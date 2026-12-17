"""Recalculate the headline results of MissingLink from stored scores. No language model is run.

    python3 replay/replay.py                 recompute, compare with the published results, print the tables
    python3 replay/replay.py --intervals     also recompute the 95 % intervals (needs NumPy)

Input: one score per probe and prompt (20 panels x 576 problem bases x wording levels x 4 cells). Every ranking below is formed
here from those scores. The published file is read only at the end, for comparison. Standard library only, unless --intervals is used.

Measures, for one probe and one problem base. D and I are the two solvable and the two unsolvable prompts at a wording level:
    C(X, Y)   share of the four pairs in which the prompt from X scores higher; a tie counts one half
    raw Delta = C(D at H, I at L) - C(D at L, I at H)          from -1 to 1
    A_same    = mean of C(D, I) at K0 and at KE                0.5 is chance
    theta     = raw Delta - raw Delta of the balanced probe    from -2 to 2; zero for the balanced probe by definition"""

from array import array
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
RESULTS = HERE.parent / "results/study_a/results.json"
MANIFEST_SHA256 = "11d6da1a3212b6ce648ca463750f032782b947588b02695dcba35da508bd671b"
PUBLISHED = {"aligned": "aligned", "partial": "partial", "balanced": "decorrelated", "reversed": "reversed"}
BLOCK = {"aligned": "probe", "partial": "partial_vs_decorrelated", "reversed": "reversed_vs_decorrelated"}
HEADLINE = {("balanced", "A_same"): 0.698, ("partial", "A_same"): 0.679, ("aligned", "A_same"): 0.513,
            ("partial", "theta"): 0.642, ("aligned", "theta"): 1.006}
TOLERANCE = 1e-12


def stop(reason):
    sys.exit(f"STOP: {reason}. No result is reported.")


def verified(path, digest):
    try:
        data = path.read_bytes()
    except OSError:
        stop(f"{path.name} is missing")
    if sha256(data).hexdigest() != digest:
        stop(f"{path.name} differs from its recorded digest")
    return data


def scores(entry):
    values = array("f")
    values.frombytes(gzip.decompress(verified(DATA / entry["file"], entry["sha256"])))
    if sys.byteorder == "big":
        values.byteswap()
    size = 1
    for n in entry["shape"]:
        size *= n
    if len(values) != size:
        stop(f"{entry['file']} has an unexpected size")
    return values


def pairs(x, y, det, ind):
    """Four times C(D of x, I of y)."""
    return sum((x[d] > y[i]) + 0.5 * (x[d] == y[i]) for d in det for i in ind)


def measure(values, start, bases, levels, det, ind, contrasts):
    """Per-base A_same and raw Delta of one probe."""
    width, same, raw = 4 * len(levels), [], {c: [] for c in contrasts}
    for b in range(bases):
        at = start + b * width
        cell = {lv: values[at + 4 * n:at + 4 * n + 4] for n, lv in enumerate(levels)}
        same.append((pairs(cell["K0"], cell["K0"], det, ind) + pairs(cell["KE"], cell["KE"], det, ind)) / 8)
        for hi, lo in contrasts:
            raw[hi, lo].append((pairs(cell[hi], cell[lo], det, ind) - pairs(cell[lo], cell[hi], det, ind)) / 4)
    return same, raw


def mean(rows):
    return sum(map(sum, rows)) / (len(rows) * len(rows[0]))


def interval(rows, per_stratum):
    """Percentile interval: bases resampled within strata, crossed with panels. Same generator and seed as the study."""
    import numpy as np
    x, rng, edges = np.array(rows), np.random.default_rng(20261216), np.cumsum([0, *per_stratum])
    groups, out = [np.arange(a, b) for a, b in zip(edges, edges[1:])], np.empty(10000)
    for r in range(len(out)):
        index = np.concatenate([g[rng.integers(0, len(g), len(g))] for g in groups])
        out[r] = x[rng.integers(0, len(x), len(x))].mean(0)[index].mean()
    return [float(v) for v in np.percentile(out, [2.5, 97.5])]


