#!/usr/bin/env python3
"""Role-playing dice with real luck, and a log that only grows.

On its own:
  python dice.py 1d20+1d6 --who Nell --why "hold the cable" --target 12
  python dice.py 1d20 --advantage
  python dice.py 2d6+3 --seed "friday night"
  python dice.py --verify rolls.jsonl

With no seed, numbers come from the operating system's generator: nobody can predict or repeat them.
With a seed, the same seed and the same order of rolls give the same game.
Python standard library only (3.8 or newer).
"""
import argparse
import hashlib
import json
import random
import re
import sys
from datetime import datetime
from pathlib import Path

FACES = (4, 6, 8, 10, 12, 20, 100)
_TERM = re.compile(r"([+-])(\d*)d(\d+)|([+-])(\d+)")


class DiceError(Exception):
    """A request the dice can't take, with the reason in plain words."""


def parse(text):
    """'2d6+3' -> [(sign, count, faces)], with faces=1 for a fixed number."""
    s = re.sub(r"\s+", "", str(text).lower())
    if not s:
        raise DiceError("no dice given. Try 1d20 or 2d6+3")
    if s[0] not in "+-":
        s = "+" + s
    terms, pos = [], 0
    while pos < len(s):
        m = _TERM.match(s, pos)
        if not m:
            raise DiceError(f"can't read '{text}'. Examples: 1d20, 2d6+3, 1d20+1d6-1")
        if m.group(1):
            count, faces = int(m.group(2) or 1), int(m.group(3))
            if faces not in FACES:
                raise DiceError(f"there is no d{faces} here. Use d4, d6, d8, d10, d12, d20 or d100")
            if not 1 <= count <= 50:
                raise DiceError("roll 1 to 50 dice at a time")
            terms.append((m.group(1), count, faces))
        else:
            terms.append((m.group(4), int(m.group(5)), 1))
        pos = m.end()
    if all(f == 1 for _, _, f in terms):
        raise DiceError("there has to be at least one die")
    return terms


def generator(seed=None, number=0):
    """System luck, or a sequence that depends on the seed and on which roll this is."""
    if seed is None:
        return random.SystemRandom()
    base = hashlib.sha256(f"{seed}|{number}".encode("utf-8")).hexdigest()
    return random.Random(int(base, 16))


def roll(expression, advantage=0, rng=None):
    """advantage: 1 rolls two d20 and keeps the higher, -1 keeps the lower, 0 is normal."""
    rng = rng or random.SystemRandom()
    terms = parse(expression)
    if advantage and sum(c for _, c, f in terms if f == 20) != 1:
        raise DiceError("advantage and disadvantage need exactly one d20")
    groups, total, natural = [], 0, None
    for sign, count, faces in terms:
        if faces == 1:
            value, group = count, {"sign": sign, "fixed": count}
        else:
            fell = [rng.randint(1, faces) for _ in range(count)]
            group = {"sign": sign, "faces": faces, "fell": fell}
            value = sum(fell)
            if faces == 20 and count == 1:
                if advantage:
                    other = rng.randint(1, 20)
                    kept = max(fell[0], other) if advantage > 0 else min(fell[0], other)
                    group.update(fell=[fell[0], other], kept=kept)
                    value = kept
                natural = value if natural is None else natural
        groups.append(group)
        total += value if sign == "+" else -value
    return {"expression": expression, "advantage": advantage, "groups": groups, "natural": natural, "total": total}


def judge(result, target):
    """pass, scrape (short by 1 to 3: it works, at a price) or fail."""
    if result["natural"] == 20:
        return "pass"
    if result["natural"] == 1:
        return "fail"
    short = target - result["total"]
    return "pass" if short <= 0 else "scrape" if short <= 3 else "fail"


def distribution(expression, advantage=0):
    """{(natural d20 or None, total): probability}. Exact, not simulated."""
    dist = {(None, 0): 1.0}
    for sign, count, faces in parse(expression):
        k = 1 if sign == "+" else -1
        if faces == 1:
            dist = {(n, t + k * count): p for (n, t), p in dist.items()}
            continue
        for _ in range(count):
            new, d20 = {}, faces == 20 and count == 1
            for v in range(1, faces + 1):
                pv = 1 / faces
                if d20 and advantage:
                    pv = ((2 * v - 1) if advantage > 0 else (2 * (faces - v) + 1)) / faces ** 2
                for (n, t), p in dist.items():
                    key = (v if d20 and n is None else n, t + k * v)
                    new[key] = new.get(key, 0) + p * pv
            dist = new
    return dist


