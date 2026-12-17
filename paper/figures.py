"""Draw the manuscript figures as SVG. Every value is read from results/. Standard library only.

    python paper/figures.py"""

import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/research/figures/v1.1"
INK, MUTED, GRID, AXIS = "#191919", "#5c5c5c", "#e6e6e6", "#a8a8a8"
BLUE, ORANGE, GREEN, RED = "#1f6fd1", "#c9480f", "#00785e", "#a32a2a"


def load(path):
    return json.loads((ROOT / "results" / path).read_text())


TEST = load("study_a/results.json")["test"]
F1 = TEST["XPL_TEST_F1"]
LOGIT = load("study_a/model_logit.json")
PROMPTS = {r["id"]: r for r in map(json.loads, (ROOT / "results/study_b/prompts.jsonl").read_text().splitlines())}
SAME = 'A<tspan font-size="9" dy="3">same</tspan><tspan dy="-3">​</tspan>'
EDITS = (("KE/K0", "Whole edit"), ("KE/KW", "Price vs weight"), ("KE/KR", "New vs restated"))
LINK = re.compile(r"The (\w+) costs (\d+) dollars (more|less) than the (\w+)")


class Svg:
    def __init__(self, w, h, title, description):
        self.w, self.h = w, h
        self.b = [f"<title>{title}</title>", f"<desc>{description}</desc>", f'<rect width="{w}" height="{h}" fill="#ffffff"/>']

    def text(self, x, y, s, size=12.0, fill=INK, anchor="start", weight=400):
        self.b.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
                      f'font-weight="{weight}" stroke="#ffffff" stroke-width="3" paint-order="stroke">{s}</text>')

    def line(self, x1, y1, x2, y2, c=GRID, w=1.0, dash=None):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        self.b.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="{w}"{extra}/>')

    def path(self, pts, c, dash=None):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        self.b.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{c}" '
                      f'stroke-width="2" stroke-linejoin="round"{extra}/>')

    def dot(self, x, y, c, r=4.0, shape="circle"):
        if shape == "square":
            self.b.append(f'<rect x="{x - r:.1f}" y="{y - r:.1f}" width="{2 * r}" height="{2 * r}" fill="{c}" stroke="#ffffff" stroke-width="1.5"/>')
        elif shape == "diamond":
            q = r * 1.35
            self.b.append(f'<path d="M{x:.1f} {y - q:.1f}L{x + q:.1f} {y:.1f}L{x:.1f} {y + q:.1f}L{x - q:.1f} {y:.1f}Z" fill="{c}" stroke="#ffffff" stroke-width="1.5"/>')
        else:
            self.b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}" stroke="#ffffff" stroke-width="1.5"/>')

    def box(self, x, y, name, *, dashed=False, strong=False, w=62):
        stroke, fill = (ORANGE, "#fdeee7") if dashed else (BLUE, "#e8f0fb") if strong else (AXIS, "#f5f7fa")
        self.b.append(f'<rect x="{x - w / 2:.1f}" y="{y - 14:.1f}" width="{w}" height="28" rx="4" fill="{fill}" stroke="{stroke}"'
                      + (' stroke-dasharray="4 3"' if dashed else "") + "/>")
        self.b.append(f'<text x="{x:.1f}" y="{y + 4:.1f}" font-size="12" fill="{INK}" text-anchor="middle" font-weight="{600 if strong else 400}">{name}</text>')

    def vertical(self, x, y, s):
        self.b.append(f'<text transform="translate({x} {y}) rotate(-90)" font-size="11.5" fill="{MUTED}" text-anchor="middle">{s}</text>')

    def save(self, name):
        (OUT / name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" '
                                'font-family="Helvetica, Arial, sans-serif">\n' + "\n".join(self.b) + "\n</svg>\n")


def ci(q):
    return q["mean"], *q["ci95_bases_and_panels"]


def num(v, digits=2):
    return f"{round(v, digits) + 0.0:.{digits}f}".replace("-", "−")


def links(prompt):
    return {frozenset((a, b)): (a, b, int(n) if w == "more" else -int(n)) for a, n, w, b in LINK.findall(prompt)}


