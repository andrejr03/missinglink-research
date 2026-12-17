"""Token invariants of every problem base.

Per base: equal token count over all generated cells, wrapped and unwrapped;
KW->KE 2, KR->KE 1, KM->KE 2 differing token ids; KQ and KN equal raw word bags.
Pairs compare the cells of the same sigma-q. Words are maximal runs of
characters other than space and LF.
"""

from collections import Counter, defaultdict
import re


DIFFERING = {"KW": 2, "KR": 1, "KM": 2}
_WORD = re.compile(r"[^ \n]+")


class InvariantError(ValueError):
    """At least one base failed a token invariant."""

    def __init__(self, failures):
        super().__init__(f"{len(failures)} token invariant failure(s): {failures[:5]}")
        self.failures = failures


def word_bag(text: str) -> Counter:
    return Counter(_WORD.findall(text))


def differing_positions(a, b) -> int | None:
    """Number of positions with different ids; None if the lengths differ."""
    if len(a) != len(b):
        return None
    return sum(x != y for x, y in zip(a, b))


def check_base(cells) -> list[str]:
    """``cells``: (cell, user_text, wrapped_ids, unwrapped_ids) of one base. Returns failure codes."""
    failures = []
    cells = list(cells)
    if len({len(c[2]) for c in cells}) > 1:
        failures.append("WRAPPED_COUNT")
    if len({len(c[3]) for c in cells}) > 1:
        failures.append("UNWRAPPED_COUNT")
    by = {cell: (text, wrapped) for cell, text, wrapped, _ in cells}
    sqs = sorted({cell.split("-")[1] for cell in by})
    for sq in sqs:
        ke = by.get(f"KE-{sq}")
        for level, expected in DIFFERING.items():
            other = by.get(f"{level}-{sq}")
            if other is None or ke is None:
                continue
            if differing_positions(other[1], ke[1]) != expected:
                failures.append(f"{level}_KE_{sq}")
        kq, kn = by.get(f"KQ-{sq}"), by.get(f"KN-{sq}")
        if kq is not None and kn is not None and word_bag(kq[0]) != word_bag(kn[0]):
            failures.append(f"KQ_KN_BAG_{sq}")
    return failures


def check(rows) -> dict[str, list[str]]:
    """``rows``: (base_id, cell, user_text, wrapped_ids, unwrapped_ids). Base -> failures."""
    grouped = defaultdict(list)
    for base_id, cell, text, wrapped, unwrapped in rows:
        grouped[base_id].append((cell, text, tuple(wrapped), tuple(unwrapped)))
    return {base_id: failures for base_id, items in grouped.items() if (failures := check_base(items))}


def require(rows) -> None:
    failures = check(rows)
    if failures:
        raise InvariantError(sorted(f"{base}:{code}" for base, codes in failures.items() for code in codes))
