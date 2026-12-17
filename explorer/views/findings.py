"""Results of the exploratory study. Values, intervals and denominators are read from the verified release."""
from html import escape

import streamlit as st

from charts import (CONDITIONS, EDIT_MARKS, EDITS, MODEL, TEXT_ONLY, condition_label, define, dot_interval, evidence,
                    exploratory, facts, has_results, interval, num, pct, profile, prose)
from components import header, status, table
from empirical_reader import document

CHANCE = (.5, "Chance")


def styled(release, names, pick, **extra):
    return [{**pick(n), "label": condition_label(release, n), "color": CONDITIONS[n][1], "symbol": CONDITIONS[n][2], **extra}
            for n in names]


def manuscript_button(release, *, key):
    pdf = document(release, "manuscript_pdf")
    if pdf:
        st.download_button("Download the manuscript (PDF)", pdf, file_name="MISSINGLINK_RESEARCH_MANUSCRIPT_v1.1.pdf",
                           mime="application/pdf", icon=":material/description:", key=key)
    else:
        st.caption("The manuscript PDF is not part of this copy, or differs from the recorded version.")


def finding_charts(release, key):
    """The main result: response to the edit beside what remains of the target."""
    conditions = release.study_a["families"]["F1"]["conditions"]
    names = ("balanced", "partial", "aligned")
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("**Sensitivity to the edit rises**")
        rows = styled(release, names[1:], lambda n: conditions[n]["effect"]["KE/K0"])
        dot_interval([{"value": 0, "label": condition_label(release, "balanced"), "color": CONDITIONS["balanced"][1],
                       "symbol": "circle-open", "note": "Reference, zero by definition"}, *rows],
                     key=f"{key}:effect", title="Effect of alignment θ, whole edit", limits=(-.1, 1.15),
                     reference=(0, "Reference"), ticks=(0, .5, 1))
    with right:
        st.markdown("**Same-level ranking fell close to chance at 100% agreement.**")
        dot_interval(styled(release, names, lambda n: conditions[n]["same_level"]), key=f"{key}:same",
                     title="Same-level ranking", limits=(.48, .75), reference=CHANCE, ticks=(.5, .6, .7))
    return [("θ(KE/K0), " + n, conditions[n]["effect"]["KE/K0"]) for n in names[1:]] + \
           [("Same-level ranking, " + n, conditions[n]["same_level"]) for n in names]