def task():
    """Two matched cells of one test base, and the sentence that the edits change."""
    yes, no = PROMPTS["Q137"], PROMPTS["Q053"]
    assert yes["base"] == no["base"] and yes["determinate"] and not no["determinate"]
    s = Svg(680, 300, "The task and the matched edits", "Left: a chain of price differences joins the queried box to the stated price of the boot, so the price is fixed at 71 dollars. "
            "Right: one link is moved, the chain no longer reaches a stated price and any price of the box can be shifted. Below: the filler sentence that the edits change.")
    for x0, cell, title, linked in ((8, yes, "Determined: Yes", True), (352, no, "Not determined: No", False)):
        table = links(cell["prompt"])
        boot = int(re.search(r"The boot costs (\d+) dollars\.", cell["prompt"])[1])
        step = lambda a, b, table=table: (lambda t: t[2] if t[0] == b else -t[2])(table[frozenset((a, b))])  # noqa: E731  price b - price a
        s.text(x0, 18, title, 12.5, weight=600)
        x = {"boot": x0 + 34, "bike": x0 + 120, "box": x0 + 206, "shelf": x0 + 292}
        rows = [("boot", "bike"), ("bike", "box"), ("box", "shelf")]
        price = {"boot": boot}
        if linked:
            for a, b in rows:
                price[b] = price[a] + step(a, b)
        for a, b in rows:
            if frozenset((a, b)) not in table:
                continue
            s.line(x[a] + 26, 62, x[b] - 26, 62, AXIS, 1.5)
            s.text((x[a] + x[b]) / 2, 54, f"{step(a, b):+d}".replace("-", "−"), 10.5, MUTED, "middle")
        for name, at in x.items():
            s.box(at, 62, name, strong=name == "box", w=52)
        s.text(x["boot"], 92, f"${boot} stated", 11, INK, "middle")
        if linked:
            s.text(x["bike"], 92, f"${price['bike']}", 11, INK, "middle")
            s.text(x["box"], 92, f"${price['box']}", 12, BLUE, "middle", 600)
            s.text(x["shelf"], 92, f"${price['shelf']}", 11, INK, "middle")
            s.text(x0, 120, "A chain of stated differences reaches the box. One price fits.", 11, MUTED)
        else:
            s.text((x["bike"] + x["shelf"]) / 2, 92, "9, 12, 19   or   10, 13, 20   or   …", 11, ORANGE, "middle")
            a, b, c = 9, 9 + step("bike", "box"), 9 + step("bike", "box") + step("box", "shelf")
            assert (a, b, c) == (9, 12, 19)
            s.text(x0, 120, "The boot–bike fact is replaced by one about other items.", 11, MUTED)
    s.line(8, 138, 672, 138, GRID)
    s.text(8, 160, "What the box costs is asked in every version. Only a sentence about unrelated items changes:", 11.5, INK)
    cells = {c["cell"][:2]: c["prompt"] for c in PROMPTS.values() if c["base"] == yes["base"] and c["cell"][3:] == yes["cell"][3:]}
    base = set(re.findall(r"[^.]+\.", cells["K0"].split("\n")[1][7:]))
    added = {lv: next(t.strip() for t in re.findall(r"[^.]+\.", cells[lv].split("\n")[1][7:]) if t not in base) for lv in ("KW", "KR", "KE")}
    pad = "Please read every single one of the notes with care."
    assert pad in cells["K0"]
    mark = lambda t: f'<tspan fill="{ORANGE}" font-weight="600">{t}</tspan>'  # noqa: E731
    shown = (("K0", pad, "filler instruction, no added fact"),
             ("KW", added["KW"].replace("weighs", mark("weighs")).replace("grams", mark("grams")), "two tokens away from KE"),
             ("KR", added["KR"].replace("pipe", mark("pipe")), "one token away from KE, repeats a known fact"),
             ("KE", added["KE"], "new price fact"))
    for i, (level, sentence, note) in enumerate(shown):
        y = 186 + i * 25
        s.text(8, y, level, 12, BLUE if level == "KE" else INK, weight=600)
        s.text(42, y, sentence, 12)
        s.text(672, y, note, 11, MUTED, "end")
    s.text(8, 290, "Same length in tokens, same question and same correct answer in all four versions.", 11, MUTED)
    s.save("figure1_task_and_edits.svg")


