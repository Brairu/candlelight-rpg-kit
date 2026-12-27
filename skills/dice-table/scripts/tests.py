#!/usr/bin/env python3
"""Tests for the dice and the table. Run: python tests.py"""
import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import ask as a
import dice as d
from play import play
from table import Table, new


class Dice(unittest.TestCase):
    def test_expressions(self):
        self.assertEqual(d.parse("2d6+3"), [("+", 2, 6), ("+", 3, 1)])
        self.assertEqual(d.parse("D20 - 1d4"), [("+", 1, 20), ("-", 1, 4)])
        for bad in ("", "d7", "abc", "2d", "0d6", "99d6", "5", "1d20+", "1d20++2"):
            with self.assertRaises(d.DiceError, msg=bad):
                d.parse(bad)

    def test_every_die_is_fair(self):
        """Chi-square, 60,000 rolls per die. The limit fails an honest die about once in 10,000 runs."""
        limits = {4: 21.1, 6: 25.7, 8: 29.9, 10: 33.7, 12: 37.4, 20: 50.8, 100: 160}
        for faces, limit in limits.items():
            for rng in (d.generator(), d.generator("test", faces)):
                n = 60000
                c = Counter(d.roll(f"1d{faces}", rng=rng)["total"] for _ in range(n))
                self.assertEqual(set(c), set(range(1, faces + 1)))
                self.assertLess(sum((c[i] - n / faces) ** 2 / (n / faces) for i in range(1, faces + 1)), limit, f"d{faces}")

    def test_seeded_games_are_fair(self):
        """In a seeded game every roll has its own generator, so the series has to be fair too."""
        n = 20000
        c = Counter(d.roll("1d20", rng=d.generator("x", i))["total"] for i in range(n))
        self.assertLess(sum((c[i] - n / 20) ** 2 / (n / 20) for i in range(1, 21)), 50.8)

    def test_advantage(self):
        n = 40000
        for adv, mean in ((0, 10.5), (1, 13.825), (-1, 7.175)):
            self.assertAlmostEqual(sum(d.roll("1d20", adv)["total"] for _ in range(n)) / n, mean, delta=.2)
        with self.assertRaises(d.DiceError):
            d.roll("2d6", 1)

    def test_seed(self):
        a, b, c = ([d.roll("3d6+1d20", rng=d.generator(s, i))["total"] for i in range(20)] for s in ("fri", "fri", "sat"))
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)

    def test_results(self):
        r = lambda natural, total: {"natural": natural, "total": total}
        self.assertEqual([d.judge(r(10, t), 12) for t in (12, 11, 9, 8)], ["pass", "scrape", "scrape", "fail"])
        self.assertEqual(d.judge(r(20, 16), 20), "pass")
        self.assertEqual(d.judge(r(1, 13), 8), "fail")

    def test_odds_match_the_dice(self):
        self.assertAlmostEqual(d.odds("1d20", 0, 12)["pass"], .45)
        for dice, adv, target, against in (("1d20+1d6-1d4", 1, 16, None), ("1d20+1d6", 0, None, "1d20+1d4"), ("1d20-1d4", -1, 8, None)):
            o, n = d.odds(dice, adv, target, against), 40000
            self.assertAlmostEqual(sum(o.values()), 1)
            fell = Counter(d.judge(d.roll(dice, adv), target or d.roll(against)["total"]) for _ in range(n))
            for k in o:
                self.assertAlmostEqual(fell[k] / n, o[k], delta=.015)

    def test_the_log_shows_tampering(self):
        with tempfile.TemporaryDirectory() as t:
            log = d.Log(Path(t) / "r.jsonl")
            for i in range(4):
                log.add("roll", total=i)
            self.assertEqual(log.verify(), [])
            lines = log.path.read_text(encoding="utf-8").splitlines()
            log.path.write_text("\n".join(lines).replace('"total": 2', '"total": 20'), encoding="utf-8")
            self.assertTrue(log.verify())
            log.path.write_text("\n".join(lines[:1] + lines[2:]), encoding="utf-8")
            self.assertTrue(log.verify())