def overview(release, pages):
    header("MissingLink · Exploratory research", "Can a probe follow a cue and still track its target?",
           "A probe is a small classifier that reads a model’s internal activations. It is often taken to show what the model "
           "represents. This study asks whether its sensitivity to a superficial wording cue can rise substantially without immediately "
           "destroying its ability to recognise the property it was trained on.")
    if not has_results(release):
        st.page_link(pages["prompt"], label="Open the teaching examples", icon=":material/school:")
        return
    record, study_a, study_b = release.record, release.study_a, release.study_b
    f1 = study_a["families"]["F1"]["conditions"]
    status("EXPLORATORY", "One small model and synthetic prompts. Not peer reviewed.")

    st.subheader("Cue sensitivity rose while most of the target discrimination remained")
    st.write(f"When a wording edit matched the correct answer in {f1['partial']['agreement']} % of training prompts, the probe already "
             f"followed the edit strongly, yet it ranked solvable above unsolvable problems almost as well as before "
             f"({num(f1['partial']['same_level']['value'])} against {num(f1['balanced']['same_level']['value'])}). "
             f"At {f1['aligned']['agreement']} % it fell close to chance ({num(f1['aligned']['same_level']['value'])}, chance 0.5). "
             "Four agreement levels were measured, so the results locate no threshold.")
    rows = finding_charts(release, "overview")
    st.caption("Rows show how often the edit matched the answer in training. Bars are 95 % intervals, some smaller than the marker.")
    a, b = st.columns(2)
    a.page_link(pages["alignment"], label="Compare the training conditions", icon=":material/tune:")
    b.page_link(pages["problems"], label="Try one of the price problems", icon=":material/calculate:")

    st.subheader("The experiment")
    facts([("Distinct prompts", f"{record['design']['prompts']:,}"), ("Problem bases", f"{record['design']['bases']:,}"),
           ("Training panels", str(record["design"]["panels"])), ("Model probed", record["model"]["name"].split("/")[-1]),
           ("Prompts read by two evaluators", str(study_b["design"]["items"]))])
    st.write("Each prompt lists prices and price differences, then asks whether one price can be worked out. The answer is exact. "
             "Each problem also exists in matched wordings that differ by as little as one token and never change the answer. "
             "Only the link between wording and answer in the probe’s training data was varied.")

    st.subheader("What else was found")
    np_control = study_a["families"]["F1"]["text_controls"]["NP"]["effect"]
    harder = [study_a["families"][f]["conditions"]["balanced"]["same_level"]["value"] for f in ("F2", "F2L")]
    aligned = f1["aligned"]
    b_counts = study_b["evaluators"]["evaluator_b"]["counts"]
    behaviour = release.behaviour["families"]["F1"]
    for text, target, label in (
        (f"**Large ranking effects can rest on tiny score shifts.** A two-token edit gave a contrast of "
         f"{num(aligned['contrast']['KE/KW']['value'], 2)} while the score moved about "
         f"{num((aligned['shift']['KE/KW']['determinate']['value'] + aligned['shift']['KE/KW']['indeterminate']['value']) / 2, 2)} "
         "standard deviations.", "matched", "Matched interventions"),
        (f"**Text alone can reproduce the pattern.** Ten name-pair counts, with no access to the model, gave an effect of "
         f"{num(np_control['KE/K0']['value'], 2)} on all three edits.", "controls", "Text-only controls"),
        (f"**Weak same-level ranking on the two harder families.** The balanced probe reached {num(harder[0])} and {num(harder[1])}, "
         "where chance is 0.5.", "structure", "Structural generalisation"),
        (f"**The model’s own answers move too.** Its share of Yes answers rose from {pct(behaviour['yes_rate']['K0']['value'])} to "
         f"{pct(behaviour['yes_rate']['KE']['value'])} across the edit, with accuracy near one half (post hoc).", "behaviour",
         "The model’s answers"),
        (f"**A correct answer can rest on a wrong proof.** Two language-model evaluators classified all {study_b['design']['items']} sampled "
         f"prompts correctly, but Evaluator B gave {b_counts['valid_witness']['of'] - b_counts['valid_witness']['value']} invalid proof and "
         f"{b_counts['all_cited_facts_exist']['of'] - b_counts['all_cited_facts_exist']['value']} citation of a fact that does not exist.",
         "verification", "Answers and evidence"),
    ):
        left, right = st.columns([3, 1], vertical_alignment="center")
        left.markdown(text)
        right.page_link(pages[target], label=label, icon=":material/arrow_forward:")

    st.subheader("Why it matters")
    st.write("Probes are used to argue that a model encodes a concept and to monitor model behaviour. Here a probe could look healthy on "
             "one measure and compromised on another. Reporting same-level ranking, cross-edit contrasts, score shifts and text-only "
             "controls together makes that visible. The alignment effect replicates and extends earlier work, most directly Klein (2026). "
             "The results concern what these probes measured, not how the model reasons.")
    st.subheader("How to check it")
    st.write(f"Every result on these pages is read from a release bound to {len(release.manifest['sources'])} source files by SHA-256. "
             "If a file changes, the results are withheld.")
    a, b = st.columns(2, vertical_alignment="center")
    a.page_link(pages["reproducibility"], label="Inspect the evidence trail", icon=":material/link:")
    with b:
        manuscript_button(release, key="overview-pdf")
    evidence(release, rows, scope="Main charts · full F1 test set · 576 problem bases · 20 training panels · planned, exploratory.")
    define(release, "agreement", "effect", "same_level", "interval")


def mixture(agreement):
    """Which wording each class carries in training, as two labelled bars."""
    def bar(label, share):
        parts = [(share, "KE", "ke"), (100 - share, "K0", "k0")]
        return f'<p>{label}</p><div class="ml-mix">' + "".join(
            f'<span class="{css}" style="flex:{value}">{name} {value} %</span>' for value, name, css in parts if value) + "</div>"
    return bar("Solvable prompts", agreement) + bar("Unsolvable prompts", 100 - agreement)


