"""The exploratory probe experiment: prompts, activations, probes and evaluation.

    python experiment/run.py prepare  --profile full                 generate and check every prompt
    python experiment/run.py extract  --profile full --set train     read activations for the training prompts (model, Apple GPU)
    python experiment/run.py fit      --profile full                 select the layer and C, fit and store every probe
    python experiment/run.py extract  --profile full --set test      refused until every probe is stored
    python experiment/run.py evaluate --profile full                 score each test set once

Files are kept in $MISSINGLINK_WORK (default experiment/work): model/ holds the three weight files and tokenizer/ the two tokenizer files.
See REPRODUCE.md for sources, sizes and times. --profile smoke runs the same steps on a small design.
"""

import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import resource
import shutil
import subprocess
import sys
import time
import warnings

for _v in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "4")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402

from mlink import generate as gen  # noqa: E402
from mlink.generate import STRATA, pattern_cells  # noqa: E402
from mlink.nouns import nouns, pools  # noqa: E402
from mlink.rng import Stream  # noqa: E402

LOCAL = Path(os.environ.get("MISSINGLINK_WORK", HERE / "work"))
MODEL_DIR, TOKENIZER_DIR = LOCAL / "model", LOCAL / "tokenizer"
WEIGHT_SHA256 = "dd924a11b4c220f385b51ffa522daea7c9f3d850e31b162bb5661df483c6d3ee"  # published by the model repository
NAMESPACE = "missinglink-exploratory-v1.0"
MASTER = sha256(NAMESPACE.encode()).hexdigest()[:32]
FLOOR_BYTES = 10 * 10**9  # free disk that must remain after every planned write

LAYERS = (4, 8, 12, 16, 20, 24, 28)
C_GRID = (0.001, 0.01, 0.1, 1.0)
HIDDEN = 1536
YES_ID, NO_ID = 9454, 2753
SQ = ("00", "01", "10", "11")
LABEL = {"00": 1, "01": 0, "10": 0, "11": 1}  # determinate iff sigma == q
TWO, LADDER = ("K0", "KE"), gen.LEVELS
PAIRS = (("KE", "K0"), ("KE", "KW"), ("KE", "KR"))
STEPS = (("KQ", "K0"), ("KN", "KQ"), ("KW", "KN"), ("KE", "KW"), ("KE", "KR"), ("KE", "KM"), ("KE", "K0"))
ARMS = ("aligned", "decorrelated", "reversed", "partial")  # cue agrees with the label in 100, 50, 0, 75 % of rows
TEXT_CONTROLS = ("W12", "C35", "W35N", "NP", "ND", "QN")

# profile -> stream -> (family, noun pool, bases per stratum, levels). Training pool A and test pool B are disjoint.
PROFILES = {
    "smoke": {"SMK_DEV_F1": ("F1", "A", (32, 16, 16), TWO),
              **{f"SMK_TRAIN_P{p}": ("F1", "A", (16, 8, 8), TWO) for p in range(2)},
              "SMK_REF_F2": ("F2", "A", (8, 8, 8), TWO),
              "SMK_TEST_F1": ("F1", "B", (8, 4, 4), LADDER),
              "SMK_TEST_F2": ("F2", "B", (4, 4, 4), TWO),
              "SMK_TEST_F2L": ("F2L", "B", (4, 4), TWO)},
    "full": {"XPL_DEV_F1": ("F1", "A", (96, 48, 48), TWO),
             **{f"XPL_TRAIN_P{p}": ("F1", "A", (96, 48, 48), TWO) for p in range(20)},
             "XPL_REF_F2": ("F2", "A", (64, 64, 64), TWO),
             "XPL_TEST_F1": ("F1", "B", (288, 144, 144), LADDER),
             "XPL_TEST_F2": ("F2", "B", (192, 192, 192), TWO),
             "XPL_TEST_F2L": ("F2L", "B", (288, 288), TWO)},
}


def streams(profile: str, which: str | None = None) -> list[str]:
    names = list(PROFILES[profile])
    return [n for n in names if which is None or ("_TEST_" in n) == (which == "test")]


def dump(path: Path, value) -> str:
    data = (json.dumps(value, sort_keys=True, indent=1) + "\n").encode()
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)
    return sha256(data).hexdigest()


def disk_guard(planned: int) -> int:
    free = shutil.disk_usage(LOCAL if LOCAL.exists() else HERE).free
    if free - planned < FLOOR_BYTES:
        raise SystemExit(f"REFUSED: {free} bytes free, {planned} planned, floor {FLOOR_BYTES}")
    return free


# ---------------------------------------------------------------- data


