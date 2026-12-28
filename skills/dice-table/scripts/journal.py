"""Turns the log of a game into one page to read on a phone. It changes no word and no number."""
import re
from html import escape as h

SHAPE = {4: ("50,8 96,90 4,90", 72), 6: ("12,12 88,12 88,88 12,88", 63), 8: ("50,3 92,50 50,97 8,50", 63),
         10: ("50,3 95,42 95,58 50,97 5,58 5,42", 63), 12: ("50,4 96,38 78,93 22,93 4,38", 66),
         20: ("50,2 92,26 92,74 50,98 8,74 8,26", 63), 100: ("50,2 92,26 92,74 50,98 8,74 8,26", 63)}
SAID = {"pass": "Passed", "scrape": "Scraped by", "fail": "Failed"}
LUCK = {"bad": "fail", "mixed": "scrape", "good": "pass"}

CSS = """
:root{color-scheme:dark;--bg:#1c1310;--felt:#2a1c17;--deep:#120b09;--ink:#f6ece2;--low:#c9b3a3;--lit:#ffd23e;--bad:#ff7a5c;--line:#57413690}
*{box-sizing:border-box;min-width:0}html{scroll-padding-top:16px}
body{margin:0;background:var(--bg);color:var(--ink);font:18px/1.62 Literata,Georgia,serif;overflow-x:clip}
header,section{padding:clamp(28px,5vw,60px) max(5vw,18px)}header>*,section>*{max-width:700px;margin-inline:auto}
header{background:var(--deep)}h1,h2,h3,button,.n{font-family:"Barlow Condensed","Arial Narrow",sans-serif}
h1{font-size:clamp(46px,11vw,84px);line-height:.98;margin-block:0 14px;font-weight:700}
h2{font-size:38px;line-height:1.05;font-weight:700;margin-block:0 18px}h3{font-size:23px;line-height:1.2;margin-block:0 4px}
p{margin-block:0 16px;overflow-wrap:break-word}a{color:inherit}ul{padding-left:20px}
.strip{display:flex;flex-wrap:wrap;gap:8px;margin-block:26px 10px}.strip a{display:block;width:clamp(44px,12vw,62px)}
svg{display:block;width:100%}.pass .f{fill:var(--lit)}.pass text{fill:#1c1310}
.scrape .f{fill:var(--ink)}.scrape text{fill:#1c1310}.fail .f{fill:var(--bad)}.fail text{fill:#1c1310}
.world .f,.harm .f{fill:none;stroke:var(--low);stroke-width:5}.world text,.harm text{fill:var(--ink)}.world.hit .f{stroke:var(--bad)}
text{font:700 40px "Barlow Condensed","Arial Narrow",sans-serif;text-anchor:middle}
.small{font-size:15px;line-height:1.5;color:var(--low)}.small i{font-style:normal;color:var(--lit)}.small i+i{color:var(--ink)}.small i+i+i{color:var(--bad)}
.alt{background:var(--felt)}
.people{display:grid;gap:26px}.people p{margin:0 0 6px}.people b,.turn .n{color:var(--lit)}
.turn{margin-block:24px;padding-left:16px;border-left:2px solid var(--line)}.turn p{margin:0 0 8px}.turn .n{font-size:21px;font-weight:700;margin:0}
.line{font-size:19px}.inside{color:var(--low);font-style:italic;font-size:16.5px}
.quiet .inside{display:none}
button{font-size:19px;font-weight:600;min-height:46px;padding:6px 18px;border:2px solid var(--lit);background:none;color:var(--lit);border-radius:6px;cursor:pointer}
button:focus-visible,a:focus-visible{outline:3px solid var(--ink);outline-offset:3px}
.stakes{background:var(--deep);border-radius:10px;padding:18px;margin-block:22px;scroll-margin-top:12px}
.stakes p{font-size:16.5px;line-height:1.5;margin-bottom:10px}
.hand{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin-block:12px}.hand span{width:58px;flex:none}
.hand .off{opacity:.35}.hand strong{font:700 27px/1.1 "Barlow Condensed","Arial Narrow",sans-serif}
.hand em{font:600 24px "Barlow Condensed","Arial Narrow",sans-serif}
.outs{list-style:none;padding:0;margin:0;font-size:16px;line-height:1.5}.outs li{padding-block:5px;color:var(--low)}
.outs .chosen{color:var(--ink);font-weight:600}.outs b{color:inherit}
.rule{border:2px dashed var(--lit);border-radius:10px;padding:14px 18px;margin-block:22px}.rule p{margin:0}
.parts{list-style:none;padding:0;margin:0 0 10px;font-size:16px;line-height:1.45}.parts b{color:var(--lit);display:inline-block;min-width:56px}
.odds{display:flex;height:26px;border-radius:5px;overflow:hidden;margin-block:10px 4px;font:600 15px/26px "Barlow Condensed","Arial Narrow",sans-serif;color:#1c1310;text-align:center}
.odds span{overflow:hidden}.odds .pass{background:var(--lit)}.odds .scrape{background:var(--ink)}.odds .fail{background:var(--bad)}
.bar{height:14px;border-radius:7px;background:var(--felt);overflow:hidden;margin-block:10px}.bar span{display:block;height:100%;background:var(--lit)}
dl{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px 20px;margin:0 auto 20px}dd{margin:0;font-weight:600;text-align:right}
@media(min-width:760px){.people{grid-template-columns:repeat(2,minmax(0,1fr))}}
"""


