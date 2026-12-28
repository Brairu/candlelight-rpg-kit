#!/usr/bin/env python3
"""Runs the table: builds what each one may read, rolls the announced dice and keeps everything.

  python table.py new FOLDER       starts the game described in FOLDER/game.json
  python table.py step FOLDER      stores the last answer and says who to call now
  python table.py redo FOLDER      makes the current sheet again, if the agent never answered
  python table.py score FOLDER     breath, tension, rules made and calls spent
  python table.py verify FOLDER    checks whether anyone touched the log
  python table.py journal FOLDER   writes FOLDER/journal.html with the whole game

Whoever runs the table repeats "step" and calls the agent it names. Nothing is copied by hand, so no line
and no number changes on the way. Python standard library only.
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

from dice import DiceError, Log, generator, judge, odds, parse, roll, spell
from words import leaks, repeated, silent, worn

HERE = Path(__file__).resolve().parent
BREATH, TENSION, RETRIES = 10, 4, 2
EASIEST, EXPOSED = .55, .45  # the most a risk may pass: for anyone, and for whoever has a secret at risk this round
SAID = {"pass": "passed", "scrape": "scraped by (it works, at a price)", "fail": "failed"}

OPEN = """Tell what happened and open the round. Write a JSON file like this:

{
  "scenes": [{"to": "all", "text": "..."}],
  "secrets": {"NAME": "what only this person notices now"},
  "secret_at_risk": "NAME",
  "hands": {"NAME": "what this person is holding now, or nothing"},
  "order": ["NAME", "NAME"],
  "together": [["NAME", "NAME"], ["NAME"]],
  "rules": [],
  "over": false
}

- scenes: up to 160 words per person, in prose. First what each die and each act led to, then the new situation, which asks for a decision. If people are apart, write one scene per place and put the list of names who are there instead of "all". There is no warm-up: from the first round, waiting costs something that can be seen.
- What someone did under HIDDEN was seen by nobody. Don't tell it in a scene others read, unless a die gave it away.
- secrets: only when someone notices something alone. May be empty.
- secret_at_risk: whose secret this scene threatens to show, through something seen or heard. It has to be: {risk}. Put the clue where someone else at the table can see it too. It has to raise a doubt, without saying what it is or whose: the corner of a paper, not the words on it. The detail goes in "secrets", to the owner alone, and more comes out each round, or when a die fails.
- hands: everyone in play. It's how they know what they can use.
- order: who is in play, starting with whoever was pushed hardest.
- together: who can hear whom this round.
- rules: {rule_open}
- over: true only if the story has already reached its end. Then the scene is the ending."""

JUDGE = """Everyone has said what they try. Decide what needs dice and which formula fits. Write a JSON file like this (the four stakes are models, one per formula; use only what you need):

{
  "no_dice": [{"who": "NAME", "happens": "...", "only_for": null}],
  "stakes": [
    {"formula": "risk", "who": "NAME", "act": "what they try, in a few words",
     "adds": [{"die": "+1d6", "why": "good at: ..."}], "advantage": 0, "target": 12,
     "pass": "...", "scrape": "it works, but ...", "fail": "...",
     "harm": "1d8 or null", "harmed": "NAME of who is hurt on a fail",
     "heal": "1d6 or null", "healed": "NAME", "rules": ["Name of a rule used"], "only_for": null},
    {"formula": "contest", "who": "NAME", "act": "...", "adds": [],
     "against": {"who": "OTHER NAME", "adds": [{"die": "+1d6", "why": "good at: ..."}]},
     "pass": "...", "scrape": "...", "fail": "..."},
    {"formula": "project", "who": "NAME", "act": "...", "die": "1d8", "why": "has the tool",
     "project": "short name of the job", "goal": 12, "pass": "if the job is finished", "fail": "if it isn't yet"},
    {"formula": "resist", "who": "NAME", "act": "hold out against what", "adds": [], "target": 12,
     "pass": "...", "scrape": "...", "fail": "...", "harm": "1d4"}
  ],
  "chance": [{"question": "...?", "die": "1d6", "why": "...", "bad": "...", "mixed": "...", "good": "..."}],
  "effects": [{"rule": "Name of the rule", "who": "NAME", "harm": "1d4 or null", "heal": null, "why": "what the person did"}],
  "world": {"happens": "what the threat does if the 1d12 says so", "harm": "1d4 or null", "harmed": ["NAME"]},
  "rules": []
}

- At most one act with dice per person, plus one "resist" if the place attacks them. Whoever runs no risk goes in no_dice.
- You don't know yet what will fall. Write outcomes you'd be willing to tell, each taking the story somewhere else. What you write stands.
- pass, scrape and fail: one sentence each, with a fact that can be seen. A pass solves one thing and leaves another open: it never makes everything safe.
- target: 12 is medium, 16 is hard. An act that would pass more than 55% of the time isn't worth a die: put it in no_dice, or make it harder. Otherwise the script raises the target by itself.{exposed}
- HIDDEN is what someone does without being seen. If another person is close enough to notice, make it a contest against whoever is best placed, and on a fail that person notices. The script shows those stakes, and that no_dice, only to whoever acts. To show them to more people, list everyone in only_for.
- Someone uses a thing they don't have? They reach for it first, and that is the attempt.
- adds: every die besides the d20, with its reason. advantage: 1, 0 or -1.
- chance: up to 2 yes-or-no questions about the world that you haven't decided yet. The answer can't undo what has already appeared.
- effects: harm or healing that a rule made at this table gives without a roll. Go through each rule in force and each person: a rule is the same for everyone.
- One character asking, arguing with or begging another has no dice: whoever heard it has already answered, or answers on their turn.
- only_for: a list of names, when reading the stakes would give a secret away to the others. Otherwise null.
- rules: {rule_judge}"""

RULE = """{"name": "two or three words", "text": "when it happens and which sum changes, with a number", "why": "what came up in the story that the rules didn't cover"}"""

CLOSE = """This is the last narration. Tell what the last dice led to and end the story. Write a JSON file like this:

