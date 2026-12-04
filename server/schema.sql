-- Khmer-Asian News: reader accounts and posts (Cloudflare D1 / SQLite).
-- Apply: npx wrangler d1 execute khmerasian --remote --file=schema.sql   (the deploy workflow does this)

CREATE TABLE IF NOT EXISTS users (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  tg_id      TEXT UNIQUE,            -- Telegram user id (Telegram accounts are phone-verified)
  phone      TEXT UNIQUE,            -- for SMS sign-in later (not used yet)
  name       TEXT NOT NULL,
  username   TEXT,
  photo      TEXT,
  approved   INTEGER NOT NULL DEFAULT 0,  -- number of this user's posts the editor approved
  trusted    INTEGER NOT NULL DEFAULT 0,  -- 1 after `TRUST_AFTER` approved posts: posts go public at once
  banned     INTEGER NOT NULL DEFAULT 0,
  created    INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
  token      TEXT PRIMARY KEY,
  user_id    INTEGER NOT NULL,
  expires    INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS posts (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id    INTEGER NOT NULL,
  kind       TEXT NOT NULL,          -- 'post' (written) or 'phos' (ផុស: shared from a social network)
  text       TEXT NOT NULL DEFAULT '',
  link       TEXT,                   -- the shared post (ផុស) or a link in a written post
  platform   TEXT,                   -- telegram, youtube, tiktok, facebook, instagram, web
  topic      TEXT,
  status     TEXT NOT NULL,          -- 'pending', 'public', 'removed'
  held_why   TEXT,                   -- why it waits for review
  created    INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS posts_status ON posts (status, created);
CREATE INDEX IF NOT EXISTS posts_user ON posts (user_id, created);

CREATE TABLE IF NOT EXISTS reports (
  post_id    INTEGER NOT NULL,
  user_id    INTEGER NOT NULL,
  created    INTEGER NOT NULL,
  PRIMARY KEY (post_id, user_id)
);

-- Readers' reports that an AI summary on a talking point is wrong (no sign-in needed: one report per reader,
-- readers are told apart by a salted hash of their address, never stored in plain form).
CREATE TABLE IF NOT EXISTS story_reports (
  story      TEXT NOT NULL,          -- talking point key (docs/radar.json)
  who        TEXT NOT NULL,          -- 'u<user id>' when signed in, else a salted hash
  created    INTEGER NOT NULL,
  PRIMARY KEY (story, who)
);
CREATE TABLE IF NOT EXISTS story_flags (
  story      TEXT PRIMARY KEY,
  state      TEXT NOT NULL,          -- 'hidden' (waits for the editor), 'ok' (editor checked), 'removed' (editor removed the summary)
  updated    INTEGER NOT NULL
);