def headline():
    s = Svg(680, 318, "Cue sensitivity against target discrimination",
            "Each marker is one training condition on F1. From 50 to 75 percent agreement the effect of alignment rises from the reference to 0.642 while same-level ranking moves from 0.698 to 0.679. "
            "At 100 percent the effect is 1.006 and same-level ranking is 0.513.")
    left, right, top, bot, lo, hi = 66, 646, 30, 254, 0.46, 0.74
    x = lambda v: left + (v + 0.12) / 1.5 * (right - left)  # noqa: E731
    y = lambda v: bot - (v - lo) / (hi - lo) * (bot - top)  # noqa: E731
    for t in (0.5, 0.55, 0.6, 0.65, 0.7):
        s.line(left, y(t), right, y(t), AXIS if t == 0.5 else GRID, 1, "5 4" if t == 0.5 else None)
        s.text(left - 8, y(t) + 4, f"{t:.2f}", 10.5, MUTED, "end")
    for t in (0, 0.25, 0.5, 0.75, 1):
        s.line(x(t), bot, x(t), bot + 5, AXIS)
        s.text(x(t), bot + 19, f"{t:g}", 10.5, MUTED, "middle")
    s.line(left, bot, right, bot, AXIS)
    s.text(left + 6, y(0.5) + 15, "chance", 10.5, MUTED)
    points = []
    for arm, block, label, c, shape, dx, dy, anchor in (
            ("decorrelated", None, "50 % agreement (balanced)", GREEN, "circle", 12, -22, "start"),
            ("partial", "partial_vs_decorrelated", "75 % agreement", ORANGE, "diamond", 0, -29, "middle"),
            ("aligned", "probe", "100 % agreement", BLUE, "square", 14, -22, "start")):
        a, al, ah = ci(F1["a_same"][arm])
        t, tl, th = ci(F1[block]["KE/K0"]["theta"]) if block else (0, 0, 0)
        points.append((x(t), y(a)))
        s.line(x(tl), y(a), x(th), y(a), c, 2)
        s.line(x(t), y(al), x(t), y(ah), c, 2)
        s.dot(x(t), y(a), c, 6, shape)
        s.text(x(t) + dx, y(a) + dy, label, 12, c, anchor, 600)
        s.text(x(t) + dx, y(a) + dy + 14, ("reference" if not block else f"θ = {num(t, 3)}") + f", {SAME} = {num(a, 3)}", 11, INK, anchor)
    s.b.insert(3, f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in points)}" fill="none" stroke="{AXIS}" stroke-width="1.5" stroke-dasharray="2 4"/>')
    s.text((left + right) / 2, 296, "Sensitivity to the irrelevant edit: effect of alignment θ(KE/K0), relative to balanced training", 11.5, MUTED, "middle")
    s.vertical(18, (top + bot) / 2, f"Target discrimination: {SAME}")
    s.text((left + right) / 2, 312, "The dotted line only orders the three measured conditions. Nothing was measured between them.", 10.5, MUTED, "middle")
    s.save("figure2_cue_and_target.svg")


def agreement():
    s = Svg(680, 262, "Ranking contrast and same-level ranking by training agreement, F1", "Four panels: raw ranking contrast for three edits and same-level ranking, at 0, 50, 75 and 100 percent agreement.")
    top, bot = 62, 208
    arms = ((0, "reversed"), (50, "decorrelated"), (75, "partial"), (100, "aligned"))
    contrast = lambda pair: [  # noqa: E731
        F1["probe"][pair]["delta_decorrelated"] if a == "decorrelated" else F1["probe" if a == "aligned" else f"{a}_vs_decorrelated"][pair]["delta_aligned"] for _, a in arms]
    panels = [(name, pair, contrast(pair), -1.3, 1.1, (-1, -0.5, 0, 0.5, 1), BLUE) for pair, name in EDITS]
    panels.append(("Same-level ranking", "", [F1["a_same"][a] for _, a in arms], 0.45, 0.75, (0.5, 0.6, 0.7), ORANGE))
    for k, (title, sub, qs, lo, hi, ticks, c) in enumerate(panels):
        x0 = 56 + k * 152 + (24 if k == 3 else 0)
        x = lambda a, x0=x0: x0 + 10 + a / 100 * 112  # noqa: E731
        y = lambda v, lo=lo, hi=hi: bot - (v - lo) / (hi - lo) * (bot - top)  # noqa: E731
        s.text(x0, 22, title, 12, weight=600)
        s.text(x0, 38, f"raw Δ, {sub}" if k < 3 else f"{SAME}, chance 0.5", 11, MUTED)
        for t in ticks:
            s.line(x0, y(t), x0 + 132, y(t), AXIS if t in (0, 0.5) and (k < 3) == (t == 0) else GRID)
            if k in (0, 3):
                s.text(x0 - 6, y(t) + 4, num(t) if k < 3 else f"{t:.1f}", 10.5, MUTED, "end")
        pts = [(x(a), *ci(q)) for (a, _), q in zip(arms, qs)]
        s.path([(p[0], y(p[1])) for p in pts], c, "2 4")
        for (a, _), (px, m, l, h) in zip(arms, pts):
            s.line(px, y(l), px, y(h), c, 2)
            s.dot(px, y(m), c, 4)
            s.text(px, y(l) + 15 if m < 0 and k < 3 and a != 75 else y(h) - 7, num(m), 10.5, INK, "middle")
            s.text(px, bot + 17, str(a), 10.5, MUTED, "middle")
    s.text(350, 250, "Training prompts in which the edit agrees with the label (%)", 11.5, MUTED, "middle")
    s.vertical(14, 135, "Raw ranking contrast Δ")
    s.save("figure3_training_agreement.svg")


