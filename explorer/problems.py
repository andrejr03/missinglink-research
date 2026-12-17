"""Exact price arithmetic for study prompts. Deterministic, standard library only, no model involved."""
from collections import deque
from dataclasses import dataclass
import re

ANCHOR = re.compile(r"The (\w+) costs (\d+) dollars")
LINK = re.compile(r"The (\w+) costs (\d+) dollars (more|less) than the (\w+)")
WEIGHT = re.compile(r"The (\w+) weighs \d+ grams (?:more|less) than the (\w+)")
TARGET = re.compile(r"determine the price of the (\w+)\?")


@dataclass(frozen=True)
class Fact:
    text: str
    kind: str  # "price", "difference" or "weight"
    items: tuple
    value: int | None  # stated price, or price(items[0]) - price(items[1])

    @property
    def label(self):
        return "-".join(self.items)

    def holds(self, prices):
        """True or False when every item is priced, otherwise None. Weight facts never constrain a price."""
        if self.kind == "weight" or any(item not in prices for item in self.items):
            return None
        if self.kind == "price":
            return prices[self.items[0]] == self.value
        return prices[self.items[0]] - prices[self.items[1]] == self.value


@dataclass(frozen=True)
class Problem:
    preamble: str
    facts: tuple
    target: str

    @property
    def items(self):
        return tuple(dict.fromkeys(item for fact in self.facts for item in fact.items))

    @property
    def price_facts(self):
        return tuple(fact for fact in self.facts if fact.kind != "weight")


def parse(prompt):
    preamble, body, question = prompt.split("\n")
    if not body.startswith("Facts: "):
        raise ValueError("The prompt has no facts list")
    facts = []
    for sentence in re.findall(r"[^.]+\.", body.removeprefix("Facts: ")):
        sentence = sentence.strip()
        clause = sentence.removesuffix(".")
        if match := LINK.fullmatch(clause):
            a, amount, direction, b = match.groups()
            facts.append(Fact(sentence, "difference", (a, b), int(amount) * (1 if direction == "more" else -1)))
        elif match := ANCHOR.fullmatch(clause):
            facts.append(Fact(sentence, "price", (match[1],), int(match[2])))
        elif match := WEIGHT.fullmatch(clause):
            facts.append(Fact(sentence, "weight", match.groups(), None))
        else:
            raise ValueError("The prompt contains an unknown statement")
    return Problem(preamble, tuple(facts), TARGET.search(question)[1])


def neighbours(problem):
    links = {item: [] for item in problem.items}
    for fact in problem.facts:
        if fact.kind == "difference":
            a, b = fact.items
            links[a].append((b, -fact.value, fact))
            links[b].append((a, fact.value, fact))
    return links


def component(problem, start):
    """Items joined to start by price differences, with each price relative to start and the fact that reached it."""
    links, offsets, via = neighbours(problem), {start: 0}, {start: None}
    queue = deque([start])
    while queue:
        here = queue.popleft()
        for item, change, fact in links[here]:
            if item not in offsets:
                offsets[item], via[item] = offsets[here] + change, (here, fact)
                queue.append(item)
    return offsets, via


def components(problem):
    groups, seen = [], set()
    for item in problem.items:
        if item not in seen:
            group = tuple(component(problem, item)[0])
            seen.update(group)
            groups.append(group)
    return groups


def stated(problem):
    return {fact.items[0]: fact.value for fact in problem.facts if fact.kind == "price"}


def determined_price(problem, item=None):
    """The unique price, or None when the item has no link to a stated price."""
    item = item or problem.target
    offsets, _ = component(problem, item)
    values = {price - offsets[anchor] for anchor, price in stated(problem).items() if anchor in offsets}
    if len(values) > 1:
        raise ValueError("The stated facts contradict each other")
    return values.pop() if values else None


def chain(problem):
    """Path from a stated price to the target as (item, price, fact)."""
    offsets, _ = component(problem, problem.target)
    anchor = next((item for item in stated(problem) if item in offsets), None)
    if anchor is None:
        return []
    _, via = component(problem, anchor)
    path, item = [], problem.target
    while item is not None:
        step = via[item]
        path.append((item, determined_price(problem, item), step[1] if step else
                     next(f for f in problem.facts if f.kind == "price" and f.items == (item,))))
        item = step[0] if step else None
    return path[::-1]


def lowest_target(problem):
    """Smallest price of a free target that keeps every linked item at one dollar or more."""
    return 1 - min(component(problem, problem.target)[0].values())


def full_assignment(problem, target_price=None):
    """Price every item. Free groups start at their lowest positive prices. The target's group may be moved."""
    prices = {}
    for group in components(problem):
        offsets, _ = component(problem, group[0])
        base = determined_price(problem, group[0])
        if base is None:
            base = 1 - min(offsets.values())
        if problem.target in group and target_price is not None:
            base = target_price - offsets[problem.target]
        prices.update({item: base + change for item, change in offsets.items()})
    return prices


def complete(problem, assignment):
    """Add each omitted item linked to the target that the given prices and the stated facts force."""
    prices = dict(assignment)
    offsets, _ = component(problem, problem.target)
    known = next((item for item in offsets if item in prices), None)
    if known is not None:
        for item, change in offsets.items():
            prices.setdefault(item, prices[known] + change - offsets[known])
    return prices


def assignment_errors(problem, assignment):
    """Reasons why a proposed price list cannot satisfy the prompt. An empty list means that it can."""
    prices = complete(problem, assignment)
    errors = [f"{fact.text} (violated)" for fact in problem.facts if fact.holds(prices) is False]
    return errors + [f"The {item} would cost {price} dollars (not positive)" for item, price in prices.items()
                     if type(price) is not int or price < 1]


def witness_valid(problem, response):
    """Check a stated price (YES) or a pair of price lists (NO) against the prompt."""
    if response["answer"] == "YES":
        return response["solution"] is not None and response["solution"] == determined_price(problem)
    pair = response["assignments"]
    if response["answer"] != "NO" or not pair or len(pair) != 2:
        return False
    return (all(problem.target in prices and not assignment_errors(problem, prices) for prices in pair) and
            pair[0][problem.target] != pair[1][problem.target])


def missing_citations(problem, cited):
    """Cited facts that match no price statement in the prompt."""
    known = {frozenset(fact.items) for fact in problem.price_facts}
    return [name for name in cited if frozenset(name.split("-")) not in known]
