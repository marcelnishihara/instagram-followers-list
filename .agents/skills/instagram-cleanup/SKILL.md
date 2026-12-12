---
name: instagram-cleanup
description: >-
  Safely execute approved Instagram unfollows via /browser from the SQLite queue
  and record unfollowed_at timestamps back into data/instagram.db.
  Use when the user asks to run an unfollow batch or clean up queued accounts.
---

# Skill: Instagram Cleanup Workflow

## Preconditions
1. Validate the browser bridge using `.agents/skills/validate-browser-env/SKILL.md` if connection issues occur.
2. Inspect the approved queue:
   ```bash
   PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db analyze queue
   ```

## Execution Rules
1. **Explicit Confirmation Required:** Show the exact list of queued accounts (`to_unfollow = 1` and `unfollowed_at IS NULL`) and ask the user to confirm before clicking unfollow on any profile.
   - **Non-mutual accounts (`followers = 0`):** Standard **Unfollow**.
   - **Mutual accounts (`followers = 1`):** Ask whether to perform **Unfollow only** (they still follow you) or **Soft-block (Block → Unblock)** on their profile page to remove both follow directions.
2. **Rate-Limit Safety:** Process small batches with pauses between profile visits. Never unfollow or block accounts where `to_unfollow` is `0` or `NULL`.
3. **Audit Trail:** Immediately after confirming the action in `/browser`, update SQLite:
   ```bash
   PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db account update <username> --unfollowed-at <ISO-8601-UTC> --unfollow-source browser
   ```
   *(Use `--unfollow-source browser_soft_block` when Block → Unblock was executed.)*
4. **Deactivated Accounts:** If a profile returns `Page not found • Instagram`, mark it inactive rather than looping:
   ```bash
   PYTHONPATH=src python3 -m ig_analyzer.cli --db data/instagram.db account update <username> --active false
   ```
