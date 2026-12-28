#!/usr/bin/env python3
"""Asks one question to an AI that starts from zero, and prints the answer. Python standard library only.

  python ask.py --with opencode --model deepseek/deepseek-flash role.md turn.txt
  python ask.py --with ollama --model qwen3 role.md turn.txt
  python ask.py --with "my-program --model {model}" --model some-name role.md turn.txt

It runs the program once, in an empty folder, with the text of the files and nothing else: no conversation, no
project, nobody's secrets. That is how a table works in a program that has no agents, or with a model that runs
on your own computer.

Programs it already knows: claude, codex, gemini, ollama, opencode, qwen. Any other works if it reads the question
from standard input and prints the answer. {model} is where the name goes.
"""
import argparse
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROGRAMS = {  # the command, and how it takes a model
    "claude": (["claude", "-p", "--tools", "", "--strict-mcp-config", "--setting-sources", "", "--disable-slash-commands",
                "--no-session-persistence", "--system-prompt", "Follow the instructions you are given."], ["--model"]),
    "codex": (["codex", "exec", "--skip-git-repo-check", "--ephemeral", "--sandbox", "read-only"], ["--model"]),
    "gemini": (["gemini", "--skip-trust"], ["--model"]),
    "ollama": (["ollama", "run", "--nowordwrap", "--hidethinking"], []),
    "opencode": (["opencode", "run"], ["--model"]),
    "qwen": (["qwen"], ["--model"]),
}


class AskError(Exception):
    pass


def command(program, model=""):
    if program in PROGRAMS:
        base, flag = PROGRAMS[program]
        if program == "ollama" and not model:
            raise AskError("ollama needs the name of a model: --model NAME")
        return base + (flag + [model] if model else [])
    parts = shlex.split(program, posix=sys.platform != "win32")
    if any("{model}" in p for p in parts) and not model:
        raise AskError("this command asks for a model, and none was given")
    return [p.strip('"').replace("{model}", model) for p in parts]


def ask(text, program, model="", minutes=10):
    cmd = command(program, model)
    found = shutil.which(cmd[0])  # on Windows this also finds .cmd and .bat
    if not found:
        raise AskError(f"{cmd[0]} isn't installed, or isn't in the PATH")
    with tempfile.TemporaryDirectory() as empty:
        try:
            r = subprocess.run([found] + cmd[1:], input=text, cwd=empty, capture_output=True, encoding="utf-8",
                               errors="replace", timeout=minutes * 60)
        except subprocess.TimeoutExpired:
            raise AskError(f"{cmd[0]} didn't answer in {minutes} minutes")
    out = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", r.stdout)
    out = re.sub(r"<think>.*?</think>", "", out, flags=re.S).strip()
    if r.returncode or not out:
        why = (r.stderr.strip() or out or "no answer")[-600:]
        if re.search(r"not logged in|unauthorized|/login", why, re.I):
            why += f"\n{cmd[0]} has to be signed in on this terminal first" + (": claude auth login" if program == "claude" else "")
        raise AskError(f"{cmd[0]} stopped with code {r.returncode}: {why}")
    return out


def main():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--with", dest="program", required=True)
    p.add_argument("--model", default="")
    p.add_argument("files", nargs="+", type=Path)
    o = p.parse_args()
    try:
        print(ask("\n\n".join(f.read_text(encoding="utf-8-sig") for f in o.files), o.program, o.model))
    except (AskError, OSError) as e:
        sys.exit(f"Error: {e}")


if __name__ == "__main__":
    main()
