# Spec 001: Domain & SQLite Data Model

## 1. Purpose
Define a local, serverless SQLite schema (`instagram.db`) to track Instagram account relationships over time without losing identity when users rename their `@username`.

## 2. Core Design Principle
- **`@username` is mutable.** Users frequently rename handles (e.g., `only_juh_ -> jupere.s_ -> jupere.s`, `valeriasbeh -> evlnslv`).
- **Follow timestamps (`following_ts`, `followers_ts`) are immutable per relationship** inside official Instagram export JSONs and serve as the primary correlation key across snapshots.

## 3. Schema

### 3.1 `accounts`
Canonical entity per tracked Instagram account.
- `account_id` (`INTEGER PRIMARY KEY AUTOINCREMENT`)
- `current_username` (`TEXT NOT NULL UNIQUE`)
- `display_name` (`TEXT`)
- `account_type` (`TEXT NOT NULL DEFAULT 'unknown'`)
- `active_account` (`INTEGER NOT NULL DEFAULT 1` — `1` active, `0` deactivated/paused)
- `to_unfollow` (`INTEGER` — `1` queued for unfollow, `0` keep, `NULL` undecided)
- `unfollowed_at` (`TEXT` — ISO-8601 timestamp when unfollow actually occurred)
- `unfollow_source` (`TEXT` — `'browser'`, `'browser_soft_block'`, `'snapshot_diff'`, `'manual'`)
- `hide_story_from` (`INTEGER NOT NULL DEFAULT 0`)
- `is_blocked` (`INTEGER NOT NULL DEFAULT 0`)
- `muted_options` (`TEXT` — manual note for Android mute flags: `posts,stories,notes`)
- `notes` (`TEXT`)
- `created_at` (`TEXT NOT NULL`)
- `updated_at` (`TEXT NOT NULL`)

### 3.2 `username_history`
Audit trail of every observed handle for an `account_id`.
- `id` (`INTEGER PRIMARY KEY AUTOINCREMENT`)
- `account_id` (`INTEGER NOT NULL REFERENCES accounts(account_id)`)
- `username` (`TEXT NOT NULL`)
- `first_seen_date` (`TEXT NOT NULL` — `YYYY-MM-DD`)
- `last_seen_date` (`TEXT NOT NULL` — `YYYY-MM-DD`)
- `UNIQUE(account_id, username)`

### 3.3 `snapshots`
Point-in-time relationship state extracted from each export `.zip`.
- `id` (`INTEGER PRIMARY KEY AUTOINCREMENT`)
- `snapshot_date` (`TEXT NOT NULL` — `YYYY-MM-DD`)
- `account_id` (`INTEGER NOT NULL REFERENCES accounts(account_id)`)
- `following` (`INTEGER NOT NULL DEFAULT 0`)
- `followers` (`INTEGER NOT NULL DEFAULT 0`)
- `following_ts` (`INTEGER`)
- `followers_ts` (`INTEGER`)
- `UNIQUE(snapshot_date, account_id)`

### 3.4 `interaction_signals`
Optional activity signals extracted from full export `.zip` files.
- `id` (`INTEGER PRIMARY KEY AUTOINCREMENT`)
- `account_id` (`INTEGER NOT NULL REFERENCES accounts(account_id)`)
- `signal_type` (`TEXT NOT NULL` — currently ingested: `'like_post'`, `'story_like'`; reserved: `'note_repost'`, `'like_comment'`, `'story_view'`, `'threads_following'`, `'threads_followers'`)
- `last_interaction_at` (`TEXT`)
- `total_count` (`INTEGER NOT NULL DEFAULT 0`)
- `UNIQUE(account_id, signal_type)`

### 3.5 `timeline_events`
Account lifecycle events extracted from full exports (see [`004-timeline.md`](004-timeline.md)):
- `id` (`INTEGER PRIMARY KEY AUTOINCREMENT`)
- `event_ts` (`INTEGER NOT NULL`)
- `event_type` (`TEXT NOT NULL` — `'signup'`, `'profile_change'`, `'post'`, `'story'`)
- `description` (`TEXT NOT NULL`)
- `source` (`TEXT NOT NULL`)
- `UNIQUE(event_type, event_ts, description)`