ALIGNMENT_READING = {
    "reversed": "The edit marks the wrong answer every time, so the probe follows it in the opposite direction.",
    "balanced": "The edit says nothing about the answer. This condition is the reference.",
    "partial": "The edit is a useful but imperfect clue. The probe responds to it strongly and keeps most of its ranking of the property.",
    "aligned": "The edit gives the answer away every time. The probe follows it in every comparison and its ranking of the property is close to chance.",
}


def alignment(release, pages):
    header("Study A · Training conditions", "Training Alignment Laboratory",
           "Same model, same layer, same number of prompts. Only the link between wording and answer changes.")
    if not has_results(release):
        return
    exploratory()
    conditions = release.study_a["families"]["F1"]["conditions"]
    names = tuple(conditions) if list(conditions) == list(CONDITIONS) else tuple(CONDITIONS)
    columns = st.columns(2, gap="large")
    chosen = []
    for side, (column, default) in enumerate(zip(columns, ("partial", "aligned"))):
        with column:
            name = st.radio(("Condition", "Compare with")[side], names, index=names.index(default), horizontal=True,
                            format_func=lambda n: f"{conditions[n]['agreement']} %", key=f"alignment-{side}")
            chosen.append(name)
            row = conditions[name]
            st.subheader(condition_label(release, name))
            st.html(mixture(row["agreement"]))
            st.write(ALIGNMENT_READING[name])
            effect = row["effect"]
            facts([("Effect of alignment θ, whole edit", "Reference" if effect is None else num(effect["KE/K0"]["value"])),
                   ("Same-level ranking", num(row["same_level"]["value"]))])
            st.caption(("θ is zero by definition" if effect is None else f"θ {interval(effect['KE/K0'])}") +
                       f". Ranking {interval(row['same_level'])}.")
    if set(chosen) == {"partial", "aligned"}:
        gap = conditions["partial"]["same_level"]["value"] - conditions["aligned"]["same_level"]["value"]
        kept = conditions["balanced"]["same_level"]["value"] - conditions["partial"]["same_level"]["value"]
        status("KEY_COMPARISON", f"Going from balanced to 75 % costs {num(kept)} of same-level ranking. Going from 75 % to 100 % "
                                 f"costs a further {num(gap)}. Both probes respond strongly to the edit.")
    st.subheader("All four measured conditions")
    measure = st.radio("Edit", tuple(EDITS), format_func=lambda p: EDITS[p][0], horizontal=True)
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown(f"**Ranking contrast, {EDITS[measure][0].lower()}**")
        dot_interval(styled(release, names, lambda n: conditions[n]["contrast"][measure]), key="alignment:contrast",
                     title="Δ (−1 to 1)", limits=(-1.15, 1.15), reference=(0, "No effect"), ticks=(-1, -.5, 0, .5, 1))
    with right:
        st.markdown("**Same-level ranking**")
        dot_interval(styled(release, names, lambda n: conditions[n]["same_level"]), key="alignment:same",
                     title="Same-level ranking", limits=(.48, .75), reference=CHANCE, ticks=(.5, .6, .7))
    st.caption("Only these four agreement levels were run. The study says nothing about levels in between.")
    if measure != "KE/K0":
        effect = conditions["partial"]["effect"][measure]
        st.write(f"At 75 % this matched edit showed no detected effect of alignment: θ = {num(effect['value'])}, {interval(effect)}. "
                 "The interval includes zero, which is inconclusive. It does not show that there is no effect.")
        st.page_link(pages["matched"], label="See the edit and its score shift", icon=":material/swap_horiz:")
    with st.expander("Same-level ranking by problem type"):
        st.write("The balanced probe did not rank all three F1 problem types equally well. No interval was computed for these means.")
        table([{"Condition": condition_label(release, n), **{f"Type {s['stratum']}": num(s["value"]) for s in conditions[n]["by_stratum"]}}
               for n in names])
    evidence(release, [(f"θ({p}), {n}", conditions[n]["effect"][p]) for n in names if conditions[n]["effect"] for p in EDITS] +
             [(f"Δ({p}), {n}", conditions[n]["contrast"][p]) for n in names for p in EDITS] +
             [(f"Same-level ranking, {n}", conditions[n]["same_level"]) for n in names],
             scope="Full F1 test set · 576 problem bases · 20 training panels · 768 training prompts per condition and panel.")
    define(release, "agreement", "contrast", "effect", "same_level", "interval")


