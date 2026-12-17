"""Deterministic pseudorandom streams from SHA-256 in counter mode."""

import hashlib
import re

PREFIX = "missinglink-v3.1"      # part of every stream's name; changing it changes every prompt
SEED_RE = re.compile(r"[0-9a-f]{32}")
TWO64 = 1 << 64


class Stream:
    """One stream (seed, path). Blocks j = 0, 1, ... each give four big-endian 64-bit words."""

    def __init__(self, seed: str, path: str):
        if not SEED_RE.fullmatch(seed) or not path.isascii():
            raise ValueError("a stream needs 32 lower-case hex characters and an ASCII path")
        self.seed, self.path = seed, path
        self._block = 0
        self._words: list[int] = []

    def word(self) -> int:
        if not self._words:
            digest = hashlib.sha256(f"{PREFIX}|rng|{self.seed}|{self.path}|{self._block}".encode("ascii")).digest()
            self._block += 1
            self._words = [int.from_bytes(digest[i:i + 8], "big") for i in (24, 16, 8, 0)]
        return self._words.pop()

    def below(self, n: int) -> int:
        """Uniform integer in [0, n), by rejection."""
        limit = TWO64 - (TWO64 % n)
        while True:
            w = self.word()
            if w < limit:
                return w % n

    def between(self, a: int, b: int) -> int:
        return a + self.below(b - a + 1)

    def shuffle(self, values) -> list:
        v = list(values)
        for i in range(len(v) - 1, 0, -1):
            j = self.below(i + 1)
            v[i], v[j] = v[j], v[i]
        return v

    def sample(self, values, k: int) -> list:
        v = list(values)
        if not 0 <= k <= len(v):
            raise ValueError("sample size out of range")
        for i in range(k):
            j = i + self.below(len(v) - i)
            v[i], v[j] = v[j], v[i]
        return v[:k]

    def coin(self) -> int:
        return self.below(2)


def public_seed(noun_hash: str) -> str:
    return hashlib.sha256(f"{PREFIX}|public-seed|{noun_hash}".encode("ascii")).hexdigest()[:32]
