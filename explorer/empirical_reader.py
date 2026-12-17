"""Read the pinned evidence release. Any missing, altered or inconsistent evidence withholds every result."""
from dataclasses import dataclass, field
from functools import lru_cache
import json
import math
import os
from pathlib import Path
import stat

from integrity import BundleError, digest, hash_string, require
import problems

# SHA-256 of empirical/v1.1/manifest.json, printed by scripts/build_empirical_release.py.
PINNED_MANIFEST_SHA256 = "bf3e6739f0be664728a08fefa4a9eb3edb5d5e4925a24e42546bd88eb917edb0"
EXPLORER = Path(os.path.abspath(__file__)).parent
RELEASE_ROOT = EXPLORER / "empirical" / "v1.1"
REPOSITORY = EXPLORER.parent
MANIFEST = "manifest.json"
ARTIFACTS = {"study_a.json": ("explorer-study-a/1", "EXPLORATORY"), "behaviour.json": ("explorer-behaviour/1", "POST HOC"),
             "study_b.json": ("explorer-study-b/2", "EXPLORATORY"), "record.json": ("explorer-record/2", "EXPLORATORY")}
MANIFEST_KEYS = {"schema", "release_id", "status", "confirmatory", "provenance_commit", "statement", "studies", "artifacts",
                 "documents", "sources"}
QUANTITY_KEYS = {"source", "path", "bases", "panels", "status", "value", "low", "high", "resamples"}
LIMIT = 4 * 1024 * 1024
TOLERANCE = 1e-9


@dataclass(frozen=True)
class Release:
    verification: str
    reason: str
    manifest: dict = field(default_factory=dict)
    study_a: dict = field(default_factory=dict)
    behaviour: dict = field(default_factory=dict)
    study_b: dict = field(default_factory=dict)
    record: dict = field(default_factory=dict)
    sources_checked: int = 0

    @property
    def ok(self):
        return self.verification == "VERIFIED"

    def definition(self, key):
        return self.record["definitions"][key]

    def item(self, key):
        return next(row for row in self.study_b["items"] if row["id"] == key)


def read_file(path, limit=LIMIT):
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as handle:
        info = os.fstat(handle.fileno())
        require(stat.S_ISREG(info.st_mode) and info.st_size <= limit, "Unsafe or oversized evidence file")
        return handle.read(limit + 1)


def unique_keys(pairs):
    found = dict(pairs)
    require(len(found) == len(pairs), "Duplicate key in evidence file")
    return found


def parse(raw):
    def refuse(_):
        raise BundleError("Evidence holds a value that is not finite")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys, parse_constant=refuse)


def safe_path(path):
    parts = Path(path).parts
    return not Path(path).is_absolute() and ".." not in parts and parts[0] in ("docs", "paper", "results")


def check_manifest(manifest):
    require(set(manifest) == MANIFEST_KEYS and manifest["schema"] == "explorer-empirical/2", "Unknown release schema")
    require(manifest["status"] == "EXPLORATORY" and manifest["confirmatory"] is False,
            "The release is not labelled as exploratory")
    require(set(manifest["artifacts"]) == set(ARTIFACTS), "Evidence files differ from the release schema")
    for name, entry in manifest["artifacts"].items():
        require((entry["schema"], entry["status"]) == ARTIFACTS[name] and hash_string(entry["sha256"]),
                "Unexpected evidence schema or status")
    for path, value in manifest["sources"].items():
        require(safe_path(path) and hash_string(value), "Malformed source digest")
    for entry in manifest["documents"].values():
        require(safe_path(entry["path"]) and manifest["sources"].get(entry["path"]) == entry["sha256"],
                "Document is not bound to the release")


def quantities(node):
    """Yield every copied estimate in a document."""
    if isinstance(node, dict):
        if "resamples" in node:
            yield node
        else:
            for value in node.values():
                yield from quantities(value)
    elif isinstance(node, list):
        for value in node:
            yield from quantities(value)


