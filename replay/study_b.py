"""Check the two evaluators' 256 records against the prompts themselves. No language model is run. Standard library only.

    python3 replay/study_b.py

Solvability is recomputed from each prompt's text by propagating the stated prices. A Yes needs the exact price. A No needs two
price lists that extend to positive whole prices, satisfy every linked fact and differ on the queried item. Citations are compared with
the facts in the prompt. The recorded verification is read only for comparison."""

from hashlib import sha256
import json
from pathlib import Path
import re
import sys

STUDY = Path(__file__).resolve().parents[1] / "results/study_b"
RECORDS = STUDY / "evaluator_records"
INPUTS = {
    "prompts.jsonl": "197554eae8a556204383ac4f12cc623bebe21082749acd30811edc8183111013",
    "summary.json": "c2cd8dbb3e7e47e1e6889632b47e88447cd3015b0e697cc8bb98221c7eafb065",
    "verification.json": "f7f83d09971db22e5dedc012d90ae013a4060dc305274f950e158b5a0ff2a0dd",
    "evaluator_records/evaluator_a.jsonl": "f929abcfaf59b02c6426a523b079a717b4ccf8a19c3cb49be8b7aca9b67ca0ec",
    "evaluator_records/evaluator_b.jsonl": "7f1019f151558cd8ca710742f4c46a274a1b6ba45380c98615af4d07f39d3167",
}
LINK = re.compile(r"[Tt]he (\w+) costs (\d+) dollars (more|less) than the (\w+)")
PRICE = re.compile(r"[Tt]he (\w+) costs (\d+) dollars(?! (?:more|less))")
OTHER = re.compile(r"[Tt]he (\w+) weighs \d+ grams (?:more|less) than the (\w+)")
TARGET = re.compile(r"determine the price of the (\w+)\?")
CHECKS = ("correct", "valid_witness", "all_cited_facts_exist", "cited_facts_sufficient")


def read(name):
    data = (STUDY / name).read_bytes()
    if sha256(data).hexdigest() != INPUTS[name]:
        sys.exit(f"STOP: {name} differs from its recorded digest. No result is reported.")
    return [json.loads(x) for x in data.splitlines()] if name.endswith(".jsonl") else json.loads(data)


def spread(links, known):
    """Every price forced by the known prices and the linking facts."""
    known, moved = dict(known), True
    while moved:
        moved = False
        for a, b, d in links:
            for x, y, e in ((a, b, d), (b, a, -d)):
                if y in known and x not in known:
                    known[x], moved = known[y] + e, True
    return known


def holds(links, stated, guess):
    if any(stated.get(x, v) != v for x, v in guess.items()):
        return False
    full = spread(links, {**stated, **guess})
    return all(v > 0 for v in full.values()) and all(full[a] - full[b] == d for a, b, d in links if a in full or b in full)


def check(prompt, r):
    links = [(a, b, int(n) if s == "more" else -int(n)) for a, n, s, b in LINK.findall(prompt)]
    stated, target = {a: int(n) for a, n in PRICE.findall(prompt)}, TARGET.search(prompt)[1]
    prices, weights = spread(links, stated), {frozenset(p) for p in OTHER.findall(prompt)}
    solvable = target in prices
    witness = False
    if r["answer"] == "YES":
        witness = solvable and r["solution"] == prices[target]
    elif r["assignments"]:
        a, b = r["assignments"]
        witness = target in a and target in b and a[target] != b[target] and holds(links, stated, a) and holds(links, stated, b)
    cited = {frozenset(c.split("-")) for c in r["facts"]}
    exist = all(c in weights or c in {frozenset((a, b)) for a, b, _ in links} or (len(c) == 1 and c <= set(stated)) for c in cited)
    if solvable:            # the cited facts alone must determine the price
        enough = target in spread([x for x in links if frozenset(x[:2]) in cited], {x: v for x, v in stated.items() if frozenset((x,)) in cited})
    else:                   # every fact that links an item to the queried item must be cited
        group = set(spread(links, {target: 0}))
        enough = {frozenset(x[:2]) for x in links if x[0] in group} <= cited
    return solvable, {"correct": (r["answer"] == "YES") == solvable, "valid_witness": witness, "all_cited_facts_exist": exist, "cited_facts_sufficient": enough}


def main():
    items, summary, recorded = read("prompts.jsonl"), read("summary.json")["evaluators"], read("verification.json")
    if not RECORDS.is_dir():
        sys.exit("The evaluator records are not part of this copy. See LICENSES.md. The derived table is results/study_b/verification.json.")
    ok = True
    print(f"{'':<14}{'correct':>9}{'valid proof':>13}{'cited facts exist':>19}{'cited facts suffice':>21}")
    for name in ("evaluator_a", "evaluator_b"):
        rows, table, total = {r["id"]: r for r in read(f"evaluator_records/{name}.jsonl")}, {v["id"]: v for v in recorded[name]}, dict.fromkeys(CHECKS, 0)
        failed = []
        for item in items:
            solvable, got = check(item["prompt"], rows[item["id"]])
            row = table[item["id"]]
            ok &= solvable == item["determinate"] and got == {
                "correct": row["class"].startswith("CORRECT"), "valid_witness": row["witness"] == "VALID",
                "all_cited_facts_exist": not row["facts"]["nonexistent"], "cited_facts_sufficient": row["facts"]["sufficient"]}
            for key in CHECKS:
                total[key] += got[key]
            if not all(got.values()):
                failed.append(f"{item['id']} ({', '.join(k.replace('_', ' ') for k in CHECKS if not got[k])}: no)")
        ok &= all(total[k] == summary[name]["counts"]["all"][k] for k in CHECKS)
        print(f"{name.replace('_', ' ').title():<14}{total['correct']:>5}/{len(items)}{total['valid_witness']:>9}/{len(items)}"
              f"{total['all_cited_facts_exist']:>15}/{len(items)}{total['cited_facts_sufficient']:>17}/{len(items)}")
        for line in failed:
            print("    " + line)
    print("PASS" if ok else "FAIL: a recomputed value differs from the recorded verification")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