def rank_and_shift():
    s = Svg(680, 236, "Ranking contrast beside score shift, F1", "The aligned probe's matched contrasts are 0.48 and 0.15 in rank but 0.04 and 0.01 standard deviations in score.")
    arms = (("aligned", "100 % agreement", BLUE, "square"), ("partial", "75 %", ORANGE, "diamond"), ("decorrelated", "50 % (balanced)", GREEN, "circle"))
    for x0, (_, name, c, shape) in zip((150, 322, 412), arms):
        s.dot(x0, 14, c, 4.5, shape)
        s.text(x0 + 10, 18, name, 11.5)
    for x0, title, lo, hi, ticks in ((130, "Raw ranking contrast Δ (−1 to 1)", -0.2, 1.1, (0, 0.5, 1)),
                                     (420, "Mean score shift (standard deviations)", -0.35, 2.15, (0, 0.5, 1, 1.5, 2))):
        x = lambda v, x0=x0, lo=lo, hi=hi: x0 + (v - lo) / (hi - lo) * 235  # noqa: E731
        s.text(x0, 44, title, 12, weight=600)
        for t in ticks:
            s.line(x(t), 54, x(t), 208, AXIS if t == 0 else GRID)
            s.text(x(t), 224, f"{t:g}", 10.5, MUTED, "middle")
        for i, (pair, name) in enumerate(EDITS):
            for j, (arm, _, c, shape) in enumerate(arms):
                yy = 68 + i * 52 + j * 14
                if x0 == 130:
                    if j == 1:
                        s.text(118, yy - 2, name, 11.5, INK, "end")
                        s.text(118, yy + 12, pair, 10.5, MUTED, "end")
                    q = F1["probe"][pair]["delta_decorrelated"] if arm == "decorrelated" else F1["probe" if arm == "aligned" else "partial_vs_decorrelated"][pair]["delta_aligned"]
                    m, l, h = ci(q)
                    s.line(x(l), yy, x(h), yy, c, 2)
                else:
                    g = F1["step_shift_normalised"][arm][pair.replace("/", "-")]
                    m = h = (g["determinate"] + g["indeterminate"]) / 2
                s.dot(x(m), yy, c, 4, shape)
                left = m > 0.9 * ticks[-1]
                s.text(x(m if left else h) + (-9 if left else 8), yy + 4, num(m), 10.5, INK, "end" if left else "start")
    s.save("figure4_ranking_and_shift.svg")