class Game(unittest.TestCase):
    RISK = dict(who="Ann", act="x", adds=[dict(die="1d6", why="good at")], target=20, scrape="s", fail="f", harm="1d4", harmed="Ben")
    RISK["pass"] = "p"
    WORLD = dict(happens="w", harm=None, harmed=[])

    def setup_game(self, folder, seed="t", rounds=3, models=None, own=()):
        card = dict(age=30, looks="l", background="b", good_at="g", bad_at="b", wants="w")
        game = dict(title="T", rounds=rounds, seed=seed, place="P", tone="T", only_the_master_knows="TRUTH",
                    models=models, people=[dict(card, name=n, hides=f"SECRET-{n}", model=dict(own).get(n)) for n in ("Ann", "Ben", "Cal")])
        Path(folder, "game.json").write_text(json.dumps(game), encoding="utf-8")
        new(folder)

    def answer(self, folder, text):
        t = Table(folder)
        (t.folder / t.pending["answer"]).write_text(text if isinstance(text, str) else json.dumps(text), encoding="utf-8")
        Table(folder).step()
        return Table(folder)

    @staticmethod
    def opening(risk, **k):
        return dict(dict(scenes=[dict(to=["Ann", "Ben"], text="PLACE-ONE"), dict(to=["Cal"], text="PLACE-TWO")],
                         secrets={"Ben": "BEN-NOTICES"}, together=[["Ann", "Ben"], ["Cal"]], secret_at_risk=risk), **k)

    @staticmethod
    def turn(who, asks="nobody", does=None):
        return f"**DOES:** {does or 'acts ' + who}\nSAYS: hi {who}\nASKS: {asks}\nINSIDE: THINKS-{who}\nPUSHES: yes"

    def play(self, folder, seed="t"):
        self.setup_game(folder, seed)
        n = 0
        while True:
            t = Table(folder)
            if t.over:
                return t
            e = t.pending
            if n == 0:
                r = "this is not json"
            elif n == 1:
                r = {"scenes": [{"to": "all", "text": "x"}], "order": 5}  # opens, but has the wrong shape
            elif e["phase"] == "play":
                r = self.turn(e["role"])
            elif e["phase"] == "judge":
                dig = dict(formula="project", who="Cal", act="dig", die="1d4", project="hole", goal=20, fail="ONLY-CAL")
                look = dict(formula="contest", who="Ben", act="y", against=dict(who="Ann"), scrape="s", fail="f")
                dig["pass"] = look["pass"] = "p"
                r = dict(stakes=[self.RISK, dig, look], world=self.WORLD,
                         chance=[dict(question="CHANCE?", die="1d6", bad="a", mixed="b", good="c")],
                         rules=[dict(name="Mud", text="MUD -1d4", why="rain")] if t.round == 1 else [])
            else:
                r = "```json\n" + json.dumps(self.opening((t.at_risk() or [None])[0])) + "\n```"
            self.answer(folder, r)
            n += 1

    def test_whole_game(self):
        with tempfile.TemporaryDirectory() as f:
            t = self.play(f)
            self.assertEqual(t.log.verify(), [])
            kinds = [e["kind"] for e in t.ev]
            for before in ("world_stakes", "chance_stakes"):
                self.assertLess(kinds.index(before), kinds.index("roll"), "stakes come before the dice")
            self.assertEqual(kinds.count("call"), 3 * 5 + 1 + 2)  # two repeats
            self.assertEqual(sorted(t.risked), ["Ann", "Ben", "Cal"])
            work = [e for e in t.ev if e["kind"] == "project"]
            self.assertEqual(work[-1]["done"], sum(e["total"] for e in work))
            for p in (t.folder / "sheets").glob("*-play.md"):  # nobody reads what they didn't see
                text, me = p.read_text(encoding="utf-8"), p.name.split("-")[1].capitalize()
                self.assertNotIn("TRUTH", text)
                self.assertNotIn("CHANCE?", text)
                for other in {"Ann", "Ben", "Cal"} - {me}:
                    self.assertNotIn(f"SECRET-{other}", text)
                    self.assertNotIn(f"THINKS-{other}", text)
                if me != "Ben":
                    self.assertNotIn("BEN-NOTICES", text)
                for hidden in ("PLACE-ONE", "hi Ann") if me == "Cal" else ("ONLY-CAL",):
                    self.assertNotIn(hidden, text)
            last = sorted((t.folder / "sheets").glob("*-play.md"))[-1].read_text(encoding="utf-8")
            self.assertIn("MUD -1d4", last)
            from journal import write
            page = Path(write(t)).read_text(encoding="utf-8")
            for x in ("PLACE-TWO", "MUD -1d4", "CHANCE?", "ONLY-CAL"):
                self.assertIn(x, page)

    def test_a_model_is_only_named_by_whoever_plays(self):
        with tempfile.TemporaryDirectory() as f:
            self.setup_game(f)
            self.assertEqual(Table(f).pending["model"], "")
        with tempfile.TemporaryDirectory() as f:
            self.setup_game(f, models={"master": "any/big", "players": "any-small"}, own={"Ben": "mine:7b"})
            t = self.answer(f, self.opening("Ann", order=["Ann", "Ben", "Cal"]))
            for name in ("Ann", "Ben", "Cal"):
                self.assertEqual((t.pending["role"], t.pending["model"]), (name, "mine:7b" if name == "Ben" else "any-small"))
                t = self.answer(f, self.turn(name))
            self.assertEqual(t.pending["model"], "any/big")

    def test_it_plays_by_itself(self):
        """Every prompt starts from zero, holds one role and one sheet, and never someone else's secret."""
        seen = []

        def someone(text, program, model):
            t = Table(f)
            e = t.pending
            seen.append((e["role"], text, model))
            self.assertEqual(program, "any")
            self.assertNotIn("answer only: done", text)
            if len(seen) == 4:
                raise a.AskError("the network fell")
            if e["phase"] == "play":
                return "Here is my answer.\n" + self.turn(e["role"])
            if e["phase"] == "judge":
                return json.dumps(dict(stakes=[self.RISK], world=self.WORLD))
            return json.dumps(self.opening((t.at_risk() or [None])[0]))

        with tempfile.TemporaryDirectory() as f:
            self.setup_game(f, rounds=2)
            with self.assertRaises(a.AskError):
                play(f, "any", "spare", someone)
            page = Path(play(f, "any", "spare", someone))  # the same line again goes on from there
            self.assertIn("PLACE-ONE", page.read_text(encoding="utf-8"))
            self.assertTrue(Table(f).over)
        for role, text, _ in seen:
            self.assertEqual("You are the master of a role-playing table" in text, role == "master")
            for other in {"Ann", "Ben", "Cal"} - {role} if role != "master" else ():
                self.assertNotIn(f"SECRET-{other}", text)
        self.assertEqual({m for _, _, m in seen}, {"spare"})

    def test_same_seed_same_game(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            x, y = ([e["total"] for e in self.play(f).ev if "groups" in e] for f in (a, b))
            self.assertEqual(x, y)

    def test_a_request_gets_a_reply(self):
        with tempfile.TemporaryDirectory() as f:
            self.setup_game(f)
            self.answer(f, self.opening("Ann", order=["Ann", "Ben", "Cal"]))
            self.answer(f, self.turn("Ann"))
            self.answer(f, self.turn("Ben", "Ann"))
            t = self.answer(f, self.turn("Cal", "Ann"))  # Cal is far away: Ann doesn't hear
            self.assertEqual((t.pending["role"], t.pending["phase"]), ("Ann", "reply"))
            self.assertIn("Ben is waiting for your answer", (t.folder / t.pending["sheet"]).read_text(encoding="utf-8"))
            t = self.answer(f, self.turn("Ann", "Ben", "I keep it"))
            self.assertEqual(t.pending["phase"], "judge")
            self.assertTrue([e for e in t.ev if e["kind"] == "turn"][-1]["kept"])

    def test_the_master_cant_break_the_rules(self):
        mud = dict(name="Mud", text="runs with -1d4", why="rain")
        uses, w = dict(self.RISK, rules=["Mud"]), self.WORLD
        with tempfile.TemporaryDirectory() as f:
            self.setup_game(f, rounds=2)
            t = self.answer(f, self.opening("Ann"))
            for n in t.names:
                t = self.answer(f, self.turn(n))
            for bad in (dict(stakes=[uses], world=w, rules=[mud]),                             # doesn't hold yet
                        dict(world=w, rules=[dict(mud, text="slips")]),                        # no number
                        dict(stakes=[self.RISK, self.RISK], world=w),                          # two acts
                        dict(stakes=[dict(self.RISK, adds=[dict(die="1d6")])], world=w),       # a die with no reason
                        dict(stakes=[dict(self.RISK, target=30)], world=w)):
                with self.assertRaises(d.DiceError):
                    t.read_master(json.dumps(bad), "judge")
            t = self.answer(f, dict(stakes=[self.RISK], world=w, rules=[mud]))
            for bad in (self.opening("Ann"), self.opening("Ben", rules=[mud])):                # same secret; same rule
                with self.assertRaises(d.DiceError):
                    t.read_master(json.dumps(bad), "open")
            t = self.answer(f, self.opening("Ben"))
            for n in t.alive:
                t = self.answer(f, self.turn(n))
            t.read_master(json.dumps(dict(stakes=[uses], world=w)), "judge")                   # now it holds
            effect = dict(rule="Mud", who="Cal", harm="1d4", why="ran")
            for bad in (dict(effects=[dict(effect, rule="Other")], world=w), dict(effects=[dict(effect, heal="1d4")], world=w),
                        dict(world=w, rules=[dict(mud, name="New")])):                         # last round
                with self.assertRaises(d.DiceError):
                    t.read_master(json.dumps(bad), "judge")
            t = self.answer(f, dict(effects=[effect], world=w))
            hurt = [e for e in t.ev if e["kind"] == "harm" and e["act"] == "rule Mud"]
            self.assertEqual([(e["who"], e["breath"]) for e in hurt], [("Cal", 10 - hurt[0]["total"])])


class Ask(unittest.TestCase):
    def run_code(self, code, text="hi", **k):
        with tempfile.TemporaryDirectory() as t:
            file = Path(t, "fake.py")
            file.write_text(code, encoding="utf-8")
            exe, file = Path(sys.executable).as_posix(), file.as_posix()
            return a.ask(text, f'"{exe}" "{file}" {{model}}', k.pop("model", "m"), **k)

    def test_it_starts_from_zero(self):
        out = self.run_code("import os, sys\nsys.stdin.reconfigure(encoding='utf-8'); sys.stdout.reconfigure(encoding='utf-8')\n"
                            "print('\\x1b[1m<think>hm</think>', sys.argv[1], os.listdir('.'), sys.stdin.read())", "caf\u00e9 \u2603", model="x/y:7b")
        self.assertEqual(out, "x/y:7b [] caf\u00e9 \u2603")

    def test_it_says_what_went_wrong(self):
        for code, why in (("import sys; sys.exit('no key')", "no key"), ("pass", "no answer")):
            with self.assertRaisesRegex(a.AskError, why):
                self.run_code(code)
        with self.assertRaisesRegex(a.AskError, "didn't answer"):
            self.run_code("import time; time.sleep(9)", minutes=.01)
        with self.assertRaisesRegex(a.AskError, "isn't installed"):
            a.ask("hi", "no-such-program-here")
        with self.assertRaisesRegex(a.AskError, "name of a model"):
            a.ask("hi", "ollama")

    def test_known_programs(self):
        for name in a.PROGRAMS:
            self.assertEqual(a.command(name, "m")[-1], "m")
        self.assertNotIn("--model", a.command("codex"))


if __name__ == "__main__":
    unittest.main(buffer=True)