def make_stream(name: str, spec, exclusion: set) -> list[dict]:
    """Rows of one stream from the base generator. build_row checks each label in three ways."""
    family, pool, blocks, levels = spec
    rows, index = [], 0
    for k, (stratum, size) in enumerate(zip(STRATA[family], blocks)):
        cfg = gen.Config(family, stratum, pools()[pool], 1)
        for _ in range(size):
            prop = gen.first_accepted(MASTER, name, index, cfg, exclusion)
            exclusion.add(prop.norm_key)
            ident = gen.Identity(name, None, index, k)
            for cell in gen.cells_for(levels):
                r = gen.build_row(prop, ident, cell)
                rows.append({x: r[x] for x in ("base_id", "cell", "family", "label", "norm_key", "prompt", "sentences",
                                               "stratum_index", "target", "equations", "preamble")})
            index += 1
    return rows


def check_parse(row: dict) -> None:
    """The independently written parser must recover the generator's clauses from the text alone."""
    from mlink.parser import parse
    got = parse(row["prompt"].encode("ascii"))
    preamble = None if row["preamble"] == "NONE" else row["preamble"]
    if got["sentences"] != row["sentences"] or got["target"] != row["target"] or got["preamble"] != preamble:
        raise SystemExit(f"parser disagreement at {row['base_id']} {row['cell']}")


def check_leakage(by_stream: dict) -> dict:
    """Bases, prompts and (train vs test) nouns are disjoint."""
    owner, prompts = {}, {}
    used = {"train": set(), "test": set()}
    vocabulary = set(nouns())
    for name, rows in by_stream.items():
        side = "test" if "_TEST_" in name else "train"
        for r in rows:
            key = (name, r["base_id"])
            if owner.setdefault(r["norm_key"], key) != key:
                raise SystemExit("a base structure repeats across bases")
            # sigma 0/1 cells can never coincide; identical text anywhere would be a duplicate row
            if prompts.setdefault(r["prompt"], key + (r["cell"],)) != key + (r["cell"],):
                raise SystemExit("a prompt repeats")
            words = {w.strip(".;?") for w in r["prompt"].replace("\n", " ").split(" ")}
            used[side] |= words & vocabulary
    if used["train"] & used["test"]:
        raise SystemExit("a noun occurs in both training and test prompts")
    return {"bases": len(owner), "prompts": len(prompts), "train_nouns": len(used["train"]),
            "test_nouns": len(used["test"])}


def prepare(profile: str, run: Path) -> None:
    from mlink import invariants
    from mlink.tokens import Tokenizer
    run.mkdir(parents=True, exist_ok=True)
    disk_guard(10**8)
    tok, exclusion, by_stream, meta = Tokenizer(TOKENIZER_DIR), set(), {}, {}
    for name, spec in PROFILES[profile].items():
        rows = make_stream(name, spec, exclusion)
        token_rows = []
        for r in rows:
            check_parse(r)
            enc = tok.encode(r["prompt"])
            r["ids"] = list(enc.ids)
            token_rows.append((r["base_id"], r["cell"], r["prompt"], enc.ids, tok.unwrapped(r["prompt"])))
        invariants.require(token_rows)
        data = b"".join(json.dumps(r, sort_keys=True, separators=(",", ":")).encode() + b"\n" for r in rows)
        (run / f"rows_{name}.jsonl").write_bytes(data)
        lengths = Counter(len(r["ids"]) for r in rows)
        meta[name] = {"rows": len(rows), "bases": len({r["base_id"] for r in rows}), "sha256": sha256(data).hexdigest(),
                      "tokens_min": min(lengths), "tokens_max": max(lengths),
                      "tokens_total": sum(k * v for k, v in lengths.items())}
        by_stream[name] = rows
        print(name, meta[name], flush=True)
    leak = check_leakage(by_stream)
    dump(run / "data.json", {"namespace": NAMESPACE, "master_is": "sha256(namespace)[:32]", "profile": profile,
                             "streams": meta, "disjointness": leak})
    print("disjointness", leak)


def load_rows(run: Path, name: str, expected: str | None = None) -> list[dict]:
    data = (run / f"rows_{name}.jsonl").read_bytes()
    want = expected or json.loads((run / "data.json").read_text())["streams"][name]["sha256"]
    if sha256(data).hexdigest() != want:
        raise SystemExit(f"{name}: rows changed since prepare")
    return [json.loads(x) for x in data.splitlines()]


# ---------------------------------------------------------------- extraction


