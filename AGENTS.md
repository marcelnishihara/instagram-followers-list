# Project Rules (`ig-analyzer`)

- **Privacy:** Never stage, commit, or expose files inside `data/` (`*.zip`, `*.db`, `*.csv`, personal JSONs).
- **Source of Truth:** Use `data/instagram.db` via `ig-analyzer` (or `PYTHONPATH=src python3 -m ig_analyzer.cli` inside the repository) for all account queries and updates.
- **Specification-Driven Development (SDD):** Keep `specs/` aligned with any CLI, schema, or pipeline changes, and verify changes with `python3 -m unittest discover -s tests -v`.
- **Safe Browser Automation:** Never execute unfollows without explicit user confirmation of the queue (`analyze queue`), and always record `unfollowed_at` and `unfollow_source` after execution.
- **Communication:** Keep all responses objective, concise, and friendly to non-technical users (explain empty results or platform limitations plainly, and suggest the next step when relevant).
