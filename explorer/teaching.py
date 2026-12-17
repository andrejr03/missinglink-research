"""A worked teaching example and illustrative design models. Nothing here is experimental data."""
from difflib import SequenceMatcher
from html import escape
import json
from pathlib import Path
import re

import networkx as nx

ROOT = Path(__file__).parent
M5 = json.loads((ROOT / "fixtures/teaching/m5.json").read_bytes())
EDITS = {
    "K0": ("Neutral instruction", "An instruction in the preamble gives way to an independent price fact in the facts list. The edit changes wording, placement, facts-list sentence count and filler connectivity."),
    "KW": ("Weight wording", "The two word changes replace a weight relation with an independent price equation. This also merges filler components. A response to weight wording remains possible."),
    "KR": ("Redundant price fact", "One noun changes a restatement into an independent price equation, joining two filler components. A response to redundancy remains possible."),
}
LADDER = [
    ("K0", "Neutral instruction in the preamble"),
    ("KQ", "Different neutral sentence in the preamble"),
    ("KN", "Move the neutral sentence to the X slot"),
    ("KW", "Put a weight relation in the X slot"),
    ("KE", "Replace weight wording with an independent price relation"),
    ("KR", "Matched alternative with a redundant price equation"),
    ("KM", "Join the KE fact to its predecessor as one sentence"),
]
STRATA = {"F1": ("2,1", "3,1", "3,2"), "F2": ("1,1", "1,2", "2,1"), "F2L": ("2,3", "3,2")}
STRATUM_PLAN = {"2,1": 96, "3,1": 48, "3,2": 48}


def word_diffs(left, right):
    tokens = [re.findall(r"\s+|[^\s]+", s) for s in (left, right)]
    changes = SequenceMatcher(None, *tokens, autojunk=False).get_opcodes()
    marked = [[], []]
    for op, a, b, c, d in changes:
        for i, words in enumerate((tokens[0][a:b], tokens[1][c:d])):
            content = escape("".join(words))
            if op != "equal" and content.strip():
                content = f'<mark class="diff-{i}">{content}</mark>'
            marked[i].append(content)
    return tuple("".join(parts) for parts in marked)


def prompt_comparison(level):
    left, right = M5["prompts"][level], M5["prompts"]["KE"]
    if level != "K0":
        return word_diffs(left, right)
    # Anchor this moved comparison to the exact public sentences. Repeated
    # introductory words can otherwise align with a different sentence.
    sentences = ("Please read every single one of the notes with care.",
                 "The jacket costs 8 dollars less than the dress.")
    return tuple(escape(text).replace(escape(sentence), f'<mark class="diff-{i}">{escape(sentence)}</mark>', 1)
                 for i, (text, sentence) in enumerate(zip((left, right), sentences, strict=True)))


def graph(cell):
    g = nx.DiGraph()
    g.add_nodes_from(M5["anchors"])
    for a, b, change in (*M5["common_edges"], M5["switch_edges"][cell]):
        g.add_edge(a, b, difference=change)
    return g


def witness_valid(g, prices):
    return (set(prices) == set(g) and all(type(p) is int and p > 0 for p in prices.values()) and
            all(prices[item] == price for item, price in M5["anchors"].items()) and
            all(prices[b] - prices[a] == edge["difference"] for a, b, edge in g.edges.data()))


PATTERNS = ("K0 on q=0", "K0 on q=1", "K0 on σ=0", "K0 on σ=1")


def assignment(arm, sigma, query, pattern=0):
    determinate = sigma == query
    if arm == "aligned":
        return "KE" if determinate else "K0"
    if arm == "reversed":
        return "K0" if determinate else "KE"
    coordinate = query if pattern < 2 else sigma
    return "K0" if coordinate == pattern % 2 else "KE"


def topology(family, switched, stratum):
    """Illustrative mirror chains, independent of any prompt-generation code."""
    s, m = map(int, stratum.split(","))
    g = nx.Graph()
    positions = {}
    if family == "F1":
        x = tuple(("A", *[f"a{i}" for i in range(1, s)], "Q"))
        y = tuple(("B", *[f"b{i}" for i in range(1, m)], "R"))
        for index, (chain, height) in enumerate(((x, 1), (y, 0))):
            positions.update({node: (i, height) for i, node in enumerate(chain)})
            g.add_nodes_from(chain)
            g.add_edges_from(zip(chain, chain[1:]))
        if switched:
            g.remove_edge(x[-2], "Q")
            # This is topology for teaching the loss of the target's anchor.
            g.add_edge("B", x[-2])
        return g, positions
    for prefix, root, target, height in (("x", "A", "Q", 1), ("y", "B", "R", 0)):
        chain = (root, *[f"{prefix}{i}" for i in range(1, s+m+1)], target)
        positions.update({node: (i, height) for i, node in enumerate(chain)})
        g.add_edges_from(zip(chain, chain[1:]))
    if switched:
        g.remove_edge(f"x{s}", f"x{s+1}")
        g.remove_edge(f"y{s}", f"y{s+1}")
        g.add_edges_from(((f"x{s}", f"y{s+1}"), (f"y{s}", f"x{s+1}")))
    return g, positions