class Extractor:
    """FP32 forward pass over the published BF16 weights, one decoder layer in memory at a time.

    Returns the residual stream after block L (before the final norm) at the last prompt token, and the Yes and No
    logits. The weights are cast exactly; arithmetic is FP32 because measured
    BF16 rounding error at this position was as large as the effect under study.
    """

    def __init__(self, device: str = "mps", layers=LAYERS):
        import torch
        from safetensors import safe_open
        import transformers
        from transformers.models.qwen2.modeling_qwen2 import Qwen2DecoderLayer, Qwen2RotaryEmbedding
        from mlink import weights
        record = weights.check_files(str(MODEL_DIR), WEIGHT_SHA256)
        if device == "mps" and not torch.backends.mps.is_available():
            raise SystemExit("Metal is unavailable: stop, no silent CPU fallback")
        cfg = transformers.AutoConfig.from_pretrained(str(MODEL_DIR), local_files_only=True)
        cfg._attn_implementation = "sdpa"
        self.torch, self.device, self.layers, self.eps = torch, device, layers, cfg.rms_norm_eps
        self.file = safe_open(str(MODEL_DIR / "model.safetensors"), "pt")
        self.emb = self.file.get_tensor("model.embed_tokens.weight")
        self.block = Qwen2DecoderLayer(cfg, 0).to(device=device, dtype=torch.float32).eval()
        self.rotary = Qwen2RotaryEmbedding(config=cfg).to(device)
        self.norm = self.file.get_tensor("model.norm.weight").float().numpy().astype(np.float64)
        self.w = self.emb[[YES_ID, NO_ID]].float().numpy().astype(np.float64)
        self.provenance = {
            "model": weights.MODEL_ID, "revision": weights.REVISION, "files": record["files"], "weights": "bfloat16, exact",
            "arithmetic": "float32", "device": device, "attention": "sdpa, causal, no padding", "quantised": False,
            "torch": torch.__version__, "transformers": transformers.__version__, "numpy": np.__version__,
            "python": platform.python_version(), "macos": platform.mac_ver()[0],
            "chip": subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()}

    def __call__(self, ids: list[list[int]], micro: int = 8):
        """(rows, layers, 1536) float32 activations and (rows, 2) float64 logits. All rows must have one length."""
        torch = self.torch
        if len({len(x) for x in ids}) != 1:
            raise ValueError("no padding: a chunk holds one length")
        acts = np.empty((len(ids), len(self.layers), HIDDEN), np.float32)
        with torch.inference_mode():
            hs = [self.emb[torch.tensor(ids[s:s + micro])].float().to(self.device) for s in range(0, len(ids), micro)]
            pos = self.rotary(hs[0], torch.arange(len(ids[0]), device=self.device)[None])
            for n in range(28):
                for key, value in self.block.state_dict().items():
                    value.copy_(self.file.get_tensor(f"model.layers.{n}.{key}"))  # BF16 to FP32, exact
                for j, h in enumerate(hs):
                    out = self.block(h, attention_mask=None, position_embeddings=pos)
                    hs[j] = out[0] if isinstance(out, tuple) else out
                if n + 1 in self.layers or n == 27:
                    last = np.concatenate([h[:, -1].cpu().numpy() for h in hs])
                    if not np.isfinite(last).all():
                        raise SystemExit("non-finite activation: stop")
                    if n + 1 in self.layers:
                        acts[:, self.layers.index(n + 1)] = last
        x = last.astype(np.float64)
        x = self.norm * x / np.sqrt((x ** 2).mean(1, keepdims=True) + self.eps)
        return acts, x @ self.w.T


def batches(rows: list[dict], size: int) -> list[list[int]]:
    """Whole four-cell (base, level) groups, joined up to `size` rows when their lengths agree."""
    out, cur = [], []
    for s in range(0, len(rows), 4):
        group = list(range(s, s + 4))
        if len({(rows[i]["base_id"], rows[i]["cell"][:2]) for i in group}) != 1:
            raise ValueError("rows are not in four-cell groups")
        if cur and (len(cur) + 4 > size or len(rows[cur[0]]["ids"]) != len(rows[s]["ids"])):
            out.append(cur)
            cur = []
        cur = cur + group
    return out + ([cur] if cur else [])


def swap_used_mb() -> float:
    text = subprocess.check_output(["sysctl", "-n", "vm.swapusage"], text=True)
    return float(text.split("used = ")[1].split("M")[0])


