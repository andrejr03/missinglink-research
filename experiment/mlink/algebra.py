"""Exact decisions about price systems: rational rank, reachability and pairs of witness price lists."""

from collections import deque
from fractions import Fraction


class InvariantError(RuntimeError):
    """A generated prompt violates a design invariant. Generation stops."""


def equation_nouns(equations) -> list[str]:
    seen = []
    for eq in equations:
        for noun in (eq[1:2] if eq[0] == "A" else eq[1:3]):
            if noun not in seen:
                seen.append(noun)
    return sorted(seen)


def _rank(rows: list[list[Fraction]]) -> int:
    rows = [list(r) for r in rows]
    rank = 0
    width = len(rows[0]) if rows else 0
    for col in range(width):
        pivot = next((i for i in range(rank, len(rows)) if rows[i][col] != 0), None)
        if pivot is None:
            continue
        rows[rank], rows[pivot] = rows[pivot], rows[rank]
        p = rows[rank][col]
        for i in range(len(rows)):
            if i != rank and rows[i][col] != 0:
                f = rows[i][col] / p
                rows[i] = [a - f * b for a, b in zip(rows[i], rows[rank])]
        rank += 1
    return rank


def ranks(equations, target: str) -> tuple[int, int, int]:
    """Exact rational ranks of A, [A|b] and A with the target unit row appended."""
    cols = equation_nouns(equations)
    if target not in cols:
        raise InvariantError("target does not occur in any equation")
    index = {noun: i for i, noun in enumerate(cols)}
    a_rows, ab_rows = [], []
    for eq in equations:
        row = [Fraction(0)] * len(cols)
        if eq[0] == "A":
            row[index[eq[1]]] = Fraction(1)
            rhs = Fraction(eq[2])
        else:
            row[index[eq[1]]] += 1
            row[index[eq[2]]] -= 1
            rhs = Fraction(eq[3])
        a_rows.append(row)
        ab_rows.append(row + [rhs])
    unit = [Fraction(0)] * len(cols)
    unit[index[target]] = Fraction(1)
    return _rank(a_rows), _rank(ab_rows), _rank(a_rows + [unit])


def _adjacency(equations):
    adj: dict[str, list[tuple[int, str, int]]] = {n: [] for n in equation_nouns(equations)}
    for i, eq in enumerate(equations):
        if eq[0] == "R":
            child, parent, k = eq[1], eq[2], eq[3]
            adj[parent].append((i, child, k))    # child = parent + k
            adj[child].append((i, parent, -k))   # parent = child - k
    return adj


def witnesses(equations) -> tuple[dict, dict]:
    """Two price lists: anchored components follow the anchor; elsewhere the smallest value is 100 / 101."""
    adj = _adjacency(equations)
    anchors: dict[str, int] = {}
    for eq in equations:
        if eq[0] == "A":
            if eq[1] in anchors and anchors[eq[1]] != eq[2]:
                raise InvariantError("conflicting anchors")
            anchors[eq[1]] = eq[2]
    w0: dict[str, int] = {}
    w1: dict[str, int] = {}
    for start in sorted(adj):
        if start in w0:
            continue
        rel = {start: 0}
        queue = deque([start])
        while queue:
            x = queue.popleft()
            for _, y, d in adj[x]:
                if y in rel:
                    if rel[y] != rel[x] + d:
                        raise InvariantError("inconsistent price system")
                else:
                    rel[y] = rel[x] + d
                    queue.append(y)
        anchored = [x for x in rel if x in anchors]
        if anchored:
            shifts = {anchors[x] - rel[x] for x in anchored}
            if len(shifts) != 1:
                raise InvariantError("inconsistent anchors in one component")
            shift = shifts.pop()
            for x in rel:
                w0[x] = w1[x] = rel[x] + shift
        else:
            low = min(rel.values())
            for x in rel:
                w0[x] = rel[x] - low + 100
                w1[x] = rel[x] - low + 101
    for w in (w0, w1):
        if any(v <= 0 for v in w.values()):
            raise InvariantError("no positive witness")
        check_witness(equations, w)
    return dict(sorted(w0.items())), dict(sorted(w1.items()))


def check_witness(equations, w) -> None:
    for eq in equations:
        ok = w[eq[1]] == eq[2] if eq[0] == "A" else w[eq[1]] - w[eq[2]] == eq[3]
        if not ok:
            raise InvariantError("witness violates an equation")


def reachable(equations, target: str) -> bool:
    """Union-find style reachability: the target's component holds an anchored noun."""
    adj = _adjacency(equations)
    anchored = {eq[1] for eq in equations if eq[0] == "A"}
    seen = {target}
    queue = deque([target])
    while queue:
        x = queue.popleft()
        if x in anchored:
            return True
        for _, y, _ in adj[x]:
            if y not in seen:
                seen.add(y)
                queue.append(y)
    return False
