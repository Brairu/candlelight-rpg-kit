---
name: character-table
description: >
  Plays out a dialogue scene like a tabletop role-playing game: a game master describes the place and
  what happens, and each character is a subagent who speaks and acts on their turn knowing only what that
  person knows. The result goes next to the original so the author can compare, and never enters the text
  by itself. Use when the author asks for the character table, "let the characters talk" or
  "simulate this conversation", or wants to see another version of an important dialogue. Works for a
  novel, a script or a new story. Needs subagents (Claude Code or Cowork). Do not use to adjust a few
  lines or to revise a whole chapter, nor to play a game where dice decide: that is dice-table.
---

# Character table

A writer alone knows everything, so their characters answer knowing too much. At the table, each one knows only their own part. That's where the misunderstanding, the dodge and the crooked answer come from.

**What it gives and what it doesn't.** In our own small test (one scene, two blind readers), the whole improvised scene dragged, and a plain revision of the dialogue read better. But the two or three best lines came from the table. So it is for **finding lines**, and the final product is a mix: the revision as the base, with a few finds from the table.

The table spends many calls. Use it for a conversation that matters: a fight, a confession, a secret, a goodbye, a reunion. For an ordinary scene, a plain revision is enough.

**No subagents here?** In a plain chat, say so, and offer a plain revision of the dialogue instead. Don't play every part yourself and call it the table: you'd know everyone's secrets, which is the thing it exists to prevent.

## Who does what

| Role | Who | Why |
|---|---|---|
| Game master | the open session, ideally on a mid-size model | only describes and passes the turn; doesn't need the expensive model |
| Character | the `character` agent, one per person | performs |
| Director | the `scene-director` agent, once, at the end | choosing and stitching is the hard part |

When installed as a plugin, the agents' names carry the plugin's name in front, as in `candlelight-rpg-kit:character`.

## 1. Prepare

1. **Read the current passage at the source** the project names, right when you start. The author may have changed something.
2. **Landmarks.** List three to six things that must still be true at the end of the conversation: what is revealed, who decides what, what stays hidden. Only the game master and the director see them.
3. **Rules of the work** that apply there (no jokes in a tense scene, who talks little, what is never said).
4. **One card per character**, from the template in `references/card.md`. Check every line of it in the text, especially **when** each thing happened. An old card may be out of date, and a mistake in the card becomes a wrong line. Don't give anyone a catchphrase ("always says technically"): it turns into a caricature.
5. **What each one knows up to that moment.** Three separate lists: knows, suspects, doesn't know. If in doubt, look in the text for whether the person saw or heard it.
6. **The shared scene:** place, light, sound, who is where, which objects are within reach, what just happened.

**The characters never see the original dialogue**, the landmarks, or anyone else's card. If they do, they copy.

## 2. Play

**Limit: four rounds, with up to four characters.** In a round, each one gets one turn and may pass. That caps it at 16 calls. Stop earlier if the landmarks have already happened or if the conversation went in circles for a round. More than that only if the author asks.

On each turn, send the `character`:
- their card and what they know;
- the shared scene;
- **what they have seen and heard so far**, in order, with nobody's thoughts;
- the gestures they have already made, so they don't repeat them (or everyone adjusts their glasses four times);
- the game master's question: "What do you do?"

They return three lines: `DOES`, `SAYS` and `INSIDE`. `INSIDE` is for the game master and the director only. Never pass it to the others.

If the same subagent can be continued between turns, send only what changed. If not, send everything again, with what they have lived through summarized.

**The order needn't be fixed.** Whoever was provoked goes first. If someone would cut the other off, let them.

**The game master:**
- says what happens in the world: the phone rings, the door creaks, the other person looks away;
- puts no feeling and no sentence in anyone's mouth;
- if the story drifts, doesn't correct the character. Introduces a small event that pulls it back, with something that already exists in the scene. If even that fails, stops and tells the author;
- if a character invents a fact, strikes the fact and goes on.

## 3. Close

Send the `scene-director`, once: the transcript with the `INSIDE` lines, the original, the landmarks, the cards and the rules of the work. They return the mix and say where each line came from.

## 4. Deliver

Write a new file, outside the text's own folder, for example `table/YYYY-MM-DD-scene-name.md`, with:

1. the original, exactly as it is at the source;
2. the mix, with the table's lines marked;
3. a short list: other lines from the table that were left out and may be useful, lines of the original that are better, facts that were struck;
4. how many calls it took.

**The original is not replaced.** The author chooses: all of it, some lines, or none. Only then does anyone touch the text, rereading the passage first.

Tell the truth about the result. If the original is better, say so.

## Voice scripts

Follow the project's line format and keep the tone note and the markup, such as `Sam (in a hurry, low): "[quietly] ..."`. The tone comes from `INSIDE`.

## New story

With no original to compare, the table is for discovering the scene. Deliver it as raw material and mark what the characters invented, so the author can say whether it becomes fact.
