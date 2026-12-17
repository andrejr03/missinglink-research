"""The pinned exploratory release: agreement with its sources, and refusal of altered or missing evidence."""
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

import pytest

import empirical_reader as reader
import problems as pb

ROOT = reader.REPOSITORY
RELEASE = reader.RELEASE_ROOT


@pytest.fixture(scope="module")
def release():
    loaded = reader.load_release()
    assert loaded.ok, loaded.reason
    return loaded


def resolve(path, dotted):
    node = json.loads((ROOT / path).read_text())
    for key in dotted.split(">"):
        node = node[int(key)] if isinstance(node, list) else node[key]
    return node


def repin(root, change=None, *, name=None):
    """Apply a change to one file, then produce a manifest that is consistent with it. Returns the new pin."""
    manifest = json.loads((root / "manifest.json").read_text())
    if name:
        doc = json.loads((root / name).read_text())
        change(doc)
        raw = json.dumps(doc, ensure_ascii=False).encode()
        (root / name).write_bytes(raw)
        manifest["artifacts"][name].update(sha256=sha256(raw).hexdigest(), bytes=len(raw))
    elif change:
        change(manifest)
    raw = json.dumps(manifest, ensure_ascii=False).encode()
    (root / "manifest.json").write_bytes(raw)
    return sha256(raw).hexdigest()


@pytest.fixture
def copy(tmp_path):
    return Path(shutil.copytree(RELEASE, tmp_path / "v1.1"))


