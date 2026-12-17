"""Problem bases, wording levels, rendered prompts and labels.

A base has four cells (sigma, q). sigma selects which of two matched structures holds, q selects the queried item, and the
price is determined exactly when sigma == q. A wording level changes one sentence that never affects the answer."""

from dataclasses import dataclass, field
from hashlib import sha256
import json

from . import algebra
from .rng import Stream

MAX_ATTEMPTS = 1000
LEVELS = ("K0", "KQ", "KN", "KW", "KR", "KE", "KM")
SIGMA_Q = ((0, 0), (0, 1), (1, 0), (1, 1))

# Fixed texts of every prompt.
INTRO = "These notes describe a small shop."
PAD = "Please read every single one of the notes with care."
RULE = ("Every price is a positive whole number of dollars, with no upper limit. "
        "Each item has exactly one price. Use only the facts listed.")


def question(target: str) -> str:
    return (f"Question: Is there enough information to determine the price of the {target}? "
            "Answer Yes or No.")


class Exhausted(Exception):
    """Attempts 0-999 all failed the eligibility rules."""

    def __init__(self, index: int):
        super().__init__(f"EXHAUSTED at index {index}")
        self.index = index


@dataclass(frozen=True)
class Config:
    family: str            # F1, F2, F2L
    stratum: tuple         # F1 (d, cut); F2/F2L (s, m)
    pool: tuple            # nouns of the pool, sorted
    core_base: int         # 1 for R1/R2, 3 for R3/R4

    def __post_init__(self):
        if self.family == "F1":
            if self.stratum not in ((2, 1), (3, 1), (3, 2)):
                raise ValueError("invalid F1 stratum")
        elif self.family == "F2":
            if self.stratum not in ((1, 1), (1, 2), (2, 1)):
                raise ValueError("invalid F2 stratum")
        elif self.family == "F2L":
            if self.stratum not in ((2, 3), (3, 2)):
                raise ValueError("invalid F2L stratum")
        else:
            raise ValueError("unknown family")
        if self.core_base not in (1, 3):
            raise ValueError("core wording base must be 1 or 3")


@dataclass
class Proposal:
    config: Config
    path: str
    attempt: int
    entities: dict          # role -> noun, in draw order
    numbers: list           # all drawn numbers, in draw order
    slots: list             # core slot descriptors
    wording: list           # wording variants: core slots, then w1, 3 - w1, w2
    order: list             # text order (ints and "F", "G")
    k1: int = 0
    k2: int = 0
    norm_key: str = field(default="")

    @property
    def nc(self) -> int:
        return len(self.slots)


def _roles(prefix: str, count: int) -> list[str]:
    return [f"{prefix}{i}" for i in range(count)]


def propose(seed: str, stream: str, index: int, attempt: int, config: Config) -> Proposal:
    """Draw one complete proposal on path <stream>|<index:05d>|<attempt:04d>."""
    if not 0 <= index <= 99999 or not 0 <= attempt < MAX_ATTEMPTS:
        raise ValueError("index or attempt out of range")
    path = f"{stream}|{index:05d}|{attempt:04d}"
    rng = Stream(seed, path)
    base = config.core_base
    if config.family == "F1":
        d, cut = config.stratum
        roles = _roles("a", 4) + _roles("b", 4) + _roles("f", 4)
        drawn = rng.sample(config.pool, 12)
        ent = dict(zip(roles, drawn))
        c_a = rng.between(10, 60)
        c_b = rng.between(10, 60)
        ka = [rng.between(2, 9) for _ in range(3)]
        kb = [rng.between(2, 9) for _ in range(3)]
        k1 = rng.between(2, 9)
        k2 = rng.between(2, 9)
        numbers = [c_a, c_b, *ka, *kb, k1, k2]
        slots = [("ANCHOR", "a0", c_a), ("ANCHOR", "b0", c_b)]
        for i in (1, 2, 3):
            if i == cut:
                continue
            slots.append(("EDGE", f"a{i}", f"a{i - 1}", ka[i - 1]))
            slots.append(("EDGE", f"b{i}", f"b{i - 1}", kb[i - 1]))
        slots.append(("SWAP", ("EDGE", f"a{cut}", f"a{cut - 1}", ka[cut - 1]),
                      ("EDGE", f"b{cut}", f"b{cut - 1}", kb[cut - 1])))
        wording = []
        for slot in slots:
            wording.append(0 if slot[0] == "ANCHOR" else base + rng.coin())
    else:
        s, m = config.stratum
        roles = (_roles("a", s + 1) + _roles("b", s + 1) + _roles("p", m + 1)
                 + _roles("r", m + 1) + _roles("f", 4))
        drawn = rng.sample(config.pool, 2 * (s + m + 2) + 4)
        ent = dict(zip(roles, drawn))
        c = rng.between(10, 60)
        ks = [rng.between(2, 9) for _ in range(s)]
        km = [rng.between(2, 9) for _ in range(m)]
        link = rng.between(2, 9)
        k1 = rng.between(2, 9)
        k2 = rng.between(2, 9)
        numbers = [c, *ks, *km, link, k1, k2]
        slots = [("ANCHOR", "a0", c)]
        for stub in ("a", "b"):
            for i in range(1, s + 1):
                slots.append(("EDGE", f"{stub}{i}", f"{stub}{i - 1}", ks[i - 1]))
        for suffix in ("p", "r"):
            for i in range(1, m + 1):
                slots.append(("EDGE", f"{suffix}{i}", f"{suffix}{i - 1}", km[i - 1]))
        # LINK_P: child p0, parent a_s (sigma 0) or b_s (sigma 1); LINK_R exchanged.
        slots.append(("LINK", "p0", (f"a{s}", f"b{s}"), link))
        slots.append(("LINK", "r0", (f"b{s}", f"a{s}"), link))
        wording = []
        for slot in slots:
            if slot[0] == "ANCHOR":
                wording.append(0)
            elif slot[0] == "LINK" and slot[1] == "r0":
                wording.append(wording[-1])          # LINK_R copies LINK_P without a draw
            else:
                wording.append(base + rng.coin())
    w1 = 1 + rng.coin()
    w2 = 1 + rng.coin()
    nc = len(slots)
    order = rng.shuffle([*range(nc), "F", "G"])
    prop = Proposal(config=config, path=path, attempt=attempt, entities=ent, numbers=numbers,
                    slots=slots, wording=[*wording, w1, 3 - w1, w2], order=order, k1=k1, k2=k2)
    prop.norm_key = norm_key(config.family, config.stratum, numbers, prop.wording, order)
    return prop


