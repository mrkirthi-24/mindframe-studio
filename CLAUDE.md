# Notes for AI assistants working on this repo

- Read README.md (architecture), channels/mental_health/NICHE.md (content + safety rules), config.yaml.
- Never edit `data/` by hand while workflows run (bot state; merged by tools/merge_state.py).
- One shot-plan format for all styles: engine/src/core/types.ts <-> studio/compiler.py vocab lists. Adding a place, pose,
  fx or overlay = add it in BOTH, draw it in every style (flat2d/Set2D + anime + toon reuse it, toon2d/CharacterToon poses, toon3d/Set3D), add to
  prompts/director.md, then run tests + stills.
- Nothing is "fixed" until stills are looked at:
  `node engine/scripts/render.mjs --plan engine/src/demo-plan.json --stills out/s --frames 45,140,230,330 --scale 0.5`
  (macOS: export CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome").
- Tests: `python -m pytest -q`; engine: `cd engine && npx tsc --noEmit`.
- Safety gate (studio/safety.py) and the help line on the end card are non-negotiable for this niche.
- Free tools only: free model tiers via FreeLLMAPI, edge-tts/Kokoro, code animation. No paid APIs.