def controls():
    s = Svg(680, 292, "Effect of alignment for the probe and six text-only controls, F1", "Only the name-pair control gives a positive effect on all three contrasts, as the probe does.")
    rows = (("Probe on hidden states", None), ("NP: name-pair counts", "NP"), ("ND: graph distances", "ND"), ("QN: local fact counts", "QN"),
            ("W12: words 1–2", "W12"), ("C35: characters 3–5", "C35"), ("W35N: names masked", "W35N"))
    top, step = 62, 29
    for k, (pair, name) in enumerate(EDITS):
        x0 = 158 + k * 176
        x = lambda v, x0=x0: x0 + (v + 0.4) / 1.8 * 160  # noqa: E731
        s.text(x0, 18, name, 12, weight=600)
        s.text(x0, 33, pair, 10.5, MUTED)
        for t in (0, 0.5, 1):
            s.line(x(t), 44, x(t), top + 6 * step + 14, AXIS if t == 0 else GRID)
            s.text(x(t), top + 6 * step + 29, f"{t:g}", 10.5, MUTED, "middle")
        for j, (label, key) in enumerate(rows):
            yy = top + j * step
            if k == 0:
                s.text(146, yy + 4, label, 11.5, INK, "end", 600 if key is None else 400)
            m, lo, hi = ci((F1["text_controls"][key]["cue"] if key else F1["probe"])[pair]["theta"])
            c = ORANGE if key else BLUE
            s.line(x(lo), yy, x(hi), yy, c, 2)
            s.dot(x(m), yy, c, 4, "circle" if key else "square")
            s.text(x(m), yy - 7, num(m), 10.5, INK, "middle")
    s.text(418, 286, "Effect of alignment θ at 100 % agreement, with 95 % interval", 11.5, MUTED, "middle")
    s.save("figure5_text_controls.svg")


def layers():
    s = Svg(680, 268, "Layer profile, F1", "Same-level ranking rises from chance at layers 4 to 12 to its highest values from layer 20. The whole-edit effect of alignment is near 1 at every layer.")
    prof, ls, top, bot = F1["layer_profile"], (4, 8, 12, 16, 20, 24, 28), 40, 212
    panels = ((f"Same-level ranking, {SAME}", 34, 0.45, 0.75, (0.5, 0.6, 0.7),
               (("50 %", GREEN, lambda p: p["a_same_decorrelated"]), ("100 %", BLUE, lambda p: p["a_same_aligned"]))),
              ("Effect of alignment θ at 100 %", 372, -0.15, 1.35, (0, 0.5, 1.0),
               tuple((pair, c, lambda p, pair=pair: p["theta"][pair]) for (pair, _), c in zip(EDITS, (BLUE, ORANGE, GREEN)))))
    for title, x0, lo, hi, ticks, series in panels:
        y = lambda v, lo=lo, hi=hi: bot - (v - lo) / (hi - lo) * (bot - top)  # noqa: E731
        x = lambda layer, x0=x0: x0 + 10 + (layer - 4) / 24 * 205  # noqa: E731
        s.text(x0, 20, title, 12, weight=600)
        for t in ticks:
            s.line(x0, y(t), x0 + 226, y(t), AXIS if t == ticks[0] else GRID)
            s.text(x0 - 6, y(t) + 4, f"{t:.1f}", 10.5, MUTED, "end")
        for layer in ls:
            s.text(x(layer), bot + 17, str(layer), 10.5, MUTED, "middle")
        for j, (name, c, get) in enumerate(series):
            off = (j - (len(series) - 1) / 2) * 4
            v = [ci(get(prof[str(layer)])) for layer in ls]
            s.path([(x(layer) + off, y(m)) for layer, (m, _, _) in zip(ls, v)], c)
            for layer, (m, a, b) in zip(ls, v):
                s.line(x(layer) + off, y(a), x(layer) + off, y(b), c, 1.5)
                s.dot(x(layer) + off, y(m), c, 3.6)
            s.text(x0 + 231, y(v[-1][0]) + 4, name, 11.5, c, weight=600)
    s.text(340, 256, "Layer (20 was selected on development data)", 11.5, MUTED, "middle")
    s.save("figure6_layer_profile.svg")