def norm_key(family, stratum, numbers, wording, order) -> str:
    """Digest of everything but the item names. No two bases share one."""
    value = [family, list(stratum), list(numbers), list(wording), list(order)]
    return sha256(json.dumps(value, separators=(",", ":")).encode("ascii")).hexdigest()


def eligible(prop: Proposal, exclusion) -> bool:
    """Reject unequal name lengths and final link facts in F2 and F2L, and any repeated base."""
    cfg = prop.config
    if cfg.family in ("F2", "F2L"):
        s = cfg.stratum[0]
        if len(prop.entities[f"a{s}"]) != len(prop.entities[f"b{s}"]):
            return False
        last = prop.order[-1]
        if last in (prop.nc - 2, prop.nc - 1):     # LINK_P, LINK_R
            return False
    return prop.norm_key not in exclusion


def first_accepted(seed: str, stream: str, index: int, config: Config, exclusion) -> Proposal:
    for attempt in range(MAX_ATTEMPTS):
        prop = propose(seed, stream, index, attempt, config)
        if eligible(prop, exclusion):
            return prop
    raise Exhausted(index)


# ---------------------------------------------------------------- rendering

def clause_text(clause) -> str:
    kind = clause[0]
    if kind == "ANCHOR":
        _, x, c = clause
        return f"The {x} costs {c} dollars"
    if kind == "PRICE":
        _, x, y, k, w = clause
        return {1: f"The {x} costs {k} dollars more than the {y}",
                2: f"The {y} costs {k} dollars less than the {x}",
                3: f"The price of the {x} is {k} dollars higher than the price of the {y}",
                4: f"The price of the {y} is {k} dollars lower than the price of the {x}"}[w]
    if kind == "WEIGHT":
        _, x, y, k, w = clause
        return {1: f"The {x} weighs {k} grams more than the {y}",
                2: f"The {y} weighs {k} grams less than the {x}"}[w]
    if kind == "NEUTRAL":
        _, x, y = clause
        return f"The {x} is kept on a shelf near the {y}"
    raise ValueError("unknown clause kind")


def sentence_text(sentence) -> str:
    if len(sentence) == 1:
        return clause_text(sentence[0]) + "."
    if len(sentence) == 2:
        first, second = (clause_text(c) for c in sentence)
        if not second.startswith("The "):
            raise ValueError("merge second sentence must start with The")
        return f"{first}; the {second[4:]}."
    raise ValueError("a sentence holds one or two clauses")


def render(preamble, sentences, target: str) -> str:
    """The three lines of a prompt."""
    head = INTRO
    if preamble == "PAD":
        head += " " + PAD
    elif preamble != "NONE":
        head += " " + sentence_text([preamble])
    head += " " + RULE
    facts = "Facts: " + " ".join(sentence_text(s) for s in sentences)
    return f"{head}\n{facts}\n{question(target)}"


def equations_of(sentences) -> list:
    """The price equations in text order."""
    eqs = []
    for sentence in sentences:
        for clause in sentence:
            if clause[0] == "ANCHOR":
                eqs.append(["A", clause[1], clause[2]])
            elif clause[0] == "PRICE":
                eqs.append(["R", clause[1], clause[2], clause[3]])
    return eqs


