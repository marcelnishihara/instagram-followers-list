# Spec 004: Account Timeline (`timeline`)

## 1. Purpose
Generate a chronological, human-readable 2-column event timeline (`Timestamp | Event`) combining account lifecycle events from full Instagram `.zip` exports with relationship events from SQLite snapshots.

## 2. Schema Extension (`timeline_events`)
- `id` (`INTEGER PRIMARY KEY AUTOINCREMENT`)
- `event_ts` (`INTEGER NOT NULL` — Unix epoch seconds)
- `event_type` (`TEXT NOT NULL` — `'signup'`, `'profile_change'`, `'post'`, `'story'`)
- `description` (`TEXT NOT NULL`)
- `source` (`TEXT NOT NULL`)
- `UNIQUE(event_type, event_ts, description)`

## 3. Event Sources
1. **Account Creation (`signup_details.json`):** `"Conta criada (@username)"`
2. **Profile Changes (`profile_changes.json`):** `"Alteração de perfil (<field>): '<new_value>'"`
3. **Feed Posts (`posts_1.json`):** `"Você postou no feed com a legenda \"<caption_or_sem_legenda>\""`
4. **Stories (`stories.json`):** `"Você publicou um story"`
5. **Follows (`snapshots.following_ts`):** `"Você começou a seguir @<username>"`
6. **Followers (`snapshots.followers_ts`):** `"@<username> começou a te seguir"`
7. **Username Renames (`username_history`):** `"@<old> alterou o username para @<new>"`
8. **Unfollows (`accounts.unfollowed_at` & follower drops across snapshots):**
   - `"Você deixou de seguir @<username>"`
   - `"@<username> parou de te seguir (após ~<duration>)"`

## 4. Formatting & Precision Rules
- **Exact timestamps** (`signup`, `profile_change`, `post`, `story`, `followed`, `followed_by`, browser `unfollowed`): formatted as `DD/MM/YYYY HHhMM` in local time.
- **Snapshot-inferred dates** (`rename`, `snapshot_diff` unfollows, `lost_follower`): formatted as `DD/MM/YYYY (exportação)` to clearly indicate export detection rather than exact event time.
- **Duration formatting** (for follower drops):
  - `< 24h`: `XXhXXmXXs`
  - `24h` to `30 dias`: `X dias`
  - `1` to `12 meses`: `X meses e Y dias`
  - `>= 1 ano`: `X anos, Y meses e Z dias`

## 5. CLI Contract
- `analyze timeline [--user <username>] [--limit <N>] [--clean | --export] [--posts | --feed | --stories] [--follow-request [--me | --they]] [--unfollow [--me | --they]] [--follow-back]`
  - `--clean`: exclude snapshot-inferred `(exportação)` events.
  - `--export`: show only snapshot-inferred `(exportação)` events.
  - `--posts`: show only feed posts and stories.
  - `--feed`: show only feed posts.
  - `--stories`: show only stories.
  - `--follow-request`: show follow events (`--me` for your follows, `--they` for followers; both if omitted).
  - `--unfollow`: show unfollow/drop events (`--me` for your unfollows, `--they` for lost followers; both if omitted).
  - `--follow-back`: show mutual follow-back events with elapsed duration (`_format_duration`).
- Outputs events sorted chronologically (`ASC`).
