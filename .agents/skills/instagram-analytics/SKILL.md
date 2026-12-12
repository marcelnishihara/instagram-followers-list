---
name: instagram-analytics
description: >-
  Query, format, triage, and update Instagram account analytics from data/instagram.db.
  Use when the user asks for non-mutual followers tables, evolution reports, username history,
  interactive classification of unknown accounts, or creating/updating account types and metadata.
---

# Skill: Instagram Analytics & Account Management

## Purpose
Provide clean, formatted Markdown reports from `data/instagram.db` and manage account classifications (`account_type`, `to_unfollow`, `muted_options`, `notes`) via `ig-analyzer`.

## Standard Commands
Always run from the repository root with `PYTHONPATH=src`:

- **Non-mutual accounts (following who don't follow back):**
  ```bash
  PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze non-mutuals [--exclude-type influencer] [--active-only]
  ```
- **Snapshot evolution:**
  ```bash
  PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze evolution
  ```
- **Username lineage (`@` renames):**
  ```bash
  PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze renames
  ```
- **List existing `account_type` categories:**
  ```bash
  PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db account types
  ```
- **Inspect or update an account (supports creating new `account_type`s):**
  ```bash
  PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db account show <username>
  PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db account update <username> --type <type> [--to-unfollow true|false|clear] [--active true|false] [--muted <options>] [--notes "<text>"]
  ```

## Output & AI Triage Guidelines
1. **Formatted Tables:** Present `non-mutuals` and `evolution` results in clean Markdown tables, separating active accounts from deactivated (`active_account = 0`) accounts.
2. **Interactive Triage (`unknown`):** When asked to classify `unknown` accounts:
   - First run `account types` to fetch all current categories.
   - Present batches of up to 4 accounts using `ask_question` (asking `account_type` with existing options + allowing custom new types, and `to_unfollow`).
   - Persist every confirmed answer immediately with `account update`.