def face(faces, value, css=""):
    points, y = SHAPE[faces]
    return (f'<svg class="{css}" viewBox="0 0 100 100" role="img" aria-label="d{faces}: {value}">'
            f'<polygon class="f" points="{points}" stroke-linejoin="round"/><text x="50" y="{y}">{value}</text></svg>')


def hand(r, css):
    out = []
    for g in r["groups"]:
        if out or g["sign"] == "-":
            out.append(f"<em>{'+' if g['sign'] == '+' else '−'}</em>")
        if "fixed" in g:
            out.append(f"<em>{g['fixed']}</em>")
            continue
        used = False
        for v in g["fell"]:
            counts = "kept" not in g or (v == g["kept"] and not used)
            used = used or counts
            out.append(f'<span class="{"" if counts else "off"}">{face(g["faces"], v, css)}</span>')
    return "".join(out)


def row(r, css, words):
    return f'<div class="hand">{hand(r, css)}<strong>{words}</strong></div>'


def paragraphs(text):
    return "".join(f"<p>{h(p.strip())}</p>" for p in re.split(r"\n\s*\n", text) if p.strip())


def harm(x):
    left = " and is out of the game" if x["breath"] == 0 else f', {x["breath"]} of 10 left'
    return row(x, "harm", f'{h(x["who"])} loses {x["total"]} breath{left}.')


def heal(x):
    return row(x, "harm", f'{h(x["who"])} gets {x["total"]} back, {x["breath"]} of 10.')


def outcomes(e, came, labels):
    return '<ul class="outs">' + "".join(
        f'<li{" class=chosen" if k == came else ""}><b>{label}:</b> {h(e[k])}</li>' for k, label in labels) + "</ul>"


def stakes(e, evs):
    rolls = [x for x in evs if x["kind"] == "roll" and x["who"] == e["who"] and x["act"] == e["act"]]
    defence = next((x for x in evs if x["kind"] == "defence" and x["against"] == e["who"]), None) if e.get("against") else None
    goal = f'against {h(e["against"]["who"])}\'s dice' if defence else f'against {e["target"]}'
    if e.get("raised_from"):
        goal += f' (the master wrote {e["raised_from"]}, too easy, and the script raised it)'
    adv = {1: " Advantage: two d20, the higher counts.", -1: " Disadvantage: two d20, the lower counts."}.get(e["advantage"], "")
    b = [f'<div class="stakes" id="d{rolls[0]["i"]}"><h3>{h(e["who"])}: {h(e["act"])}</h3>',
         f'<p class="small">{e["formula"].capitalize()}, {goal}. Written before the dice.{adv}</p>',
         '<ul class="parts"><li><b>1d20</b> the luck of the moment</li>'
         + "".join(f'<li><b>{h(x["die"])}</b> {h(x["why"])}</li>' for x in e["adds"]) + "</ul>"]
    if defence and e["against"]["adds"]:
        b.append(f'<p class="small">{h(e["against"]["who"])} resists with 1d20 and '
                 + ", ".join(f'{h(x["die"])} ({h(x["why"])})' for x in e["against"]["adds"]) + "</p>")
    o = e["odds"]
    b.append('<div class="odds">' + "".join(
        f'<span class="{k}" style="width:{100 * v:.1f}%">{f"{100 * v:.0f}%" if v >= .08 else ""}</span>' for k, v in o.items())
        + f'</div><p class="small">Before the roll: {100 * o["pass"]:.0f}% to pass, {100 * o["scrape"]:.0f}% to scrape by, {100 * o["fail"]:.0f}% to fail.</p>')
    if defence:
        b.append(row(defence, "harm", f'{h(defence["who"])} resists with {defence["total"]}.'))
    for x in rolls:
        if x["push"]:
            b.append(f'<p class="small" style="margin:0">{h(x["who"])} spent the only push and rolled again:</p>')
        b.append(row(x, x["result"], f'{x["total"]} against {x["target"]}. {SAID[x["result"]]}.'))
    b.append(outcomes(e, rolls[-1]["result"], (("pass", "Pass"), ("scrape", "Scrape"), ("fail", "Fail"))))
    b += [harm(x) if x["kind"] == "harm" else heal(x) for x in evs if x["kind"] in ("harm", "heal") and x["act"] == e["act"]]
    return "".join(b) + "</div>"


