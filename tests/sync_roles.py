#!/usr/bin/env python3
"""Each role is written once, in agents/. Programs that install only the skills need the same text inside the skill,
so run this after changing an agent: python tests/sync_roles.py. The tests fail if you forget."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROLES = {"game-master": "dice-table", "player": "dice-table", "character": "character-table", "scene-director": "character-table"}


def pairs():
    for role, skill in ROLES.items():
        yield (ROOT / f"skills/{skill}/references/{role}.md",
               (ROOT / f"agents/{role}.md").read_text(encoding="utf-8").split("---\n", 2)[2].strip() + "\n")
    yield (ROOT / "skills/character-table/scripts/ask.py",
           (ROOT / "skills/dice-table/scripts/ask.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    for path, text in pairs():
        path.write_text(text, encoding="utf-8")
        print("written", path.relative_to(ROOT))
