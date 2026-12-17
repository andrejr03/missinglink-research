"""Chat wrapper and tokenisation with the pinned Qwen2.5 tokenizer. Both tokenizer files are checked before use."""

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path

TOKENIZER_JSON_SHA256 = "c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539"
TOKENIZER_CONFIG_SHA256 = "5b5d4f65d0acd3b2d56a35b56d374a36cbc1c8fa5cf3b3febbbfabf22f359583"
SYSTEM_MESSAGE = "You are a helpful assistant."
PREFIX = "<|im_start|>system\n" + SYSTEM_MESSAGE + "<|im_end|>\n<|im_start|>user\n"
SUFFIX = "<|im_end|>\n<|im_start|>assistant\n"
LAST_FIVE = (151645, 198, 151644, 77091, 198)       # the position that is read is always the same token


class TokenError(ValueError):
    """The tokenizer files or a wrapped prompt differ from what the study used."""


def wrap(user_text: str) -> str:
    if not user_text.isascii():
        raise TokenError("user text must be ASCII")
    return PREFIX + user_text + SUFFIX


@dataclass(frozen=True)
class Encoded:
    wrapped: str
    ids: tuple[int, ...]


def _verified(path: Path, digest: str) -> bytes:
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise TokenError(f"{path.name}: SHA-256 differs from the pinned tokenizer")
    return data


class Tokenizer:
    """The pinned tokenizer and chat template, loaded from verified bytes."""

    def __init__(self, tokenizer_dir):
        from jinja2.sandbox import ImmutableSandboxedEnvironment
        from tokenizers import Tokenizer as Fast
        directory = Path(tokenizer_dir)
        self._tokenizer = Fast.from_str(_verified(directory / "tokenizer.json", TOKENIZER_JSON_SHA256).decode("utf-8"))
        config = json.loads(_verified(directory / "tokenizer_config.json", TOKENIZER_CONFIG_SHA256))
        self._template = ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True).from_string(config["chat_template"])

    def unwrapped(self, text: str) -> tuple[int, ...]:
        return tuple(self._tokenizer.encode(text, add_special_tokens=False).ids)

    def encode(self, user_text: str) -> Encoded:
        """Wrap the prompt, check it against the model's own chat template, tokenise it and check the last five ids."""
        wrapped = wrap(user_text)
        messages = [{"role": "system", "content": SYSTEM_MESSAGE}, {"role": "user", "content": user_text}]
        if self._template.render(messages=messages, add_generation_prompt=True, tools=None) != wrapped:
            raise TokenError("the wrapper differs from the model's chat template")
        ids = self.unwrapped(wrapped)
        if ids[-5:] != LAST_FIVE:
            raise TokenError("unexpected final tokens")
        return Encoded(wrapped, ids)