def check_quantity(row, sources):
    require(QUANTITY_KEYS <= set(row) <= QUANTITY_KEYS | {"stratum"}, "Malformed estimate record")
    require(type(row["value"]) in (int, float) and math.isfinite(row["value"]) and row["source"] in sources and
            type(row["bases"]) is int and row["bases"] > 0 and row["status"] in ("planned, exploratory", "post hoc"),
            "Estimate without a valid value, source, denominator or status")
    if row["low"] is None:
        require(row["high"] is None and row["resamples"] is None, "Incomplete interval")
    else:
        require(row["low"] - TOLERANCE <= row["value"] <= row["high"] + TOLERANCE and row["resamples"] in (2000, 10000),
                "Interval does not contain its estimate")


def check_study_a(doc):
    require(set(doc["families"]) == {"F1", "F2", "F2L"}, "Unexpected problem families")
    for family, block in doc["families"].items():
        expected = ["KE/K0", "KE/KR", "KE/KW"] if family == "F1" else ["KE/K0"]
        require(sorted(block["contrasts"]) == expected, "Unexpected contrasts")
        conditions = block["conditions"]
        require({k: v["agreement"] for k, v in conditions.items()} ==
                {"reversed": 0, "balanced": 50, "partial": 75, "aligned": 100}, "Unexpected training conditions")
        reference = conditions["balanced"]["contrast"]
        require(conditions["balanced"]["effect"] is None, "The reference condition cannot have an effect of its own")
        for name, condition in conditions.items():
            require(0 <= condition["same_level"]["value"] <= 1, "Same-level ranking is outside its scale")
            for pair in block["contrasts"]:
                contrast = condition["contrast"][pair]["value"]
                require(-1 <= contrast <= 1, "Ranking contrast is outside its scale")
                if name != "balanced":
                    require(abs(condition["effect"][pair]["value"] - (contrast - reference[pair]["value"])) < TOLERANCE,
                            "Effect of alignment differs from its two contrasts")
        layers = {row["layer"]: row for row in block["layers"]}
        require(list(layers) == [4, 8, 12, 16, 20, 24, 28] and doc["selection"]["layer"] in layers,
                "Unexpected measured layers")
        chosen = layers[doc["selection"]["layer"]]
        require(all(abs(chosen["same_level"][k]["value"] - conditions[k]["same_level"]["value"]) < TOLERANCE
                    for k in ("balanced", "aligned")), "Layer profile disagrees with the main result")


def check_behaviour(doc):
    require(set(doc["families"]) == {"F1", "F2", "F2L"}, "Unexpected problem families")
    for block in doc["families"].values():
        require(set(block["yes_rate"]) == set(block["accuracy"]) == set(block["levels"]) and
                all(0 <= row["value"] <= 1 for key in ("yes_rate", "accuracy") for row in block[key].values()),
                "Behavioural rates are incomplete or outside their scale")
        require(all(row["status"] == "post hoc" for key in ("yes_rate", "accuracy", "contrast") for row in block[key].values()),
                "Post hoc analysis without its label")


def check_study_b(doc, sources):
    items = doc["items"]
    size = doc["design"]["items"]
    require(len(items) == size == len({row["id"] for row in items}) and len({row["base"] for row in items}) ==
            doc["design"]["bases"], "Study B items are incomplete or repeated")
    for row in items:
        problem = problems.parse(row["prompt"])
        require((problems.determined_price(problem) is not None) == row["determinate"], "A label fails exact recomputation")
        for who in doc["evaluators"]:
            response, verified = row[who]["response"], row[who]["verified"]
            require(response["id"] == row["id"] and
                    problems.witness_valid(problem, response) == verified["witness_valid"] and
                    problems.missing_citations(problem, response["facts"]) == verified["nonexistent_citations"],
                    "An evaluator record fails exact recomputation")
    for who, evaluator in doc["evaluators"].items():
        answers = [(row, row[who]["response"], row[who]["verified"]) for row in items]
        valid = [row["determinate"] for row, _, check in answers if check["witness_valid"]]
        counted = {
            "correct": sum(response["answer"] == ("YES" if row["determinate"] else "NO") for row, response, _ in answers),
            "valid_witness": len(valid), "valid_price": sum(valid), "valid_list_pair": len(valid) - sum(valid),
            "all_cited_facts_exist": sum(not check["nonexistent_citations"] for *_, check in answers),
            "cited_facts_sufficient": sum(check["citations_sufficient"] for *_, check in answers),
            "clear_and_no_issue": sum((response["clarity"], response["issue"]) == ("CLEAR", "NONE")
                                      for _, response, _ in answers),
        }
        require({k: v["value"] for k, v in evaluator["counts"].items()} == counted, "Study B counts differ from its items")
        require(abs(sum((response["p_yes"] - row["determinate"]) ** 2 for row, response, _ in answers) / size -
                    evaluator["brier"]["value"]) < TOLERANCE, "Brier score differs from the stated probabilities")
    a, b = doc["evaluators"]
    require(doc["agreement"]["agreed"] == sum(row[a]["response"]["answer"] == row[b]["response"]["answer"] for row in items),
            "Agreement differs from the recorded answers")
    display = {}
    for row in items:
        display[row["display_to_evaluator_b"]] = display.get(row["display_to_evaluator_b"], 0) + 1
    require(display == doc["display"]["counts"], "Display formats differ from the recorded counts")
    require(all(row["source"] in sources for family in doc["sampled_comparison"].values() for row in family.values()),
            "Sampled estimate without a source")


