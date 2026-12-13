# Database Backup & Restore Guide (`data/instagram.db`)

All of your Instagram export history, custom categories (`account_type`), cleanup queue (`to_unfollow`), notes, and unfollow timestamps (`unfollowed_at`) live in a **single local file**: `data/instagram.db`.

Backing it up takes a few seconds and protects your manual classifications if you switch computers or want a safety copy before major changes.

---

## Option 1: Simple File Copy (Recommended for Most Users)

1. Make sure no `ig-analyzer` command or Antigravity skill is currently writing to the database.
2. Copy `data/instagram.db` to a safe, **private** location outside the repository—such as a local backup folder, an external drive, or a private cloud folder (Google Drive, OneDrive, iCloud).
3. *(Optional)* Rename the copy with the date, e.g. `instagram-backup-2026-12-12.db`.

---

## Option 2: Safe SQLite Backup Command (Terminal)

If you prefer a guaranteed consistent snapshot via SQLite's built-in backup command, run this from the repository root:

```bash
sqlite3 data/instagram.db ".backup ~/instagram-backup-$(date +%F).db"
```

This creates a timestamped copy in your home folder (`~/`), which you can then move to your preferred backup storage.

---

## How to Restore a Backup

1. Ensure no `ig-analyzer` process is running.
2. Copy your backup file back to `data/instagram.db` (replacing the existing file if needed):
   ```bash
   cp ~/instagram-backup-2026-12-12.db data/instagram.db
   ```
3. Verify the database works:
   ```bash
   PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze evolution
   ```

---

> [!IMPORTANT]
> **Privacy Reminder:** Never upload `instagram.db` or any backup copy to a public GitHub repository—it contains your personal account relationships and activity history.
