**Language:** [🇺🇸 English](README.md) | [🇧🇷 Português (BR)](README.pt-BR.md)

# Instagram Followers List

<div align="center">

[![Project Status: Active](https://img.shields.io/badge/status-active-success.svg)](https://www.repostatus.org/#active)
[![Release](https://img.shields.io/badge/release-v1.0.0-blue.svg)](https://github.com/marcelnishihara/instagram-followers-list/releases/tag/v1.0.0)
[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![SQLite](https://img.shields.io/badge/SQLite-Local-003B57.svg?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![SDD](https://img.shields.io/badge/architecture-SDD-informational.svg)](specs/)
[![Antigravity Skills](https://img.shields.io/badge/Antigravity-Skills-4285F4.svg?logo=google&logoColor=white)](.agents/skills/)

*Local, zero-dependency Instagram account analyzer powered by official Instagram data export `.zip` archives, Specification-Driven Development (SDD), and local SQLite.*

[Motivation](#motivation--evolution-vs-master) •
[Architecture](#architecture--workflow-sdd) •
[Structure](#repository-structure) •
[Quick Start](#quick-start-cli) •
[Antigravity (`agy`)](#running-with-antigravity-agy)

</div>

> [!IMPORTANT]
> **Privacy & Security:** Personal data (`.zip`, `.db`, `.csv`, and exported JSONs under `data/`) must never be committed. `.gitignore` strictly ignores `data/*` (except `data/README.md` and `data/README.pt-BR.md`), `*.zip`, `*.db`, `*.sqlite*`, and `*.csv`.

---

## Motivation & Evolution (vs. `master`)

The original [`master`](https://github.com/marcelnishihara/instagram-followers-list/tree/master) branch relied on Selenium + ChromeDriver scraping, which broke due to Meta's desktop UI changes:

- **Issue [#1 — XPath Out of Date](https://github.com/marcelnishihara/instagram-followers-list/issues/1):** Instagram desktop updates invalidated static XPath selectors.
- **Issue [#2 — Method scrollTo() isn't work](https://github.com/marcelnishihara/instagram-followers-list/issues/2):** Virtualized modal scrolling (`/{user}/following`) skipped or failed to load accounts.

This `feat/sqlite-analyzer` branch replaces fragile browser scraping with a deterministic data pipeline:
1. **Zero ChromeDriver/XPath dependencies:** Parses official Instagram `.zip` exports using Python's standard library only.
2. **Immutable identity via `timestamp`:** Correlates accounts across `@username` renames using `following_ts` / `followers_ts`, preserving full lineage in `username_history`.
3. **Serverless local SQLite:** Stores multi-snapshot history, detects received/executed unfollows, and exports spreadsheet-compatible CSVs.

---

## Architecture & Workflow (SDD)

### 1. Ingestion & Cleanup Pipeline

```mermaid
flowchart TD
    A["Instagram ZIP Export"] --> B["Read connections/followers_and_following + signals"]
    B --> C{"Resolve account in SQLite"}
    C -->|"Matching timestamp (following_ts / followers_ts)"| D["Update current_username + append username_history"]
    C -->|"New timestamp & new username"| E["Create new account_id (account_type = unknown)"]
    C -->|"Missing in latest snapshot"| F["Record unfollow or potential deactivation"]

    D --> G["Enrich automatic flags"]
    E --> G
    F --> G

    G --> H["hide_story_from.json / blocked_profiles.json"]
    G --> I["Optional signals (likes, story_likes, notes)"]

    H --> J["Export triage CSV / to_unfollow queue"]
    I --> J
    J --> K["Surgical unfollow / deactivation check"]
    K --> L["Record unfollowed_at + unfollow_source"]
```

### 2. Database Schema (`instagram.db`)

```mermaid
erDiagram
    ACCOUNTS ||--o{ USERNAME_HISTORY : "tracks @"
    ACCOUNTS ||--o{ SNAPSHOTS : "appears in"
    ACCOUNTS ||--o{ INTERACTION_SIGNALS : "has optional"

    ACCOUNTS {
        integer account_id PK
        text current_username
        text display_name
        text account_type
        boolean active_account
        boolean to_unfollow
        text unfollowed_at
        text unfollow_source
        boolean hide_story_from
        boolean is_blocked
        text muted_options
        text notes
    }

    USERNAME_HISTORY {
        integer id PK
        integer account_id FK
        text username
        text first_seen_date
        text last_seen_date
    }

    SNAPSHOTS {
        integer id PK
        text snapshot_date
        integer account_id FK
        boolean following
        boolean followers
        integer following_ts
        integer followers_ts
    }

    INTERACTION_SIGNALS {
        integer id PK
        integer account_id FK
        text signal_type
        text last_interaction_at
        integer total_count
    }

    TIMELINE_EVENTS {
        integer id PK
        integer event_ts
        text event_type
        text description
        text source
    }
```

---

## Repository Structure

- [`specs/`](specs/) — SDD specifications:
  - [`001-domain-and-data-model.md`](specs/001-domain-and-data-model.md)
  - [`002-zip-ingestion-pipeline.md`](specs/002-zip-ingestion-pipeline.md)
  - [`003-analysis-and-cleanup-workflow.md`](specs/003-analysis-and-cleanup-workflow.md)
  - [`004-timeline.md`](specs/004-timeline.md)
- [`src/ig_analyzer/`](src/ig_analyzer/) — Standard-library Python package (`db.py`, `ingest.py`, `migrate_csv.py`, `accounts.py`, `analyze.py`, `cli.py`)
- [`tests/`](tests/) — Unit tests using anonymized synthetic ZIP fixtures
- [`.agents/skills/`](.agents/skills/) — Antigravity workspace skills (`analyse`, `instagram-analytics`, `instagram-cleanup`, `timeline`, `validate-browser-env`)
- [`data/`](data/README.md) — Local-only `.zip` exports and `instagram.db` (git-ignored)

---

## Quick Start (CLI)

```bash
# 1. Run unit tests
python3 -m unittest discover -s tests -v

# 2. Ingest all .zip archives in data/ into data/instagram.db
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db ingest --data-dir data

# 3. Run reports & inspect/update accounts
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze evolution
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze non-mutuals --exclude-type influencer --active-only
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze renames
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze timeline --clean --limit 40
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze queue
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db account types
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db account update <username> --type <category> --to-unfollow true
```

### Optional: Spreadsheet Export & Legacy Text Mappings
If you prefer reviewing accounts in a spreadsheet or already maintain a legacy text/CSV classification file:

```bash
# Export current state to a spreadsheet-friendly CSV
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db export-csv --out data/instagram_latest.csv

# Import existing manual classifications (account_type, to_unfollow, active_account)
PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db migrate-csv data/legacy_mapping.csv
```

---

## Running with Antigravity (`agy`)

This repository is also designed to be operated through **Antigravity CLI / IDE**, combining deterministic SQLite ingestion with surgical `/browser` automation:

1. **Validate `/browser` bridge (optional, WSL2 ↔ Windows Chrome):**
   - Run the local skill [`.agents/skills/validate-browser-env/SKILL.md`](.agents/skills/validate-browser-env/SKILL.md) to audit DevTools connectivity before opening pages.
2. **Ingest new `.zip` exports:**
   - Drop a new `.zip` into [`data/`](data/README.md) and run `/analyse` (or ask the agent to sync `data/instagram.db`); only new snapshot dates are ingested and summarized automatically.
3. **Interactive triage & deactivation checks:**
   - Use interactive forms in Antigravity to classify `unknown` accounts (`account_type` and `to_unfollow`).
   - Use `/browser` only on the short list of discrepancies (accounts in `following.json` missing from the web modal) to confirm deactivated profiles without triggering rate limits.
4. **Execute cleanup:**
   - Review `analyze queue`, run approved unfollows (`to_unfollow = TRUE`) via `/browser` with safe pauses, and record `unfollowed_at` in SQLite.
