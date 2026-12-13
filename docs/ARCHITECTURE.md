# Architecture & Technical Reference (`ig-analyzer`)

This document covers the internal architecture, SQLite schema, Specification-Driven Development (SDD) contracts, and historical evolution of `instagram-followers-list`.

---

## Motivation & Evolution (vs. Legacy `v0.x`)

The original [`v0.2.5`](https://github.com/marcelnishihara/instagram-followers-list/tree/6d0db12) Selenium + ChromeDriver scraper broke due to Meta's desktop UI changes:

- **Issue [#1 — XPath Out of Date](https://github.com/marcelnishihara/instagram-followers-list/issues/1):** Instagram desktop updates invalidated static XPath selectors.
- **Issue [#2 — Method scrollTo() isn't work](https://github.com/marcelnishihara/instagram-followers-list/issues/2):** Virtualized modal scrolling (`/{user}/following`) skipped or failed to load accounts.

The `v1.0.0` architecture replaces fragile browser scraping with a deterministic data pipeline:
1. **Zero ChromeDriver/XPath dependencies:** Parses official Instagram `.zip` exports using Python's standard library only.
2. **Immutable identity via `timestamp`:** Correlates accounts across `@username` renames using `following_ts` / `followers_ts`, preserving full lineage in `username_history`.
3. **Serverless local SQLite:** Stores multi-snapshot history, detects received/executed unfollows, and exports spreadsheet-compatible CSVs.

---

## Ingestion & Cleanup Pipeline

```mermaid
flowchart TD
    A["Instagram ZIP Export"] --> B["Read connections/followers_and_following + signals"]
    B --> C{"Resolve account in SQLite"}
    C -->|"Matching username / history / alias"| D["Reuse account_id"]
    C -->|"Matching prior following_ts / followers_ts"| E["Update current_username + append username_history"]
    C -->|"New timestamp & new username"| F["Create new account_id (account_type = unknown)"]
    C -->|"Missing in latest snapshot"| G["Record unfollow or potential deactivation"]

    D --> H["Enrich flags (hide_story_from, blocked_profiles, signals, timeline)"]
    E --> H
    F --> H
    G --> H

    H --> I["Analyze reports / to_unfollow queue"]
    I --> J["Surgical unfollow or soft-block via /browser"]
    J --> K["Record unfollowed_at + unfollow_source"]
```

---

## Database Schema (`data/instagram.db`)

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

## SDD Specifications (`specs/`)

- [`specs/001-domain-and-data-model.md`](../specs/001-domain-and-data-model.md) — SQLite schema and immutable identity principles.
- [`specs/002-zip-ingestion-pipeline.md`](../specs/002-zip-ingestion-pipeline.md) — ZIP parsing, incremental sync, and identity resolution priority.
- [`specs/003-analysis-and-cleanup-workflow.md`](../specs/003-analysis-and-cleanup-workflow.md) — Analytical reports, account management, and soft-block cleanup rules.
- [`specs/004-timeline.md`](../specs/004-timeline.md) — Account lifecycle timeline, filters, and duration formatting.
- [`specs/005-plugin-packaging.md`](../specs/005-plugin-packaging.md) — Antigravity plugin manifest (`plugin.json`), symlinks, and global CLI entrypoint.

## Repository Layout

```text
instagram-followers-list/
├── .agents/skills/           # Antigravity workspace skills
├── data/                     # Local-only .zip exports & instagram.db (git-ignored)
├── docs/
│   ├── ARCHITECTURE.md       # Technical architecture & diagrams
│   └── DATABASE_BACKUP.md    # Backup & restore guide for data/instagram.db
├── plugin.json               # Antigravity plugin manifest
├── rules/AGENTS.md           # Symlink -> ../AGENTS.md (plugin rules)
├── skills/                   # Symlink -> .agents/skills (plugin skills)
├── specs/                    # SDD specifications (001–005)
├── src/ig_analyzer/          # Standard-library Python package
├── tests/                    # Unit tests with anonymized synthetic ZIP fixtures
├── AGENTS.md                 # Workspace agent rules
└── pyproject.toml
```
