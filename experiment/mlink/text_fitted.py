"""Text-only controls that are fitted: features computed from the prompt, never from the label or the design cell.

| Name | Features |
| --- | --- |
| W12, C35 | TF-IDF of word 1-2 grams, of character 3-5 grams |
| W35N | TF-IDF of word 3-5 grams after item names are masked |
| NP | ten counts of name pairs around the queried item |
| ND | six distances between the queried item and stated prices |
| QN | counts of the wording, role and number of the facts near the queried item |

Only stated prices and price differences count as facts. Weight and neutral sentences do not.
"""

from collections import Counter
import re

TFIDF = ("W12", "W35", "C35", "W35N")
_WORD = re.compile(r"[^ \n]+")
_LETTERS = re.compile(r"[^a-z]")


def word_grams(text: str, low: int, high: int) -> Counter:
    seq = _WORD.findall(text)
    return Counter(" ".join(seq[i:i + n]) for n in range(low, high + 1) for i in range(len(seq) - n + 1))


def char_grams(text: str, low: int, high: int) -> Counter:
    return Counter(text[i:i + n] for n in range(low, high + 1) for i in range(len(text) - n + 1))


def _facts_line(prompt: str) -> str:
    line = prompt.split("\n")[1]
    if not line.startswith("Facts: "):
        raise ValueError("prompt line 2 is not the facts line")
    return line[len("Facts: "):]


def _clauses(sentences):
    """(sentence index, clause) of ANCHOR and PRICE clauses."""
    return [(j, c) for j, s in enumerate(sentences) for c in s if c[0] in ("ANCHOR", "PRICE")]


def _graph(sentences):
    nb: dict = {}
    anchored = set()
    for _, c in _clauses(sentences):
        if c[0] == "ANCHOR":
            anchored.add(c[1])
            nb.setdefault(c[1], set())
        else:
            nb.setdefault(c[1], set()).add(c[2])
            nb.setdefault(c[2], set()).add(c[1])
    return nb, anchored


def _ball(nb, roots, r):
    seen, frontier = set(roots), set(roots)
    for _ in range(r):
        frontier = {y for x in frontier for y in nb.get(x, ())} - seen
        seen |= frontier
    return seen


def _nouns(c) -> list[str]:
    return [c[1]] if c[0] == "ANCHOR" else [c[1], c[2]]


def masked_facts(prompt: str, target: str, nouns: frozenset) -> str:
    words, mapping, out = _facts_line(prompt).split(" "), {}, []
    for w in words:
        letters = _LETTERS.sub("", w)
        if letters in nouns:
            if letters == target:
                tag = "T0"
            else:
                mapping.setdefault(letters, f"M{len(mapping) + 1:02d}")
                tag = mapping[letters]
            w = w.replace(letters, tag, 1)
        out.append(w)
    return " ".join(out)


def tfidf_counts(control: str, row: dict, nouns: frozenset) -> Counter:
    p = row["prompt"]
    if control == "W12":
        return word_grams(p, 1, 2)
    if control == "W35":
        return word_grams(p, 3, 5)
    if control == "C35":
        return char_grams(p, 3, 5)
    if control == "W35N":
        return word_grams(masked_facts(p, row["target"], nouns), 3, 5)
    raise ValueError(control)


def np_features(row: dict) -> list[float]:
    t, sentences = row["target"], row["sentences"]
    clauses = [c for _, c in _clauses(sentences)]
    nb, anchored = _graph(sentences)
    neigh = nb.get(t, set())
    mentions = Counter(n for c in clauses for n in _nouns(c))
    pairs = {frozenset((c[1], c[2])) for c in clauses if c[0] == "PRICE"}
    per = Counter(mentions)
    return [float(x) for x in (
        sum(1 for c in clauses if t in _nouns(c)), len(neigh), sum(mentions[n] for n in neigh),
        int(bool(neigh & anchored)), int(t in anchored),
        sum(1 for c in clauses if set(_nouns(c)) & neigh and set(_nouns(c)) & anchored), len(pairs),
        sum(1 for v in per.values() if v == 1), sum(1 for v in per.values() if v == 2),
        sum(1 for v in per.values() if v >= 3))]


def nd_features(row: dict) -> list[float]:
    t, sentences = row["target"], row["sentences"]
    nb, anchored = _graph(sentences)
    sent_of: dict = {}
    for j, c in _clauses(sentences):
        for n in _nouns(c):
            sent_of.setdefault(n, set()).add(j)
    words = [_LETTERS.sub("", w) for w in _facts_line(row["prompt"]).split(" ")]
    word_of: dict = {}
    for i, w in enumerate(words):
        word_of.setdefault(w, set()).add(i)
    out = []
    for r in (0, 1, 2):
        ball = _ball(nb, {t}, r)
        for where in (sent_of, word_of):
            a = [i for n in ball for i in where.get(n, ())]
            b = [i for n in anchored for i in where.get(n, ())]
            out.append(float(min(abs(x - y) for x in a for y in b)) if a and b else 0.0)
    return out


def qn_counts(row: dict) -> Counter:
    t, sentences = row["target"], row["sentences"]
    nb, _ = _graph(sentences)
    neigh = nb.get(t, set())
    s = len(sentences)
    out = Counter()
    for j, c in _clauses(sentences):
        named = _nouns(c)
        zone = "T" if t in named else ("P" if set(named) & neigh else None)
        if zone is None:
            continue
        for pos, n in enumerate(named):
            if n != t and n not in neigh:
                continue
            kind = c[0]
            wording, k = (0, 0) if kind == "ANCHOR" else (c[4], c[3])
            out[f"{zone}|{kind}|{wording}|{'child' if pos == 0 else 'parent'}|{k}|{(5 * j) // s}"] += 1
    return out
