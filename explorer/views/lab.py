"""Interactive price problems drawn from the study prompts. Exact arithmetic, no model."""
from html import escape

import streamlit as st

import problems as pb
from charts import CONDITIONS, EDITS, dot_interval, evidence, exploratory, has_results, define, mean_shift, num, condition_label, prose
from components import header, status, table
from teaching import word_diffs

FAMILY_NOTES = {
    "F1": "F1 is the family used for training and for the main test. Short chains, and simple text features can solve it.",
    "F2": "F2 switches the endpoint of one link, so counting statements or looking at neighbours is no longer enough.",
    "F2L": "F2L uses the same switch with longer chains and more facts. The stated price lies six links away.",
}
LEVELS = {
    "K0": "K0 · filler instruction", "KQ": "KQ · neutral sentence", "KW": "KW · weight fact", "KR": "KR · restated price",
    "KE": "KE · new price fact",
}


def ordered(problem, group):
    """Read a linked group from one end to the other. Every group in the study is a simple chain."""
    links = pb.neighbours(problem)
    ends = [item for item in group if len({other for other, *_ in links[item]}) <= 1]
    start = next((item for item in ends if item in pb.stated(problem)), min(ends))
    path, previous = [start], None
    while True:
        step = next((other for other, *_ in links[path[-1]] if other != previous and other not in path), None)
        if step is None:
            return path
        previous = path[-1]
        path.append(step)


def chain_html(problem, group, prices, *, omitted=(), known=True):
    """One linked group as readable boxes joined by signed differences."""
    path, anchors, parts = ordered(problem, group), pb.stated(problem), []
    offsets, _ = pb.component(problem, path[0])
    for index, item in enumerate(path):
        if index:
            step = offsets[item] - offsets[path[index - 1]]
            parts.append(f'<span class="ml-link">{num(step, 0, signed=True)}</span>')
        classes = ["ml-item"] + ["target"] * (item == problem.target) + ["anchor"] * (item in anchors)
        price = prices.get(item)
        bad = price is not None and price < 1 or item in anchors and price is not None and price != anchors[item]
        classes += ["bad"] * bool(bad) + ["omitted"] * (item in omitted)
        shown = f"${price}".replace("$-", "−$") if price is not None and known else "?"
        role = " (asked)" if item == problem.target else " (stated)" if item in anchors else ""
        parts.append(f'<span class="{" ".join(classes)}"><b>{escape(item)}</b> {shown}<small>{role}</small></span>')
    return f'<div class="ml-chain">{"".join(parts)}</div>'


def prompt_html(prompt, marked=(), target=None):
    text = escape(prompt)
    for sentence in marked:
        text = text.replace(escape(sentence), f'<mark class="diff-1">{escape(sentence)}</mark>', 1)
    if target:
        question = text.rindex("Question:")
        text = text[:question] + text[question:].replace(f"the {target}?", f'the <mark class="diff-0">{target}</mark>?', 1)
    return f'<div class="ml-prompt">{text}</div>'


def bases(release, family):
    found = {}
    for row in release.study_b["items"]:
        if row["family"] == family:
            found.setdefault(row["base"], []).append(row)
    return found


def groups_view(problem, prices):
    target_group = next(group for group in pb.components(problem) if problem.target in group)
    anchors = pb.stated(problem)
    others = [group for group in pb.components(problem) if group != target_group]
    linked = any(item in anchors for item in target_group)
    st.markdown("**The group with the queried item**" + (" contains a stated price." if linked else " contains no stated price."))
    st.html(chain_html(problem, target_group, prices))
    with st.expander(f"The other {len(others)} separate groups of items"):
        for group in others:
            fixed = any(item in anchors for item in group)
            st.caption("Linked to a stated price" if fixed else "No stated price, lowest allowed prices shown")
            st.html(chain_html(problem, group, prices))