def extract(profile: str, run: Path, which: str, batch: int) -> None:
    """Resumable: finished shards are kept and skipped, so an interrupted run continues."""
    if which == "test" and not (run / "readouts.json").exists():
        raise SystemExit("REFUSED: select and fit every readout before test activations exist")
    import torch
    names, todo = streams(profile, which), []
    for name in names:
        rows = load_rows(run, name)
        for s in range(0, len(rows), 512):
            if not (run / f"acts_{name}_{s:06d}.npz").exists():
                todo.append((name, rows[s:s + 512], s))
    planned = sum(len(r) for _, r, _ in todo) * len(LAYERS) * HIDDEN * 4
    free0 = disk_guard(planned)
    if not todo:
        print("nothing to extract")
        return
    t0 = time.perf_counter()
    ex, load_s = Extractor(), time.perf_counter() - t0
    log, done, start = [], 0, time.perf_counter()
    for name, rows, s in todo:
        planned_left = planned - done * len(LAYERS) * HIDDEN * 4
        disk_guard(planned_left)
        t = time.perf_counter()
        acts = np.empty((len(rows), len(LAYERS), HIDDEN), np.float32)
        logits = np.empty((len(rows), 2))
        for b in batches(rows, batch):
            acts[b], logits[b] = ex([rows[i]["ids"] for i in b])
        tmp = run / f".acts_{name}_{s:06d}.tmp.npz"
        np.savez(tmp, acts=acts, logits=logits)
        os.replace(tmp, run / f"acts_{name}_{s:06d}.npz")
        dt = time.perf_counter() - t
        done += len(rows)
        log.append({"stream": name, "start": s, "rows": len(rows), "tokens": sum(len(r["ids"]) for r in rows),
                    "seconds": round(dt, 3), "swap_used_mb": swap_used_mb(),
                    "metal_driver_bytes": torch.mps.driver_allocated_memory()})
        print(json.dumps(log[-1]), flush=True)
    seconds = time.perf_counter() - start
    record = {"profile": profile, "set": which, "provenance": ex.provenance, "batch": batch, "load_seconds": load_s,
              "extract_seconds": seconds, "rows": done, "rows_per_second": done / seconds, "shards": log,
              "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
              "disk_free_before": free0, "disk_free_after": shutil.disk_usage(LOCAL).free}
    dump(run / f"extract_{which}_{int(time.time())}.json", record)
    print(json.dumps({k: record[k] for k in ("rows", "rows_per_second", "load_seconds", "peak_rss_bytes",
                                             "disk_free_after")}))


def load_acts(run: Path, name: str, rows: int, layer: int) -> np.ndarray:
    """(rows, 1536) float32 of one layer."""
    parts = []
    for s in range(0, rows, 512):
        with np.load(run / f"acts_{name}_{s:06d}.npz") as z:
            parts.append(z["acts"][:, LAYERS.index(layer)])
    x = np.concatenate(parts)
    if x.shape != (rows, HIDDEN):
        raise SystemExit(f"{name}: activation shape {x.shape}")
    return x


def load_logits(run: Path, name: str, rows: int) -> np.ndarray:
    parts = []
    for s in range(0, rows, 512):
        with np.load(run / f"acts_{name}_{s:06d}.npz") as z:
            parts.append(z["logits"])
    return np.concatenate(parts)


# ---------------------------------------------------------------- assignment and probes


def assignment(name: str, rows: list[dict], bases=None) -> dict[str, str]:
    """base_id -> pattern P0..P3, exactly one quarter of every stratum each and a half a/b.

    The partial arm uses the aligned cells of half a and the decorrelated cells of half b: 75 % agreement."""
    by: dict[int, list[str]] = {}
    for r in rows:
        block = by.setdefault(r["stratum_index"], [])
        if r["base_id"] not in block and (bases is None or r["base_id"] in bases):
            block.append(r["base_id"])
    out = {}
    for k, ids in sorted(by.items()):
        if len(ids) % 4:
            raise ValueError("stratum block is not a multiple of four")
        for i, b in enumerate(Stream(MASTER, f"ALLOC|{name}|{k}").shuffle(ids)):
            out[b] = f"P{i // (len(ids) // 4)}{'ab'[i % 2]}"
    return out


def arm_rows(arm: str, rows: list[dict], alloc: dict[str, str]) -> np.ndarray:
    """Indices of the four training rows per base. All arms use the same bases, rows per class and extraction."""
    keep = []
    for i, r in enumerate(rows):
        if r["base_id"] not in alloc or r["cell"][:2] not in TWO:
            continue
        high = r["cell"].startswith("KE")
        if arm == "decorrelated" or (arm == "partial" and alloc[r["base_id"]][2:] == "b"):
            take = r["cell"] in pattern_cells(alloc[r["base_id"]][:2])
        else:
            take = (high == bool(r["label"])) == (arm != "reversed")
        if take:
            keep.append(i)
    return np.array(keep)