def layers(release):
    header("Study A · Layer profile", "Layer Analysis",
           "Seven layers were measured. The response to the edit appears long before the property can be ranked.")
    if not has_results(release):
        return
    exploratory()
    family = st.radio("Problem family", ("F1", "F2", "F2L"), horizontal=True)
    block = release.study_a["families"][family]
    rows, selected = block["layers"], release.study_a["selection"]
    measured = [r["layer"] for r in rows]
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("**Can it rank solvable above unsolvable?**")
        profile([(CONDITIONS[n][0], CONDITIONS[n][1], CONDITIONS[n][2], [r["same_level"][n] for r in rows])
                 for n in ("balanced", "aligned")], key="layers:same", title="Same-level ranking", limits=(.45, .75), x=measured,
                x_title="Layer", reference=CHANCE, highlight=selected["layer"])
    with right:
        st.markdown("**How far does alignment change its response?**")
        profile([(EDITS[p][0], *EDIT_MARKS[p], [r["effect"][p] for r in rows]) for p in EDITS if p in block["contrasts"]],
                key="layers:effect", title="Effect of alignment θ", limits=(-.15, 1.4), x=measured, x_title="Layer",
                reference=(0, ""), highlight=selected["layer"])
    st.caption(f"Shaded · layer {selected['layer']}, chosen on separate development data by the balanced probe’s ranking, not by the "
               "alignment effect. Only the marked layers were measured. The lines between them are a visual guide.")
    layer = st.select_slider("Read one layer", measured, value=selected["layer"])
    row = next(r for r in rows if r["layer"] == layer)
    prose([{"Measure": f"Same-level ranking, {n}", "Value": num(row["same_level"][n]["value"]),
            "95 % interval": f"{num(row['same_level'][n]['low'])} to {num(row['same_level'][n]['high'])}"} for n in ("balanced", "aligned")] +
          [{"Measure": f"Effect of alignment, {EDITS[p][0].lower()}", "Value": num(row["effect"][p]["value"]),
            "95 % interval": f"{num(row['effect'][p]['low'])} to {num(row['effect'][p]['high'])}"} for p in block["contrasts"]])
    if family == "F1":
        early = [r for r in rows if r["layer"] in (4, 8)]
        st.write(f"At layers 4 and 8 the balanced probe ranks at chance ({' and '.join(num(r['same_level']['balanced']['value']) for r in early)}), "
                 f"yet alignment already has a whole-edit effect near 1 (θ = {' and '.join(num(r['effect']['KE/K0']['value'], 2) for r in early)}). "
                 "The tested probes respond strongly to the edit at layers where the balanced probe shows little target discrimination. Other readouts may behave differently.")
    st.write("A probe shows what a fitted classifier can read from a layer. It does not locate a reasoning circuit or show that the model "
             "uses the information.")
    evidence(release, [(f"Same-level ranking, layer {r['layer']}, {n}", r["same_level"][n]) for r in rows for n in ("balanced", "aligned")] +
             [(f"θ({p}), layer {r['layer']}", r["effect"][p]) for r in rows for p in block["contrasts"]],
             scope=f"Full {family} test set · {block['bases']} problem bases · 20 training panels · 2,000 resamples. Intervals can differ "
                   "in the last decimals from the main result, which uses 10,000.")
    define(release, "same_level", "effect", "interval")