def check_record(doc, study_a):
    rows = doc["design"]["rows"]
    require(sum(r["prompts"] for r in rows) == doc["design"]["prompts"] and sum(r["bases"] for r in rows) ==
            doc["design"]["bases"], "Design table does not sum to its totals")
    tests = {r["family"]: r for r in rows if "test" in r["set"].lower()}
    require(all((tests[f]["bases"], tests[f]["prompts"]) == (block["bases"], block["prompts"])
                for f, block in study_a["families"].items()), "Test set sizes disagree")
    require(doc["definitions"] and doc["limitations"], "Definitions or limitations are missing")


@lru_cache(maxsize=4)
def checked(raw_manifest, *raw_files):
    """Parse and check one exact set of bytes. Cached by content, so altered bytes are always checked again."""
    manifest = parse(raw_manifest)
    check_manifest(manifest)
    docs = {}
    for name, raw in zip(ARTIFACTS, raw_files, strict=True):
        entry = manifest["artifacts"][name]
        require(digest(raw) == entry["sha256"] and len(raw) == entry["bytes"], "Evidence digest mismatch")
        docs[name] = parse(raw)
        require((docs[name]["schema"], docs[name]["status"]) == ARTIFACTS[name], "Evidence schema or status mismatch")
        for row in quantities(docs[name]):
            check_quantity(row, manifest["sources"])
    check_study_a(docs["study_a.json"])
    check_behaviour(docs["behaviour.json"])
    check_study_b(docs["study_b.json"], manifest["sources"])
    check_record(docs["record.json"], docs["study_a.json"])
    return manifest, docs


def check_sources(manifest, repository):
    """Compare each source artifact that is present. A distribution may omit them. A changed one withholds the release."""
    present = 0
    for path, value in manifest["sources"].items():
        target = repository / path
        if target.exists():
            require(digest(target.read_bytes()) == value, "A source artifact differs from the release")
            present += 1
    return present


def load_release(root=RELEASE_ROOT, pin=None, repository=REPOSITORY):
    pin = pin or PINNED_MANIFEST_SHA256
    try:
        raw_manifest = read_file(root / MANIFEST)
        require(digest(raw_manifest) == pin, "Release manifest does not match the pinned digest")
        require(set(os.listdir(root)) == {MANIFEST, *ARTIFACTS}, "Missing or unlisted evidence file")
        manifest, docs = checked(raw_manifest, *(read_file(root / name) for name in ARTIFACTS))
        present = check_sources(manifest, repository)
    except BundleError as error:
        return Release("UNAVAILABLE", str(error))
    except FileNotFoundError:
        return Release("UNAVAILABLE", "A required evidence file is missing.")
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError):
        return Release("UNAVAILABLE", "An evidence file is unreadable or has an invalid structure.")
    return Release("VERIFIED", "Pinned exploratory release verified.", manifest, docs["study_a.json"],
                   docs["behaviour.json"], docs["study_b.json"], docs["record.json"], present)


def document(release, name, repository=REPOSITORY):
    """Bytes of a bound document when it is present and unchanged, otherwise None."""
    entry = release.manifest["documents"][name]
    try:
        raw = read_file(repository / entry["path"], 16 * 1024 * 1024)
    except OSError:
        return None
    return raw if digest(raw) == entry["sha256"] else None
