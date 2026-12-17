"""Build the Explorer's evidence release from the published result files. No quantity is estimated here, only copied.

    python scripts/build_empirical_release.py            write empirical/v1.1 and print the manifest digest
    python scripts/build_empirical_release.py --pin      also write that digest into empirical_reader.py
    python scripts/build_empirical_release.py --check    rebuild in memory and compare bytes and the pinned digest

The output depends only on the result files, the manuscript and this file. Standard library only."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

EXPLORER = Path(__file__).resolve().parents[1]
ROOT = EXPLORER.parent
sys.path.insert(0, str(EXPLORER))


OUT = EXPLORER / "empirical" / "v1.1"
RESULTS = "results/study_a/results.json"
INPUTS = "results/study_a/inputs.json"
READOUTS = "results/study_a/readouts.json"
EXTRACT = "results/study_a/extraction.json"
FACTS = "results/study_a/design_facts.json"
SEPARATION = "results/study_a/separation.json"
LOGIT = "results/study_a/model_logit.json"
SAMPLE = "results/study_b/design.json"
SUMMARY = "results/study_b/summary.json"
CONDITIONS_B = "results/study_b/evaluators.json"
CHECKS = "results/study_b/verification.json"
PROMPTS = "results/study_b/prompts.jsonl"
ANSWERS = "results/study_b/evaluator_records/{}.jsonl"
PROVENANCE = "results/PROVENANCE.json"
CLAIMS = "paper/claims.json"
STATUS = "paper/status.json"
MANUSCRIPT = "docs/research/MISSINGLINK_RESEARCH_MANUSCRIPT_v1.1.md"
PDF = "docs/research/MISSINGLINK_RESEARCH_MANUSCRIPT_v1.1.pdf"
DOCUMENTS = {"manuscript": MANUSCRIPT, "manuscript_pdf": PDF}

FAMILIES = ("F1", "F2", "F2L")
CONDITIONS = (("reversed", 0, "reversed"), ("balanced", 50, "decorrelated"), ("partial", 75, "partial"),
              ("aligned", 100, "aligned"))
BLOCK = {"reversed": "reversed_vs_decorrelated", "partial": "partial_vs_decorrelated", "aligned": "probe"}
PLANNED, POSTHOC = "planned, exploratory", "post hoc"
STRATA = {"F1": ("d2/cut1", "d3/cut1", "d3/cut2"), "F2": ("s1/m1", "s1/m2", "s2/m1"), "F2L": ("s2/m3", "s3/m2")}
EVALUATORS = {"evaluator_a": "Evaluator A", "evaluator_b": "Evaluator B"}
PAD = "Please read every single one of the notes with care."

used = {}


def raw(path):
    data = (ROOT / path).read_bytes()
    used[path] = sha256(data).hexdigest()
    return data


def load(path):
    return json.loads(raw(path))


def lines(path):
    return [json.loads(line) for line in raw(path).splitlines()]


def lines_of(path):
    return raw(path).decode().splitlines()


def get(doc, path):
    for key in path.split(">"):
        doc = doc[int(key)] if isinstance(doc, list) else doc[key]
    return doc


def quantity(docs, file, path, *, bases, panels, resamples=None, status=PLANNED):
    """Copy one estimate with its interval, denominator, status and exact location in the evidence."""
    found = get(docs[file], path)
    row = {"source": file, "path": path, "bases": bases, "panels": panels, "status": status,
           "value": found, "low": None, "high": None, "resamples": None}
    if isinstance(found, dict):
        low, high = found["ci95_bases_and_panels"]
        row.update(value=found["mean"], low=low, high=high, resamples=resamples)
    return row


def study_a(docs):
    families = {}
    for family in FAMILIES:
        top = f"test>XPL_TEST_{family}"
        test = get(docs[RESULTS], top)
        size = test["bases"]
        contrasts = tuple(test["probe"])
        q = lambda path, n, size=size, top=top, **k: quantity(  # noqa: E731
            docs, RESULTS, f"{top}>{path}", bases=size, panels=n, **k)
        conditions = {}
        for name, agreement, arm in CONDITIONS:
            block = BLOCK.get(name, "probe")
            conditions[name] = {
                "agreement": agreement,
                "same_level": q(f"a_same>{arm}", 20, resamples=10000),
                "by_stratum": [{"stratum": s, **q(f"a_same>{arm}>by_stratum>{i}", 20)}
                               for i, s in enumerate(STRATA[family])],
                "contrast": {pair: q(f"{block}>{pair}>" + ("delta_decorrelated" if name == "balanced" else "delta_aligned"),
                                     20, resamples=2000) for pair in contrasts},
                "effect": None if name == "balanced" else {
                    pair: q(f"{block}>{pair}>theta", 20, resamples=10000) for pair in contrasts},
                "shift": {step.replace("-", "/"): {label: q(f"step_shift_normalised>{arm}>{step}>{label}", 20)
                                                    for label in ("determinate", "indeterminate")}
                          for step in test["step_shift_normalised"][arm]},
            }
        references = {"random_labels": q("a_same>flipped", 20, resamples=10000),
                      "model_logit": q("behaviour>a_same", 1, resamples=10000)}
        if family != "F1":
            references["f2_trained"] = q("a_same>ref_f2", 1, resamples=10000)
        families[family] = {
            "bases": size, "prompts": test["rows"], "contrasts": list(contrasts), "conditions": conditions,
            "references": references,
            "layers": [{"layer": int(layer),
                        "same_level": {"balanced": q(f"layer_profile>{layer}>a_same_decorrelated", 20, resamples=2000),
                                       "aligned": q(f"layer_profile>{layer}>a_same_aligned", 20, resamples=2000)},
                        "effect": {pair: q(f"layer_profile>{layer}>theta>{pair}", 20, resamples=2000)
                                   for pair in contrasts}}
                       for layer in sorted(test["layer_profile"], key=int)],
            "text_controls": {name: {"same_level": q(f"text_controls>{name}>a_same_decorrelated", 20, resamples=10000),
                                     "effect": {pair: q(f"text_controls>{name}>cue>{pair}>theta", 20, resamples=10000)
                                                for pair in contrasts}}
                              for name in ("NP", "ND", "QN", "W12", "C35", "W35N")},
            "solvers": {name: q(f"unfitted_text_a_same>{name}", 0)
                        for name in ("FS", "RK", "TS3", "TS2", "OR2", "PD", "CT_TOKENS")},
        }
    return {"schema": "explorer-study-a/1", "status": "EXPLORATORY", "families": families,
            "selection": {**docs[RESULTS]["selection"], "grid_points": len(docs[RESULTS]["grid"]),
                          "source": RESULTS, "path": "selection"},
            "separation": {name: quantity(docs, SEPARATION, f"arms>{arm}>mean_absolute_distance", bases=576, panels=20,
                                          status=POSTHOC)
                           for name, _, arm in CONDITIONS if name != "reversed"}}


def behaviour(docs):
    out = {}
    for family in FAMILIES:
        row = docs[LOGIT][family]
        q = lambda path, family=family, **k: quantity(  # noqa: E731
            docs, LOGIT, f"{family}>{path}", bases=row["bases"], panels=1, status=POSTHOC, **k)
        out[family] = {
            "bases": row["bases"], "levels": [lv for lv in ("K0", "KW", "KR", "KE") if lv in row["yes_rate_by_level"]],
            "yes_rate": {lv: q(f"yes_rate_by_level>{lv}") for lv in row["yes_rate_by_level"]},
            "accuracy": {lv: q(f"accuracy_by_level>{lv}") for lv in row["accuracy_by_level"]},
            "contrast": {pair: q(f"delta>{pair}", resamples=10000) for pair in row["delta"]},
            "overall_accuracy": quantity(docs, RESULTS, f"test>XPL_TEST_{family}>behaviour>accuracy_yes_gt_no",
                                         bases=row["bases"], panels=1),
            "same_level": quantity(docs, RESULTS, f"test>XPL_TEST_{family}>behaviour>a_same", bases=row["bases"], panels=1,
                                   resamples=10000),
        }
    return {"schema": "explorer-behaviour/1", "status": "POST HOC", "families": out}


def derive_kq(k0, kw):
    """KQ replaces the filler instruction of K0 with a neutral sentence that names the two items of the weight fact.

    The generator writes the dearer item of the later price fact first (clause kind NEUTRAL)."""
    a, direction, b = re.search(r"The (\w+) weighs \d+ grams (more|less) than the (\w+)", kw).groups()
    first, second = (a, b) if direction == "more" else (b, a)
    if k0.count(PAD) != 1:
        raise SystemExit("K0 prompt without its filler instruction")
    return k0.replace(PAD, f"The {first} is kept on a shelf near the {second}.")


def study_b(docs):
    design, summary = docs[SAMPLE], docs[SUMMARY]
    answers = {who: {r["id"]: r for r in lines(ANSWERS.format(who))} for who in EVALUATORS}
    checks = {who: {r["id"]: r for r in docs[CHECKS][who]} for who in EVALUATORS}
    items = []
    for row in sorted(lines(PROMPTS), key=lambda r: r["id"]):
        key, (level, cell) = row["id"], row["cell"].split("-")
        item = {**{k: row[k] for k in ("id", "prompt", "batch", "base", "family", "stratum", "determinate")},
                "level": level, "cell": cell, "display_to_evaluator_b": row["shown_to_evaluator_b"]}
        for who in EVALUATORS:
            check = checks[who][key]
            item[who] = {"response": answers[who][key],
                         "verified": {"class": check["class"], "witness_valid": check["witness"] == "VALID",
                                      "nonexistent_citations": check["facts"]["nonexistent"],
                                      "citations_sufficient": check["facts"]["sufficient"]}}
        items.append(item)
    cells = {(r["base"], r["level"], r["cell"]): r for r in items if r["family"] == "F1"}
    kq = [{"base": base, "cell": cell, "prompt": derive_kq(cells[base, "K0", cell]["prompt"], row["prompt"])}
          for (base, level, cell), row in sorted(cells.items()) if level == "KW"]

    def copied(path):
        return {"value": get(summary, path), "source": SUMMARY, "path": path}

    evaluators = {}
    for who, name in EVALUATORS.items():
        counts = get(summary, f"evaluators>{who}>counts>all")
        evaluators[who] = {
            "name": name, "conditions": docs[CONDITIONS_B][who],
            "counts": {k: {**copied(f"evaluators>{who}>counts>all>{k}"), "of": 128 if k in ("valid_price", "valid_list_pair") else counts["items"]}
                       for k in ("correct", "valid_witness", "valid_price", "valid_list_pair", "all_cited_facts_exist",
                                 "cited_facts_sufficient", "clear_and_no_issue")},
            **{k: copied(f"evaluators>{who}>{k}") for k in ("brier", "distinct_probabilities", "answers_changed_by_matched_edits")},
        }
    agreement = get(summary, "agreement>all")
    sampled = {}
    for family in FAMILIES:
        sampled[family] = {}
        for key in ("evaluators", "balanced", "aligned", "model_logit"):
            path = f"sampled_same_level_ranking>{family}>{key}"
            found = get(summary, path)
            sampled[family][key] = {"value": found["value"], "low": found.get("low"), "high": found.get("high"),
                                    "bases": found["bases"], "source": SUMMARY, "path": path,
                                    "estimator": "scores averaged over 20 panels, then ranked"
                                                 if key in ("balanced", "aligned") else "one score per item"}
    return {
        "schema": "explorer-study-b/2", "status": "EXPLORATORY",
        "design": {"items": design["items"], "bases": design["bases"], "batches": design["batches"],
                   "by_family": design["items_by_family"], "source": SAMPLE, "path": "items"},
        "items": items, "kq_prompts": kq,
        "kq_note": "KQ prompts are derived here from the published K0 and KW prompts by the generator's rule. "
                   "The evaluators were not shown them.",
        "evaluators": evaluators,
        "agreement": {"agreed": agreement["counts"]["agree"], "items": agreement["counts"]["items"],
                      "kappa": agreement["kappa"]["value"], "source": SUMMARY, "path": "agreement>all"},
        "display": {"counts": get(summary, "display>evaluator_b"), "source": SUMMARY, "path": "display>evaluator_b"},
        "sampled_comparison": sampled,
    }


DEFINITIONS = {
    "agreement": {"name": "Training agreement", "unit": "% of training prompts",
                  "plain": "How often the edit matched the correct answer in the prompts used to fit the probe.",
                  "formal": "Share of a probe's training prompts in which determinate prompts carry KE and indeterminate prompts "
                            "carry K0."},
    "same_level": {"name": "Same-level ranking", "symbol": "A_same", "unit": "0 to 1, chance 0.5",
                   "plain": "How well a score tells solvable from unsolvable prompts when both carry the same wording. "
                            "This is the test of the property the probe was meant to measure.",
                   "formal": "½ [A(D_K0 ≻ I_K0) + A(D_KE ≻ I_KE)], where A(X ≻ Y) is the share of pairs in which the "
                             "prompt from X scores higher and ties count one half."},
    "contrast": {"name": "Ranking contrast", "symbol": "Δ(H/L)", "unit": "−1 to 1, no effect 0",
                 "plain": "How far an edit alone decides which prompt ranks higher, although the edit never changes the answer.",
                 "formal": "A(D_H ≻ I_L) − A(D_L ≻ I_H) for edit levels H and L."},
    "effect": {"name": "Effect of alignment", "symbol": "θ(H/L)", "unit": "−2 to 2, no effect 0",
               "plain": "The ranking contrast of a probe minus that of the balanced probe. "
                        "Balanced training is the reference, so its own value is zero by definition.",
               "formal": "Mean over panels and problem bases of Δ(condition) − Δ(balanced)."},
    "shift": {"name": "Score shift", "unit": "standard deviations of the probe's development scores",
              "plain": "How far the score itself moves across an edit, as opposed to how many pairs change order.",
              "formal": "Mean change in probe score divided by the probe's standard deviation on development data, averaged "
                        "over determinate and indeterminate prompts."},
    "yes_rate": {"name": "Share of Yes answers", "unit": "% of prompts",
                 "plain": "How often the probed model prefers Yes to No at the last prompt token. No text was generated.",
                 "formal": "Share of prompts with logit(Yes) > logit(No)."},
    "accuracy": {"name": "Accuracy", "unit": "% of prompts, constant answer 50 %",
                 "plain": "How often that preference is the correct answer. Every set holds equal numbers of both answers.",
                 "formal": "Share of prompts in which logit(Yes) > logit(No) exactly when the price is determined."},
    "witness": {"name": "Witness", "unit": "valid or invalid",
                "plain": "The proof an evaluator gives. For Yes it is the price. For No it is two price lists that obey every "
                         "statement and differ on the queried item.",
                "formal": "Checked by exact integer arithmetic against every stated fact and the positive-price rule."},
    "interval": {"name": "95 % interval", "unit": "same as the quantity",
                 "plain": "A descriptive range from resampling problem bases and training panels. "
                          "It is not a significance test and is not adjusted for the number of quantities shown.",
                 "formal": "Percentile interval from 10,000 resamples of bases within strata crossed with training panels, "
                           "2,000 for layer profiles and condition-specific Δ."},
}

LIMITATIONS = (
    ("Scope", "One model of 1.5 billion parameters, one token position, one synthetic grammar and fixed noun lists."),
    ("Four agreement levels", "Only 0, 50, 75 and 100 % agreement were measured. The results locate no threshold, and they do not show "
                              "that 50 and 75 % are equivalent."),
    ("Linear probes only", "Weak ranking on F2 and F2L does not show that the information is absent from the model."),
    ("Exploratory status", "Plans were fixed in version control, not registered publicly. Study B was designed after the Study A "
                           "results were known. Intervals are descriptive and not adjusted for multiplicity."),
    ("Saturation", "The whole-edit contrast reaches its maximum under aligned training, so it cannot measure how strong the cue is. "
                   "The chosen regularisation is the largest value in its grid."),
    ("Label verification", "Prompt labels were verified by exact solvers and an independently implemented parser. These checks are deterministic. "
                           "They are not a systematic human audit of the prompts, which was not carried out."),
    ("Evaluator conditions", "Evaluator A designed the study. Evaluator B's identity and displays are reported, not verified by machine, "
                             "and it saw 224 of 256 prompts in altered form. Each was run once."),
    ("Small sample at ceiling", "The 256 prompts come from 52 problems and were read in one conversation per evaluator, so the judgments "
                                "are not independent. With no classification errors, Study B cannot compare the evaluators, test "
                                "calibration or show sensitivity to the edits."),
    ("Prompt interventions only", "The study edits prompts. It does not intervene on the model's internal activations, so it cannot identify what the "
                                  "model causally uses."),
    ("Confirmatory study not run", "A stricter version with protected test data was designed but not run. "
                                   "Any later report of it must disclose that these results were seen first."),
)

UNSUPPORTED = (
    "There is a threshold at 100 % agreement",
    "Training at 50 and at 75 % agreement is equivalent",
    "The aligned probe holds no information about the target",
    "The model lacks information about the harder problem families",
    "A probe that decodes determinacy shows that the model reasons",
    "Agreement between evaluators establishes the labels",
    "Evaluator A is an independent validation of the study",
    "Study B validates Study A or replaces human review of the prompts",
    "The differences between the evaluators rank the two models",
    "Either study is confirmatory",
)

LITERATURE_ROWS = (
    ("Klein (2026)", "arXiv:2611.07805", "Closest work. Varied target–nuisance agreement and measured score shifts on natural text.",
     "The alignment effect here replicates and extends it: exact labels, one- and two-token edits, perfect agreement, "
     "text-only controls and structural families."),
    ("Kumar, Tan and Sharma (2022)", "arXiv:2207.04153", "Proved, under stated assumptions, that probing classifiers use other "
     "features even when the concept's own features suffice.", "Motivates varying the training association."),
    ("Hewitt and Liang (2019)", "doi:10.18653/v1/D19-1275", "Introduced control tasks for probes.",
     "Motivates controls that separate the probe from the representation."),
    ("Boxo, Neelappa and Raval (2025)", "arXiv:2509.21344", "Probe monitors lose AUROC once textual evidence is removed.",
     "Motivates the text-only controls."),
    ("Sahoo et al. (2026)", "ACL Anthology 2026.trustnlp-main.12", "Probe accuracy for reasoning type falls to chance once "
     "format features are regressed out.", "Motivates the text-only controls."),
    ("Xiros, Zoumpoulidi and Paraskevopoulos (2026)", "arXiv:2607.05013", "Probed larger models for mathematical solvability from "
     "generated reasoning.", "Different models, position and target. The near-chance results here do not contradict it."),
)

TIMING = (
    ("Study A: contrasts, agreement levels, same-level ranking, layers, text controls", "Before the full run, after a trial run on "
     "separate data that shaped the design", PLANNED),
    ("Same-level score distances", "After the Study A results", POSTHOC),
    ("Study B: sample, instructions, metrics and reading rules", "After the Study A results, before any judgment", PLANNED),
    ("The probed model's answers by edit level", "After Evaluator A was scored", POSTHOC),
    ("Evidence counts by type, display formats and estimator comparison", "After both evaluators were scored", POSTHOC),
)


def record(docs):
    streams = docs[INPUTS]["streams"]
    rows = []
    for label, family, prefix in (("Development", "F1", "XPL_DEV_F1"), ("Training, 20 independent panels", "F1", "XPL_TRAIN_P"),
                                  ("F2-trained reference", "F2", "XPL_REF_F2"), ("Main test", "F1", "XPL_TEST_F1"),
                                  ("Structural test", "F2", "XPL_TEST_F2"), ("Structural test", "F2L", "XPL_TEST_F2L")):
        chosen = [v for k, v in streams.items() if (k.startswith(prefix) if prefix.endswith("_P") else k == prefix)]
        rows.append({"set": label, "family": family, "bases": sum(v["bases"] for v in chosen),
                     "prompts": sum(v["rows"] for v in chosen), "streams": len(chosen)})
    facts, machine = docs[FACTS], docs[EXTRACT]["test"]["extraction"]
    if sum(r["prompts"] for r in rows) != facts["distinct_prompts"] or sum(r["bases"] for r in rows) != facts["bases"]:
        raise SystemExit("design table does not sum to the verified totals")
    return {
        "schema": "explorer-record/2", "status": "EXPLORATORY",
        "identity": {"title": lines_of(MANUSCRIPT)[0].removeprefix("# "), "author": "André Ramos",
                     "affiliation": "Undergraduate Researcher, Artificial Intelligence and Data Science, "
                                    "Universidade da Beira Interior, Portugal",
                     "manuscript_status": docs[STATUS]["status_line"],
                     "contribution_statement": re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", docs[STATUS]["contribution_statement"])},
        "design": {"rows": rows, "prompts": facts["distinct_prompts"], "bases": facts["bases"],
                   "panels": docs[READOUTS]["panels"], "training_prompts_per_condition_and_panel": 768,
                   "matched_test_cells": facts["f1_test_cells"],
                   "differing_tokens": {pair: int(next(iter(v))) for pair, v in facts["differing_tokens"].items()},
                   "sources": [INPUTS, FACTS, READOUTS]},
        "model": {"name": machine["model"], "revision": machine["revision"], "parameters": "1.5 billion",
                  "quantised": machine["quantised"], "arithmetic": machine["arithmetic"],
                  "weights_sha256": machine["files"]["model.safetensors"],
                  "read_position": "Last input token, after each recorded layer", "source": EXTRACT},
        "machine": {"computer": "Mac mini, 8 GB memory", "chip": machine["chip"], "python": machine["python"], "torch": machine["torch"], "transformers": machine["transformers"],
                    "numpy": machine["numpy"], "source": EXTRACT},
        "checks": {"planted_signal_accuracy": docs[RESULTS]["planted_accuracy"],
                   "readouts_sha256": docs[PROVENANCE]["readouts_sha256"],
                   "recorded_at_the_time": docs[PROVENANCE]["recorded_at_the_time"],
                   "not_recorded_at_the_time": docs[PROVENANCE]["not_recorded_at_the_time"]},
        "definitions": DEFINITIONS, "limitations": [{"topic": a, "text": b} for a, b in LIMITATIONS],
        "literature": [dict(zip(("work", "identifier", "finding", "relation"), row, strict=True)) for row in LITERATURE_ROWS],
        "timing": [dict(zip(("component", "specified", "status"), row, strict=True)) for row in TIMING],
        "must_not_claim": list(UNSUPPORTED),
    }


def check_provenance(docs):
    """Study A files must be the recorded evidence, and the manuscript must have been built from the same files."""
    recorded = docs[PROVENANCE]["study_a_evidence_sha256"]
    for path, name in ((RESULTS, "full_results.json"), (INPUTS, "full_inputs.json"), (READOUTS, "full_readouts.json")):
        if used[path] != recorded[name]:
            raise SystemExit(f"not the recorded evidence: {path}")
    for path, value in docs[CLAIMS]["sources_sha256"].items():
        if used[path] != value:
            raise SystemExit(f"the manuscript was built from another version of {path}")


def build():
    used.clear()
    docs = {path: load(path) for path in (RESULTS, INPUTS, READOUTS, EXTRACT, FACTS, SEPARATION, LOGIT, SAMPLE, SUMMARY, CONDITIONS_B,
                                          CHECKS, PROVENANCE, CLAIMS, STATUS)}
    if docs[RESULTS]["status"] != "EXPLORATORY":
        raise SystemExit("source status is not exploratory")
    check_provenance(docs)
    parts = {"study_a.json": study_a(docs), "behaviour.json": behaviour(docs), "study_b.json": study_b(docs),
             "record.json": record(docs)}
    for path in DOCUMENTS.values():
        raw(path)
    files = {name: (json.dumps(doc, sort_keys=True, indent=1, ensure_ascii=False, allow_nan=False) + "\n").encode()
             for name, doc in parts.items()}
    manifest = {
        "schema": "explorer-empirical/2", "release_id": "MISSINGLINK-EXPLORATORY-v1.1", "status": "EXPLORATORY",
        "confirmatory": False, "provenance_commit": docs[PROVENANCE]["source"]["commit"],
        "statement": "Results of an exploratory study. A stricter confirmatory study was designed but has not been run, and nothing "
                     "here is a result of it.",
        "studies": {"A": "Training alignment and linear probes", "behaviour": "Yes/No preference of the probed model, post hoc",
                    "B": "Correct answers and valid evidence"},
        "artifacts": {name: {"schema": parts[name]["schema"], "status": parts[name]["status"],
                             "sha256": sha256(data).hexdigest(), "bytes": len(data)} for name, data in files.items()},
        "documents": {name: {"path": path, "sha256": used[path]} for name, path in DOCUMENTS.items()},
        "sources": dict(sorted(used.items())),
    }
    files["manifest.json"] = (json.dumps(manifest, sort_keys=True, indent=1, ensure_ascii=False) + "\n").encode()
    return files


def main():
    files = build()
    pin = sha256(files["manifest.json"]).hexdigest()
    if "--check" in sys.argv:
        from empirical_reader import PINNED_MANIFEST_SHA256
        stale = [name for name, data in files.items() if not (OUT / name).is_file() or (OUT / name).read_bytes() != data]
        extra = {p.name for p in OUT.iterdir()} - set(files)
        if stale or extra or pin != PINNED_MANIFEST_SHA256:
            raise SystemExit(f"FAIL: stale {stale}, unexpected {sorted(extra)}, pin matches {pin == PINNED_MANIFEST_SHA256}")
        print("PASS: the release is reproduced byte for byte and matches the pinned digest")
        return
    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (OUT / name).write_bytes(data)
    if "--pin" in sys.argv:
        reader = EXPLORER / "empirical_reader.py"
        reader.write_text(re.sub(r'(?m)^(PINNED_MANIFEST_SHA256 = )".*"', rf'\g<1>"{pin}"', reader.read_text()))
    print(f"{len(files)} files written to {OUT.relative_to(ROOT)}\nmanifest SHA-256 {pin}")


if __name__ == "__main__":
    main()
