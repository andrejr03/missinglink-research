"""The replay reproduces the expected output, refuses altered input, and forms its values from the scores, not from the published file."""

import gzip
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def run(root, script):
    return subprocess.run([sys.executable, "-I", str(root / "replay" / script)], capture_output=True, text=True)


@pytest.fixture
def copy(tmp_path):
    shutil.copytree(HERE, tmp_path / "replay", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(ROOT / "results", tmp_path / "results")
    return tmp_path


def test_clean_copy_gives_the_expected_output(copy):
    a, b = run(copy, "replay.py"), run(copy, "study_b.py")
    assert a.returncode == b.returncode == 0, a.stderr + b.stderr
    assert f"$ python3 replay/replay.py\n{a.stdout}\n$ python3 replay/study_b.py\n{b.stdout}" == (HERE / "EXPECTED_OUTPUT.txt").read_text()


@pytest.mark.parametrize("name,script", (
    ("replay/data/F1_probe_scores.f32.gz", "replay.py"), ("replay/data/manifest.json", "replay.py"), ("results/study_a/results.json", "replay.py"),
    ("results/study_b/evaluator_records/evaluator_b.jsonl", "study_b.py"), ("results/study_b/prompts.jsonl", "study_b.py")))
def test_altered_input_is_refused(copy, name, script):
    data = bytearray((copy / name).read_bytes())
    data[len(data) // 2] ^= 1
    (copy / name).write_bytes(data)
    got = run(copy, script)
    assert got.returncode != 0 and "STOP" in got.stderr and "0.698" not in got.stdout


def test_values_come_from_the_scores(copy):
    """With re-bound digests, changed scores change the output: nothing is copied from the published file."""
    from hashlib import sha256
    path, code, listing = copy / "replay/data/F1_probe_scores.f32.gz", copy / "replay/replay.py", copy / "replay/data/manifest.json"
    raw = gzip.decompress(path.read_bytes())
    path.write_bytes(gzip.compress(bytes(len(raw)), mtime=0))            # every score equal: all pairs tie
    old = sha256(listing.read_bytes()).hexdigest()
    m = json.loads(listing.read_text())
    m["families"]["F1"]["files"]["probe"]["sha256"] = sha256(path.read_bytes()).hexdigest()
    listing.write_text(json.dumps(m))
    code.write_text(code.read_text().replace(old, sha256(listing.read_bytes()).hexdigest()))
    got = run(copy, "replay.py")
    assert got.returncode == 1 and "FAIL" in got.stdout and "0.698" not in got.stdout
