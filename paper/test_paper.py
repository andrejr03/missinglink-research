"""Checks of the manuscript: numbers, headline values, anchors, references, figures, wording and PDF."""

from hashlib import sha256
import json
from pathlib import Path
import re
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build  # noqa: E402
import figures  # noqa: E402

ROOT = build.ROOT
TEXT = (ROOT / build.TARGET).read_text()
TEMPLATE = (HERE / "manuscript.template.md").read_text()


def test_text_and_claims_come_from_the_result_files():
    assert build.render() == TEXT
    assert build.index() == (HERE / "claims.json").read_text()


def test_headline_table():
    rows = {m[1]: [c.strip() for c in m[0].split("|")[2:5]] for m in re.finditer(r"\| (50|75|100) %, \w+ \|.*\|", TEXT.split('id="tab-headline"')[1].split("That training")[0])}
    assert rows == {"50": ["−0.006", "Reference", "0.698 (0.687, 0.710)"], "75": ["0.637", "0.642 (0.615, 0.671)", "0.679 (0.669, 0.690)"],
                    "100": ["1.000", "1.006 (0.979, 1.032)", "0.513 (0.503, 0.523)"]}


@pytest.mark.parametrize("section", ("## Abstract", "## 5. Results", "### 6.2 Results", "## 9. Conclusion"))
def test_typed_numbers_in_results_are_design_constants(section):
    part = TEMPLATE.split(section)[1].split("\n## ")[0]
    typed = set(re.findall(r"\d+\.\d+", re.sub(r"\{\{.+?\}\}|Qwen2\.5-1\.5B|\]\([^)]*\)|#+ \d\.\d", "", part)))
    assert typed <= {"0.5", "5.5", "6.2", "0.001"}, typed


def test_typed_probability_matches_the_record():
    rows = [json.loads(x) for x in (ROOT / "results/study_b/evaluator_records/evaluator_b.jsonl").read_text().splitlines()]
    assert {r["p_yes"] for r in rows if r["answer"] == "NO"} == {0.001}


def test_data_table_matches_the_inputs():
    streams = json.loads((ROOT / "results/study_a/inputs.json").read_text())["streams"]
    assert sum(s["bases"] for s in streams.values()) == 5952 and sum(s["rows"] for s in streams.values()) == 59136
    assert sum(s["rows"] for n, s in streams.items() if "TRAIN" in n) == 30720 and streams["XPL_TEST_F1"]["rows"] == 16128


def test_anchors_and_references():
    anchors, links = re.findall(r'<a id="([^"]+)">', TEXT), set(re.findall(r"\]\(#([^)]+)\)", TEXT))
    assert len(anchors) == len(set(anchors)) and links <= set(anchors)
    assert {a for a in anchors if a.startswith("ref-")} <= links and {a for a in anchors if a.startswith("fig-")} <= links and len([a for a in anchors if a.startswith("ref-")]) == 16


def test_figures_match_their_source(tmp_path, monkeypatch):
    kept = {f.name: f.read_bytes() for f in figures.OUT.glob("*.svg")}
    monkeypatch.setattr(figures, "OUT", tmp_path)
    figures.main()
    assert {f.name: f.read_bytes() for f in tmp_path.glob("*.svg")} == kept and len(kept) == 8
    assert all(f"figures/v1.1/{name}" in TEXT for name in kept)


def test_evaluator_conditions_are_stated_where_first_described():
    section = TEXT.split("### 6.1 Design")[1].split("### 6.2")[0]
    assert "read 32 verbatim, 32 with the repeated introduction shortened and 192 with the price statements rewritten as equations" in section
    assert "upper bound" not in TEXT and not re.search(r"saw only|Judge|5\.6 %|8\.8 %|22 %", TEXT)


def test_status_is_consistent():
    s = build.STATUS
    assert s["status_line"] in TEXT and s["contribution_statement"] in TEXT and "ot peer reviewed" in s["status_line"]
    assert s["pdf_author"] == "André Ramos" and not re.search(r"pending|intended (human )?author|draft:", TEXT + json.dumps(s), re.I)


def test_limitations_state_what_was_and_was_not_verified():
    part = TEXT.split("## 8. Limitations")[1].split("## 9.")[0]
    assert "verified by exact solvers and an independently implemented parser" in part and "No systematic human audit of the prompts" in part
    assert "does not intervene on the model's internal activations" in part


def test_pdf_is_complete():
    data = (ROOT / build.PDF).read_bytes()
    assert data.startswith(b"%PDF") and data.rstrip().endswith(b"%%EOF") and len(sha256(data).hexdigest()) == 64
    assert build.STATUS["pdf_author"].encode("utf-16-be").hex().upper().encode() in data