def round_html(evs, names):
    out = []
    for e in evs:
        k = e["kind"]
        if k == "scene":
            if set(e["sees"]) != set(names):
                out.append(f'<p class="small">Where {h(", ".join(e["sees"]))} {"is" if len(e["sees"]) == 1 else "are"}</p>')
            out.append(paragraphs(e["text"]))
        elif k == "secret":
            out.append(f'<p class="inside">Only {h(e["who"])} notices: {h(e["text"])}</p>')
        elif k == "rule":
            when = "holds from this round" if e["from_round"] == e["round"] else f'holds from round {e["from_round"]}'
            out.append(f'<div class="rule" id="r{e["i"]}"><h3>A new rule: {h(e["name"])}</h3><p>{h(e["text"])}</p>'
                       f'<p class="small">Why: {h(e["why"])} ({when})</p></div>')
        elif k == "turn":
            silent = e["says"].strip(" .").lower() in ("nothing", "")
            out.append(f'<div class="turn"><p class="n">{h(e["who"])}{" answers " + h(e["to"]) if e.get("reply") else ""}</p>'
                       + ("" if e.get("kept") else f'<p>{h(e["does"])}</p>')
                       + (f'<p class="inside">Out of sight: {h(e["hidden"])}</p>' if e.get("hidden") else "")
                       + ("" if silent else f'<p class="line">“{h(e["says"])}”</p>')
                       + f'<p class="inside">Inside: {h(e["inside"])}</p></div>')
        elif k == "no_dice":
            out.append(f'<div class="stakes"><h3>{h(e["who"])}, no dice</h3><p>{h(e["happens"])}</p></div>')
        elif k == "stakes" and e["formula"] == "project":
            x = next(x for x in evs if x["kind"] == "project" and x["who"] == e["who"] and x["project"] == e["project"])
            done = x["done"] >= x["goal"]
            out.append(f'<div class="stakes" id="d{x["i"]}"><h3>{h(e["who"])} works: {h(e["act"])}</h3>'
                       f'<p class="small">Project "{h(e["project"])}". {h(e["die"])} a round ({h(e.get("why") or "")}) up to {x["goal"]}.</p>'
                       + row(x, "pass", f'{x["done"]} of {x["goal"]}.')
                       + f'<div class="bar"><span style="width:{100 * x["done"] // x["goal"]}%"></span></div>'
                       f'<p>{h(e["pass"] if done else e["fail"])}</p></div>')
        elif k == "stakes":
            out.append(stakes(e, evs))
        elif k == "effect":
            x = next((x for x in evs if x["kind"] in ("harm", "heal") and x["who"] == e["who"] and x["act"] == "rule " + e["rule"]), None)
            if x:
                out.append(f'<div class="stakes"><h3>Rule {h(e["rule"])}: {h(e["who"])}</h3><p class="small">{h(e.get("why") or "")}</p>'
                           + (harm(x) if x["kind"] == "harm" else heal(x)) + "</div>")
        elif k == "chance":
            out.append(f'<div class="stakes" id="d{e["i"]}"><h3>Left to chance: {h(e["question"])}</h3>'
                       f'<p class="small">Not even the master knew. {h(e["die"])}{": " + h(e["why"]) if e.get("why") else ""}</p>'
                       + row(e, LUCK[e["result"]], f'{e["total"]}.')
                       + outcomes(e, e["result"], (("bad", "1 or 2"), ("mixed", "3 or 4"), ("good", "5 or more"))) + "</div>")
        elif k == "world":
            hurt = [x for x in evs if x["kind"] == "harm" and x["act"] == "the world"]
            out.append(f'<div class="stakes" id="d{e["i"]}"><h3>World die</h3>'
                       + row(e, "world hit" if e["acted"] else "world",
                             f'{e["total"]} against tension {e["tension"]}. {"The threat acts." if e["acted"] else "They got away with it."}')
                       + f'<p{"" if e["acted"] else " class=small"}>{"" if e["acted"] else "It would have been: "}{h(e["happens"])}</p>'
                       + "".join(map(harm, hurt)) + "</div>")
    return "".join(out)


