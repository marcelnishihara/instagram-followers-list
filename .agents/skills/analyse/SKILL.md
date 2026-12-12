---
name: analyse
description: >-
  Detect and ingest any new Instagram export .zip archives in data/ into data/instagram.db,
  then summarize database status, evolution, and unfollow queue.
  Use when the user drops a new .zip in data/ or invokes /analyse.
---

# Skill: Sync & Analyse Instagram Exports

## Purpose
Keep `data/instagram.db` up to date whenever new `.zip` exports are placed in `data/`, and present an instant health & evolution summary.

## Execution Steps
*(Use `ig-analyzer` when installed via `pip install -e .`, or `PYTHONPATH=src python3 -m ig_analyzer.cli` from the repo root. Pass `--db` and `--data-dir` if working outside the repo.)*

1. **Sync new `.zip` archives into SQLite:**
   ```bash
   ig-analyzer --db data/instagram.db ingest --data-dir data
   ```
   *(Already-ingested snapshot dates are skipped automatically; only new `.zip` files are processed.)*
2. **Generate overview reports:**
   ```bash
   ig-analyzer --db data/instagram.db analyze evolution
   ig-analyzer --db data/instagram.db analyze queue
   ```
3. **Present a concise, layperson-friendly summary:**
   - State whether new `.zip` files were ingested (or if the database was already up to date).
   - Show the latest evolution table (`Data | Following | Followers | Mútuos | Não-mútuas | Razão`).
   - Highlight how many accounts are currently in the `to_unfollow` queue and suggest next steps (`/instagram-analytics`, `/timeline`, or `/instagram-cleanup`).