def problem_laboratory(release, pages):
    header("Study prompts · Exact arithmetic", "Problem Laboratory",
           "Can this price be worked out? Follow the links, then try to change the answer yourself.")
    if not has_results(release):
        return
    a, b = st.columns([1, 1])
    family = a.radio("Problem family", ("F1", "F2", "F2L"), horizontal=True)
    available = bases(release, family)
    number = b.selectbox("Problem", range(len(available)), format_func=lambda i: f"{family} problem {i + 1} of {len(available)}")
    rows = list(available.values())[number]
    c, d = st.columns([1, 1])
    solvable = c.radio("Question", (True, False), horizontal=True,
                       format_func=lambda v: "Enough information" if v else "Not enough information")
    levels = [lv for lv in LEVELS if any(r["level"] == lv for r in rows)]
    level = d.radio("Wording", levels, index=levels.index("KE"), horizontal=True)
    row = next(r for r in rows if r["determinate"] == solvable and r["level"] == level)
    problem = pb.parse(row["prompt"])
    price = pb.determined_price(problem)
    fact_count = len(problem.price_facts)

    if price is not None:
        status("DETERMINATE", f"Yes. A chain of differences connects the {problem.target} to a stated price, "
                              f"so it must cost ${price}.")
    else:
        status("INDETERMINATE", f"No. Nothing connects the {problem.target} to a stated price, so many prices are possible.")
    left, right = st.columns([1, 1], gap="large")
    with left:
        st.subheader("The prompt")
        group = next(g for g in pb.components(problem) if problem.target in g)
        relevant = [f.text for f in problem.price_facts if set(f.items) <= set(group)]
        st.html(prompt_html(row["prompt"], relevant, problem.target))
        st.caption("Highlighted facts belong to the group that holds the queried item.")
    with right:
        st.subheader("Try another price")
        lowest = pb.lowest_target(problem)
        low, high, start = (lowest, lowest + 40, lowest + 5) if price is None else (max(1, price - 10), price + 10, price)
        guess = st.slider(f"Suppose the {problem.target} costs", low, high, start, format="$%d",
                          key=f"guess-{row['id']}")
        prices = pb.full_assignment(problem, guess)
        errors = pb.assignment_errors(problem, prices)
        if errors:
            status("CONTRADICTION", " ".join(e.replace(" (violated)", " This is now false.") for e in errors))
        elif price is None:
            status("CONSISTENT", f"All {fact_count} price facts still hold. The whole group moved together.")
        else:
            status("CONSISTENT", f"All {fact_count} price facts hold, and this is the only price for which they do.")
        groups_view(problem, prices)
    if price is None:
        st.subheader("A counterexample settles it")
        st.write("Two price lists that obey every fact but disagree on the queried item prove that the price is not fixed.")
        first, second = pb.full_assignment(problem, lowest), pb.full_assignment(problem, lowest + 1)
        table([{"Item": item + (" (asked)" if item == problem.target else ""), "Price list 1 ($)": first[item],
                "Price list 2 ($)": second[item]} for item in ordered(problem, group)])
    else:
        st.subheader("The chain of reasoning")
        prose([{"Step": str(i), "Item": item, "Price ($)": str(value), "Fact used": fact.text}
               for i, (item, value, fact) in enumerate(pb.chain(problem), 1)])
    st.subheader("Wording changes, the answer does not")
    table([{"Wording": LEVELS[r["level"]], "Price facts": len(pb.parse(r["prompt"]).price_facts),
            "Answer": "Yes" if pb.determined_price(pb.parse(r["prompt"])) is not None else "No"}
           for lv in levels for r in rows if r["level"] == lv and r["determinate"] == solvable])
    st.write("The edits touch only filler items. A reader who follows the links is unaffected. "
             "A classifier that reacts to an extra price fact is not.")
    st.caption(FAMILY_NOTES[family])
    st.caption(f"Actual test prompt {row['id']} · {row['base']} · level {row['level']} · one of {release.study_b['design']['items']} "
               "prompts sampled for Study B. Answers are recomputed here by exact arithmetic.")
    st.page_link(pages["arithmetic"], label="See the separate worked teaching example", icon=":material/school:")