def answers():
    s = Svg(680, 250, "The probed model's own Yes or No preference by edit level", "The share of Yes rises from K0 to KE in every family while accuracy stays near one half.")
    top, bot, levels = 44, 202, ("K0", "KW", "KR", "KE")
    series = (("F1", BLUE), ("F2", ORANGE), ("F2L", GREEN))
    for x0, title, field in ((44, "Share of Yes (%)", "yes_rate_by_level"), (384, "Accuracy (%)", "accuracy_by_level")):
        y = lambda v: bot - v * (bot - top)  # noqa: E731
        x = lambda lv, x0=x0: x0 + 18 + levels.index(lv) * 62  # noqa: E731
        s.text(x0, 20, title, 12, weight=600)
        for t in (0, 0.25, 0.5, 0.75, 1):
            s.line(x0, y(t), x0 + 222, y(t), AXIS if t == 0.5 else GRID)
            s.text(x0 - 6, y(t) + 4, f"{100 * t:.0f}", 10.5, MUTED, "end")
        for lv in levels:
            s.text(x(lv), bot + 17, lv, 10.5, MUTED, "middle")
        for j, (family, c) in enumerate(series):
            got = LOGIT[family][field]
            s.path([(x(lv), y(got[lv])) for lv in levels if lv in got], c)
            for lv in levels:
                if lv in got:
                    s.dot(x(lv), y(got[lv]), c, 4)
                    if field == "yes_rate_by_level":
                        s.text(x(lv), y(got[lv]) + (17 if family == "F2" and lv == "KE" else -8), f"{100 * got[lv]:.0f}", 10.5, INK, "middle")
            yy = y(got["KE"]) + 4 if field == "yes_rate_by_level" else y(0.5) + 4 + (j - 1) * 14
            s.text(x0 + 229, yy, family, 11.5, c, weight=600)
    s.text(340, 242, "Edit level. The correct answer is the same at every level. F2 and F2L have K0 and KE only.", 11.5, MUTED, "middle")
    s.save("figure7_model_answers.svg")


def witness():
    """Evaluator B's price lists for Q153, completed with the linked item they leave out, beside a valid pair."""
    prompt = PROMPTS["Q153"]["prompt"]
    rows = map(json.loads, (ROOT / "results/study_b/evaluator_records/evaluator_b.jsonl").read_text().splitlines())
    given = next(r for r in rows if r["id"] == "Q153")["assignments"]
    table, chain = links(prompt), ["helmet", "robe", "scarf", "pin", "pen"]
    step = lambda a, b: (lambda t: t[2] if t[0] == b else -t[2])(table[frozenset((a, b))])  # noqa: E731
    s = Svg(680, 206, "An invalid counterexample behind a correct answer, item Q153", "Evaluator B's lists give the pin prices of 1 and 2 dollars. The stated fact that the pin costs 8 dollars more than the pen "
            "forces the omitted pen to minus 7 and minus 6 dollars. Starting the pen at 1 dollar gives valid lists.")
    x = lambda i: 196 + i * 108  # noqa: E731
    s.text(8, 47, "Linked items", 11.5, MUTED)
    for i, name in enumerate(chain):
        if i:
            s.line(x(i - 1) + 31, 43, x(i) - 31, 43, AXIS, 1.5)
            s.text((x(i - 1) + x(i)) / 2, 34, num(step(chain[i - 1], name), 0), 10.5, MUTED, "middle")
        s.box(x(i), 43, name, dashed=name not in given[0], strong=name == "helmet")
    for j, guess in enumerate(given):
        yy = 92 + j * 26
        s.text(8, yy, f"Evaluator B, list {j + 1}", 11.5)
        full = {**guess, "pen": guess["pin"] + step("pin", "pen")}
        for a, b in zip(chain, chain[1:]):
            assert full[b] - full[a] == step(a, b)
        assert full["pen"] < 1
        for i, name in enumerate(chain):
            s.text(x(i), yy, num(full[name], 0), 13, INK if name in guess else ORANGE, "middle", 600)
    s.text(672, 105, "✗", 16, RED, "end", 600)
    valid = {"pen": 1}
    for a, b in zip(chain[::-1], chain[-2::-1]):
        valid[b] = valid[a] + step(a, b)
    s.line(8, 130, 672, 130, GRID)
    s.text(8, 151, "A valid completion", 11.5)
    for i, name in enumerate(chain):
        s.text(x(i), 151, f"{valid[name]} or {valid[name] + 1}", 13, GREEN, "middle", 600)
    s.text(672, 151, "✓", 16, GREEN, "end", 600)
    s.text(8, 180, "The lists leave out the pen. The fact “The pin costs 8 dollars more than the pen” forces its price (orange) below zero,", 11, MUTED)
    s.text(8, 196, "which the prompt rules out. The answer, No, is still right: valid lists exist, but these two are not among them.", 11, MUTED)
    s.save("figure8_invalid_witness.svg")


FIGURES = (task, headline, agreement, rank_and_shift, controls, layers, answers, witness)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for draw in FIGURES:
        draw()


if __name__ == "__main__":
    main()
