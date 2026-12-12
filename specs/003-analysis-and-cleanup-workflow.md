# Spec 003: Analysis, CSV Export & Cleanup Workflow

## 1. Purpose
Provide deterministic queries, evolution reports, CSV exports compatible with manual spreadsheet workflows, and safe unfollow tracking.

## 2. Capabilities
1. **Timeline Summary (`analyze evolution`):**
   - For each `snapshot_date`: `following`, `followers`, `mutual`, `non_mutual_following`, `ratio (followers/following)`, and net deltas (`+added / -removed`).
2. **Username Lineage (`analyze renames`):**
   - List every `account_id` that has `>= 2` entries in `username_history`, ordered chronologically.
3. **Unfollow Queue (`analyze queue`):**
   - List accounts currently `following = 1` in the latest snapshot where `to_unfollow = 1` and `unfollowed_at IS NULL`.
   - Mutual accounts (`followers = 1`) require choosing between **Unfollow only** or **Soft-block (Block → Unblock)** to also remove them as a follower (`unfollow_source = 'browser_soft_block'`).
4. **Non-Mutuals (`analyze non-mutuals`):**
   - List accounts currently `following = 1` and `followers = 0` in the latest snapshot, filterable via `--exclude-type` (repeatable) and `--active-only`.
5. **Account Management (`account show`, `account types`, `account update`):**
   - `account show <username>`: inspect full account metadata, `username_history`, `snapshots`, and `interaction_signals`.
   - `account types`: list all distinct `account_type` values in use and their counts.
   - `account update <username>`: update `account_type` (including creating new custom categories), `to_unfollow` (`true`/`false`/`clear`), `active_account`, `muted_options`, `notes`, or `unfollowed_at` + `unfollow_source`.
6. **Optional Spreadsheet Export (`export-csv`):**
   - Export latest snapshot state on demand to a spreadsheet-compatible CSV (`user,href,following,followers,hide_story_from,mutual_followers,active_account,to_unfollow,account_type`).
6. **Optional Legacy Mapping Migration (`migrate-csv`):**
   - Import `account_type`, `to_unfollow`, and `active_account` from any legacy plain-text/CSV mapping file into `accounts` without overwriting newer snapshot relationship flags.