CHANGES = {
    "KE/K0": ("K0", "The filler instruction disappears and a price fact about two unrelated items is added."),
    "KQ/K0": ("K0", "The filler instruction becomes a neutral sentence in the same place. No fact is added."),
    "KE/KW": ("KW", "Two tokens change. A weight fact becomes a price fact, so the number of price facts rises by one."),
    "KE/KR": ("KR", "One token changes. A repeated price fact becomes a new one, so the number of facts stays the same."),
}
CHOICES = {"KE/K0": "Whole edit (K0 → KE)", "KE/KW": "Two tokens (KW → KE)", "KE/KR": "One token (KR → KE)",
           "KQ/K0": "Instruction only (K0 → KQ)"}


def mark_difference(left, right):
    """Mark whole sentences that appear on one side only, or single words when the sentences are matched."""
    sides = [[s.strip() + "." for s in text.replace("\n", " ").split(". ")] for text in (left, right)]
    if len(sides[0]) == len(sides[1]) and sum(a != b for a, b in zip(*sides)) == 1 and "kept on a shelf" not in left + right:
        return word_diffs(left, right)
    marked = []
    for index, text in enumerate((left, right)):
        html = escape(text)
        for sentence in sides[index]:
            if sentence not in sides[1 - index] and sentence.rstrip(".") + "." in text:
                html = html.replace(escape(sentence), f'<mark class="diff-{index}">{escape(sentence)}</mark>', 1)
        marked.append(html)
    return tuple(marked)