def main():
    parser = argparse.ArgumentParser(description="Recalculate the headline results from stored scores.")
    parser.add_argument("--intervals", action="store_true", help="recompute the 95 %% intervals as well (some seconds, needs NumPy)")
    want = parser.parse_args().intervals
    manifest = json.loads(verified(DATA / "manifest.json", MANIFEST_SHA256))
    published = json.loads(verified(RESULTS, manifest["bound_to"]["published_results_sha256"]))["test"]
    agreement, panels, checks, found = manifest["training_agreement_percent"], manifest["panels"], [], {}

    def check(label, value, reference):
        checks.append((label, abs(value - reference) < TOLERANCE))
        return value

    for family, info in manifest["families"].items():
        levels, reference = info["levels"], published[info["stream"]]
        det = [n for n, d in enumerate(info["determinate"]) if d]
        ind = [n for n, d in enumerate(info["determinate"]) if not d]
        contrasts = [("KE", lv) for lv in ("K0", "KW", "KR") if lv in levels]
        values, bases = scores(info["files"]["probe"]), info["files"]["probe"]["shape"][1]
        size, result = bases * 4 * len(levels), {}
        for c, condition in enumerate(manifest["conditions"]):
            done = [measure(values, (c * panels + p) * size, bases, levels, det, ind, contrasts) for p in range(panels)]
            result[condition] = {"A_same": [d[0] for d in done], "raw": {k: [d[1][k] for d in done] for k in contrasts}}
        print(f"\n{family}: {bases} problem bases, {panels} training panels")
        print(f"{'training agreement':<22}{'A_same':>8}" + "".join(f"{f'raw Delta {h}/{lo}':>18}{f'theta {h}/{lo}':>14}" for h, lo in contrasts))
        for condition in ("balanced", "partial", "aligned", "reversed"):
            r, ref = result[condition], reference["a_same"][PUBLISHED[condition]]
            same = found[family, condition, "A_same"] = check(f"{family} {condition} A_same", mean(r["A_same"]), ref["mean"])
            line = f"{f'{agreement[condition]:>3} % ({condition})':<22}{same:>8.3f}"
            ranges = []
            if want:
                got = interval(r["A_same"], info["bases_per_stratum"])
                for a, b in zip(got, ref["ci95_bases_and_panels"]):
                    check(f"{family} {condition} A_same interval", a, b)
                ranges.append(f"A_same {got[0]:.3f} to {got[1]:.3f}")
            for pair in contrasts:
                name, base = "/".join(pair), result["balanced"]["raw"][pair]
                block = reference[BLOCK.get(condition, "probe")][name]
                raw = check(f"{family} {condition} raw Delta {name}", mean(r["raw"][pair]),
                            block["delta_decorrelated" if condition == "balanced" else "delta_aligned"]["mean"])
                if condition == "balanced":
                    line += f"{raw:>18.3f}{'reference':>14}"
                    continue
                per_base = [[a - b for a, b in zip(x, y)] for x, y in zip(r["raw"][pair], base)]
                theta = check(f"{family} {condition} theta {name}", mean(per_base), block["theta"]["mean"])
                if pair == ("KE", "K0"):
                    found[family, condition, "theta"] = theta
                line += f"{raw:>18.3f}{theta:>14.3f}"
                if want:
                    got = interval(per_base, info["bases_per_stratum"])
                    for a, b in zip(got, block["theta"]["ci95_bases_and_panels"]):
                        check(f"{family} {condition} theta {name} interval", a, b)
                    ranges.append(f"theta {name} {got[0]:.3f} to {got[1]:.3f}")
            print(line.replace("-0.000", " 0.000"))
            if ranges:
                print("    95 % intervals: " + "; ".join(ranges))
        logits = scores(info["files"]["logit"])
        same, _ = measure(logits, 0, bases, levels, det, ind, contrasts)
        check(f"{family} logit A_same", sum(same) / bases, reference["behaviour"]["a_same"]["mean"])
        rate = {lv: sum(logits[b * 4 * len(levels) + 4 * levels.index(lv) + c] > 0 for b in range(bases) for c in range(4)) / (4 * bases) for lv in ("K0", "KE")}
        print(f"model's own Yes minus No logit: A_same {sum(same) / bases:.3f}, share of Yes {rate['K0']:.3f} at K0 and {rate['KE']:.3f} at KE")

    print("\nHeadline comparison, family F1, whole edit KE/K0")
    print(f"{'agreement':<12}{'theta (adjusted)':>18}{'A_same':>9}")
    for condition in ("balanced", "partial", "aligned"):
        theta = "reference" if condition == "balanced" else f"{found['F1', condition, 'theta']:.3f}"
        print(f"{agreement[condition]:>3} %{'':<7}{theta:>18}{found['F1', condition, 'A_same']:>9.3f}")
    for (condition, kind), value in HEADLINE.items():
        checks.append((f"headline {condition} {kind}", round(found["F1", condition, kind], 3) == value))
    bad = [label for label, ok in checks if not ok]
    print(f"\n{len(checks) - len(bad)} of {len(checks)} recomputed values equal the published values.")
    print("PASS" if not bad else "FAIL: " + ", ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
