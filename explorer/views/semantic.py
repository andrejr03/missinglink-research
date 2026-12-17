"""Study B: correct answers from two language-model evaluators, and what only checking their evidence revealed."""
import json

import streamlit as st

import problems as pb
from charts import TEXT_ONLY, checks, define, dot_interval, evidence, exploratory, facts, has_results, num, prose
from components import header, status, table
from views.lab import chain_html, prompt_html

CASES = {"Q153": "Q153 · invalid proof", "Q256": "Q256 · invented citation", "browse": "Browse all items"}
DISPLAY = {"verbatim": "in its original wording", "repeated introduction shortened": "with the repeated introduction shortened",
           "price statements as equations": "with prices rewritten as equations"}


def verification(release, pages):
    header("Study B · Two evaluators, 256 prompts", "Answers and Evidence Laboratory",
           "Both evaluators classified every prompt correctly. Checking their proofs told a fuller story.")
    if not has_results(release):
        return
    doc = release.study_b
    evaluators = doc["evaluators"]
    a, b = evaluators.values()
    exploratory("A study of answers and evidence, not a comparison of models. Every answer and proof is checked by exact arithmetic.")
    st.subheader("Four checks that can disagree")
    labels = {"correct": "Answer is correct", "valid_witness": "Proof is valid", "all_cited_facts_exist": "Cited facts exist",
              "cited_facts_sufficient": "Cited facts are enough"}
    prose([{"Check": label, **{e["name"]: f"{e['counts'][k]['value']} of {e['counts'][k]['of']}" for e in (a, b)}}
           for k, label in labels.items()])
    st.write("A proof is a price for Yes, or two price lists for No that obey every fact and differ on the queried item.")

    st.subheader("Inspect a case")
    choice = st.radio("Case", tuple(CASES), format_func=CASES.__getitem__, horizontal=True)
    if choice == "browse":
        key = st.selectbox("Item", [row["id"] for row in doc["items"]])
        who = st.radio("Evaluator", tuple(evaluators), format_func=lambda j: evaluators[j]["name"], horizontal=True)
    else:
        key = choice
        who = st.radio("Evaluator", ("evaluator_b", "evaluator_a"), format_func=lambda j: evaluators[j]["name"], horizontal=True,
                         key=f"evaluator-{choice}")
    inspect(release, key, who)

    st.subheader("What the two cases teach")
    st.markdown("- A correct answer does not guarantee a valid proof.\n- A valid proof does not guarantee real citations.\n"
                "- Agreement between evaluators does not establish the truth. Here exact arithmetic does.\n"
                "- Stated confidence does not guarantee correctness.")

    st.subheader("Confidence and agreement")
    agreement = doc["agreement"]
    facts([("Answers that agree", f"{agreement['agreed']} of {agreement['items']}"), ("Cohen’s κ", num(agreement["kappa"], 0)),
           (f"Distinct probabilities, {a['name']}", str(a["distinct_probabilities"]["value"])),
           (f"Distinct probabilities, {b['name']}", str(b["distinct_probabilities"]["value"]))])
    failed = [release.item(k)["evaluator_b"]["response"]["p_yes"] for k in ("Q153", "Q256")]
    st.write(f"{b['name']} stated a {failed[0]} probability of Yes for Q153 and {failed[1]} for Q256, as for every other No. Its confidence "
             "gave no warning. With no wrong answers, agreement adds nothing to accuracy, and calibration is barely tested.")
    st.write(f"The counts describe this sample. Its {doc['design']['items']} prompts come from {doc['design']['bases']} problems, and each evaluator read "
             "all of them in one conversation, so the judgments are not independent. No answer changed across any matched edit, but "
             "evaluators at ceiling give that test little power.")

    st.subheader("How the evaluators worked")
    shown = doc["display"]["counts"]
    labels_of = {"model": "Reported model", "identity_basis": "Basis of identity", "role": "Knowledge of the study", "prompts_shown": "Prompts as displayed",
                 "conversation": "Conversation", "tools": "Tools"}
    prose([{"Condition": label, **{e["name"]: e["conditions"][k] for e in (a, b)}} for k, label in labels_of.items()])
    st.write(f"Both received the same package of original prompts. What each then read differed: Evaluator B saw {shown['verbatim']} in original wording, "
             f"{shown['repeated introduction shortened']} with the introduction shortened and {shown['price statements as equations']} as equations. "
             "Evaluator A is an informed reader, not an independent validator. These unequal conditions rule out a ranking of the two models.")

    with st.expander("Study A scores on the same sampled problems"):
        st.write("These values use only the sampled problems, and probe scores are averaged over panels before ranking. "
                 "They are imprecise and must not be mixed with the full Study A results.")
        family = st.radio("Sampled family", ("F1", "F2", "F2L"), horizontal=True)
        rows = doc["sampled_comparison"][family]
        names = {"evaluators": ("Both evaluators", "#00635e", "circle"), "balanced": ("Balanced probe", "#2f6db3", "circle"),
                 "aligned": ("Aligned probe", "#b03a2e", "square"), "model_logit": ("Probed model’s Yes − No logit", TEXT_ONLY, "diamond")}
        dot_interval([{**rows[k], "label": v[0], "color": v[1], "symbol": v[2]} for k, v in names.items()], key="verification:sample",
                     title=f"Same-level ranking, {rows['balanced']['bases']} sampled bases", limits=(0, 1.02), reference=(.5, "Chance"),
                     places=2, ticks=(0, .25, .5, .75, 1))
        st.caption("No interval is shown for the evaluators because no problem base varied.")
    rows = [(f"{labels[k]}, {e['name']}", {**e["counts"][k], "bases": 52}) for e in (a, b) for k in labels]
    rows += [(f"Brier score, {e['name']}", {**e["brier"], "bases": 52}) for e in (a, b)]
    rows += [(f"Sampled ranking, {f}, {k}", q) for f, group in doc["sampled_comparison"].items() for k, q in group.items()]
    evidence(release, rows, scope=f"Study B sample · {doc['design']['items']} prompts from {doc['design']['bases']} test problems, equal "
                                  "numbers of both answers. The figures describe this sample only.")
    define(release, "witness", "same_level")