def strict_warnings() -> None:
    """An unconverged fit is an error; scikit-learn 1.10 only renames C, the objective is unchanged."""
    from sklearn.exceptions import ConvergenceWarning
    warnings.filterwarnings("ignore", category=FutureWarning, message=".*'C' was deprecated.*")
    warnings.filterwarnings("error", category=ConvergenceWarning)


def fit_probe(x: np.ndarray, y: np.ndarray, c: float) -> dict:
    """Training-only scaler (ddof 0) and L2 logistic regression; stops rather than returning an unconverged fit."""
    from sklearn.linear_model import LogisticRegression
    strict_warnings()
    x = x.astype(np.float64)
    mean, sd = x.mean(0), x.std(0)
    sd = np.where(sd < 1e-8, 1.0, sd)
    m = LogisticRegression(C=c, tol=1e-6, max_iter=20000).fit((x - mean) / sd, y)
    return {"mean": mean, "sd": sd, "w": m.coef_[0], "b": float(m.intercept_[0]), "n_iter": int(m.n_iter_[0])}


def apply_probe(p: dict, x: np.ndarray) -> np.ndarray:
    return ((x.astype(np.float64) - p["mean"]) / p["sd"]) @ p["w"] + p["b"]


# ---------------------------------------------------------------- measures


def cube(scores: np.ndarray, rows: list[dict], levels) -> np.ndarray:
    """(bases, levels, 4 sigma-q cells) in manifest order."""
    if [r["cell"] for r in rows[:4 * len(levels)]] != [f"{lv}-{s}" for lv in levels for s in SQ]:
        raise ValueError("cell order")
    return scores.reshape(-1, len(levels), 4)


def conc(det: np.ndarray, ind: np.ndarray) -> np.ndarray:
    """Four-pair concordance times 8 (integer), ties one half."""
    d, i = det[:, [0, 3], None], ind[:, None, [1, 2]]
    return (2 * (d > i) + (d == i)).sum((1, 2))


def delta8(s: np.ndarray, levels, hi: str, lo: str) -> np.ndarray:
    """8 * Delta_{hi/lo} per base: signed cross-level ranking contrast."""
    h, low = s[:, levels.index(hi)], s[:, levels.index(lo)]
    return conc(h, low) - conc(low, h)


def same16(s: np.ndarray, levels) -> np.ndarray:
    """16 * A_same per base (K0 and KE)."""
    return sum(conc(s[:, levels.index(lv)], s[:, levels.index(lv)]) for lv in TWO)


def betting(values: list[Fraction], null: Fraction) -> dict:
    """Betting bound on [0,1] values, used descriptively."""
    from mlink.betting import Sample
    s = Sample(values)
    return {"lower97.5": float(s.lower_grid()), "upper97.5": float(s.upper_grid()), "e_at_margin": float(
        min(s.e_value(null), Fraction(10**300)))}


def boot(x: np.ndarray, strata: np.ndarray, reps: int = 10000) -> dict:
    """x is (panels, bases). Percentile intervals resampling bases within strata, alone and crossed with panels."""
    rng = np.random.default_rng(20261216)
    groups = [np.flatnonzero(strata == k) for k in np.unique(strata)]
    fixed, crossed = np.empty(reps), np.empty(reps)
    mean_panel = x.mean(0)
    for r in range(reps):
        idx = np.concatenate([g[rng.integers(0, len(g), len(g))] for g in groups])
        fixed[r] = mean_panel[idx].mean()
        crossed[r] = x[rng.integers(0, len(x), len(x))].mean(0)[idx].mean()
    q = lambda v: [float(a) for a in np.percentile(v, [2.5, 97.5])]  # noqa: E731
    return {"mean": float(x.mean()), "ci95_bases": q(fixed), "ci95_bases_and_panels": q(crossed),
            "panel_means": [float(v) for v in x.mean(1)]}


# ---------------------------------------------------------------- text controls


def text_features(control: str, rows: list[dict]):
    from mlink import text_fitted as fitted
    vocab = frozenset(nouns())
    if control in fitted.TFIDF:
        return (fitted.tfidf_counts(control, r, vocab) for r in rows)
    if control == "QN":
        return (fitted.qn_counts(r) for r in rows)
    f = fitted.np_features if control == "NP" else fitted.nd_features
    return np.array([f(r) for r in rows])


