**Language:** [🇺🇸 English](README.md) | [🇧🇷 Português (BR)](README.pt-BR.md)

# Instagram Followers List

<div align="center">

[![Project Status: Active](https://img.shields.io/badge/status-active-success.svg)](https://www.repostatus.org/#active)
[![Release](https://img.shields.io/badge/release-v1.1.1-blue.svg)](https://github.com/marcelnishihara/instagram-followers-list/releases)
[![Antigravity Plugin](https://img.shields.io/badge/Antigravity-Plugin-4285F4.svg?logo=google&logoColor=white)](plugin.json)
[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![SQLite](https://img.shields.io/badge/SQLite-Local-003B57.svg?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![SDD](https://img.shields.io/badge/architecture-SDD-informational.svg)](specs/)
[![Antigravity Skills](https://img.shields.io/badge/Antigravity-Skills-4285F4.svg?logo=google&logoColor=white)](.agents/skills/)

*Track your Instagram followers, handle renames, and unfollows safely from official `.zip` exports — powered by local SQLite and Antigravity AI skills.*

[Features](#features) •
[Antigravity Skills](#antigravity-skills) •
[Quick Start](#quick-start) •
[Architecture](#technical-documentation)

</div>

> [!IMPORTANT]
> **Privacy First:** Everything runs 100% locally. Your `.zip` exports, `instagram.db`, and spreadsheets under `data/` are strictly git-ignored and never leave your machine.

---

## Why This Project?

Instead of fragile browser scraping that breaks whenever Instagram changes its UI, **Instagram Followers List** reads your **official Instagram data export `.zip` archives** into a local **SQLite** database (`data/instagram.db`).

You drop your `.zip` files into [`data/`](data/README.md) and get instant answers: who unfollowed you, who changed their `@username`, how your account evolved over time, and a safe cleanup workflow.

---

## Features

- **Automatic `@username` Rename Tracking:** Matches accounts across snapshots using Instagram's immutable follow timestamps (`following_ts` / `followers_ts`), so handle renames never look like lost followers.
- **Unfollow & Deactivation Insights:** Spot accounts you follow that don't follow back, filter out influencers/institutions, and distinguish real unfollows from paused/deactivated profiles.
- **Account Lifecycle Timeline:** Chronological feed of account creation, profile edits, posts, stories, follows, renames, unfollows, and mutual follow-back durations.
- **Custom Account Categories & Triage:** Classify accounts (`family`, `personal`, `influencer`, or any custom `account_type`), mark `to_unfollow`, and track `unfollowed_at` timestamps.
- **Zero External Dependencies:** Pure Python standard library (`sqlite3`, `zipfile`, `json`, `csv`, `unittest`).

---

## Antigravity Skills

When opened in **Antigravity CLI / IDE**, five workspace skills let you operate the entire project in natural language:

| Skill | What it does | Example prompt |
| :--- | :--- | :--- |
| **`/analyse`** | Detects and ingests any new `.zip` files in `data/` and summarizes your database health | `/analyse` |
| **`/instagram-analytics`** | Generates formatted tables (`non-mutuals`, `evolution`, `renames`), runs interactive `unknown` triage forms, and manages `account_type`s | `/instagram-analytics Show non-mutuals excluding influencers` |
| **`/timeline`** | Displays a 2-column chronological timeline with filters (`--clean`, `--export`, `--posts`, `--feed`, `--stories`, `--follow-request`, `--unfollow`, `--follow-back`, `--help`) | `/timeline --follow-back --limit 10` |
| **`/instagram-cleanup`** | Executes your approved `to_unfollow` queue safely via `/browser` (supporting standard unfollow or **soft-block** `Block → Unblock` for mutuals) | `/instagram-cleanup` |
| **`/validate-browser-env`** | Audits WSL2 ↔ Windows Chrome DevTools connectivity before running `/browser` | `/validate-browser-env` |

---

## Quick Start

1. **Export your Instagram data in JSON format** and place the `.zip` archive(s) in [`data/`](data/README.md).
2. **Ingest into local SQLite:**
   ```bash
   PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db ingest --data-dir data
   ```
3. **Run reports or manage accounts:**
   ```bash
   PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze evolution
   PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze non-mutuals --exclude-type influencer --active-only
   PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze renames
   PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze timeline --clean --limit 40
   PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze queue
   ```

<details>
<summary>Optional: Install as Antigravity Plugin & Global CLI, CSV Export, and Tests</summary>

```bash
# Install global `ig-analyzer` CLI command (works from any directory)
pip install --no-build-isolation --no-deps -e .

# Install as an Antigravity plugin (loads all 5 skills + AGENTS.md globally)
agy plugin install .

# Run unit tests (anonymized synthetic ZIP fixtures)
python3 -m unittest discover -s tests -v

# Manage account types and metadata
ig-analyzer --db data/instagram.db account types
ig-analyzer --db data/instagram.db account update <username> --type <category> --to-unfollow true

# Export current state to CSV or import a legacy CSV mapping
ig-analyzer --db data/instagram.db export-csv --out data/instagram_latest.csv
ig-analyzer --db data/instagram.db migrate-csv data/legacy_mapping.csv
```

</details>

---

## Technical Documentation

- **[Architecture & Database Schema](docs/ARCHITECTURE.md)** — Mermaid diagrams (`flowchart` & `erDiagram`), pipeline internals, and legacy `v0.x` context (Issues #1 and #2).
- **[Database Backup & Restore Guide](docs/DATABASE_BACKUP.md)** — How to safely back up and restore `data/instagram.db`.
- **[SDD Specifications](specs/)** — Formal contracts for the data model (`001`), ingestion (`002`), workflows (`003`), timeline (`004`), and plugin packaging (`005`).
- **[Workspace Rules](AGENTS.md)** — Agent safety, privacy, and communication guidelines.