def structure(release):
    header("Study A · Harder problem families", "Structural Generalisation",
           "F1 can be solved with simple shortcuts. F2 and F2L were built so that those shortcuts fail.")
    if not has_results(release):
        return
    exploratory()
    families = release.study_a["families"]
    name = st.radio("Probe", ("balanced", "partial", "aligned", "reversed"), horizontal=True,
                    format_func=lambda n: condition_label(release, n))
    left, right = st.columns(2, gap="large")
    row = lambda f, q: {**q, "label": f, "color": CONDITIONS[name][1], "symbol": CONDITIONS[name][2]}  # noqa: E731
    with left:
        st.markdown("**Does it still rank the property?**")
        dot_interval([row(f, families[f]["conditions"][name]["same_level"]) for f in families], key="structure:same",
                     title="Same-level ranking", limits=(.46, .75), reference=CHANCE, ticks=(.5, .6, .7))
    with right:
        st.markdown("**Does it still follow the whole edit?**")
        dot_interval([row(f, families[f]["conditions"][name]["contrast"]["KE/K0"]) for f in families], key="structure:contrast",
                     title="Ranking contrast Δ(KE/K0)", limits=(-1.15, 1.15), reference=(0, "No effect"), ticks=(-1, -.5, 0, .5, 1))
    st.markdown("**Weak same-level ranking on the two harder families.**")
    st.write("On F2 and F2L every probe ranks the property at or close to chance, while the response to the edit remains. "
             "The harder families test whether the F1 results generalise across structures. F1 alone could encourage an unsupported interpretation of general determinacy representation.")
    ref = families["F2"]["references"]["f2_trained"]
    st.write(f"A probe trained on F2 itself did no better ({num(ref['value'])}, {interval(ref)}), so a mismatch between training and "
             "test problems is not enough to explain the result. That reference used one panel and the layer chosen on F1.")
    status("LIMIT", "A weak linear probe does not show that the information is absent from the model.")
    labels = {"random_labels": "Random-label probe", "f2_trained": "F2-trained probe", "model_logit": "Model’s own Yes − No logit"}
    cell = lambda q: f"{num(q['value'])} ({num(q['low'])} to {num(q['high'])})"  # noqa: E731
    prose([{"Scorer": condition_label(release, n), **{f: cell(families[f]["conditions"][n]["same_level"]) for f in families}}
           for n in ("balanced", "partial", "aligned", "reversed")] +
          [{"Scorer": label, **{f: cell(families[f]["references"][k]) if k in families[f]["references"] else "Not applicable"
                                for f in families}} for k, label in labels.items()])
    evidence(release, [(f"Same-level ranking, {f}, {n}", families[f]["conditions"][n]["same_level"]) for f in families for n in CONDITIONS] +
             [(f"Δ(KE/K0), {f}, {n}", families[f]["conditions"][n]["contrast"]["KE/K0"]) for f in families for n in CONDITIONS] +
             [(f"Same-level ranking, {f}, {labels[k]}", q) for f in families for k, q in families[f]["references"].items()],
             scope="Full test sets · 576 problem bases per family · 20 training panels unless stated.")
    define(release, "same_level", "contrast", "interval")


CONTROL_NAMES = {
    "NP": ("Name-pair counts", "Ten counts of names and name pairs in the price facts", "Structural information"),
    "ND": ("Graph distances", "Six distances between the queried item’s linked neighbourhood and a stated price", "Structural information"),
    "QN": ("Clause counts", "Counts of the price clauses that name the queried item or its neighbours", "Structural information"),
    "W12": ("Words, 1–2", "Single words and word pairs", "Surface text"),
    "C35": ("Characters, 3–5", "Character sequences", "Surface text"),
    "W35N": ("Words, 3–5, nouns hidden", "Word sequences with item names masked", "Surface text"),
}
SOLVERS = {"FS": "Full search through the links", "RK": "Exact linear algebra", "TS3": "Search of radius three from both ends"}