def odds(expression, advantage=0, target=None, against=None):
    """Chance to pass, scrape and fail, against a number or against someone else's dice."""
    targets = {target: 1.0}
    if against:
        targets = {}
        for (_, t), p in distribution(against).items():
            targets[t] = targets.get(t, 0) + p
    out = {"pass": 0.0, "scrape": 0.0, "fail": 0.0}
    for (n, t), p in distribution(expression, advantage).items():
        for goal, q in targets.items():
            out[judge({"natural": n, "total": t}, goal)] += p * q
    return out


def spell(r):
    parts = []
    for g in r["groups"]:
        if "fixed" in g:
            parts.append(f"{g['sign']} {g['fixed']}")
        elif "kept" in g:
            parts.append(f"{g['sign']} 1d20 [{g['fell'][0]} and {g['fell'][1]}, keeps {g['kept']}]")
        else:
            parts.append(f"{g['sign']} {len(g['fell'])}d{g['faces']} [{'+'.join(map(str, g['fell']))}]")
    return " ".join(parts).lstrip("+ ").strip() + f" = {r['total']}"


class Log:
    """A .jsonl file where every line carries the seal of the line before.

    There is only a way to add. If someone edits, deletes or moves a line, the seals stop matching
    and verify() says where. It shows tampering; it can't stop someone from rebuilding the whole file.
    """

    def __init__(self, path):
        self.path = Path(path)

    def read(self):
        if not self.path.exists():
            return []
        return [json.loads(x) for x in self.path.read_text(encoding="utf-8").splitlines() if x.strip()]

    @staticmethod
    def _seal(ev):
        body = {k: v for k, v in ev.items() if k != "seal"}
        return hashlib.sha256(json.dumps(body, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]

    def add(self, kind, **fields):
        before = self.read()
        ev = {"i": len(before) + 1, "time": datetime.now().isoformat(timespec="seconds"), "kind": kind, **fields,
              "previous": before[-1]["seal"] if before else ""}
        ev["seal"] = self._seal(ev)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(ev, ensure_ascii=False) + "\n")
        return ev

    def verify(self):
        """List of problems. Empty means nobody touched it."""
        problems, previous = [], ""
        try:
            events = self.read()
        except json.JSONDecodeError as e:
            return [f"a line is broken: {e}"]
        for n, ev in enumerate(events, 1):
            if ev.get("i") != n or ev.get("previous") != previous:
                problems.append(f"line {n}: a line before it is missing or was added")
            if self._seal(ev) != ev.get("seal"):
                problems.append(f"line {n}: changed after it was written")
            previous = ev.get("seal")
        return problems


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("expression", nargs="?", help="1d20, 2d6+3, 1d20+1d6")
    p.add_argument("--who", default="")
    p.add_argument("--why", default="")
    p.add_argument("--target", type=int)
    g = p.add_mutually_exclusive_group()
    g.add_argument("--advantage", action="store_true")
    g.add_argument("--disadvantage", action="store_true")
    p.add_argument("--seed")
    p.add_argument("--log", default="rolls.jsonl")
    p.add_argument("--verify", metavar="FILE")
    a = p.parse_args()
    if a.verify:
        if not Path(a.verify).exists():
            sys.exit(f"Can't find {a.verify}")
        bad = Log(a.verify).verify()
        print("\n".join(bad) if bad else "The log is whole: no line was changed.")
        sys.exit(1 if bad else 0)
    if not a.expression:
        p.error("say which dice, for example 1d20")
    log = Log(a.log)
    try:
        number = sum(e["kind"] == "roll" for e in log.read())
        r = roll(a.expression, 1 if a.advantage else -1 if a.disadvantage else 0, generator(a.seed, number))
    except DiceError as e:
        sys.exit(f"Error: {e}")
    result = judge(r, a.target) if a.target is not None else None
    log.add("roll", who=a.who, why=a.why, target=a.target, result=result, seed=a.seed, **r)
    print(f"{a.who + ', ' if a.who else ''}{spell(r)}{f' against {a.target}: {result}' if result else ''}")
    if result:
        print("(before the roll: " + ", ".join(f"{k} {v:.0%}" for k, v in odds(a.expression, r["advantage"], a.target).items()) + ")")


if __name__ == "__main__":
    main()
