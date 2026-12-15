"""Reconstruction engines behind one interface (spec 19, req. 2.1): images by view → raw mesh + metadata.

Every adapter writes the same layout in its output folder:

- `views/<view>.png`: the prepared images the engine saw (square RGBA, one scale across views);
- `raw.glb`: the mesh as the engine returned it, never edited;
- `engine.json`: engine, model, views, parameters, timings and anything the engine reported.

Each engine runs in its own environment (TripoSR: `~/.venvs/tsr`; the Hugging Face Space client: `~/.venvs/hf`), so
the orchestrator (`pipeline/engines/run.py`) is stdlib only and starts each adapter in its interpreter.
"""

