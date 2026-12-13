**Language:** [🇺🇸 English](README.md) | [🇧🇷 Português (BR)](README.pt-BR.md)

# `data/` Directory — Instagram Data Exports

This directory holds local input/output files for `ig-analyzer`. **No personal data is tracked by Git** — only the `README*.md` files are versioned.

## How to Export & Place Your Data

1. In **Instagram** (mobile app or web), go to **Accounts Center → Your information and permissions → Download your information**.
2. Select your Instagram account and choose **Format: JSON** *(required — HTML exports are not supported)*.
3. Download the generated `.zip` archive (full export recommended, or at least **Followers and following**).
4. Place the `.zip` file directly inside `data/`, keeping Instagram's original filename pattern:
   ```text
   data/instagram-<username>-YYYY-MM-DD-<id>.zip
   ```
   *(You can store multiple `.zip` archives from different dates here to track historical evolution.)*

## Local Generated & Optional Files
- `data/instagram.db`: Local SQLite database created by `ig-analyzer ingest` (`accounts`, `username_history`, `snapshots`, `interaction_signals`, `timeline_events`). See the [Database Backup & Restore Guide](../docs/DATABASE_BACKUP.md) to keep a safe copy.
- Optional text/spreadsheet files: any ad-hoc exports generated on demand (`export-csv`) or legacy plain-text/CSV mappings you may already have from previous manual tracking (git-ignored).