def controls(release):
    header("Study A · Classifiers that never see the model", "Text-only Control Laboratory",
           "If a classifier that reads only the prompt behaves like the probe, the probe’s behaviour is not evidence about the model.")
    if not has_results(release):
        return
    exploratory()
    block = release.study_a["families"]["F1"]
    pair = st.radio("Edit", tuple(EDITS), format_func=lambda p: EDITS[p][0], horizontal=True)
    entries = {"probe": ("Probe on the model", block["conditions"]["aligned"]["effect"], block["conditions"]["balanced"]["same_level"])}
    entries.update({k: (CONTROL_NAMES[k][0], v["effect"], v["same_level"]) for k, v in block["text_controls"].items()})
    order = ["probe", *CONTROL_NAMES]
    look = lambda k: {"color": MODEL if k == "probe" else TEXT_ONLY, "symbol": "circle" if k == "probe" else "diamond"}  # noqa: E731
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown(f"**Effect of alignment, {EDITS[pair][0].lower()}**")
        dot_interval([{**entries[k][1][pair], "label": entries[k][0], **look(k)} for k in order], key="controls:effect",
                     title="θ", limits=(-.45, 1.45), reference=(0, "No effect"), ticks=(0, .5, 1))
    with right:
        st.markdown("**Ranking the property, balanced training**")
        dot_interval([{**entries[k][2], "label": entries[k][0], **look(k)} for k in order], key="controls:same",
                     title="Same-level ranking", limits=(.44, 1.06), reference=CHANCE, ticks=(.5, .75, 1))
    st.caption("Blue circle · linear probe on hidden states. Orange diamond · classifier trained on the same rows but given text features only.")
    better = [k for k in CONTROL_NAMES if entries[k][2]["value"] > entries["probe"][2]["value"]]
    np_values = [num(entries["NP"][1][p]["value"], 2) for p in EDITS]
    st.write(f"Name-pair counts reproduce the positive effect on all three edits ({', '.join(np_values)}). One of those counts is the number "
             "of distinct item pairs linked by a price fact, which is exactly what the new price fact changes. "
             f"{('No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six')[len(better)]} controls also rank solvability on F1 better than the probe.")
    status("READING_RULE", "Fixed before the run: if a text-only control matches the probe on a quantity, the probe result is not "
                           "distinguished from that class of features.")
    st.subheader("Four kinds of evidence")
    solved = {f: {k: release.study_a["families"][f]["solvers"][k]["value"] for k in SOLVERS} for f in ("F1", "F2", "F2L")}
    prose([
        {"Kind": "Surface cues", "Example": "Word and character sequences", "What success would show": "The wording gives the answer away"},
        {"Kind": "Structural information", "Example": "Name pairs, distances, clause counts",
         "What success would show": "Simple properties of the facts are enough"},
        {"Kind": "Formal solvers", "Example": "; ".join(SOLVERS.values()),
         "What success would show": "The label follows from the text. All three score " +
                                    ("1.0 on every family" if all(v == 1 for f in solved.values() for v in f.values()) else "as listed")},
        {"Kind": "Learned linear readouts", "Example": "The probes in this study",
         "What success would show": "A classifier can read the label from activations, not that the model reasons"},
    ])
    with st.expander("What each control can see"):
        prose([{"Control": f"{v[0]} ({k})", "Features": v[1], "Kind": v[2]} for k, v in CONTROL_NAMES.items()])
    evidence(release, [(f"θ({p}), {entries[k][0]}", entries[k][1][p]) for k in order for p in EDITS] +
             [(f"Same-level ranking, {entries[k][0]}", entries[k][2]) for k in order] +
             [(f"Same-level ranking, {label}, {f}", release.study_a["families"][f]["solvers"][k])
              for k, label in SOLVERS.items() for f in ("F1", "F2", "F2L")],
             scope="Full F1 test set · 576 problem bases · 20 training panels. Solvers are not fitted, so they have no panels.")
    define(release, "effect", "same_level", "interval")