def core_clause(prop: Proposal, j: int, sigma: int) -> list:
    slot = prop.slots[j]
    w = prop.wording[j]
    ent = prop.entities
    if slot[0] == "ANCHOR":
        return ["ANCHOR", ent[slot[1]], slot[2]]
    if slot[0] == "SWAP":
        slot = slot[1 + sigma]
    if slot[0] == "EDGE":
        return ["PRICE", ent[slot[1]], ent[slot[2]], slot[3], w]
    if slot[0] == "LINK":
        return ["PRICE", ent[slot[1]], ent[slot[2][sigma]], slot[3], w]
    raise ValueError("unknown slot")


def cell_content(prop: Proposal, level: str, sigma: int, q: int):
    """Preamble, sentences and target for one cell."""
    if level not in LEVELS or sigma not in (0, 1) or q not in (0, 1):
        raise ValueError("invalid cell")
    ent = prop.entities
    nc = prop.nc
    w1, x_w, w2 = prop.wording[nc], prop.wording[nc + 1], prop.wording[nc + 2]
    f0, f1, f2, f3 = (ent[f"f{i}"] for i in range(4))
    filler1 = ["PRICE", f1, f0, prop.k1, w1]
    filler2 = ["PRICE", f3, f2, prop.k2, w2]
    x = {"KN": ["NEUTRAL", f1, f2],
         "KW": ["WEIGHT", f1, f2, prop.k1, x_w],
         "KR": ["PRICE", f1, f0, prop.k1, x_w],
         "KE": ["PRICE", f1, f2, prop.k1, x_w],
         "KM": ["PRICE", f1, f2, prop.k1, x_w]}.get(level)
    sentences = []
    for unit in prop.order:
        if unit == "F":
            if level in ("K0", "KQ"):
                sentences.append([filler1])
            elif level == "KM":
                sentences.append([filler1, x])
            else:
                sentences.append([filler1])
                sentences.append([x])
        elif unit == "G":
            sentences.append([filler2])
        else:
            sentences.append([core_clause(prop, unit, sigma)])
    preamble = {"K0": "PAD", "KQ": ["NEUTRAL", f1, f2]}.get(level, "NONE")
    cfg = prop.config
    if cfg.family == "F1":
        d = cfg.stratum[0]
        target = ent[f"a{d}" if q == 0 else f"b{d}"]
    else:
        m = cfg.stratum[1]
        target = ent[f"p{m}" if q == 0 else f"r{m}"]
    return preamble, sentences, target


@dataclass(frozen=True)
class Identity:
    """Name and position of one base."""
    split: str
    panel: object
    index: int
    stratum_index: int

    @property
    def base_id(self) -> str:
        return f"{self.split}-{self.index:05d}"


def build_row(prop: Proposal, ident: Identity, cell: str) -> dict:
    """One prompt with its label. Rank, reachability, witnesses and the design must agree on the label."""
    level, sq = cell.split("-")
    sigma, q = int(sq[0]), int(sq[1])
    preamble, sentences, target = cell_content(prop, level, sigma, q)
    prompt = render(preamble, sentences, target)
    equations = equations_of(sentences)
    rank, rank_aug, rank_t = algebra.ranks(equations, target)
    label = 1 if sigma == q else 0
    if rank != rank_aug:
        raise algebra.InvariantError("inconsistent system")
    rank_det = rank_t == rank
    w0, w1 = algebra.witnesses(equations)
    witness_det = w0[target] == w1[target]
    if not (rank_det == algebra.reachable(equations, target) == witness_det == bool(label)):
        raise algebra.InvariantError("rank, reachability, witness and sigma = q labels differ")
    return {"base_id": ident.base_id, "cell": cell, "equations": equations, "family": prop.config.family, "label": label,
            "norm_key": prop.norm_key, "preamble": preamble, "prompt": prompt, "sentences": sentences,
            "stratum_index": ident.stratum_index, "target": target}


def cells_for(levels) -> list[str]:
    """Canonical cell order: level order, then sigma q = 00, 01, 10, 11."""
    return [f"{lv}-{s}{q}" for lv in LEVELS if lv in levels for s, q in SIGMA_Q]


# ---------------------------------------------------------------- structure classes and training cells

STRATA = {"F1": ((2, 1), (3, 1), (3, 2)), "F2": ((1, 1), (1, 2), (2, 1)), "F2L": ((2, 3), (3, 2))}
PATTERN_CELLS = {  # pattern -> (determinate cell that carries KE, indeterminate cell that carries KE)
    "P0": ("00", "01"), "P1": ("00", "10"), "P2": ("11", "01"), "P3": ("11", "10"),
}


def pattern_cells(pattern: str) -> list[str]:
    """Four training cells in which KE and K0 each occur once per class."""
    pos_high, neg_high = PATTERN_CELLS[pattern]
    pos_other = ({"00", "11"} - {pos_high}).pop()
    neg_other = ({"01", "10"} - {neg_high}).pop()
    cells = {f"KE-{pos_high}", f"KE-{neg_high}", f"K0-{pos_other}", f"K0-{neg_other}"}
    return [c for c in cells_for(("K0", "KE")) if c in cells]
