# Spec 005: Antigravity Plugin Packaging

## 1. Purpose
Package `instagram-followers-list` as a native Antigravity plugin so all skills and workspace rules can be installed and used globally across any workspace.

## 2. Plugin Layout
- `plugin.json`: Native plugin manifest at repository root (`name`, `author`, `homepage`, `repository`).
- `rules/AGENTS.md`: Symlink to `../AGENTS.md` so rules are loaded when installed as a plugin without duplicating content.
- `skills/`: Symlink to `.agents/skills` so all 5 skills (`analyse`, `instagram-analytics`, `instagram-cleanup`, `timeline`, `validate-browser-env`) are discovered both by workspace auto-discovery and by Antigravity's plugin loader.

## 3. Global CLI Entrypoint
- Installing via `pip install -e .` (or `pip install .`) exposes the global `ig-analyzer` command defined in `pyproject.toml`.
- Skills invoke `ig-analyzer` directly (falling back to `PYTHONPATH=src python3 -m ig_analyzer.cli` when running inside the repository without installation).
