"""The 155 item names and their fixed division into a training pool (100) and a disjoint test pool (55)."""

from functools import lru_cache
import hashlib
from pathlib import Path

from .rng import Stream, public_seed

NOUN_HASH = "135543e93bc75439141979470e488830b64d12fb23264a2df14a114a6c9233fc"
POOL_HASHES = {"A": "8a84d361f60a235dea3ba56e6fe7220e4c3540e717c70ae32e393c2d6ec75ebb",
               "B": "db849e3304768ee2b0421b3a90be10df48d9502c479a6743cc9209661d73611d"}
POOL_A_SIZE = 100


@lru_cache(maxsize=1)
def nouns() -> tuple[str, ...]:
    data = Path(__file__).with_name("nouns.txt").read_bytes()
    if hashlib.sha256(data).hexdigest() != NOUN_HASH:
        raise ValueError("the noun list differs from its recorded digest")
    return tuple(data.decode("ascii").split())


@lru_cache(maxsize=1)
def pools() -> dict[str, tuple[str, ...]]:
    """Pool A is the first 100 names of a fixed shuffle, pool B the rest. Each is sorted."""
    shuffled = Stream(public_seed(NOUN_HASH), "PART").shuffle(nouns())
    out = {"A": tuple(sorted(shuffled[:POOL_A_SIZE])), "B": tuple(sorted(shuffled[POOL_A_SIZE:]))}
    for name, pool in out.items():
        if hashlib.sha256("".join(n + "\n" for n in pool).encode("ascii")).hexdigest() != POOL_HASHES[name]:
            raise ValueError(f"pool {name} differs from its recorded digest")
    return out
