"""Every exploratory page with verified evidence, with refused evidence, and its labels."""
import ast
from pathlib import Path
import re

import pytest
from streamlit.testing.v1 import AppTest

from empirical_reader import Release, load_release

HERE = Path(__file__).resolve().parents[1]
PAGES = ("overview", "problem_laboratory", "alignment", "matched_laboratory", "layers", "structure", "controls", "behaviour",
         "verification", "record", "limitations")
WITH_CHARTS = {"overview", "alignment", "matched_laboratory", "layers", "structure", "controls", "behaviour", "verification"}


def render(name, release):
    import inspect as signature
    import streamlit as st
    from views import findings, lab, semantic

    def blank():
        st.write("")

    pages = {key: st.Page(blank, title=key, url_path=key) for key in
             ("overview", "problems", "alignment", "matched", "layer", "structure", "controls", "behaviour", "verification",
              "reproducibility", "limitations", "prompt", "arithmetic")}
    st.navigation(list(pages.values()), position="hidden")
    view = next(getattr(m, name) for m in (findings, lab, semantic) if hasattr(m, name))
    view(release, pages) if len(signature.signature(view).parameters) == 2 else view(release)


def run(name, release=None):
    app = AppTest.from_function(render, args=(name, release or load_release()), default_timeout=20).run()
    assert not app.exception, app.exception
    return app


def text(app):
    parts = [e.proto.body for e in app.get("html")]
    for kind in ("title", "subheader", "markdown", "caption"):
        parts += [e.value for e in getattr(app, kind)]
    return " ".join(parts)


@pytest.mark.parametrize("name", PAGES)
def test_page_renders_verified_evidence(name):
    app = run(name)
    assert "UNAVAILABLE" not in text(app)
    assert bool(app.get("plotly_chart")) == (name in WITH_CHARTS)


@pytest.mark.parametrize("name", PAGES)
def test_refused_evidence_shows_no_value(name):
    app = run(name, Release("UNAVAILABLE", "Evidence digest mismatch"))
    shown = text(app)
    assert "UNAVAILABLE" in shown and "Evidence digest mismatch" in shown
    assert not app.get("plotly_chart") and not app.dataframe and not app.get("download_button")
    assert not re.search(r"\d[.,]\d{2}|\b\d+ %", re.sub(r"Qwen\S+", "", shown))


@pytest.mark.parametrize("name", sorted(WITH_CHARTS - {"behaviour"}))
def test_exploratory_label(name):
    assert "EXPLORATORY" in text(run(name))


def test_post_hoc_label():
    shown = text(run("behaviour"))
    assert "POST HOC" in shown and "Specified after results were known" in shown


def test_overview_answers_the_five_questions():
    shown = text(run("overview"))
    for part in ("Can a probe follow a cue", "most of the target discrimination remained", "The experiment", "Why it matters", "How to check it",
                 "0.679", "0.698", "0.513", "Klein (2026)", "Not peer reviewed"):
        assert part in shown, part


def test_alignment_compares_chosen_conditions():
    app = run("alignment")
    assert "0.642" in text(app) and "1.006" in text(app)
    condition = next(r for r in app.radio if r.label == "Condition")
    condition.set_value("balanced").run()
    assert not app.exception and "0.698" in text(app)


@pytest.mark.parametrize("pair", ("KE/K0", "KE/KW", "KE/KR", "KQ/K0"))
def test_matched_edits_keep_the_answer(pair):
    app = run("matched_laboratory")
    next(r for r in app.radio if r.label == "Edit").set_value(pair).run()
    assert not app.exception
    rows = app.dataframe[0].value.set_index("Property")
    assert list(rows.loc["Correct answer"])[0] == list(rows.loc["Correct answer"])[1]
    assert "<mark" in text(app)


def test_problem_laboratory_separates_determinate_and_indeterminate():
    app = run("problem_laboratory")
    assert "DETERMINATE" in text(app)
    next(r for r in app.radio if r.label == "Question").set_value(False).run()
    assert not app.exception and "INDETERMINATE" in text(app)


def test_q153_can_be_tested_by_hand():
    app = run("verification")
    assert "INCOMPLETE" in text(app) and "−$7" in text(app)
    app.toggle[0].set_value(True).run()
    assert "INVALID" in text(app)
    next(s for s in app.slider if "helmet" in s.label).set_value(29).run()
    assert "Every price is positive. Any helmet price from $29 upwards works" in text(app)


def test_q256_shows_the_invented_citation():
    app = run("verification")
    next(r for r in app.radio if r.label == "Case").set_value("Q256").run()
    shown = text(app)
    assert not app.exception and "rake" in shown and "the citation fails separately" in shown


def test_study_b_conditions_are_disclosed():
    shown = text(run("verification"))
    for part in ("designed the study", "32 in original wording", "192 as equations", "not a comparison of models",
                 "checked by exact arithmetic", "not an independent validator"):
        assert part in shown, part


def test_author_credit_and_verification_are_stated_precisely():
    shown = text(run("limitations"))
    assert "not peer reviewed" in shown.lower() and "does not imply sponsorship" in shown
    assert "André Ramos is the author of this study" in shown and "substantial use of AI systems" in shown
    assert "independently implemented parser" in shown and "not a systematic human audit" in shown
    assert "pending" not in shown


def test_teaching_and_empirical_pages_use_separate_data():
    """Teaching code never imports the release, and result pages never import the teaching cells."""
    def imports(path):
        tree = ast.parse((HERE / path).read_text())
        return {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | \
               {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}

    for path in ("views/methods.py", "teaching.py"):
        assert not imports(path) & {"empirical_reader", "views.findings", "views.lab", "views.semantic"}, path
    for path in ("views/findings.py", "views/semantic.py", "empirical_reader.py"):
        assert "teaching" not in imports(path), path


def test_views_hold_no_typed_results():
    """A result written into the code could drift from the evidence. Three-decimal literals are the tell."""
    for path in ("views/findings.py", "views/lab.py", "views/semantic.py", "charts.py"):
        strings = [n.value for n in ast.walk(ast.parse((HERE / path).read_text())) if isinstance(n, ast.Constant) and isinstance(n.value, (str, float))]
        assert not [s for s in strings if re.search(r"\b[01]\.\d{3}\b", str(s))], path


def test_no_network_or_model_code():
    for path in ("app.py", "empirical_reader.py", "problems.py", "charts.py", "views/findings.py", "views/lab.py", "views/semantic.py"):
        source = (HERE / path).read_text()
        assert not re.search(r"^\s*(?:import|from) (requests|httpx|urllib|socket|subprocess|torch|transformers|anthropic|openai)\b",
                             source, re.MULTILINE), path
        assert "http://" not in source and "https://" not in source, path


def test_bounded_wording():
    """Sentences that overstated the result must not return, and bounds that assume independent problems stay out."""
    shown = " ".join(text(run(name)) for name in PAGES)
    assert "Same-level ranking fell close to chance at 100% agreement." in shown
    assert "Weak same-level ranking on the two harder families." in shown
    for phrase in ("stops tracking", "did not transfer", "are separable", "almost gone", "upper 95", "Upper bound", "Judge", "judge_"):
        assert phrase not in shown, phrase


def test_evaluators_have_neutral_names_outside_their_conditions():
    for name in set(PAGES) - {"verification"}:
        assert not re.search(r"Claude|Opus|GPT|Codex", text(run(name))), name
