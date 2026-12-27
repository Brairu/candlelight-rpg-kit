#!/usr/bin/env python3
"""Plays a whole game by itself, for programs with no agents and for models on your own computer.

  python play.py FOLDER --with opencode
  python play.py FOLDER --with ollama --model qwen3
  python play.py FOLDER --with "my-program --model {model}" --model some-name

FOLDER has the game.json, as in table.py. Each turn starts the program again, from zero, with only the role and
that person's sheet, so a secret can't leak from one to the other. The model named in game.json comes first, and
--model fills in for whoever has none. If it stops halfway, run the same line again: it goes on from there.
Programs it knows: claude, codex, gemini, ollama, opencode, qwen. See ask.py. Python standard library only.
"""
import argparse
import re
import sys
from pathlib import Path

from ask import AskError, ask
from dice import DiceError
from table import HERE, Table, new

NOTE = """

There are no files to open or write here. Your sheet is below. Your whole reply is your answer, in the format the
sheet asks for, with nothing before or after it.

"""


class Alone(Table):
    fallback = ""

    def show_call(self):
        e = self.pending
        print(f"\nCall {e['n']}: {e['role']}" + (f", on {e['model']}" if e["model"] else ""), flush=True)


def prompt(t):
    role = "game-master" if t.pending["role"] == "master" else "player"
    text = (HERE.parent / "references" / f"{role}.md").read_text(encoding="utf-8")
    text = re.sub(r"\n*After writing the file, answer only: done\.\s*$", "", text)
    return text + NOTE + (t.folder / t.pending["sheet"]).read_text(encoding="utf-8")


def play(folder, program, model="", asker=ask):
    Alone.fallback = model
    if not Alone(folder).ev:
        new(folder, Alone)
    while not (t := Alone(folder)).over:
        answer = t.folder / t.pending["answer"]
        if not answer.exists():
            text = asker(prompt(t), program, t.pending["model"] or model)
            answer.write_text(text + "\n", encoding="utf-8")
        Alone(folder).step()
    from journal import write
    return write(t)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", type=Path)
    p.add_argument("--with", dest="program", required=True)
    p.add_argument("--model", default="")
    o = p.parse_args()
    try:
        print("Journal at", play(o.folder, o.program, o.model))
    except (AskError, DiceError, OSError) as e:
        sys.exit(f"Error: {e}\nNothing was lost. Fix it and run the same line again.")


if __name__ == "__main__":
    main()