{"scenes": [{"to": "all", "text": "..."}], "over": true}

- Up to 260 words. The ending comes from what the dice and the people did, even if it isn't the one you imagined.
- It may be sad, happy or open: follow the tone section. Don't patch it up, don't explain the moral and don't close on a punchline.
- A secret nobody found out may stay that way."""


class Table:
    fallback = ""  # the model of whoever has none in game.json. Empty means the one the session is on

    def __init__(self, folder):
        self.folder = Path(folder).resolve()
        file = self.folder / "game.json"
        if not file.exists():
            raise DiceError(f"can't find {file}. Copy references/example-game.json there and change the story")
        try:
            self.game = json.loads(file.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as e:
            raise DiceError(f"game.json has a mistake on line {e.lineno}: {e.msg}")
        self.log = Log(self.folder / "game.jsonl")
        self.reload()

    # ---------- state, always rebuilt from the log ----------
    def reload(self):
        self.ev = self.log.read()
        if self.ev:  # the game stands as it was at the start, even if game.json changes later
            self.game = self.ev[0]["game"]
        self.names = [p["name"] for p in self.game["people"]]
        self.people = {p["name"]: p for p in self.game["people"]}
        self.breath = {n: BREATH for n in self.names}
        self.tension, self.round, self.rules = TENSION, 0, []
        self.pushed, self.order, self.together, self.queue = set(), [], [], []
        self.projects, self.risked, self.asker, self.hands = {}, [], None, {}
        self.pending, self.phase, self.over = None, "open", False
        for e in self.ev:
            k = e["kind"]
            if k == "call":
                self.pending = e
            elif k == "received":
                self.pending = None
            elif k == "opening":
                self.hands = e.get("hands") or {}
                self.round, self.order, self.together = e["round"], e["order"], e["together"]
                self.queue, self.phase, self.over = list(e["order"]), "play", e["over"]
                if e.get("secret_at_risk"):
                    self.risked.append(e["secret_at_risk"])
            elif k == "turn":
                self.queue.remove(e["who"])
                if not self.queue:
                    self.asker = self.who_waits(e["i"])
                    self.phase = "reply" if self.asker else "judge"
                    self.queue = [self.asker["asks"]] if self.asker else []
            elif k in ("harm", "heal"):
                self.breath[e["who"]] = e["breath"]
            elif k == "rule":
                self.rules.append(e)
            elif k == "project":
                self.projects[e["project"]] = {"done": e["done"], "goal": e["goal"]}
            elif k == "roll" and e["push"]:
                self.pushed.add(e["who"])
            elif k == "tension":
                self.tension = e["value"]
            elif k == "round_end":
                self.phase = "open"

    def who_waits(self, until):
        """The latest request made to someone who had already played this round and hasn't answered."""
        turns = [e for e in self.ev if e["kind"] == "turn" and e["round"] == self.round and e["i"] <= until]
        replied = [e["who"] for e in turns if e.get("reply")]
        if len(replied) >= int(self.game.get("replies", 1)):
            return None
        for k in range(len(turns) - 1, -1, -1):
            who = turns[k].get("asks")
            if who and who not in replied and who in turns[k]["sees"] and self.breath[who] > 0 \
                    and any(t["who"] == who for t in turns[:k]):
                return turns[k]
        return None

    def at_risk(self):
        """Whose secret may be threatened now: nobody twice before everyone has been once."""
        having = [n for n in self.names if self.breath[n] > 0 and self.people[n].get("hides")]
        times = {n: self.risked.count(n) for n in having}
        return [n for n in having if times[n] == min(times.values())]

    def turns(self, who, rnd=None):
        return [e for e in self.ev if e["kind"] == "turn" and e["who"] == who and rnd in (None, e["round"])]

    def out_of_sight(self, who):
        """What this person is doing unseen this round, if anything."""
        mine = self.turns(who, self.round)
        last = mine[-1:] + (mine[-2:-1] if mine and mine[-1].get("kept") else [])
        return next((e["hidden"] for e in last if e.get("hidden")), "")

    def audience(self, d, *near):
        """Who reads what the master wrote about an act: whoever is near, or only its owner if it was done unseen."""
        return d.pop("only_for", None) or ([d["who"]] if self.out_of_sight(d["who"]) else self.near(d["who"], *near))

    def public_text(self, who):
        """All that the others may have read or heard. What this person did doesn't count, or a slip would become public."""
        g = self.game
        out = [g["title"], g["place"], g["tone"]] + [f'{p["name"]} {p["looks"]}' for p in g["people"]]
        for e in self.ev:
            if e["kind"] == "scene" and set(e["sees"]) != {who}:
                out.append(e["text"])
            elif e["kind"] == "turn":
                out.append(e["says"] if e["who"] == who and not e.get("openly") else e["does"] + " " + e["says"])
            elif e["kind"] == "rule":
                out.append(e["name"] + " " + e["text"])
        return " ".join(out)

    def given_away(self, d):
        """What an opening tells the others about a secret that no die has shown yet. One word may be chance, two are a clue too strong."""
        last = {(e["round"], e["who"], e["act"]): e["result"] for e in self.ev if e["kind"] == "roll"}  # a push replaces the first roll
        fell = [e[last[k]] for e in self.ev if e["kind"] == "stakes" and (k := (e["round"], e["who"], e["act"])) in last]
        for e in self.ev:
            if e["kind"] == "world" and e["acted"] or e["kind"] == "no_dice":
                fell.append(e["happens"])
            elif e["kind"] == "chance":
                fell.append(e["answer"])
        texts = [(c["to"], c["text"]) for c in d["scenes"]] + [([n], t) for n, t in d["secrets"].items()]
        for n in self.names:
            public = " ".join([self.public_text(n)] + fell)
            for readers, text in texts:
                told = leaks(text, self.people[n].get("hides") or "", public) if set(readers) - {n} else []
                if len(told) > 1:
                    return (f"others will read this, and it gives away too much of {n}'s secret ({', '.join(told)}). Show something that raises "
                            f"a doubt, without saying what it is or whose, and put the detail in \"secrets\", for {n} alone")
        return ""

    def in_force(self):
        return {r["name"].lower() for r in self.rules if r["from_round"] <= self.round}

    def add(self, kind, **k):
        self.log.add(kind, **k)
        self.reload()

    @property
    def alive(self):
        return [n for n in self.names if self.breath[n] > 0]

    def rng(self):
        return generator(self.game.get("seed"), sum("groups" in e for e in self.ev))

    # ---------- what each one reads ----------
    def story(self, reader=None):
        """The game as text. With a name, only what that person saw and heard."""
        out, rnd = [], None
        for e in self.ev:
            k = e["kind"]
            if reader and "sees" in e and reader not in e["sees"]:
                continue
            if k == "scene" and e["round"] != rnd:
                rnd = e["round"]
                out.append(f"\n## Round {rnd}")
            if k == "scene":
                where = "" if reader or set(e["sees"]) == set(self.names) else f" (only {', '.join(e['sees'])})"
                out.append(f"Narration{where}: {e['text']}")
            elif k == "secret":
                out.append(f"Only {'you notice' if reader else e['who'] + ' notices'}: {e['text']}")
            elif k == "turn":
                me = reader == e["who"]
                who = "You" if me else e["who"]
                if e.get("reply"):
                    out.append(f"({who} {'answered' if me else 'answers'} {e['to']})")
                out.append(f"{who} DOES: {e['does']}\n{who} SAYS: {e['says']}")
                if e.get("hidden") and (me or not reader):
                    out.append(f"{who} HIDDEN (nobody saw): {e['hidden']}")
                if e.get("asks") and not e.get("reply"):
                    out.append(f"({who} {'wanted' if me else 'wants'} an answer from {'you' if e['asks'] == reader else e['asks']})")
                if me or not reader:
                    out.append(f"{who} INSIDE: {e['inside']}")
            elif k == "no_dice":
                out.append(f"No dice, {e['who']}: {e['happens']}")
            elif k == "stakes":
                if e["formula"] == "project":
                    out.append(f"{e['who']}'s project: {e['act']}, {e['die']} a round up to {e['goal']}. "
                               f"If finished: {e['pass']} If not yet: {e['fail']}")
                    continue
                goal = f"against {e['against']['who']}'s dice" if e.get("against") else f"target {e['target']}"
                out.append(f"Stakes, before the dice: {e['who']} tries {e['act']}, {goal}. "
                           f"Pass: {e['pass']} Scrape: {e['scrape']} Fail: {e['fail']}")
            elif k == "defence":
                out.append(f"{e['who']} resists: {spell(e)}")
            elif k == "roll":
                again = " (pushed)" if e["push"] else ""
                out.append(f"{e['who']}'s dice{again}: {spell(e)} against {e['target']}, {SAID[e['result']]}")
            elif k == "project":
                out.append(f"Project \"{e['project']}\": {e['who']} adds {e['total']}, now {e['done']} of {e['goal']}"
                           + (". Finished." if e["done"] >= e["goal"] else "."))
            elif k == "harm":
                out.append(f"{e['who']} loses {e['total']} breath and has {e['breath']}.")
            elif k == "heal":
                out.append(f"{e['who']} gets {e['total']} back and has {e['breath']}.")
            elif k == "chance":
                out.append(f"Left to chance: {e['question']} {spell(e)}: {e['answer']}")
            elif k == "world":
                if e["acted"]:
                    out.append(f"World die: {e['total']} against tension {e['tension']}. It happened: {e['happens']}")
                elif not reader:
                    out.append(f"World die: {e['total']} against tension {e['tension']}. The threat held back.")
            elif k == "rule":
                out.append(f"New rule at the table: {e['name']}. {e['text']}")
        return "\n".join(out).strip() or "(the game hasn't started)"

    @staticmethod
    def card(p):
        fields = (("background", "Who you are"), ("good_at", "Good at"), ("bad_at", "Bad at"), ("wants", "Wants tonight"),
                  ("hides", "Hides"), ("knows", "Knows"), ("speech", "Way of talking (a leaning, not words to repeat)"))
        return "\n".join([f"{p['name']}, {p['age']}. From outside: {p['looks']}"]
                         + [f"- {label}: {p[k]}" for k, label in fields if p.get(k)])

    def shared(self):
        g = self.game
        text = f"# {g['title']}\n\n## The place\n{g['place']}\n\n## Tone and limits\n{g['tone']}"
        text += f"\n\nWrite narration and lines in {g.get('language', 'English')}. Keep the field names and labels in English."
        if self.rules:
            text += "\n\n## Rules made at this table, the same for everyone\n" + "\n".join(
                f"- **{r['name']}** (from round {r['from_round']}): {r['text']}" for r in self.rules)
        return text

    def player_sheet(self, name):
        others = "\n".join(f"- {o['name']}, {o['age']}: {o['looks']}" + ("" if self.breath[o["name"]] > 0 else " (out of the game)")
                           for o in self.game["people"] if o["name"] != name)
        hears = [o for g in self.together if name in g for o in g if o != name and self.breath[o] > 0]
        token = "You still have your only push." if name not in self.pushed else 'You have used your push. Write "no" in PUSHES.'
        said = [e["says"] for e in self.turns(name)]
        front = [e for e in self.ev if e["kind"] == "turn" and e["round"] == self.round and e["who"] != name and name in e["sees"]]
        front = [self.asker] if self.phase == "reply" else front[-3:]
        just = "\n".join(f"{e['who']} DOES: {e['does']}\n{e['who']} SAYS: {e['says']}"
                         + (f"\n({e['who']} wants an answer from you)" if e.get("asks") == name else "") for e in front) \
            or "Nobody has acted yet this round. React to the last narration."
        tired = worn(said, self.names)
        tired = f"\nYou have worn these out. Leave them out of this line: {'; '.join(tired)}." if tired else ""
        if self.phase == "reply":
            mine = [e for e in self.ev if e["kind"] == "turn" and e["who"] == name][-1]
            invite = (f"{self.asker['who']} is waiting for your answer now, {name}, before the dice. This round you had already "
                      f"tried this: {mine['does']}\nYou decide whether to give in, refuse, lie or dodge. No die can make you. "
                      "You may keep what you were going to do or change it.")
        else:
            invite = (f"It's your turn, {name}. What do you do? Try ONE thing. The dice decide whether it works, so write the attempt "
                      "and not the result. If someone asked you for something, it's up to you: no die can make you.")
        does = 'the word KEEP, in English, or the new attempt that replaces the last one' if self.phase == "reply" else "what you try now, only as a stranger across the room would see it"
        return f"""{self.shared()}

## You
{self.card(self.people[name])}

## Who is with you in the story
{others}

## What you have seen and heard
{self.story(name)}

## Now
Round {self.round} of {self.game['rounds']}. Your breath: {self.breath[name]} of {BREATH}. {token}
In your hands when the round began: {self.hands.get(name) or 'nothing the story has mentioned'}.
Who can hear you: {', '.join(hears) or 'nobody'}.

What just happened in front of you:
{just}

{invite}
If someone spoke to you, your line has to meet what they said: a yes, a no, a dodge, a question back. Then your own business.{tired}

Write exactly these six lines:
DOES: ({does}. Everyone near reads this line: no reason, no amount, nothing that only you know)
HIDDEN: (what you do without being seen, or what the gesture is really for. Only the master reads it. Or nothing)
SAYS: (what comes out of your mouth, no quotation marks, or nothing)
ASKS: (the name of who you want an answer from now, or nobody)
INSIDE: (one sentence of what you didn't say)
PUSHES: (yes or no. "Yes" spends your only push if the roll fails: you roll again, and failing twice hurts more)"""

    def master_sheet(self, phase):
        g, last = self.game, self.round >= self.game["rounds"]
        task = {"open": OPEN, "judge": JUDGE, "close": CLOSE}[phase]
        made = "usually []. " if self.rules or self.round < 1 else (
            "this table has no rule of its own yet. Look for what has come up and will come back: a floor, a light, an animal, a "
            "tool, a habit. If there is one, now is the time. If not, []. ")
        exposed = self.risked[-1] if self.risked else None
        task = task.replace("{exposed}", f" This round it is {exposed}'s secret that is at risk: {exposed} should have something "
                            "at stake, never above 45%, and the fail shows a piece of the secret to someone else." if exposed else "")
        task = task.replace("{risk}", " or ".join(self.at_risk()) or "nobody, leave it null").replace(
            "{rule_open}", made + "If the new situation needs a sum that doesn't exist, make up to one: " + RULE
            + ". It holds from this round, because everyone reads it before acting.").replace(
            "{rule_judge}", "[]. No new rule in the last round." if last else
            made + "If someone tried something the rules don't cover, settle it now with the closest formula and make up to "
            "one rule for next time: " + RULE + ". It holds only from the next round.")
        r = self.round + (phase == "open")
        moment = "End of the game" if phase == "close" else f"Round {r} of {g['rounds']}"
        if phase == "open" and r == g["rounds"]:
            moment += ", the last one: the situation has to force each of them to decide"
        score = ", ".join(f"{n} {self.breath[n]}" + (" (out of the game)" if self.breath[n] <= 0 else "") for n in self.names)
        hands = " In their hands: " + "; ".join(f"{n}, {v}" for n, v in self.hands.items()) + "." if self.hands and phase == "judge" else ""
        jobs = "".join(f" Project {n}: {o['done']} of {o['goal']}." for n, o in self.projects.items() if o["done"] < o["goal"])
        ref = HERE.parent / "references"
        cards = "\n\n".join(self.card(p) for p in g["people"])
        return f"""{self.shared()}

## Only you know
{g['only_the_master_knows']}

## The people
{cards}

{(ref / 'rules.md').read_text(encoding='utf-8')}
{(ref / 'formulas.md').read_text(encoding='utf-8')}
# The game so far
{self.story()}

# Now
{moment}. Breath: {score}. Tension: {self.tension}. In play: {', '.join(self.alive)}.{jobs}{hands}

{task}"""

    # ---------- moving on ----------
    def call(self, error=None, again=None):
        if again:
            role, phase, attempt = again["role"], again["phase"], again["attempt"] + 1
        elif self.phase in ("play", "reply"):
            role, phase, attempt = self.queue[0], self.phase, 1
        else:
            role, phase, attempt = "master", self.phase, 1
            if phase == "open" and (self.round >= self.game["rounds"] or not self.alive):
                phase = "close"
        models = self.game.get("models") or {}
        model = (models.get("master") if role == "master" else self.people[role].get("model") or models.get("players")) \
            or self.fallback
        text = self.master_sheet(phase) if role == "master" else self.player_sheet(role)
        if error:
            text += (f"\n\nThis was your last answer:\n\n{(self.folder / again['answer']).read_text(encoding='utf-8-sig').strip()}\n\n"
                     f"It can't be used: {error}\nWrite the whole answer again, fixing only that.")
        n = sum(e["kind"] == "call" for e in self.ev) + 1
        plain = unicodedata.normalize("NFKD", role.lower()).encode("ascii", "ignore").decode()
        base = f"{n:02d}-{re.sub('[^a-z0-9]+', '-', plain).strip('-') or 'person'}-{phase}"
        for d in ("sheets", "answers"):
            (self.folder / d).mkdir(exist_ok=True)
        (self.folder / "sheets" / f"{base}.md").write_text(text + "\n", encoding="utf-8")
        self.add("call", n=n, role=role, phase=phase, model=model, attempt=attempt, sheet=f"sheets/{base}.md",
                 answer=f"answers/{base}.{'json' if role == 'master' else 'txt'}")

    def show_call(self):
        e = self.pending
        print(f"\nCALL {e['n']}: {e['role']}")
        print(f"agent: {'game-master' if e['role'] == 'master' else 'player'}   model: {e['model'] or 'the same as this session'}")
        print(f"message: Read {(self.folder / e['sheet']).as_posix()} and write your answer to "
              f"{(self.folder / e['answer']).as_posix()}. Don't open any other file. When it is written, reply only: done.")

    def step(self):
        if self.over:
            print("The game is over. Run: table.py journal")
            return
        if self.pending:
            e, file = self.pending, self.folder / self.pending["answer"]
            if not file.exists():
                print("Still waiting for this answer:")
                return self.show_call()
            raw = file.read_text(encoding="utf-8-sig")
            try:
                data = self.read_master(raw, e["phase"], e["attempt"]) if e["role"] == "master" else self.read_turn(raw, e["role"], e["attempt"])
            except (DiceError, TypeError, ValueError, AttributeError, KeyError) as x:
                why = str(x) if isinstance(x, DiceError) else f"a field has the wrong shape ({x})"
                if e["attempt"] > RETRIES:
                    raise DiceError(f"{e['role']} got the format wrong {e['attempt']} times ({why}). Look at {file}")
                self.add("received", n=e["n"], ok=False, error=why)
                self.call(error=why, again=e)
                print(f"The answer can't be used ({why}). Call again:")
                return self.show_call()
            self.add("received", n=e["n"], ok=True)
            getattr(self, "apply_" + e["phase"])(data, e["role"])
        if self.over:
            print("\nThe game is over. Run: table.py journal")
            return
        self.call()
        self.show_call()

    # ---------- reading answers ----------
    def read_turn(self, raw, who, attempt=1):
        labels, got = "DOES|HIDDEN|SAYS|ASKS|INSIDE|PUSHES", {"ASKS": "", "HIDDEN": ""}
        for label in labels.split("|"):
            m = re.search(rf"^\W*{label}\W*?:\s*(.*?)(?=^\W*(?:{labels})\W*?:|\Z)", raw, re.M | re.S | re.I)
            if m:
                got[label] = re.sub(r"\s+", " ", m.group(1)).strip().strip("*").strip()
            elif label not in got:
                raise DiceError(f"the line {label}: is missing")
        asks = next((n for n in self.names if n != who and re.search(rf"\b{re.escape(n)}\b", got["ASKS"], re.I)), None)
        does, hidden = got["DOES"], "" if silent(got["HIDDEN"]) else got["HIDDEN"]
        # The line everyone reads can't hold the secret. One chance to write it again; after that, the act is kept out of sight.
        openly = re.match(r"\W*openly\W+", does, re.I)
        if openly:
            does = does[openly.end():]
        shown = [] if openly else leaks(does, self.people[who].get("hides") or "", self.public_text(who))
        again = repeated(got["SAYS"], [e["says"] for e in self.turns(who)])
        if attempt == 1 and (shown or again):
            raise DiceError(" ".join(
                ([f"everyone near reads DOES, and it holds something from your secret ({', '.join(shown)}). Write there only what a "
                  "stranger would see, and move the rest to HIDDEN. If you truly want them to see it, start DOES with OPENLY."] if shown else [])
                + ([f'you have already said "{again}". Say something else, that answers what was just said, or say nothing.'] if again else [])))
        if shown:
            does, hidden = "(something the others can't make out)", " ".join(x for x in (does, hidden) if x)
        return {"asks": asks, "does": does, "hidden": hidden, "openly": bool(openly), "says": got["SAYS"], "inside": got["INSIDE"],
                "pushes": got["PUSHES"].lower().startswith("yes")}

    def check_names(self, v, where):
        v = [v] if isinstance(v, str) else list(v or [])
        for n in v:
            if n not in self.names:
                raise DiceError(f"{where} has a name that isn't at the table: {n}")
        return v

    @staticmethod
    def check_dice(v):
        if v in (None, "", "null"):
            return None
        parse(v)
        return v

    def read_master(self, raw, phase, attempt=1):
        m = re.search(r"\{.*\}", raw, re.S)
        try:
            d = json.loads(m.group(0) if m else raw, strict=False)
        except json.JSONDecodeError as e:
            raise DiceError(f"the JSON doesn't open: {e.msg}, line {e.lineno}")
        if phase in ("open", "close"):
            self.read_scenes(d, phase)
            if attempt == 1 and not d["over"] and (much := self.given_away(d)):
                raise DiceError(much)
        else:
            self.read_judgement(d)
        d["rules"] = d.get("rules") or []
        if len(d["rules"]) > 1:
            raise DiceError("one new rule at a time, at most")
        for r in d["rules"]:
            if not isinstance(r, dict) or not all(str(r.get(k) or "").strip() for k in ("name", "text", "why")):
                raise DiceError('a new rule needs "name", "text" and "why"')
            if not re.search(r"\d", r["text"]):
                raise DiceError(f"the rule {r['name']} has no number: say which die or which sum changes")
            if r["name"].lower() in {x["name"].lower() for x in self.rules}:
                raise DiceError(f"the rule {r['name']} already exists. A rule made at the table can't be replaced")
            if phase == "close" or phase == "judge" and self.round >= self.game["rounds"]:
                raise DiceError("in the last round, no new rule after everyone has acted")
        return d

    def read_scenes(self, d, phase):
        scenes = d.get("scenes") or []
        if not scenes or not all(isinstance(c, dict) and c.get("text") for c in scenes):
            raise DiceError('"scenes" with "text" is missing')
        for c in scenes:
            c["to"] = list(self.names) if c.get("to", "all") == "all" else self.check_names(c["to"], "scenes")
        d["over"] = phase == "close" or bool(d.get("over"))
        d["secrets"] = {k: v for k, v in (d.get("secrets") or {}).items() if v}
        self.check_names(d["secrets"], "secrets")
        d["hands"] = {k: str(v) for k, v in (d.get("hands") or {}).items() if v}
        self.check_names(d["hands"], "hands")
        if not d["over"]:
            may = self.at_risk()
            if may and d.get("secret_at_risk") not in may:
                raise DiceError(f"secret_at_risk has to be {' or '.join(may)}: the others have already been through it")
            seen = {n for c in scenes for n in c["to"]}
            for n in self.alive:
                if n not in seen:
                    raise DiceError(f"{n} is in play and got no scene")
        order = [n for n in dict.fromkeys(self.check_names(d.get("order"), "order")) if n in self.alive]
        d["order"] = order + [n for n in self.alive if n not in order]
        groups = [[n for n in self.check_names(g, "together") if n in self.alive] for g in d.get("together") or [self.alive]]
        d["together"] = [g for g in groups if g] + [[n] for n in self.alive if not any(n in g for g in groups)]

    def read_judgement(self, d):
        done = set()
        for s in d.setdefault("stakes", []):
            self.read_stakes(s, done)
        if len(d.setdefault("chance", [])) > 2:
            raise DiceError("at most two questions left to chance per round")
        for q in d["chance"]:
            if not all(q.get(k) for k in ("question", "die", "bad", "mixed", "good")):
                raise DiceError('each chance needs "question", "die", "bad", "mixed" and "good"')
            if q["die"].replace(" ", "").lower().lstrip("1") not in ("d4", "d6", "d8", "d12"):
                raise DiceError("a question left to chance uses 1d4, 1d6, 1d8 or 1d12")
        for x in d.setdefault("effects", []):
            self.check_names(x.get("who") or "", "effects")
            if x["who"] not in self.alive or str(x.get("rule", "")).lower() not in self.in_force():
                raise DiceError("an effect is for someone in play and comes from a rule that already holds this round")
            x["harm"], x["heal"] = self.check_dice(x.get("harm")), self.check_dice(x.get("heal"))
            if bool(x["harm"]) == bool(x["heal"]):
                raise DiceError('each effect has "harm" or "heal", one of the two')
        for s in d.setdefault("no_dice", []):
            self.check_names(s.get("who") or "", "no_dice")
            s["only_for"] = self.check_names(s.get("only_for"), "only_for") or None
        w = d.get("world") or {}
        if not w.get("happens"):
            raise DiceError('"world" with "happens" is missing')
        d["world"] = {"happens": w["happens"], "harm": self.check_dice(w.get("harm")),
                      "harmed": [n for n in self.check_names(w.get("harmed"), "world") if n in self.alive]}

    def read_stakes(self, s, done):
        s["formula"] = f = str(s.get("formula") or "risk").lower()
        if f not in ("risk", "contest", "project", "resist"):
            raise DiceError(f"there is no formula {f}. Use risk, contest, project or resist")
        need = ["who", "act", "pass", "fail"] + {"project": ["project", "die"], "contest": ["scrape", "against"]}.get(
            f, ["scrape", "target"])
        for k in need:
            if not s.get(k):
                raise DiceError(f'a {f} is missing "{k}"')
        self.check_names(s["who"], "stakes")
        key = (s["who"], f == "resist")
        if key in done or s["who"] not in self.alive:
            raise DiceError(f"{s['who']} gets one act with dice per round, and only while in play")
        done.add(key)
        s["only_for"] = self.check_names(s.get("only_for"), "only_for") or None
        s["rules"] = s.get("rules") or []
        for r in s["rules"]:
            if r.lower() not in self.in_force():
                raise DiceError(f"the rule {r} doesn't exist or doesn't hold yet this round")
        if f == "project":
            old = self.projects.get(s["project"])
            s["goal"] = old["goal"] if old else int(s.get("goal") or 12)
            if old and old["done"] >= old["goal"]:
                raise DiceError(f"the project {s['project']} is already finished")
            if any(x == 20 for _, _, x in parse(s["die"])):
                raise DiceError("a project has no d20: use 1d4, 1d6, 1d8, 1d10 or 1d12")
            return
        s["adds"] = s.get("adds") or []
        s["dice"] = self.build(s["adds"], s["who"])
        s["advantage"] = max(-1, min(1, int(s.get("advantage") or 0)))
        if f == "contest":
            a = s["against"]
            if a.get("who") not in self.alive or a["who"] == s["who"]:
                raise DiceError("in a contest, the other side has to be someone else who is in play")
            a["adds"] = a.get("adds") or []
            a["dice"] = self.build(a["adds"], a["who"])
            s.pop("target", None)
        else:
            s.pop("against", None)
            s["target"] = int(s["target"])
            if not 5 <= s["target"] <= 25:
                raise DiceError("the target goes from 5 to 25")
            if f == "risk":
                top, asked = EXPOSED if self.risked[-1:] == [s["who"]] else EASIEST, s["target"]
                while s["target"] < 25 and odds(s["dice"], s["advantage"], s["target"])["pass"] > top:
                    s["target"] += 1
                if s["target"] > asked:
                    s["raised_from"] = asked
        s["harm"], s["heal"] = self.check_dice(s.get("harm")), self.check_dice(s.get("heal"))
        s["harmed"] = (self.check_names(s.get("harmed") if s["harm"] else None, "harmed") or [s["who"]])[0]
        s["healed"] = (self.check_names(s.get("healed") if s["heal"] else None, "healed") or [s["who"]])[0]
        s["odds"] = {k: round(v, 4) for k, v in odds(
            s["dice"], s["advantage"], s.get("target"), s["against"]["dice"] if f == "contest" else None).items()}

    @staticmethod
    def build(adds, owner):
        """1d20 plus each die that has a reason."""
        if len(adds) > 4:
            raise DiceError("at most four dice besides the d20")
        out = "1d20"
        for x in adds:
            die = str(x.get("die", "")).replace(" ", "").lower()
            die = die if die[:1] in ("+", "-") else "+" + die
            if not x.get("why"):
                raise DiceError(f"{owner}'s die {die} has no reason")
            if any(k == 20 for _, _, k in parse(die)):
                raise DiceError("the d20 comes in by itself; adds takes only the other dice")
            x["die"] = die
            out += die
        return out

    # ---------- applying ----------
    def near(self, *who):
        return [n for n in self.names if n in who or any(n in g and w in g for g in self.together for w in who)]

    def apply_open(self, d, _):
        r = self.round if d["over"] and self.round >= self.game["rounds"] else self.round + 1
        for c in d["scenes"]:
            self.add("scene", round=r, sees=c["to"], text=c["text"], ending=d["over"])
        for n, text in d["secrets"].items():
            self.add("secret", round=r, who=n, sees=[n], text=text)
        self.keep_rules(d["rules"], r, r)
        self.add("opening", round=r, order=d["order"], together=d["together"], over=d["over"], hands=d["hands"],
                 secret_at_risk=None if d["over"] else d.get("secret_at_risk"))

    apply_close = apply_open

    def keep_rules(self, rules, rnd, from_round):
        for x in rules:
            self.add("rule", round=rnd, from_round=from_round, name=x["name"], text=x["text"], why=x["why"])
            print(f"New rule, holds from round {from_round}: {x['name']}. {x['text']}")

    def apply_play(self, d, who):
        self.add("turn", round=self.round, who=who, sees=self.near(who), **d)

    def apply_reply(self, d, who):
        before = [e for e in self.ev if e["kind"] == "turn" and e["who"] == who][-1]
        kept = bool(re.match(r"\W*(i )?(keep|mantenho|mantengo)\b", d["does"], re.I))
        if kept:
            d["pushes"] = d["pushes"] or before["pushes"]
        self.add("turn", round=self.round, who=who, sees=self.near(who), reply=True, kept=kept, to=self.asker["who"], **d)

    def apply_judge(self, d, _):
        r = self.round
        pushes = {e["who"]: e["pushes"] for e in self.ev if e["kind"] == "turn" and e["round"] == r}
        for s in d["no_dice"]:
            self.add("no_dice", round=r, who=s["who"], sees=self.audience(s), happens=s["happens"])
        # Everything at stake goes into the log before the first die falls.
        for s in d["stakes"]:
            other = (s.get("against") or s)["who"]
            s["sees"] = self.audience(s, s.get("harmed", s["who"]), other)
            self.add("stakes", round=r, **s)
        for q in d["chance"]:
            self.add("chance_stakes", round=r, **q)
        for x in d["effects"]:
            self.add("effect", round=r, **x)
        self.add("world_stakes", round=r, tension=self.tension, **d["world"])
        fails = sum(self.resolve(s, pushes.get(s["who"], False)) for s in d["stakes"])
        for q in d["chance"]:
            x = roll(q["die"], 0, self.rng())
            res = "bad" if x["total"] <= 2 else "mixed" if x["total"] <= 4 else "good"
            self.add("chance", round=r, sees=[], result=res, answer=q[res], **q, **x)
            print(f"Chance, {q['question']} {spell(x)}: {q[res]}")
        for x in d["effects"]:
            if self.breath[x["who"]] > 0:
                (self.hurt if x["harm"] else self.mend)(x["who"], x["harm"] or x["heal"], "rule " + x["rule"], list(self.names))
        x, w = roll("1d12", 0, self.rng()), d["world"]
        acted = x["total"] <= self.tension
        self.add("world", round=r, sees=list(self.names), tension=self.tension, acted=acted, happens=w["happens"], **x)
        print(f"World die: {x['total']} against tension {self.tension}: {'the threat acts' if acted else 'nothing'}")
        if acted and w["harm"]:
            for n in w["harmed"]:
                if self.breath[n] > 0:
                    self.hurt(n, w["harm"], "the world", list(self.names))
        self.add("tension", round=r, value=TENSION if acted else self.tension + 1 + fails)
        self.keep_rules(d["rules"], r, r + 1)
        self.add("round_end", round=r)

    def resolve(self, s, pushes):
        """Rolls one set of stakes and does what it promised. Returns 1 on a fail."""
        r, sees, who, target = self.round, s["sees"], s["who"], s.get("target")
        if s["formula"] == "project":
            x = roll(s["die"], 0, self.rng())
            done = min(s["goal"], self.projects.get(s["project"], {"done": 0})["done"] + max(0, x["total"]))
            self.add("project", round=r, who=who, sees=sees, project=s["project"], goal=s["goal"], done=done, act=s["act"], **x)
            print(f"{who}, project {s['project']}: {spell(x)}, now {done} of {s['goal']}")
            return 0
        if s["formula"] == "contest":
            other = s["against"]
            x = roll(other["dice"], 0, self.rng())
            self.add("defence", round=r, who=other["who"], sees=sees, against=who, act=s["act"], **x)
            print(f"{other['who']} resists: {spell(x)}")
            target = x["total"]
        for turn in (1, 2):
            x = roll(s["dice"], s["advantage"], self.rng())
            res = judge(x, target)
            self.add("roll", round=r, who=who, sees=sees, act=s["act"], formula=s["formula"], target=target, result=res,
                     push=turn == 2, **x)
            print(f"{who}, {s['act']}: {spell(x)} against {target}: {SAID[res]}")
            if res != "fail" or not pushes or who in self.pushed or s["formula"] == "resist":
                break
        if res == "fail" and (s["harm"] or turn == 2):
            self.hurt(s["harmed"], (s["harm"] or "") + ("+1d6" if turn == 2 else ""), s["act"], sees)
        if res != "fail" and s["heal"] and self.breath[s["healed"]] > 0:
            self.mend(s["healed"], s["heal"], s["act"], sees)
        return int(res == "fail")

    def mend(self, who, dice, act, sees):
        x = roll(dice, 0, self.rng())
        now = min(BREATH, self.breath[who] + max(0, x["total"]))
        self.add("heal", round=self.round, who=who, sees=sorted(set(sees) | {who}), act=act, breath=now, **x)
        print(f"{who} gets {x['total']} back and has {now}")

    def hurt(self, who, dice, act, sees):
        x = roll(dice, 0, self.rng())
        now = max(0, self.breath[who] - max(0, x["total"]))
        self.add("harm", round=self.round, who=who, sees=sorted(set(sees) | {who}), act=act, breath=now, **x)
        print(f"{who} loses {x['total']} breath and has {now}")

    def score(self):
        print(f"Round {self.round} of {self.game['rounds']}. Tension {self.tension}. Calls: {sum(e['kind'] == 'call' for e in self.ev)}")
        for n in self.names:
            print(f"  {n}: breath {self.breath[n]}{', push spent' if n in self.pushed else ''}")
        for r in self.rules:
            print(f"  rule made in round {r['round']}: {r['name']}. {r['text']}")