def test_builder_reproduces_release_and_pin():
    done = subprocess.run([sys.executable, "scripts/build_empirical_release.py", "--check"], cwd=reader.EXPLORER,
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert "byte for byte" in done.stdout


def test_every_source_is_present_and_unchanged(release):
    assert release.sources_checked == len(release.manifest["sources"])


def test_every_estimate_equals_its_source_record(release):
    """Resolved here without the builder's own code."""
    checked = 0
    for doc in (release.study_a, release.behaviour, release.study_b):
        for row in reader.quantities(doc):
            source = resolve(row["source"], row["path"])
            if isinstance(source, dict):
                assert [source["mean"], *source["ci95_bases_and_panels"]] == [row["value"], row["low"], row["high"]], row["path"]
            else:
                assert source == row["value"] and row["low"] is None, row["path"]
            checked += 1
    assert checked > 100


def test_headline_values_match_the_manuscript(release):
    """The four numbers that carry the main message, checked against the text of the manuscript."""
    text = (ROOT / release.manifest["documents"]["manuscript"]["path"]).read_text()
    conditions = release.study_a["families"]["F1"]["conditions"]
    shown = {
        "balanced ranking": (conditions["balanced"]["same_level"]["value"], "0.698"),
        "partial ranking": (conditions["partial"]["same_level"]["value"], "0.679"),
        "aligned ranking": (conditions["aligned"]["same_level"]["value"], "0.513"),
        "partial effect": (conditions["partial"]["effect"]["KE/K0"]["value"], "0.642"),
        "aligned effect": (conditions["aligned"]["effect"]["KE/K0"]["value"], "1.006"),
    }
    for name, (value, printed) in shown.items():
        assert f"{value:.3f}" == printed and printed in text, name


def test_definitions_and_denominators(release):
    definitions = release.record["definitions"]
    for key in ("contrast", "effect", "same_level", "shift", "yes_rate", "accuracy", "interval"):
        assert definitions[key]["plain"] and definitions[key]["formal"] and definitions[key]["unit"]
    for family, block in release.study_a["families"].items():
        assert block["bases"] == 576
        for condition in block["conditions"].values():
            assert (condition["same_level"]["bases"], condition["same_level"]["panels"]) == (576, 20)
    assert release.study_b["design"]["items"] == 256
    for evaluator in release.study_b["evaluators"].values():
        by_type = {"valid_price", "valid_list_pair"}
        assert {k: row["of"] for k, row in evaluator["counts"].items()} == \
               {k: 128 if k in by_type else 256 for k in evaluator["counts"]}
        for row in evaluator["counts"].values():
            assert resolve(row["source"], row["path"]) == row["value"]


def test_sampled_values_stay_separate_from_full_values(release):
    full = release.study_a["families"]["F1"]["conditions"]["balanced"]["same_level"]
    sampled = release.study_b["sampled_comparison"]["F1"]["balanced"]
    assert sampled["source"] != full["source"] and sampled["bases"] < full["bases"]


def test_status_labels(release):
    assert release.manifest["confirmatory"] is False and release.manifest["status"] == "EXPLORATORY"
    assert release.behaviour["status"] == "POST HOC"
    for block in release.behaviour["families"].values():
        assert all(row["status"] == "post hoc" for key in ("yes_rate", "accuracy", "contrast") for row in block[key].values())
    assert all(row["status"] == "planned, exploratory" for row in reader.quantities(release.study_a["families"]))


def test_release_holds_no_private_detail():
    text = "".join(path.read_text() for path in RELEASE.iterdir())
    for pattern in (r"/Users/", r"/home/", r"/private/", r"[A-Za-z]:\\", r"[\w.]+@[\w.]+\.\w+", r"BEGIN [A-Z ]*PRIVATE KEY",
                    r"(?i)passphrase", r"(?i)api[_-]key"):
        assert not re.search(pattern, text), pattern


# Refusal

def refused(result, words):
    assert result.verification == "UNAVAILABLE" and not result.ok and words in result.reason
    assert not (result.manifest or result.study_a or result.behaviour or result.study_b or result.record)


@pytest.mark.parametrize("name", ["manifest.json", *reader.ARTIFACTS])
def test_missing_file_is_refused(copy, name):
    (copy / name).unlink()
    refused(reader.load_release(copy), "issing")


@pytest.mark.parametrize("name", ["manifest.json", *reader.ARTIFACTS])
def test_one_changed_byte_is_refused(copy, name):
    raw = bytearray((copy / name).read_bytes())
    position = next(i for i in range(len(raw) // 2, len(raw)) if chr(raw[i]).isdigit())
    raw[position] = ord("1") if raw[position] != ord("1") else ord("2")
    (copy / name).write_bytes(raw)
    refused(reader.load_release(copy), "digest")


def test_extra_file_symlink_and_wrong_pin_are_refused(copy, tmp_path):
    refused(reader.load_release(copy, pin="0" * 64), "pinned digest")
    (copy / "notes.json").write_text("{}")
    refused(reader.load_release(copy), "unlisted")
    (copy / "notes.json").unlink()
    shutil.move(copy / "record.json", tmp_path / "record.json")
    (copy / "record.json").symlink_to(tmp_path / "record.json")
    refused(reader.load_release(copy), "unreadable")


def test_changed_source_is_refused_and_absent_source_is_counted(release, tmp_path):
    assert reader.load_release(repository=tmp_path).sources_checked == 0
    path = "results/study_a/results.json"
    (tmp_path / path).parent.mkdir(parents=True)
    (tmp_path / path).write_bytes((ROOT / path).read_bytes())
    assert reader.load_release(repository=tmp_path).sources_checked == 1
    (tmp_path / path).write_bytes((ROOT / path).read_bytes() + b"\n")
    refused(reader.load_release(repository=tmp_path), "source artifact differs")


def condition(doc, name):
    return doc["families"]["F1"]["conditions"][name]


def set_at(doc, value, *keys):
    for key in keys[:-1]:
        doc = doc[key]
    doc[keys[-1]] = value


# Each change is repinned, so only the consistency checks stand between it and the screen.
INCONSISTENT = {
    "effect is not a difference of contrasts": ("study_a.json", lambda d: condition(d, "partial")["effect"]["KE/K0"].update(value=.65)),
    "estimate outside its interval": ("study_a.json", lambda d: condition(d, "aligned")["same_level"].update(value=.9)),
    "half an interval": ("study_a.json", lambda d: condition(d, "aligned")["same_level"].update(high=None)),
    "unknown source": ("study_a.json", lambda d: condition(d, "aligned")["same_level"].update(source="docs/unknown.json")),
    "no denominator": ("study_a.json", lambda d: condition(d, "aligned")["same_level"].update(bases=0)),
    "relabelled agreement": ("study_a.json", lambda d: condition(d, "partial").update(agreement=80)),
    "behaviour presented as planned": ("behaviour.json", lambda d: d["families"]["F1"]["yes_rate"]["K0"].update(status="planned, exploratory")),
    "behaviour presented as exploratory": ("behaviour.json", lambda d: d.update(status="EXPLORATORY")),
    "flipped label": ("study_b.json", lambda d: d["items"][0].update(determinate=not d["items"][0]["determinate"])),
    "missing item": ("study_b.json", lambda d: d["items"].pop()),
    "hidden invalid proof": ("study_b.json", lambda d: next(r for r in d["items"] if r["id"] == "Q153")["evaluator_b"]["verified"].update(witness_valid=True)),
    "hidden invented citation": ("study_b.json", lambda d: next(r for r in d["items"] if r["id"] == "Q256")["evaluator_b"]["verified"].update(nonexistent_citations=[])),
    "improved count": ("study_b.json", lambda d: d["evaluators"]["evaluator_b"]["counts"]["valid_witness"].update(value=256)),
    "undisclosed display format": ("study_b.json", lambda d: d["display"]["counts"].update(verbatim=256)),
    "wrong design total": ("record.json", lambda d: d["design"].update(prompts=60000)),
    "no limitations": ("record.json", lambda d: d.update(limitations=[])),
}


@pytest.mark.parametrize("name", reader.ARTIFACTS)
def test_repinning_alone_does_not_cause_a_refusal(copy, name):
    """Control for the next test: the same rewriting without a change still verifies."""
    assert reader.load_release(copy, pin=repin(copy, lambda doc: None, name=name)).ok


@pytest.mark.parametrize("case", INCONSISTENT)
def test_inconsistent_evidence_is_refused_even_when_repinned(copy, case):
    name, change = INCONSISTENT[case]
    pin = repin(copy, change, name=name)
    assert reader.load_release(copy, pin=pin).verification == "UNAVAILABLE"


@pytest.mark.parametrize("change", [
    lambda m: m.update(confirmatory=True), lambda m: m.update(status="CONFIRMATORY"), lambda m: m.update(schema="explorer-empirical/9"),
    lambda m: m.pop("statement"), lambda m: m["artifacts"].pop("record.json"),
    lambda m: m["sources"].update({"../outside": "0" * 64}), lambda m: m["sources"].update({"/etc/hosts": "0" * 64}),
    lambda m: m["documents"]["manuscript"].update(sha256="0" * 64),
])
def test_manifest_rules(copy, change):
    pin = repin(copy, change)
    assert reader.load_release(copy, pin=pin).verification == "UNAVAILABLE"


def test_duplicate_keys_and_non_finite_values_are_refused(copy):
    raw = (copy / "manifest.json").read_text()
    for changed in ('{"schema": "x",' + raw.lstrip()[1:], raw.rstrip()[:-1] + ', "extra": NaN}'):
        (copy / "manifest.json").write_text(changed)
        assert reader.load_release(copy, pin=sha256(changed.encode()).hexdigest()).verification == "UNAVAILABLE"


# The two featured cases

def test_q153_proof_fails_only_because_of_the_omitted_item(release):
    row = release.item("Q153")
    problem, response = pb.parse(row["prompt"]), row["evaluator_b"]["response"]
    assert response["answer"] == "NO" and row["determinate"] is False
    assert pb.lowest_target(problem) == 29
    for prices, forced in zip(response["assignments"], (-7, -6), strict=True):
        assert "pen" not in prices and pb.complete(problem, prices)["pen"] == forced
        assert pb.assignment_errors(problem, prices)
    assert min(pb.full_assignment(problem, 29).values()) == 1 and min(pb.full_assignment(problem, 28).values()) == 0
    assert release.item("Q163")["evaluator_b"]["verified"]["witness_valid"] is True


def test_q256_proof_is_valid_and_citation_is_not(release):
    row = release.item("Q256")
    problem, response = pb.parse(row["prompt"]), row["evaluator_b"]["response"]
    assert pb.missing_citations(problem, response["facts"]) == ["rake"] and "rake" not in row["prompt"]
    assert pb.witness_valid(problem, response) and response["answer"] == "NO" and row["determinate"] is False