def write(t):
    ev, g = t.ev, t.game
    dice = [e for e in ev if e["kind"] in ("roll", "world", "chance", "project")]

    def anchor(x):
        """A pushed roll lives in the same box as the first one."""
        if x["kind"] != "roll":
            return x["i"]
        return next(y["i"] for y in dice if y["kind"] == "roll" and (y["round"], y["who"], y["act"]) == (x["round"], x["who"], x["act"]))

    def stone(x):
        d = x["groups"][0]
        css = {"roll": x.get("result"), "project": "pass", "chance": LUCK.get(x.get("result")),
               "world": "world hit" if x.get("acted") else "world"}[x["kind"]]
        return f'<a href="#d{anchor(x)}">{face(d["faces"], d.get("kept", d["fell"][0]), css)}</a>'

    def uses(r):
        name = r["name"].lower()
        where = [e for e in ev if e["kind"] == "stakes" and name in [x.lower() for x in e["rules"]]]
        where += [e for e in ev if e["kind"] == "effect" and e["rule"].lower() == name]
        return "; ".join(dict.fromkeys(f'{h(e["who"])} in round {e["round"]}' for e in where))

    people = "".join(f'<div><h3>{h(p["name"])}, {h(str(p["age"]))}</h3><p>{h(p["looks"][:1].upper() + p["looks"][1:])}.</p>'
                     f'<p><b>Wants</b> {h(p["wants"])}.</p>'
                     + (f'<p class="inside">Hides: {h(p["hides"])}</p>' if p.get("hides") else "") + "</div>" for p in g["people"])
    body, ending = [], ""
    for r in range(1, t.round + 1):
        evs = [e for e in ev if e.get("round") == r]
        ending += "".join(paragraphs(e["text"]) for e in evs if e["kind"] == "scene" and e["ending"])
        evs = [e for e in evs if not (e["kind"] == "scene" and e["ending"])]
        if any(e["kind"] == "scene" for e in evs):
            body.append(f'<section{" class=alt" if r % 2 == 0 else ""}><h2>Round {r}</h2><div>{round_html(evs, t.names)}</div></section>')
    if ending:
        body.append(f'<section style="background:var(--deep)"><h2>The end</h2><div>{ending}</div></section>')
    calls = [e for e in ev if e["kind"] == "call"]
    models = sorted({("master" if e["role"] == "master" else "players", e["model"]) for e in calls})
    rules = "".join(f'<li><a href="#r{r["i"]}"><b>{h(r["name"])}</b></a>, round {r["round"]}: {h(r["text"])} <span class="small">'
                    + (f"Counted for {uses(r)}." if uses(r) else "Never came into play.") + "</span></li>" for r in t.rules) \
        or "<li>None. The written rules were enough.</li>"
    score = "".join(f"<dt>{h(n)}</dt><dd>{'out of the game' if t.breath[n] <= 0 else f'{t.breath[n]} of 10'}</dd>" for n in t.names)
    bill = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in (
        ("Calls to the master", sum(e["role"] == "master" for e in calls)),
        ("Calls to the players", sum(e["role"] != "master" for e in calls)),
        ("Asked again", sum(e["attempt"] > 1 for e in calls)),
        ("Models", ", ".join(f"{h(who)} on {h(m or 'the model of the session')}" for who, m in models)),
        ("Luck", "seeded" if g.get("seed") else "from the system, no seed"),
        ("Log", "whole" if not t.log.verify() else "changed")))
    notes, extra = t.folder / "notes.txt", ""
    if notes.exists():
        blocks = re.split(r"^## +(.+)$", notes.read_text(encoding="utf-8"), flags=re.M)[1:]
        extra = "".join(f"<section{'' if i % 4 else ' class=alt'}><h2>{h(blocks[i])}</h2><div>{paragraphs(blocks[i + 1])}</div></section>"
                        for i in range(0, len(blocks), 2))
    title = h(g["title"])
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{title}</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700&family=Literata:ital,opsz,wght@0,7..72,400;0,7..72,600;1,7..72,400&display=swap">
<style>{CSS}</style></head><body>
<header><h1>{title}</h1><p>A role-playing game in {t.round} rounds. The master and each character are separate agents, and the script rolled these dice, in this order.</p>
<div class="strip">{"".join(map(stone, dice))}</div>
<p class="small"><i>Yellow</i> passed, <i>white</i> scraped by, <i>coral</i> failed. The outlined ones are the world die. Tap a die to go to its moment.</p></header>
<section><h2>At the table</h2><div class="people">{people}</div>
<p style="margin-top:26px"><button id="think" type="button" aria-pressed="false">Hide thoughts and secrets</button></p></section>
{"".join(body)}
<section class="alt"><h2>What only the master knew</h2><div>{paragraphs(g["only_the_master_knows"])}</div></section>
<section><h2>Score</h2><h3>Breath at the end</h3><dl>{score}</dl><h3>Rules made during the game</h3><ul>{rules}</ul><h3>What it cost</h3><dl>{bill}</dl></section>
{extra}
<script>{{const b=document.getElementById("think");b.onclick=()=>{{const s=document.body.classList.toggle("quiet");b.setAttribute("aria-pressed",s);b.textContent=s?"Show thoughts and secrets":"Hide thoughts and secrets"}}}}</script>
</body></html>"""
    out = t.folder / "journal.html"
    out.write_text(page, encoding="utf-8")
    return out