def new(folder, table=Table):
    t = table(folder)
    if t.ev:
        raise DiceError("there is already a game in that folder. Use another one: the log is never erased")
    g = t.game
    for k in ("title", "rounds", "place", "tone", "only_the_master_knows", "people"):
        if not g.get(k):
            raise DiceError(f'game.json has no "{k}"')
    if not 2 <= len(g["people"]) <= 4 or len(set(t.names)) != len(t.names):
        raise DiceError("a table has 2 to 4 people, with different names")
    for p in g["people"]:
        for k in ("name", "age", "looks", "background", "good_at", "bad_at", "wants"):
            if not p.get(k):
                raise DiceError(f'the card of {p.get("name", "someone")} has no "{k}"')
        if p["name"].lower() in ("master", "all", "nobody"):
            raise DiceError("master, all and nobody can't be names")
    g["rounds"] = int(g["rounds"])
    t.add("start", game=g)
    top = g["rounds"] * (len(t.names) + 2 + int(g.get("replies", 1))) + 1
    print(f"Game created. It will spend up to {top} calls, not counting repeats for a broken format.")
    t.step()


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 3 or sys.argv[1] not in ("new", "step", "redo", "score", "verify", "journal"):
        sys.exit(__doc__)
    cmd, folder = sys.argv[1:]
    try:
        if cmd == "new":
            return new(folder)
        t = Table(folder)
        if not t.ev:
            raise DiceError("the game hasn't started. First run: table.py new")
        if cmd == "step":
            t.step()
        elif cmd == "redo":
            if not t.pending:
                raise DiceError("no answer is pending")
            e = t.pending
            t.add("received", n=e["n"], ok=False, error="no answer")
            t.call(again=e)
            t.show_call()
        elif cmd == "score":
            t.score()
        elif cmd == "verify":
            bad = t.log.verify()
            print("\n".join(bad) if bad else "The log is whole: no line was changed.")
            sys.exit(1 if bad else 0)
        else:
            from journal import write
            print("Journal at", write(t))
    except DiceError as e:
        sys.exit(f"Error: {e}")


if __name__ == "__main__":
    main()
