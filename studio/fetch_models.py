"""Download the voice models once; GitHub Actions caches models/. A failed download only warns: the voice step then
moves to the next engine (Parler -> edge-tts -> Kokoro).

- Indic Parler-TTS (ai4bharat, Apache-2.0, ~3.8 GB): gated on Hugging Face. Needs HF_TOKEN (a free "read" token from an
  account that accepted the model's terms) and the Parler packages (bash tools/install_parler.sh).
- Kokoro (Apache-2.0): the offline fallback voice.
"""

import os
import urllib.request

from .common import MODELS, log
from .voice import PARLER_DIR, PARLER_TOKENIZER, parler_ready

BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = {"kokoro.onnx": "kokoro-v1.0.int8.onnx", "voices.bin": "voices-v1.0.bin"}

PARLER_REPO = "ai4bharat/indic-parler-tts"
PARLER_REVISION = "660bc53c64ae83150613264111708a0465211237"  # pinned: the voices the owner listened to
PARLER_FILES = ["config.json", "generation_config.json", "preprocessor_config.json", "special_tokens_map.json",
                "tokenizer.json", "tokenizer.model", "tokenizer_config.json", "model.safetensors"]
TOKENIZER_FILES = ["spiece.model", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json"]


def fetch_kokoro():
    for local, remote in FILES.items():
        dest = MODELS / local
        if dest.exists() and dest.stat().st_size > 1_000_000:
            continue
        tmp = dest.with_suffix(".part")
        try:
            log(f"downloading {remote}")
            urllib.request.urlretrieve(BASE + remote, tmp)
            tmp.replace(dest)
        except OSError as e:
            tmp.unlink(missing_ok=True)
            log(f"Kokoro download failed ({e}): fallback voice unavailable this run", "WARN")


def fetch_parler():
    if parler_ready():
        return
    try:
        from huggingface_hub import snapshot_download
    except ImportError:
        log("Parler not installed (bash tools/install_parler.sh): edge-tts voices this run", "WARN")
        return
    try:
        if not (PARLER_DIR / "model.safetensors").exists():
            log(f"downloading {PARLER_REPO} (~3.8 GB)")
            snapshot_download(PARLER_REPO, revision=PARLER_REVISION, local_dir=PARLER_DIR, allow_patterns=PARLER_FILES,
                              token=os.environ.get("HF_TOKEN") or None)
        snapshot_download("google/flan-t5-large", local_dir=PARLER_TOKENIZER, allow_patterns=TOKENIZER_FILES)
    except Exception as e:
        log(f"Parler download failed ({e!r}): edge-tts voices this run. Is the HF_TOKEN secret set, from an account "
            f"that accepted the terms at https://huggingface.co/{PARLER_REPO}?", "WARN")


def main():
    MODELS.mkdir(exist_ok=True)
    fetch_parler()
    fetch_kokoro()


if __name__ == "__main__":
    main()
