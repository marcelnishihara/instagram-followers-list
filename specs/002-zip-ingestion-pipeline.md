# Spec 002: ZIP Ingestion & Identity Resolution Pipeline

## 1. Purpose
Ingest official Instagram data export `.zip` files directly into `instagram.db` in chronological order, resolving handle renames automatically and enriching visibility/activity metadata.

## 2. Input Contract
- Export archives matching `instagram-*-YYYY-MM-DD-*.zip` inside `data/` (processed sorted by `snapshot_date` ascending; snapshot dates already present in `snapshots` are skipped unless `force=True`).
- Required paths inside archive:
  - `connections/followers_and_following/following.json` (`relationships_following`)
  - `connections/followers_and_following/followers_1.json` (list)
- Optional paths inside archive:
  - `connections/followers_and_following/hide_story_from.json` (`label_values` -> `Username`, `Name`)
  - `connections/followers_and_following/blocked_profiles.json`
  - `personal_information/personal_information/note_and_repost_interactions.json` (`Name`, `Username`)
  - `your_instagram_activity/likes/liked_posts.json`
  - `your_instagram_activity/story_interactions/story_likes.json`
  - `security_and_login_information/login_and_profile_creation/signup_details.json`
  - `personal_information/personal_information/profile_changes.json`
  - `your_instagram_activity/media/posts_1.json`
  - `your_instagram_activity/media/stories.json`

## 3. Identity Resolution Rules (Priority Order)
When processing `(username, following_ts, followers_ts)` in a snapshot:
1. **Exact `username` match** against `accounts.current_username`.
2. **Historical `username` match** against `username_history.username`.
3. **Known manual alias map** (e.g., `poodim_sc -> poodim.sc` when unfollowed and re-followed).
4. **Exact `following_ts` match** against a prior snapshot (`snapshot_date < current`) whose old username is not present in the current snapshot.
5. **Exact `followers_ts` match** against a prior snapshot (`snapshot_date < current`) whose old username is not present in the current snapshot.
6. **Create new `account_id`** with `account_type = 'unknown'`.

If a matched `account_id` has a different `current_username` than the incoming `username`:
- Update `accounts.current_username` to the incoming `username`.
- Upsert `username_history` with `first_seen_date` / `last_seen_date`.

## 4. Unfollow & Deactivation Detection
- If an account was `following = 1` in snapshot `t-1` and `following = 0` in snapshot `t`:
  - Record `unfollowed_at = snapshot_date(t)` and `unfollow_source = 'snapshot_diff'` if `unfollowed_at IS NULL`.
- If an account re-appears in `following = 1` later, clear `unfollowed_at` and `unfollow_source`.
- `hide_story_from` and `is_blocked` on `accounts` reflect the **latest** processed snapshot.