def text_scores_of(control: str, train: list[tuple[list[dict], np.ndarray]], tests: list[list[dict]]):
    """Yield, per training set, the score arrays of every test set. Features are computed once per prompt."""
    from sklearn.feature_extraction import DictVectorizer
    from sklearn.feature_extraction.text import TfidfTransformer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    strict_warnings()
    if control in ("NP", "ND"):
        tr, te = [text_features(control, r) for r, _ in train], [text_features(control, r) for r in tests]
    else:
        v = DictVectorizer().fit(f for r, _ in train for f in text_features(control, r))
        tr, te = [v.transform(text_features(control, r)) for r, _ in train], [v.transform(text_features(control, r)) for r in tests]
    for (rows, index), x in zip(train, tr):
        for i in index:
            sub, y = x[i], [rows[j]["label"] for j in i]
            cols = slice(None)
            if control not in ("NP", "ND"):  # vocabulary of this training set only
                cols = np.flatnonzero(sub.getnnz(0))
            scale = TfidfTransformer() if control in ("W12", "C35", "W35N") else StandardScaler()
            dense = (lambda m: m.toarray()) if control == "QN" else (lambda m: m)
            m = make_pipeline(scale, LogisticRegression(C=1.0, tol=1e-6, max_iter=20000)).fit(dense(sub[:, cols]), y)
            yield [m.decision_function(dense(t[:, cols])) for t in te]


# ---------------------------------------------------------------- stages


