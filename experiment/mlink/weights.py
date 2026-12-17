"""Identity of the probed model: file digests and the architecture the extraction code assumes."""

from hashlib import sha256
import json
from pathlib import Path

REVISION = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
MODEL_ID = "Qwen/Qwen2.5-1.5B-Instruct"
FILES = ("config.json", "generation_config.json", "model.safetensors")
REQUIRED_CONFIG = {"architectures": ["Qwen2ForCausalLM"], "num_hidden_layers": 28, "hidden_size": 1536,
                   "vocab_size": 151936, "tie_word_embeddings": True}


def check_files(model_dir: str, expected_weight_sha256: str) -> dict:
    """Digests of the three model files. Stops on a changed weight file or an unexpected architecture."""
    hashes = {}
    for name in FILES:
        h = sha256()
        with open(Path(model_dir) / name, "rb") as handle:
            while chunk := handle.read(1 << 24):
                h.update(chunk)
        hashes[name] = h.hexdigest()
    if hashes["model.safetensors"] != expected_weight_sha256:
        raise SystemExit("model.safetensors differs from the digest published for the pinned revision")
    config = json.loads((Path(model_dir) / "config.json").read_text())
    if any(config.get(k) != v for k, v in REQUIRED_CONFIG.items()):
        raise SystemExit("config.json does not describe the expected model")
    return {"revision": REVISION, "files": hashes}
