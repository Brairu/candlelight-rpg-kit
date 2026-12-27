# Candlelight RPG Kit

Skills for Claude that sit characters down at a table. Each character is a separate agent who knows only their own part, so nobody answers knowing too much.

**Never played?** Say: *"Play a short RPG with dice. Make up the story."*

| Skill | What it does | Use it when |
|---|---|---|
| **dice-table** | Plays a short role-playing game with real dice: a master, two to four characters, and a journal to read at the end | you want a story nobody planned, or to see what happens to an idea when luck gets a vote |
| **character-table** | Lets the characters improvise a scene you already have, and brings back the few lines worth keeping | a dialogue in your book or script feels stiff |

You don't need to call them by name. Ask for what you want, and Claude picks the skill.

## Install

### In Claude Code

```
claude plugin marketplace add Brairu/candlelight-rpg-kit
claude plugin install candlelight-rpg-kit@candlelight-rpg-kit
```

To try it from a folder or a zip without installing: `claude --plugin-dir ./candlelight-rpg-kit.zip`

### In the Claude app

1. Open **Customize > Plugins > Add**.
2. Choose **Add marketplace > Add from a repository** and type `Brairu/candlelight-rpg-kit`.

Or download the zip and choose **Add > Upload plugin**.

**What you need.** Both skills need subagents, so Claude Code is the place to play. The dice need Python 3.8 or newer, and nothing else.

## dice-table

The character says what they try. The master writes what is at stake. Then a script rolls, and what falls stands, even when it ruins the master's plan.

> **Try:** "Three people stuck in a lift on New Year's Eve. Play it in 4 rounds, with the players on Haiku."

### What a roll looks like

Danny goes into a cloud of gas to bring Ruth out. The master writes this first:

| | |
|---|---|
| The luck of the moment | 1d20 |
| Good at it: he's strong and knows the floor | +1d6 |
| Ruth bangs her torch so he can find her | +1d4 |
| Marla calls out where the door is | +1d4 |
| The cloud | -1d4 |
| **Target** | **16, hard** |
| Pass | he gets her out, awake |
| Scrape, short by 1 to 3 | he gets her out, but she won't be answering anything tonight |
| Fail | he comes back with empty hands |

They fell 17, 1, 1, 1 and 3. That's 17: he made it by one.

### The formulas

| Formula | For | Dice |
|---|---|---|
| **Risk** | a person against the situation | 1d20 and what helps, against 8, 12, 16 or 20 |
| **Contest** | a person against a person | both roll, and one total is the other's target |
| **Project** | work that takes time | one die a round, bigger with a better tool |
| **Resist** | the place strikes first | 1d20 and what helps |
| **Chance** | what not even the master knows | 1d4 to 1d12: the size is how likely it is |
| **World** | the danger that grows | 1d12 against a tension that rises every round |

The [formulas page](skills/dice-table/references/formulas.md) has the odds, the reasons and an example of each.

### Rules made during the game

When the story brings in something the rules don't cover, the master can make one, with a name, a number and a reason. It holds only once everyone could read it, it's the same for everyone, and it can't be taken back. The journal shows where it was born and every time it counted.

### What the script takes care of

- **Real luck.** Numbers come from the operating system, not from the AI. Add a seed if you want to repeat a game.
- **Stakes before dice.** They're in the log before the first die falls.
- **A log that shows tampering.** Every line is sealed with the one before.
- **Secrets.** Each agent gets a sheet with only what that person saw and heard.
- **Asking has no dice.** Whoever hears a request decides, and can answer right away.

### What it costs

At most **rounds × (players + 3) + 1** calls to agents. Three players in 4 rounds make up to 25. Choose the models in the game file: by default the master is on Opus and the players on Sonnet.

```
python skills/dice-table/scripts/dice.py 1d20+1d6 --target 12
python skills/dice-table/scripts/tests.py
```

## character-table

For a scene that already exists. The characters improvise it without seeing the original, and a director brings back two to four exchanges. Your text is never replaced: the result comes next to it, and you choose.

> **Try:** "Put these two characters at the table and see what they'd really say in this scene."

## Goes well with

[Campfire Story Kit](https://github.com/Brairu/campfire-story-kit), for writing the story, and [Lantern Cinema Kit](https://github.com/Brairu/lantern-cinema-kit), for filming it. You don't need either.

## Make it yours

The rules are two short pages in [`references`](skills/dice-table/references). The master reads them in every game, so changing a page changes the game. To write your own story, start from [`example-game.json`](skills/dice-table/references/example-game.json).

## Known limits

- **It has been played three times so far, with every agent on Opus:** two full games in Portuguese and a one-round game in English. Cheaper models as players haven't been tried yet, and their lines may be simpler.
- The agents are told to open only their own sheet. Nothing in the script stops one from opening another file.
- The log shows if someone changed a line. It can't stop someone from rebuilding the whole file.
- In our test of character-table, the improvised scene as a whole dragged, and a plain revision read better. The best lines came from the table, though, and that's what it is for.

License: [MIT](LICENSE). Use it, change it, share it. Just keep the license notice.
