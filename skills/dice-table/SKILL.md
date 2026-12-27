---
name: dice-table
description: >
  Plays a short tabletop role-playing game with real dice: a master agent narrates and makes the rules,
  each character is a separate, cheaper agent who only knows what they saw and heard, and a Python script
  rolls D4, D6, D8, D10, D12 and D20 and keeps every roll in a log that shows tampering. Ends with a
  journal page to read. Use when someone asks for an RPG session, a table with dice, "play a story with
  agents", "let luck decide" or a game to test a story idea, in any language and any genre. Needs
  subagents and Python (Claude Code). Do not use to find lines for a scene that already exists: that is
  character-table.
---

# Dice table

The fun is that nobody runs the story alone. The character chooses what to try, the master says first what is at stake, and the dice decide. What falls stands.

| Role | Who | What they do |
|---|---|---|
| Table | the open session, on any model | runs the script and calls whoever it names. Doesn't narrate, judge or repair |
| Master | the `game-master` agent | narrates, writes the stakes, makes a rule when one is missing |
| Player | the `player` agent, one call per turn of each character | tries, talks, hides |
| Luck | `scripts/dice.py` | rolls and writes it down |

No subagents here? Say so and stop. One AI playing every part knows every secret, and the game loses its point.

Installed as a plugin, the agents carry its name in front: `candlelight-rpg-kit:game-master`.

## 1. Set up

1. Ask for what is missing in **one** message: the idea, who is in it, any limit of tone. If the person says "make it up", make it up and go on.
2. Create `games/NN-name/game.json` in the person's project, from `references/example-game.json`. `references/card.md` says what goes in each field. Make a new story: don't reuse characters or places from the person's own work unless they ask.
3. Set `language` to the language the person is writing in.
4. Models: `"master": "opus"`, `"players": "sonnet"` is the default. Change it in the file, for everyone or for one person.
5. Say what it costs before starting: at most **rounds × (players + 3) + 1** calls. Three players in 4 rounds make up to 25. To spend less, cut rounds or set `"replies": 0`.

## 2. Play

`table.py` is in `scripts/`, in this skill's folder. Use its full path, and the person's own folder for the game.

```
python scripts/table.py new games/01-name
```

It answers with a call: agent, model and message. Repeat until it says the game is over:

1. Call **that agent, on that model, with that message**, and add nothing. One at a time, waiting for it to finish.
2. Run `python scripts/table.py step games/01-name`. It stores the answer, rolls the announced dice and shows the next call.

If the agent never wrote its answer, run `table.py redo`. If the format was wrong, `step` asks again by itself, up to three times.

If the two agents aren't available, use a general agent and put in front of the message: "First read your role in (this skill's folder)/../../agents/game-master.md" (or `player.md`).

**What the table never does:**
- edit an answer, a roll or `game.jsonl`, not even to fix an ugly sentence;
- call again because it didn't like what came;
- tell one agent what is on another's sheet;
- talk a player into giving in to a request: whoever hears it decides;
- start another game on top. New game, new folder.

After each round, tell whoever is watching what happened in two or three lines, with the die that weighed most.

## 3. Close

```
python scripts/table.py verify games/01-name
python scripts/table.py journal games/01-name
```

That writes `journal.html`: narration, lines, each die at the moment it fell, the rules that were made and the calls it cost. Before that you may write `notes.txt` in the game's folder, with blocks that start with `## Title`, and they go at the end of the page. Use it to say frankly where the dice helped and where they got in the way.

If the game was dull, find the rule or the card that caused it, say which, change it, and offer to play again.

## The rules

`references/rules.md` says when to roll, what pass, scrape and fail mean, and how a rule is born in the middle of a game. `references/formulas.md` says which die goes into each kind of act and why, with the odds and an example: risk, contest, project, resist, chance, harm and the world. The script puts both on the master's sheet. If someone asks how it works, explain from there.

The script guarantees what shouldn't depend on the master's memory: stakes written before the dice, a reason for each die, one act with dice per person, a new rule with a name and a number that only holds once everyone could read it, and whose secret is at risk. When the master breaks one of these, `step` sends the answer back with the reason.

The fixed numbers are in `table.py` (breath 10, tension 3) and in `dice.py` (a scrape is missing by up to 3).

## Just the dice

```
python scripts/dice.py 1d20+1d6 --who Nell --why "hold the cable" --target 12
python scripts/dice.py 1d20 --advantage
python scripts/dice.py 2d6+3 --seed "friday"
```

With no seed, luck comes from the system and never repeats. With `"seed"` in `game.json`, the same rolls in the same order give the same numbers. `python scripts/tests.py` tests the luck, the log and a whole game.
