---
name: dice-table
description: >
  Plays a short tabletop role-playing game with real dice: a master agent narrates and makes the rules,
  each character is a separate agent who only knows what they saw and heard, and a Python script
  rolls D4, D6, D8, D10, D12 and D20 and keeps every roll in a log that shows tampering. Ends with a
  journal page to read. Use when someone asks for an RPG session, a table with dice, "play a story with
  agents", "let luck decide" or a game to test a story idea, in any language and any genre. Needs
  Python, and either agents or permission to run commands. Do not use to find lines for a scene that already exists: that is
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

## Which way to play

One AI playing every part knows every secret, and the game loses its point. So each call has to start from zero. Take the first that is possible here:

1. **With agents.** The `game-master` and `player` agents are in your list (installed as a plugin, they carry its name in front: `candlelight-rpg-kit:game-master`). If you have agents but not these two, use a general one and put in front of the message: "First read your role in (this skill's folder)/references/game-master.md", or `player.md`. If you can choose their tools, give them only reading and writing files: they need nothing else, and each call gets much cheaper. Each must begin with an empty context. **In Codex, ask for it: `fork_turns: "none"`, or `fork_context: false` where that is the option.** Otherwise it may hand over this whole conversation, secrets included.
2. **With no agents, but you can run commands.** After setting up (section 1), `scripts/play.py` plays the whole game by itself, opening the program again for each call: `python scripts/play.py games/01-name --with opencode`. It takes `claude`, `codex`, `gemini`, `ollama`, `opencode`, `qwen` or a full command, and `--model NAME`. It can take a long while, and it goes on from where it stopped if you run it again. The program has to be signed in on the terminal first: for `claude`, that is `claude auth login`, even if the person already uses the app.
   **This is also the cheap way.** Each call carries one role and one sheet and nothing else, while a general agent carries all its tools along.
3. **Neither.** Say so and stop. Someone patient can still play by hand, with a new chat for each call: `references/by-hand.md`.

## 1. Set up

1. Ask for what is missing in **one** message: the idea, who is in it, any limit of tone. If the person says "make it up", make it up and go on.
2. Create `games/NN-name/game.json` in the person's project, from `references/example-game.json`. `references/card.md` says what goes in each field. Make a new story: don't reuse characters or places from the person's own work unless they ask.
3. Set `language` to the language the person is writing in.
4. Models: any the program accepts, for everyone or for one person. In Claude Code, write `"master": "opus"` and `"players": "sonnet"` unless the person chose others. Anywhere else, leave them empty, and everyone uses the model of the session, or write the names the person gives you. Some programs can't change the model at each call: there, it is chosen when the agents are installed.
5. Say what it costs before starting: at most **rounds × (players + 3) + 1** calls. Three players in 4 rounds make up to 25. To spend less, cut rounds or set `"replies": 0`.

## 2. Play

`table.py` is in `scripts/`, in this skill's folder. Use its full path, and the person's own folder for the game.

```
python scripts/table.py new games/01-name
```

It answers with a call: agent, model and message. Repeat until it says the game is over:

1. Call **that agent, on that model, with that message**, and add nothing. "The same as this session" means naming no model. One at a time, waiting for it to finish.
2. Run `python scripts/table.py step games/01-name`. It stores the answer, rolls the announced dice and shows the next call.

If the agent never wrote its answer, run `table.py redo`. If the format was wrong, or a player gave away their own secret or repeated a line, `step` asks again by itself. Just call the agent it names.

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

It also watches the players: a line everyone reads that holds a word from the player's own secret goes back once, and so does a line that repeats an earlier one. The master is watched too: an opening that holds two or more words from someone's secret, before any die has shown it, goes back once. It compares words, so a secret told in quite different words can still slip through.

The fixed numbers are in `table.py` (breath 10, tension 4, the 55% and 45% limits) and in `dice.py` (a scrape is missing by up to 3).

## Just the dice

```
python scripts/dice.py 1d20+1d6 --who Nell --why "hold the cable" --target 12
python scripts/dice.py 1d20 --advantage
python scripts/dice.py 2d6+3 --seed "friday"
```

With no seed, luck comes from the system and never repeats. With `"seed"` in `game.json`, the same rolls in the same order give the same numbers. `python scripts/tests.py` tests the luck, the log and a whole game.
