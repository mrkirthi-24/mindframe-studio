#!/usr/bin/env bash
# Installs Indic Parler-TTS (the default Hindi voice) into the active venv, or the system Python on CI:
# CPU-only torch + torchaudio (no 2+ GB CUDA wheels), then parler-tts with tools/parler-overrides.txt. ~1-2 min, ~1 GB.
# torch and torchaudio must be the same release: torchaudio stops at 2.11, and a newer torch makes its compiled
# library fail to load on Linux ("Could not load this library: .../_torchaudio.so").
# The model itself comes from: python -m studio.fetch_models (needs HF_TOKEN, see SETUP.md).
set -euo pipefail
cd "$(dirname "$0")/.."

if [ -n "${VIRTUAL_ENV:-}" ]; then TARGET=(--python "$VIRTUAL_ENV/bin/python"); else TARGET=(--system); fi
command -v uv >/dev/null 2>&1 || python -m pip install -q uv

uv pip install "${TARGET[@]}" -q torch==2.11.0 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/cpu
uv pip install "${TARGET[@]}" -q --override tools/parler-overrides.txt -r requirements-parler.txt
python -c "import parler_tts, torch, torchaudio; print('parler-tts ok, torch', torch.__version__, 'torchaudio', torchaudio.__version__)"