def dev_parts(rows: list[dict]) -> tuple[set, set]:
    """Last quarter of each stratum block is validation."""
    blocks: dict[int, list[str]] = {}
    for r in rows:
        b = blocks.setdefault(r["stratum_index"], [])
        if r["base_id"] not in b:
            b.append(r["base_id"])
    fit = {x for b in blocks.values() for x in b[:3 * len(b) // 4]}
    return fit, {r["base_id"] for r in rows} - fit


def fit(profile: str, run: Path) -> None:
    """Select one layer and C on development bases only, then fit and freeze every readout."""
    t0 = time.perf_counter()
    dev = next(n for n in streams(profile) if "_DEV_" in n)
    rows = load_rows(run, dev)
    y = np.array([r["label"] for r in rows])
    fit_bases, val_bases = dev_parts(rows)
    tr = arm_rows("decorrelated", rows, assignment(dev, rows, fit_bases))
    val = np.array([i for i, r in enumerate(rows) if r["base_id"] in val_bases])
    grid = []
    for layer in LAYERS:
        x = load_acts(run, dev, len(rows), layer)
        for c in C_GRID:
            p = fit_probe(x[tr], y[tr], c)
            s = cube(apply_probe(p, x[val]), [rows[i] for i in val], TWO)
            grid.append({"layer": layer, "C": c, "n_iter": p["n_iter"], "sum16_a_same": int(same16(s, TWO).sum()),
                         "a_same": float(same16(s, TWO).mean() / 16)})
    best = max(grid, key=lambda g: (g["sum16_a_same"], -g["layer"], -g["C"]))
    layer, c = best["layer"], best["C"]
    print("selected", best, flush=True)
    x = load_acts(run, dev, len(rows), layer)
    out, dev_sd = {}, {}

    def keep(key, p):
        for part in ("mean", "sd", "w"):
            out[f"{key}/{part}"] = p[part]
        out[f"{key}/b"] = np.array(p["b"])
        dev_sd[key] = float(apply_probe(p, x).std())  # normaliser for reported score shifts

    panels = [n for n in streams(profile) if "_TRAIN_" in n]
    for p, name in enumerate(panels):
        prow = load_rows(run, name)
        px, py = load_acts(run, name, len(prow), layer), np.array([r["label"] for r in prow])
        alloc = assignment(name, prow)
        for arm in ARMS:
            i = arm_rows(arm, prow, alloc)
            keep(f"{arm}/{p}", fit_probe(px[i], py[i], c))
        # control task: one coin per base flips all its labels, so features are kept and determinacy is destroyed
        i = arm_rows("decorrelated", prow, alloc)
        flip = {b: Stream(MASTER, f"FLIP|{name}|{b}").coin() for b in alloc}
        keep(f"flipped/{p}", fit_probe(px[i], py[i] ^ np.array([flip[prow[j]["base_id"]] for j in i]), c))
    for other in LAYERS:  # descriptive layer profile at the selected C, frozen before any test activation exists
        for p, name in enumerate(panels):
            prow = load_rows(run, name)
            px, py, alloc = load_acts(run, name, len(prow), other), np.array([r["label"] for r in prow]), assignment(name, prow)
            for arm in ("aligned", "decorrelated"):
                i = arm_rows(arm, prow, alloc)
                q = fit_probe(px[i], py[i], c)
                out.update({f"L{other}/{arm}/{p}/{part}": np.asarray(q[part]) for part in ("mean", "sd", "w", "b")})
    ref = next(n for n in streams(profile) if "_REF_" in n)
    rrow = load_rows(run, ref)
    rx, ry = load_acts(run, ref, len(rrow), layer), np.array([r["label"] for r in rrow])
    i = arm_rows("decorrelated", rrow, assignment(ref, rrow))
    keep("ref_f2/0", fit_probe(rx[i], ry[i], c))
    # edit decodability on development bases: KE against K0
    k = np.array([int(r["cell"].startswith("KE")) for r in rows])
    i = np.array([j for j, r in enumerate(rows) if r["base_id"] in fit_bases])
    s = apply_probe(fit_probe(x[i], k[i], c), x[val])
    edit = float(np.mean([(np.sign(a - b) + 1) / 2 for a in s[k[val] == 1] for b in s[k[val] == 0]]))
    # planted-signal pipeline check with the selected C
    rng = np.random.default_rng(7)
    sx, sy = rng.choice([-1.0, 1.0], (1152, HIDDEN)), np.tile([0, 1], 576)
    sx[:, :64] += 3 * (2 * sy[:, None] - 1)
    ps = apply_probe(fit_probe(sx[:768], sy[:768], c), sx[768:])
    planted = float(((ps > 0) == (sy[768:] == 1)).mean())
    if planted < 0.95:
        raise SystemExit("planted-signal check failed: invalid pipeline")
    np.savez(run / "readouts.npz", **out)
    digest = sha256((run / "readouts.npz").read_bytes()).hexdigest()
    dump(run / "readouts.json", {"selected": {"layer": layer, "C": c}, "grid": grid, "readouts_sha256": digest,
                                 "normaliser": dev_sd, "edit_auroc_dev": edit, "planted_accuracy": planted,
                                 "panels": len(panels), "seconds": time.perf_counter() - t0})
    print("readouts", digest, "seconds", round(time.perf_counter() - t0, 1))


def summarise(al: list[np.ndarray], de: list[np.ndarray], levels, strata) -> dict:
    """theta = mean (Delta_aligned - Delta_decorrelated) and both arms' own values, for paired readouts."""
    out, n = {}, len(al)
    for hi, lo in PAIRS if len(levels) > 2 else PAIRS[:1]:
        a = np.array([delta8(s, levels, hi, lo) for s in al])
        d = np.array([delta8(s, levels, hi, lo) for s in de])
        ys = [(Fraction(int(v), 8 * n) + 2) / 4 for v in (a - d).sum(0)]
        bound = betting(ys, Fraction(21, 40))
        for key in ("lower97.5", "upper97.5"):
            bound[key] = 4 * bound[key] - 2
        out[f"{hi}/{lo}"] = {"theta": boot((a - d) / 8, strata), "betting": bound,
                             "delta_aligned": boot(a / 8, strata, 2000), "delta_decorrelated": boot(d / 8, strata, 2000)}
    return out


def evaluate(profile: str, run: Path) -> None:
    """Score each test set once with the frozen readouts and write the compact result file."""
    from mlink.text_rules import scores as text_scores
    t0 = time.perf_counter()
    info = json.loads((run / "readouts.json").read_text())
    if sha256((run / "readouts.npz").read_bytes()).hexdigest() != info["readouts_sha256"]:
        raise SystemExit("readouts changed since fit")
    z, layer, n_p = np.load(run / "readouts.npz"), info["selected"]["layer"], info["panels"]

    def probe(key):
        return {**{k: z[f"{key}/{k}"] for k in ("mean", "sd", "w")}, "b": float(z[f"{key}/b"])}

    result = {"status": "EXPLORATORY", "profile": profile, "selection": info["selected"], "grid": info["grid"],
              "edit_auroc_dev": info["edit_auroc_dev"], "planted_accuracy": info["planted_accuracy"], "test": {}}
    tests = streams(profile, "test")
    cubes = {}
    for name in tests:
        family, _, _, levels = PROFILES[profile][name]
        rows = load_rows(run, name)
        x = load_acts(run, name, len(rows), layer)
        strata = np.array([rows[i]["stratum_index"] for i in range(0, len(rows), 4 * len(levels))])
        cubes[name] = (rows, levels, strata)
        sc = {arm: [cube(apply_probe(probe(f"{arm}/{p}"), x), rows, levels) for p in range(n_p)]
              for arm in (*ARMS, "flipped")}
        res = {"bases": len(strata), "rows": len(rows), "probe": summarise(sc["aligned"], sc["decorrelated"], levels,
                                                                           strata)}
        for arm in ("reversed", "partial"):
            res[f"{arm}_vs_decorrelated"] = summarise(sc[arm], sc["decorrelated"], levels, strata)
        res["layer_profile"] = {}
        for other in LAYERS:
            ox = load_acts(run, name, len(rows), other)
            al, de = ([cube(apply_probe(probe(f"L{other}/{arm}/{p}"), ox), rows, levels) for p in range(n_p)]
                      for arm in ("aligned", "decorrelated"))
            res["layer_profile"][other] = {
                "a_same_decorrelated": boot(np.array([same16(s, levels) for s in de]) / 16, strata, 2000),
                "a_same_aligned": boot(np.array([same16(s, levels) for s in al]) / 16, strata, 2000),
                "theta": {f"{h}/{lo}": boot(np.array([delta8(a, levels, h, lo) - delta8(d, levels, h, lo)
                                                      for a, d in zip(al, de)]) / 8, strata, 2000)
                          for h, lo in PAIRS if lo in levels}}
        res["a_same"] = {}
        for arm in sc:
            m = np.array([same16(s, levels) for s in sc[arm]])
            res["a_same"][arm] = boot(m / 16, strata)
            res["a_same"][arm]["betting"] = betting([Fraction(int(v), 16 * n_p) for v in m.sum(0)], Fraction(11, 20))
            res["a_same"][arm]["by_stratum"] = [float(m[:, strata == k].mean() / 16) for k in np.unique(strata)]
        if family != "F1":
            m = same16(cube(apply_probe(probe("ref_f2/0"), x), rows, levels), levels)
            res["a_same"]["ref_f2"] = boot(m[None] / 16, strata)
        lg = load_logits(run, name, len(rows))
        bl = cube(lg[:, 0] - lg[:, 1], rows, levels)
        res["behaviour"] = {"a_same": boot(same16(bl, levels)[None] / 16, strata),
                            "accuracy_yes_gt_no": float(((bl > 0) == (np.array([1, 0, 0, 1]) == 1)).mean()),
                            "yes_rate": float((bl > 0).mean())}
        sign = np.array([1, 0, 0, 1]) == 1
        res["step_shift_normalised"] = {
            arm: {f"{h}-{lo}": {("determinate" if lab else "indeterminate"): float(np.mean([
                (s[:, levels.index(h)] - s[:, levels.index(lo)])[:, sign == lab].mean() / info["normaliser"][f"{arm}/{p}"]
                for p, s in enumerate(sc[arm])])) for lab in (True, False)}
                for h, lo in STEPS if h in levels and lo in levels} for arm in ARMS}
        unfitted = [text_scores(r["equations"], r["target"], len(r["ids"]), len(r["sentences"])) for r in rows]
        res["unfitted_text_a_same"] = {k: float(same16(cube(np.array([u[k] for u in unfitted], float), rows, levels),
                                                       levels).mean() / 16) for k in unfitted[0]}
        result["test"][name] = res
        del x
    panels = [n for n in streams(profile) if "_TRAIN_" in n]
    train = []
    for name in panels:
        prow = load_rows(run, name)
        alloc = assignment(name, prow)
        train.append((prow, [arm_rows(arm, prow, alloc) for arm in ("aligned", "decorrelated")]))
    for control in TEXT_CONTROLS:
        got = {n: {"aligned": [], "decorrelated": []} for n in tests}
        for k, scored in enumerate(text_scores_of(control, train, [cubes[n][0] for n in tests])):
            for n, values in zip(tests, scored):
                got[n][("aligned", "decorrelated")[k % 2]].append(cube(values, *cubes[n][:2]))
        for n in tests:
            _, levels, strata = cubes[n]
            result["test"][n].setdefault("text_controls", {})[control] = {
                "cue": summarise(got[n]["aligned"], got[n]["decorrelated"], levels, strata),
                "a_same_decorrelated": boot(np.array([same16(s, levels) for s in got[n]["decorrelated"]]) / 16, strata)}
        print("control", control, round(time.perf_counter() - t0, 1), "s", flush=True)
    result["evaluate_seconds"] = time.perf_counter() - t0
    print("results", dump(run / "results.json", result), "seconds", round(result["evaluate_seconds"], 1))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="xpl")
    ap.add_argument("stage", choices=("prepare", "extract", "fit", "evaluate"))
    ap.add_argument("--profile", choices=tuple(PROFILES), required=True)
    ap.add_argument("--set", choices=("train", "test"), dest="which")
    ap.add_argument("--batch", type=int, default=256, help="rows held between layers")
    a = ap.parse_args(argv)
    run = LOCAL / a.profile
    if a.stage == "extract":
        if not a.which or a.batch % 4 or a.batch < 4:
            ap.error("extract needs --set and a --batch that is a multiple of four")
        extract(a.profile, run, a.which, a.batch)
    else:
        {"prepare": prepare, "fit": fit, "evaluate": evaluate}[a.stage](a.profile, run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