def behaviour(release):
    header("Post hoc analysis · Qwen2.5-1.5B-Instruct", "The Model’s Own Answers",
           "Leave the probes aside. Does the model’s own preference for Yes or No move when only the wording changes?")
    if not has_results(release):
        return
    exploratory("The correct answer is the same at every wording.", post_hoc=True)
    families = release.behaviour["families"]
    view = st.radio("Show", ("Across the whole edit", "Each wording of F1"), horizontal=True)
    if view.startswith("Across"):
        steps = [(f, lv) for f in families for lv in ("K0", "KE")]
    else:
        steps = [("F1", lv) for lv in families["F1"]["levels"]]
    words = {"K0": "instruction", "KW": "weight fact", "KR": "restated price", "KE": "new price fact"}
    row = lambda f, lv, key: {**families[f][key][lv], "label": f"{f}, {words[lv]}", "color": MODEL,  # noqa: E731
                              "symbol": "circle-open" if lv == "K0" else "circle", "note": f"{f} at {lv}"}
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("**Share of Yes answers**")
        dot_interval([row(f, lv, "yes_rate") for f, lv in steps], key="behaviour:yes", title="Prompts answered Yes", limits=(0, 1),
                     reference=(.5, "Correct share"), percent=True, ticks=(0, .25, .5, .75, 1))
    with right:
        st.markdown("**Accuracy**")
        dot_interval([row(f, lv, "accuracy") for f, lv in steps], key="behaviour:accuracy", title="Prompts answered correctly",
                     limits=(0, 1), reference=(.5, "Constant answer"), percent=True, ticks=(0, .25, .5, .75, 1))
    st.caption("Open marker · before the edit (K0). Filled marker · after it. No interval was computed for these rates.")
    accuracy = [q["value"] for f in families.values() for q in f["accuracy"].values()]
    st.write("The edit pushes the model towards Yes on every family. Accuracy does not improve: it stays between "
             f"{pct(min(accuracy), 1)} and {pct(max(accuracy), 1)}. On F1 most of the rise is already present with a weight fact "
             f"({pct(families['F1']['yes_rate']['KW']['value'])}), which adds no price information.")
    st.subheader("Ranking contrast of the Yes − No logit")
    data = [(f"{f}, {EDITS[p][0].lower()}", f, q) for f in families for p, q in
            sorted(families[f]["contrast"].items(), key=lambda kv: list(EDITS).index(kv[0]))]
    dot_interval([{**q, "label": label, "color": MODEL, "symbol": "circle"} for label, f, q in data], key="behaviour:logit",
                 title="Δ (−1 to 1)", limits=(-.1, 1), reference=(0, "No effect"), ticks=(0, .25, .5, .75, 1))
    st.write("The matched contrasts on F1 are much smaller than the whole-edit contrast.")
    status("LIMIT", "The probes and the model’s answers both respond to the edit. That does not show that they share a mechanism.")
    st.caption("An answer here means the larger of two logits at the last prompt token. The model generated no text.")
    evidence(release, [(f"Share of Yes, {f}, {lv}", q) for f in families for lv, q in families[f]["yes_rate"].items()] +
             [(f"Accuracy, {f}, {lv}", q) for f in families for lv, q in families[f]["accuracy"].items()] +
             [(f"Accuracy over all wordings, {f}", families[f]["overall_accuracy"]) for f in families] +
             [(f"Δ of logit, {label}", q) for label, _, q in data],
             scope="Full test sets · 576 problem bases per family · one model, so no training panels.")
    define(release, "yes_rate", "accuracy", "contrast")


