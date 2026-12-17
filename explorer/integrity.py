"""Digest and validation helpers shared by the evidence readers."""
from hashlib import sha256
import re


class BundleError(ValueError):
    """Validation failure whose message contains no input content."""


def require(condition, reason):
    if not condition:
        raise BundleError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def hash_string(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None
