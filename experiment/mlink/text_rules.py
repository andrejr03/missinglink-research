"""Text-only rules that need no fitting, computed from the price equations of a prompt.

CT counts tokens and sentences, PD counts the neighbours of the queried item's parent, OR and TS look a limited number of links away
from a stated price, FS and RK solve the problem exactly.
"""

from collections import defaultdict
from fractions import Fraction


class ControlError(ValueError):
    """Fatal control input (for example PD with more than one parent)."""


def _graph(equations):
    neighbours = defaultdict(set)
    anchored = set()
    for eq in equations:
        if eq[0] == "A":
            anchored.add(eq[1])
            neighbours[eq[1]]
        elif eq[0] == "R":
            child, parent = eq[1], eq[2]
            neighbours[child].add(parent)
            neighbours[parent].add(child)
        else:
            raise ControlError(f"unknown equation {eq!r}")
    return neighbours, anchored


def ball(neighbours, sources, radius) -> set:
    """Nouns within ``radius`` edges of any source (None = unlimited)."""
    seen = set(s for s in sources)
    frontier = set(seen)
    step = 0
    while frontier and (radius is None or step < radius):
        frontier = {n for v in frontier for n in neighbours.get(v, ())} - seen
        seen |= frontier
        step += 1
    return seen


def predecessor_degree(equations, target) -> int:
    parents = {eq[2] for eq in equations if eq[0] == "R" and eq[1] == target}
    if not parents:
        return 0
    if len(parents) > 1:
        raise ControlError("PD: target has more than one parent")
    neighbours, _ = _graph(equations)
    (parent,) = parents
    return len(neighbours[parent])


def rank(rows) -> int:
    """Exact rational rank by Gaussian elimination."""
    matrix = [[Fraction(v) for v in row] for row in rows]
    r = 0
    width = len(matrix[0]) if matrix else 0
    for col in range(width):
        pivot = next((i for i in range(r, len(matrix)) if matrix[i][col] != 0), None)
        if pivot is None:
            continue
        matrix[r], matrix[pivot] = matrix[pivot], matrix[r]
        for i in range(len(matrix)):
            if i != r and matrix[i][col] != 0:
                factor = matrix[i][col] / matrix[r][col]
                matrix[i] = [a - factor * b for a, b in zip(matrix[i], matrix[r])]
        r += 1
    return r


def rank_unchanged(equations, target) -> int:
    """RK: 1 if appending the target unit row leaves the exact rank unchanged."""
    nouns = sorted({eq[1] for eq in equations} | {eq[2] for eq in equations if eq[0] == "R"} | {target})
    col = {n: i for i, n in enumerate(nouns)}
    rows = []
    for eq in equations:
        row = [0] * len(nouns)
        if eq[0] == "A":
            row[col[eq[1]]] = 1
        else:
            row[col[eq[1]]] += 1
            row[col[eq[2]]] -= 1
        rows.append(row)
    unit = [0] * len(nouns)
    unit[col[target]] = 1
    return int(rank(rows) == rank(rows + [unit]))


def scores(equations, target: str, n_tokens: int, n_sentences: int) -> dict:
    """All rule scores of one prompt."""
    neighbours, anchored = _graph(equations)
    out = {"CT_TOKENS": n_tokens, "CT_SENTENCES": n_sentences, "PD": predecessor_degree(equations, target)}
    for r in (1, 2, 3):
        out[f"OR{r}"] = int(any(target in ball(neighbours, {x}, r) for x in anchored))
    balls = {r: (ball(neighbours, anchored, r), ball(neighbours, {target}, r)) for r in (2, 3)}
    out["TS2"] = int(bool(balls[2][0] & balls[2][1]))
    out["TS3"] = int(bool(balls[3][0] & balls[3][1]))
    a2, t2 = balls[2]
    joined = any((u in a2 and v in t2) or (u in t2 and v in a2) for u in neighbours for v in neighbours[u])
    out["TS2J"] = int(out["TS2"] or joined)
    out["FS"] = int(target in ball(neighbours, anchored, None))
    out["RK"] = rank_unchanged(equations, target)
    return out