def record(release, pages):
    header("Evidence chain", "Evidence and Reproducibility",
           "Trace any number on these pages to a record, a file and a digest.")
    if not has_results(release):
        return
    m, r = release.manifest, release.record
    status("VERIFIED", f"Release {m['release_id']}. {len(m['artifacts'])} release files match their digests, and "
                       f"{release.sources_checked} of {len(m['sources'])} source files are present and unchanged.")
    st.caption("A matching digest proves that the files are the recorded ones. It does not prove that a result is right.")
    tabs = st.tabs(("Design", "Measures", "Model and machine", "Verification", "Documents"))
    with tabs[0]:
        d = r["design"]
        prose([{"Set": x["set"], "Family": x["family"], "Problem bases": f"{x['bases']:,}", "Prompts": f"{x['prompts']:,}"}
               for x in d["rows"]] + [{"Set": "Total", "Family": "", "Problem bases": f"{d['bases']:,}", "Prompts": f"{d['prompts']:,}"}])
        st.write(f"The unit of analysis is the problem base, not the prompt. Each training condition used the same "
                 f"{d['training_prompts_per_condition_and_panel']} prompts per panel with equal classes. Training and test problems share no "
                 f"item names, bases or prompts. In all {d['matched_test_cells']:,} matched test cells, KE and KW differ in exactly "
                 f"{d['differing_tokens']['KE/KW']} tokens, and KE and KR in exactly {d['differing_tokens']['KE/KR']}.")
        st.markdown("**When each analysis was specified**")
        prose([{"Component": x["component"], "Specified": x["specified"], "Status": x["status"]} for x in r["timing"]])
        st.caption("Plans were committed to version control, not registered publicly.")
    with tabs[1]:
        for entry in r["definitions"].values():
            st.markdown(f"**{entry['name']}{' · ' + entry['symbol'] if 'symbol' in entry else ''}** ({entry['unit']})")
            st.write(entry["plain"])
            st.caption(f"Exact definition · {entry['formal']}")
    with tabs[2]:
        model, machine, selection = r["model"], r["machine"], release.study_a["selection"]
        prose([{"Item": k, "Recorded value": str(v)} for k, v in (
            ("Model", model["name"]), ("Revision", model["revision"]), ("Weights SHA-256", model["weights_sha256"]),
            ("Parameters", model["parameters"]), ("Quantised", "Yes" if model["quantised"] else "No"), ("Arithmetic", model["arithmetic"]),
            ("Activations read", model["read_position"]),
            ("Probe", f"L2-regularised logistic regression, layer {selection['layer']}, C = {selection['C']}, chosen on development data"),
            ("Computer", f"{machine['computer']}, {machine['chip']}"),
            ("Software", f"Python {machine['python']}, PyTorch {machine['torch']}, "
                         f"Transformers {machine['transformers']}, NumPy {machine['numpy']}"))])
        st.caption("This Explorer runs no model. It only reads results.")
    with tabs[3]:
        st.write("These checks run each time a page loads:")
        st.markdown("- Every release file matches the pinned manifest.\n- Each source file that is present matches its recorded digest.\n"
                    "- Each effect equals the difference of its two contrasts, and each interval contains its estimate.\n"
                    f"- All {release.study_b['design']['items']} Study B answers, proofs and citations are recomputed by exact arithmetic.")
        st.write("To rebuild the release from the published result files and compare it byte for byte, run this in `explorer/`:")
        st.code("uv run --offline --locked python scripts/build_empirical_release.py --check", language="sh")
        from empirical_reader import PINNED_MANIFEST_SHA256
        st.caption(f"Pinned manifest SHA-256 · {PINNED_MANIFEST_SHA256}")
        st.write("What was recorded during the study, and what was not:")
        st.markdown("\n".join(f"- {x}" for x in r["checks"]["recorded_at_the_time"] + r["checks"]["not_recorded_at_the_time"]))
        with st.expander("Release files"):
            table([{"File": k, "Status": v["status"], "SHA-256": v["sha256"]} for k, v in m["artifacts"].items()])
        with st.expander(f"All {len(m['sources'])} source files"):
            table([{"File": k, "SHA-256": v} for k, v in m["sources"].items()])
    with tabs[4]:
        st.write(f"**{r['identity']['title']}** · {r['identity']['author']}")
        st.caption(r["identity"]["affiliation"])
        st.write(r["identity"]["manuscript_status"])
        manuscript_button(release, key="record-pdf")
        table([{"Document": k.replace("_", " ").capitalize(), "Path": v["path"], "SHA-256": v["sha256"]} for k, v in m["documents"].items()])
    st.page_link(pages["limitations"], label="Read the limitations and contributions", icon=":material/info:")


def limitations(release):
    header("Scope and credit", "Limitations and Contributions", "What these results do not show, and who did the work.")
    if not has_results(release):
        return
    r = release.record
    st.html('<dl class="ml-limits">' + "".join(
        f"<dt>{escape(x['topic'])}</dt><dd>{escape(x['text'])}</dd>" for x in r["limitations"]) + "</dl>")
    st.subheader("Claims this evidence does not support")
    st.markdown("\n".join(f"- {text}." for text in r["must_not_claim"]))
    st.subheader("Relation to earlier work")
    prose([{"Work": x["work"], "What it showed": x["finding"], "Relation to this study": x["relation"], "Identifier": x["identifier"]}
           for x in r["literature"]])
    st.caption("Novelty was checked against selected papers, not by a systematic review.")
    st.subheader("Author and contributions")
    st.write(f"**{r['identity']['author']}** · {r['identity']['affiliation']}")
    st.write(r["identity"]["contribution_statement"])
    st.write("The research made substantial use of AI systems in experimental design, software implementation and execution, data analysis, literature review and writing. "
             "A project coordinator commissioned and ran the sessions. Two language models served as evaluators in Study B. The contribution record documents human and AI roles. "
             "The affiliation does not imply sponsorship, supervision or endorsement by the university.")
    st.subheader("Publication status")
    st.write(r["identity"]["manuscript_status"])