def inspect(release, key, who):
    row, name = release.item(key), release.study_b["evaluators"][who]["name"]
    problem, response, verified = pb.parse(row["prompt"]), row[who]["response"], row[who]["verified"]
    group = next(g for g in pb.components(problem) if problem.target in g)
    correct = (response["answer"] == "YES") == row["determinate"]
    missing = verified["nonexistent_citations"]
    left, right = st.columns([1, 1], gap="large")
    with left:
        relevant = [f.text for f in problem.price_facts if set(f.items) <= set(group)]
        st.html(prompt_html(row["prompt"], relevant, problem.target))
        shown = "in its original wording" if who == "evaluator_a" else DISPLAY[row["display_to_evaluator_b"]]
        st.caption(f"Original prompt {key} · {row['family']} · wording {row['level']}. {name} saw it {shown}. "
                   f"Highlighted facts are linked to the {problem.target}.")
    with right:
        st.markdown(f"**{name} answered {response['answer'].capitalize()}**, with a stated {response['p_yes']} probability of Yes.")
        st.caption("Facts cited · " + ", ".join(response["facts"]))
        checks([
            ("Answer", correct, "is correct" if correct else "is wrong"),
            ("Proof", verified["witness_valid"], "satisfies the prompt" if verified["witness_valid"] else "breaks a rule of the prompt"),
            ("Citations", not missing, "all exist in the prompt" if not missing else f"“{', '.join(missing)}” is not a fact in the prompt"),
            ("Cited facts", verified["citations_sufficient"],
             "are enough for the judgment" if verified["citations_sufficient"] else "are not enough for the judgment"),
        ])
    if response["assignments"]:
        st.markdown("**Test the proof**")
        omitted = [item for item in group if item not in response["assignments"][0]]
        a, b = st.columns(2, vertical_alignment="center")
        index = a.radio("Price list", (0, 1), format_func=lambda i: f"List {i + 1}", horizontal=True, key=f"list-{key}-{who}")
        prices = dict(response["assignments"][index])
        reveal = False
        if omitted:
            reveal = b.toggle(f"Add the omitted item: {', '.join(omitted)}", key=f"reveal-{key}-{who}")
        shown = pb.complete(problem, prices) if reveal else prices
        st.html(chain_html(problem, group, shown, omitted=omitted))
        if omitted and not reveal:
            status("INCOMPLETE", f"The list leaves out the {', '.join(omitted)}, which the facts link to the others. "
                                 "Add it to see what its price would have to be.")
        else:
            errors = pb.assignment_errors(problem, prices)
            if errors:
                link = next(f.text for f in problem.price_facts if omitted and omitted[0] in f.items)
                status("INVALID_PROOF", f"“{link}” {' '.join(errors).replace(' -', ' −')}. Every price in the prompt must be a positive whole number.")
            else:
                status("VALID_PROOF", f"Every fact linked to the {problem.target} holds and every price is positive.")
        if omitted:
            st.caption("Dashed box · item the evaluator left out. Its price is forced by the stated facts. Other prices are the evaluator’s own.")
    elif response["solution"] is not None:
        st.markdown("**Test the proof**")
        st.html(chain_html(problem, group, pb.full_assignment(problem)))
        status("VALID_PROOF" if verified["witness_valid"] else "INVALID_PROOF",
               f"The evaluator stated ${response['solution']}. Exact arithmetic gives ${pb.determined_price(problem)}.")
    if key == "Q153" and who == "evaluator_b":
        lowest = pb.lowest_target(problem)
        guess = st.slider(f"Choose a {problem.target} price yourself", 15, 45, response["assignments"][0][problem.target], format="$%d")
        mine = pb.full_assignment(problem, guess)
        st.html(chain_html(problem, group, mine))
        bad = [item for item in group if mine[item] < 1]
        if bad:
            status("INVALID", f"The {' and '.join(bad)} would not have a positive price.")
        else:
            status("VALID", f"Every price is positive. Any {problem.target} price from ${lowest} upwards works, so No is the right answer.")
        st.write("The judgment was right and its proof was not. Valid price lists exist, but these two are not among them. "
                 "On the matched version without the added price fact (Q163), the same evaluator included the pen and gave a valid proof. "
                 "One case does not show that the edit caused the failure.")
    elif key == "Q256" and who == "evaluator_b":
        a, b = st.columns(2, gap="large")
        with a:
            st.markdown("**Cited by the evaluator**")
            st.html('<p class="ml-words"><span class="bad">rake</span></p>' if missing == ["rake"] else "")
        with b:
            st.markdown("**Items the prompt mentions**")
            st.html('<p class="ml-words">' + "".join(f"<span>{item}</span>" for item in sorted(problem.items)) + "</p>")
        st.write("The answer and both price lists are correct. The one cited fact is not in the prompt. Under rules fixed "
                 "before the judgments, the proof counts as valid and the citation fails separately. The record was kept unchanged.")
    with st.expander("Facts cited and the recorded answer"):
        table([{"Cited fact": name, "In the prompt": "No" if name in missing else "Yes"} for name in response["facts"]])
        st.code(json.dumps(response, ensure_ascii=False, indent=1), language="json", wrap_lines=True)
        st.caption("Structured fields of the recorded answer. The evaluator’s free-text comment is not reproduced.")
