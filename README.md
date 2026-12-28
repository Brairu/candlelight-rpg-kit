# Candlelight RPG Kit

Skills for AI coding agents, such as Claude Code, OpenCode, Codex and Gemini CLI, that sit characters down at a table. Each character is a separate agent who knows only their own part, so nobody answers knowing too much.

**Never played?** Say: *"Play a short RPG with dice. Make up the story."*

| Skill | What it does | Use it when |
|---|---|---|
| **dice-table** | Plays a short role-playing game with real dice: a master, two to four characters, and a journal to read at the end | you want a story nobody planned, or to see what happens to an idea when luck gets a vote |
| **character-table** | Lets the characters improvise a scene you already have, and brings back the few lines worth keeping | a dialogue in your book or script feels stiff |

You don't need to call them by name. Ask for what you want, and the AI picks the skill.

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

### In OpenCode, Codex, Gemini CLI, Qwen Code, Antigravity, Copilot CLI or Cursor

```
git clone https://github.com/Brairu/candlelight-rpg-kit
python candlelight-rpg-kit/install.py opencode
```

Change `opencode` to `codex`, `gemini`, `qwen`, `antigravity`, `copilot` or `cursor`. Add `--project path/to/folder` to install in one project only, and `--dry-run` to see what it would do. It never overwrites a file of yours unless you say `--replace`, which is also how you update.

No Python? Copy the folders inside `skills` to `.agents/skills`, in your project or in your home folder. All of these programs read it, and so do many others. That way you get no agents.

### Which programs, and how sure we are

| Program | Skills | Agents | How we know |
|---|---|---|---|
| Claude Code | yes | yes | made and used in it |
| OpenCode 1.19, Codex 0.180, Gemini CLI 0.74, Qwen Code 0.32 | yes | yes | installed and run in December 2026, with a stand-in for the AI: the program found the skills, called an agent, and gave it the right model and an empty context |
| Antigravity, Copilot CLI, Cursor (now Grok Build) | should | should | follows their documentation, not tried yet |
| Others that read `.agents/skills` | should | no | use `install.py other` |
| A plain chat, such as the ChatGPT or DeepSeek site | no | no | the dice game can still be played by hand, a new chat for each turn |

If you try one of the "should", tell us in an issue.

### With any model

DeepSeek, GLM, Kimi, Llama and Qwen are models, not programs: you choose them inside one of the programs above, or run them on your own computer. Nothing here asks for a model by name. Agents use the model of your session unless you say otherwise:

```
python candlelight-rpg-kit/install.py opencode --model deepseek/deepseek-flash
python candlelight-rpg-kit/install.py opencode --model player=deepseek/deepseek-flash --model game-master=openai/gpt-5.4
```

The name is the one your program uses. In Gemini CLI, for example, it has no provider in front, and Antigravity only takes `flash` or `pro`. The kit was written and played on Claude. Other models haven't been tried yet: see the known limits.

### How the secrets are kept

The game only works if nobody knows too much. There are three ways, and the skill takes the first that your program allows:

1. **Agents.** The master and each character start with an empty context and one sheet.
2. **No agents.** `play.py` opens your program again, from zero, for every turn, with the text of one sheet and nothing else. It also works with a model on your own computer:

   ```
   python skills/dice-table/scripts/play.py games/01-name --with ollama --model qwen3
   ```

   This is also the cheap way, because each call carries one role and one sheet and nothing else. The program has to be signed in on the terminal first: for `claude`, run `claude auth login` once, even if you already use the app.

   It knows `claude`, `codex`, `gemini`, `ollama`, `opencode` and `qwen`, and takes any other command that reads the question from standard input. Whole games were played this way in OpenCode, Codex, Gemini CLI and Qwen Code with the stand-in AI. Ollama follows its documentation and hasn't been tried.
3. **By hand,** in any chat, with a new chat for each turn: [how](skills/dice-table/references/by-hand.md). Slow, but it works.

In a plain chat with none of these, the game **doesn't work**: one AI playing everyone knows every secret, and the skill says so instead of pretending.

### What you need

Python 3.8 or newer, and nothing else.

## dice-table

The character says what they try. The master writes what is at stake. Then a script rolls, and what falls stands, even when it ruins the master's plan.

> **Try:** "Three people stuck in a lift on New Year's Eve. Play it in 4 rounds, with a cheaper model for the players."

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
| **Risk** | a person against the situation | 1d20 and what helps, against 8, 12, 16 or 20, never an easy pass |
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
- **Secrets.** Each agent gets a sheet with only what that person saw and heard. What a character does goes in two lines, one that anyone near can see and one that stays out of sight. If the open line holds a word from their own secret, it goes back. So does an opening by the master that tells the others too much.
- **Nothing is easy.** No risk passes more than 55% of the time, or 45% for the person whose secret is in danger that round. If the master writes a softer number, the script raises it before the dice.
- **Lines that answer.** Each sheet ends with what was just done and said, and lists the expressions that person has worn out.
- **Asking has no dice.** Whoever hears a request decides, and can answer right away.

### What it costs

At most **rounds × (players + 3) + 1** calls to agents. Three players in 4 rounds make up to 25. Choose the models in the game file, by the names your program uses. In Claude Code, the skill puts the master on Opus and the players on Sonnet if you say nothing. Elsewhere, everyone uses the model of your session.

```
python skills/dice-table/scripts/dice.py 1d20+1d6 --target 12
python skills/dice-table/scripts/play.py games/01-name --with opencode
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

- **It has been played six times so far, all on Claude.** Four games had every agent on Opus, and two had the master on Sonnet and the players on Haiku, with the same story and the same cards:

  | On small models | Version 1.0 | Version 1.2 |
  |---|---|---|
  | Secrets | a player wrote one in the open line | no player gave one away, but the master's first scene said too much |
  | Lines | repeated, and barely answered each other | answered each other; one pet name fell from 4 lines in 5 to 2 in 5, so it isn't gone |
  | Dice | no act failed in the whole game | first round passed, second was mixed, both acts failed in the third |
  | Rules made by the master | none | one, and it counted |
  | Tokens | about 2.3 million, cache included, with general agents | about 155,000, with `play.py` and a bare `claude` command |

  The two token counts come from different meters, so take the difference as rough. Version 1.2.1 makes that bare command the default, and sends back an opening that tells too much of a secret. **That last check has passed its tests but hasn't been through a whole game yet.** And one game on small models doesn't prove the next one will go as well.
- Models from other companies haven't been tried. They may get the format wrong more often: the script asks again up to three times.
- The check for secrets compares words. "A hundred and eighty" doesn't match "180", and a secret told in quite different words gets through. It can also stop at an innocent word: then it costs one more call, never the game.
- The agents are told to open only their own sheet. Nothing in the script stops one from opening another file.
- The log shows if someone changed a line. It can't stop someone from rebuilding the whole file.
- In our test of character-table, the improvised scene as a whole dragged, and a plain revision read better. The best lines came from the table, though, and that's what it is for.

License: [MIT](LICENSE). Use it, change it, share it. Just keep the license notice.