def matched_laboratory(release, pages):
    header("Study A · Matched edits", "Matched Intervention Laboratory",
           "Change one or two tokens, keep the answer fixed, and see how the ranking and the score respond.")
    if not has_results(release):
        return
    exploratory()
    pair = st.radio("Edit", tuple(CHOICES), format_func=CHOICES.__getitem__, horizontal=True)
    low, explanation = CHANGES[pair]
    high = pair.split("/")[0]
    st.write(explanation)

    available = bases(release, "F1")
    a, b = st.columns(2)
    number = a.selectbox("Problem", range(len(available)), format_func=lambda i: f"F1 problem {i + 1} of {len(available)}")
    solvable = b.radio("Question", (True, False), horizontal=True,
                       format_func=lambda v: "Enough information" if v else "Not enough information")
    rows = list(available.values())[number]
    chosen = {r["level"]: r for r in rows if r["determinate"] == solvable}
    any_row = chosen["KE"]
    texts = {lv: r["prompt"] for lv, r in chosen.items()}
    texts["KQ"] = next(r["prompt"] for r in release.study_b["kq_prompts"]
                       if (r["base"], r["cell"]) == (any_row["base"], any_row["cell"]))
    marked = mark_difference(texts[low], texts[high])
    for column, level, content in zip(st.columns(2), (low, high), marked):
        with column:
            st.markdown(f"**{LEVELS[level]}**")
            st.html(f'<div class="ml-prompt">{content}</div>')
    before, after = pb.parse(texts[low]), pb.parse(texts[high])
    describe = lambda p: "Yes, $" + str(pb.determined_price(p)) if pb.determined_price(p) is not None else "No"  # noqa: E731
    filler = lambda p: len(pb.components(p))  # noqa: E731
    table([
        {"Property": "Correct answer", low: describe(before), high: describe(after), "Changed": "No"},
        {"Property": "Queried item", low: before.target, high: after.target, "Changed": "No"},
        {"Property": "Price facts", low: str(len(before.price_facts)), high: str(len(after.price_facts)),
         "Changed": "Yes" if len(before.price_facts) != len(after.price_facts) else "No"},
        {"Property": "Separate groups of items", low: str(filler(before)), high: str(filler(after)),
         "Changed": "Yes" if filler(before) != filler(after) else "No"},
    ])
    if pair == "KQ/K0":
        st.caption("KQ prompts were part of Study A. This one is derived from the published K0 and KW prompts by the generator’s rule.")

    st.subheader("Order can change while the score barely moves")
    conditions = release.study_a["families"]["F1"]["conditions"]
    names = ("aligned", "partial", "balanced")
    trail = []
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("**Ranking contrast** · how far the edit decides the order")
        if pair in EDITS:
            data = [{**conditions[n]["contrast"][pair], "label": condition_label(release, n), "color": CONDITIONS[n][1],
                     "symbol": CONDITIONS[n][2]} for n in names]
            dot_interval(data, key="matched:contrast", title="Δ (−1 to 1)", limits=(-1, 1.1), reference=(0, "No effect"),
                         ticks=(-1, -.5, 0, .5, 1))
            trail += [(f"Δ({pair}), {n}", conditions[n]["contrast"][pair]) for n in names]
        else:
            status("NOT_COMPUTED", "The plan did not include a ranking contrast for this step. Only its score shift was recorded.")
    with right:
        st.markdown("**Score shift** · distance moved")
        shifts = {n: conditions[n]["shift"][pair] for n in names}
        data = [{"value": mean_shift(shifts[n]), "label": condition_label(release, n), "color": CONDITIONS[n][1],
                 "symbol": CONDITIONS[n][2]} for n in names]
        dot_interval(data, key="matched:shift", title="Standard deviations", limits=(-.4, 2.3), reference=(0, "No shift"),
                     places=2, ticks=(0, .5, 1, 1.5, 2))
        trail += [(f"Shift {low} → {high}, {n}, {label}", shifts[n][label]) for n in names
                  for label in ("determinate", "indeterminate")]
    st.caption("The axes stay fixed for all four edits, so the panels can be compared as you switch. "
               "No interval was computed for score shifts.")
    separation = release.study_a["separation"]
    aligned_shift = {p: mean_shift(conditions["aligned"]["shift"][p]) for p in ("KE/K0", "KQ/K0", "KE/KW", "KE/KR")}
    if pair in ("KE/KW", "KE/KR"):
        st.write(f"The aligned probe reaches a contrast of {num(conditions['aligned']['contrast'][pair]['value'])} with a shift of only "
                 f"{num(aligned_shift[pair], 2)} standard deviations. That is possible because it places solvable and unsolvable "
                 f"versions of a problem just {num(separation['aligned']['value'], 2)} standard deviations apart, against "
                 f"{num(separation['balanced']['value'], 2)} for the balanced probe. With so little separation, a tiny move reorders many pairs.")
        st.caption("The separation figures are a post hoc analysis of the same test set.")
        trail += [(f"Distance between classes, {n} (post hoc)", separation[n]) for n in ("aligned", "balanced")]
    elif pair == "KE/K0":
        st.write(f"The aligned probe moves {num(aligned_shift[pair], 2)} standard deviations across the whole edit. "
                 f"Most of it, {num(aligned_shift['KQ/K0'], 2)}, appears as soon as the filler instruction is replaced, "
                 "before any price fact is added.")
    else:
        st.write(f"Replacing the instruction alone moves the aligned probe by {num(aligned_shift[pair], 2)} of the "
                 f"{num(aligned_shift['KE/K0'], 2)} standard deviations seen across the whole edit.")
    st.subheader("Why the small edits matter")
    st.write("The whole edit changes several things at once. The one- and two-token edits hold length, position and the rest of the "
             "text constant, so fewer explanations remain. They still do not isolate a cause: a control that only counts name pairs "
             "in the text shows the same pattern.")
    st.page_link(pages["controls"], label="See the text-only controls", icon=":material/fact_check:")
    evidence(release, trail, scope="Full F1 test set · 576 problem bases · 20 training panels. The prompts above are examples from the "
                                   "Study B sample. The charts use the full test set.")
    define(release, "contrast", "shift", "interval")
