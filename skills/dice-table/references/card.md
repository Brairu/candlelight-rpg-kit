# Filling in game.json

One file per game. A ready example is in `example-game.json`.

- **title**, **rounds** (4 or 5 makes a short game), **seed** (only to repeat a game; normally `null`).
- **language**: the language of the narration and the lines. The labels stay in English.
- **replies**: how many people per round may answer a request before the dice. Normally 1; 0 costs less.
- **models**: `{"master": "", "players": ""}`. Empty means the model of the session. Write any name your program accepts, such as `"opus"` and `"sonnet"` in Claude Code, `"deepseek/deepseek-flash"` in OpenCode or `"qwen3"` in Ollama. A stronger model for the master pays off most. One person can have their own: put `"model"` on their card.
- **only_the_master_knows**: what is really going on, what gets worse with time, what nobody has found out. Write the situation, never the ending.
- **place**: where it is, light, sound, weather, what can be picked up. Everyone reads it.
- **tone**: the feeling, the limits, what stays out, and how it may end.
- **people**, 2 to 4, each with:

| Field | Who reads it | What it is |
|---|---|---|
| `name`, `age` | everyone | |
| `looks` | everyone | what you notice looking at them, in one phrase |
| `background` | only them | where they come from, what they do, who the others are to them |
| `good_at` | only them | one or two concrete things: "engines and cables", not "is smart" |
| `bad_at` | only them | one or two that will come up in this story |
| `wants` | only them | what they want tonight, not in life |
| `hides` | only them | and why they can't tell |
| `knows` | only them | facts the others don't have |
| `speech` | only them | how they talk, and how they dodge: long or short, blunt or roundabout, what they never say straight. No pet name, saying or favourite subject: a player on a small model repeats it in every line |

The master reads everything.

**What makes a good table:** each person wants something that gets in another's way; each secret would change what the others do if they knew; the place gets worse by itself, with a clock; and nobody can simply leave.
