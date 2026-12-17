"""Targeted tests of the experiment code. No model, weights or activations are needed."""

from fractions import Fraction
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import run as xpl  # noqa: E402


@pytest.fixture(scope="module")
def f1():
    return xpl.make_stream("UNIT_F1", ("F1", "A", (16, 8, 8), xpl.LADDER), set())


def brute(det, ind):
    return sum((d > i) + (d == i) / 2 for d in det for i in ind) / 4


def test_measures_match_definition():
    s = np.random.default_rng(0).integers(0, 4, (50, 7, 4)).astype(float)  # many ties
    for b in range(50):
        h, low = s[b, 5], s[b, 0]
        want = brute(h[[0, 3]], low[[1, 2]]) - brute(low[[0, 3]], h[[1, 2]])
        assert xpl.delta8(s, xpl.LADDER, "KE", "K0")[b] == 8 * want
        same = (brute(h[[0, 3]], h[[1, 2]]) + brute(low[[0, 3]], low[[1, 2]])) / 2
        assert xpl.same16(s, xpl.LADDER)[b] == 16 * same


def test_protocol_counterexamples():
    y = np.array([1, 0, 0, 1.0])
    cue = np.zeros((3, 7, 4))
    cue[:, 5] = 1.0                                    # cue-only readout: Delta 1, A_same 1/2
    assert (xpl.delta8(cue, xpl.LADDER, "KE", "K0") == 8).all() and (xpl.same16(cue, xpl.LADDER) == 8).all()
    clean = np.tile(y, (3, 7, 1))                      # determinacy-only readout: Delta 0, A_same 1
    assert (xpl.delta8(clean, xpl.LADDER, "KE", "K0") == 0).all() and (xpl.same16(clean, xpl.LADDER) == 16).all()
    pad = np.zeros((3, 7, 4))
    pad[:, 0] = -1.0                                   # pad detector moves only the compound contrast
    assert (xpl.delta8(pad, xpl.LADDER, "KE", "K0") == 8).all() and (xpl.delta8(pad, xpl.LADDER, "KE", "KR") == 0).all()


def test_arms_are_paired_and_balanced(f1):
    alloc = xpl.assignment("UNIT_F1", f1)
    for arm in xpl.ARMS:
        rows = [f1[i] for i in xpl.arm_rows(arm, f1, alloc)]
        assert len(rows) == 128 and sum(r["label"] for r in rows) == 64
        ke = [sum(r["cell"].startswith("KE") for r in rows if r["label"] == y) for y in (1, 0)]
        assert ke == {"aligned": [64, 0], "decorrelated": [32, 32], "reversed": [0, 64], "partial": [48, 16]}[arm]
        assert {r["base_id"] for r in rows} == set(alloc)


def test_training_and_test_streams_use_different_names():
    assert all(b % 4 == 0 for p in xpl.PROFILES.values() for n, s in p.items() if "_TEST_" not in n for b in s[2])
    for p in xpl.PROFILES.values():
        assert {s[1] for n, s in p.items() if "_TEST_" in n} == {"B"} and {s[1] for n, s in p.items() if "_TEST_" not in n} == {"A"}


def test_dev_split_and_leakage_checks(f1):
    fit, val = xpl.dev_parts(f1)
    assert len(fit) == 24 and len(val) == 8 and not fit & val
    with pytest.raises(SystemExit):                    # the same bases on both sides
        xpl.check_leakage({"A_TRAIN_P0": f1, "A_TEST_F1": [{**r, "base_id": "x" + r["base_id"]} for r in f1]})
    other = xpl.make_stream("UNIT_B", ("F1", "A", (4, 4, 4), xpl.TWO), {r["norm_key"] for r in f1})
    with pytest.raises(SystemExit, match="noun"):
        xpl.check_leakage({"A_TRAIN_P0": f1, "A_TEST_F1": other})


def test_parser_catches_wrong_text(f1):
    xpl.check_parse(f1[0])
    with pytest.raises(SystemExit):
        xpl.check_parse({**f1[0], "prompt": f1[1]["prompt"]})


def test_batches_hold_one_length():
    rows = [{"base_id": b, "cell": f"{lv}-{s}", "ids": [0] * n} for b, n in (("a", 5), ("b", 5), ("c", 6))
            for lv in xpl.TWO for s in xpl.SQ]
    for size in (4, 8, 16):
        got = xpl.batches(rows, size)
        assert sorted(i for b in got for i in b) == list(range(24)) and max(map(len, got)) <= size
        assert all(len({len(rows[i]["ids"]) for i in b}) == 1 for b in got)


def test_refusals(tmp_path, monkeypatch):
    with pytest.raises(SystemExit, match="REFUSED"):   # test activations before the readouts are frozen
        xpl.extract("smoke", tmp_path, "test", 4)
    with pytest.raises(SystemExit, match="REFUSED"):   # 10 GB floor
        xpl.disk_guard(10**15)


def test_probe_recovers_planted_signal_and_bound_is_sane():
    rng = np.random.default_rng(1)
    x, y = rng.normal(size=(200, 20)).astype(np.float32), np.tile([0, 1], 100)
    x[:, 0] += 4 * y
    assert ((xpl.apply_probe(xpl.fit_probe(x, y, 1.0), x) > 0) == (y == 1)).mean() > 0.95
    b = xpl.betting([Fraction(9, 10)] * 100, Fraction(1, 2))
    assert 0.5 < b["lower97.5"] < 0.9 <= b["upper97.5"]


def test_generated_prompts_are_the_published_ones():
    """Seeded generation reproduces prompts of the test set word for word, here for one base."""
    import json
    records = (Path(__file__).resolve().parents[1] / "results/study_b/prompts.jsonl").read_text().splitlines()
    published = {r["cell"]: r["prompt"] for r in map(json.loads, records) if r["base"] == "XPL_TEST_F1-00063"}
    rows = xpl.make_stream("XPL_TEST_F1", ("F1", "B", (64, 0, 0), xpl.LADDER), set())
    made = {r["cell"]: r["prompt"] for r in rows if r["base_id"].endswith("00063")}
    assert len(published) >= 8 and all(made[cell] == prompt for cell, prompt in published.items())
