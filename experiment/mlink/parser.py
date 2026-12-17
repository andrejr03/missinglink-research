"""Independent parser: recovers every statement from a prompt's text alone. Written separately from the generator."""

import re
from pathlib import Path

INTRO = "These notes describe a small shop."
PAD = "Please read every single one of the notes with care."
RULE = (
    "Every price is a positive whole number of dollars, with no upper limit. "
    "Each item has exactly one price. Use only the facts listed."
)
NOUNS = frozenset(Path(__file__).with_name("nouns.txt").read_text(encoding="ascii").splitlines())

BYTE_ERROR = re.compile(rb"[^\x20-\x7e\n]")
N = r"([a-z]+)"
NUMBER = r"([0-9]+)"
QUESTION = re.compile(
    rf"Question: Is there enough information to determine the price of the {N}"
    r"\? Answer Yes or No\."
)
NEUTRAL = re.compile(rf"{N} is kept on a shelf near the {N}")
ANCHOR = re.compile(rf"{N} costs {NUMBER} dollars")
PRICE_COSTS = re.compile(rf"{N} costs {NUMBER} dollars (more|less) than the {N}")
PRICE_OF = re.compile(
    rf"price of the {N} is {NUMBER} dollars (higher|lower) than the price of the {N}"
)
WEIGHT = re.compile(rf"{N} weighs {NUMBER} grams (more|less) than the {N}")
RELATIONS = (
    (PRICE_COSTS, "PRICE", "less", 1),
    (PRICE_OF, "PRICE", "lower", 3),
    (WEIGHT, "WEIGHT", "less", 1),
)
ANCHOR_NUMBERS = {str(value): value for value in range(10, 61)}
RELATION_NUMBERS = {str(value): value for value in range(2, 10)}


class Rejection(ValueError):
    """The prompt cannot be parsed."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _check_nouns(first: str, second: str | None = None) -> None:
    if first not in NOUNS or (second is not None and second not in NOUNS):
        raise Rejection("NOUN")
    if first == second:
        raise Rejection("REPEATED_NOUN")


def _number(spelling: str, allowed: dict[str, int]) -> int:
    if spelling not in allowed:
        raise Rejection("NUMBER")
    return allowed[spelling]


def _clause(body: str, *, price_only: bool = False) -> list:
    for pattern, kind, reverse_word, variant in RELATIONS:
        if price_only and kind != "PRICE":
            continue
        if match := pattern.fullmatch(body):
            first, spelling, direction, second = match.groups()
            _check_nouns(first, second)
            value = _number(spelling, RELATION_NUMBERS)
            if direction == reverse_word:
                first, second = second, first
                variant += 1
            return [kind, first, second, value, variant]
    if not price_only:
        if match := ANCHOR.fullmatch(body):
            noun, spelling = match.groups()
            _check_nouns(noun)
            return ["ANCHOR", noun, _number(spelling, ANCHOR_NUMBERS)]
        if match := NEUTRAL.fullmatch(body):
            first, second = match.groups()
            _check_nouns(first, second)
            return ["NEUTRAL", first, second]
    raise Rejection("SYNTAX")


def _preamble(line: str) -> None | str | list:
    if line == f"{INTRO} {RULE}":
        return None
    start, end = f"{INTRO} ", f" {RULE}"
    if not line.startswith(start) or not line.endswith(end):
        raise Rejection("SYNTAX")
    preamble = line[len(start):-len(end)]
    if preamble == PAD:
        return "PAD"
    if preamble.startswith("The ") and preamble.endswith("."):
        if match := NEUTRAL.fullmatch(preamble[4:-1]):
            first, second = match.groups()
            _check_nouns(first, second)
            return ["NEUTRAL", first, second]
    raise Rejection("SYNTAX")


def parse(prompt: bytes) -> dict:
    """Return canonical clauses or raise Rejection with a stable code."""
    if BYTE_ERROR.search(prompt):
        raise Rejection("BYTE")
    lines = prompt.decode("ascii").split("\n")
    if len(lines) != 3:
        raise Rejection("SYNTAX")
    preamble_line, facts, question = lines
    preamble = _preamble(preamble_line)
    if not facts.startswith("Facts: ") or not facts.endswith("."):
        raise Rejection("SYNTAX")

    sentences = []
    for sentence in facts[7:-1].split(". "):
        if not sentence.startswith("The "):
            raise Rejection("SYNTAX")
        bodies = sentence[4:].split("; the ")
        if len(bodies) > 2:
            raise Rejection("SYNTAX")
        sentences.append([_clause(body, price_only=len(bodies) == 2) for body in bodies])

    match = QUESTION.fullmatch(question)
    if match is None:
        raise Rejection("SYNTAX")
    target = match[1]
    _check_nouns(target)
    return {"preamble": preamble, "sentences": sentences, "target": target}
