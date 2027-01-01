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

-- Comments on any story or post of the site (sign-in with Telegram needed to write; anyone can read).
CREATE TABLE IF NOT EXISTS comments (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  story      TEXT NOT NULL,          -- the site's post id (e.g. 'r<key>' for a talking point, 'u<id>' for a reader post)
  parent     INTEGER,                -- the comment this one answers
  user_id    INTEGER NOT NULL,
  text       TEXT NOT NULL,
  status     TEXT NOT NULL,          -- 'public', 'pending', 'removed'
  held_why   TEXT,
  created    INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS comments_story ON comments (story, created);
CREATE TABLE IF NOT EXISTS comment_reports (
  comment_id INTEGER NOT NULL,
  user_id    INTEGER NOT NULL,
  created    INTEGER NOT NULL,
  PRIMARY KEY (comment_id, user_id)
);
-- Likes (no sign-in needed: one like per reader, told apart like story_reports).
CREATE TABLE IF NOT EXISTS likes (
  story      TEXT NOT NULL,
  who        TEXT NOT NULL,
  created    INTEGER NOT NULL,
  PRIMARY KEY (story, who)
);
-- The editor's corrected text for an AI summary that readers reported.
CREATE TABLE IF NOT EXISTS story_edits (
  story      TEXT PRIMARY KEY,
  text_km    TEXT NOT NULL,
  text_en    TEXT NOT NULL,
  updated    INTEGER NOT NULL
);

-- When a post was last edited by its writer (or an editor).
CREATE TABLE IF NOT EXISTS post_edits (
  post_id    INTEGER PRIMARY KEY,
  edited     INTEGER NOT NULL
);

-- Reposts: a signed-in reader puts a story or post on their own profile ("Repost"). One per reader per story.
CREATE TABLE IF NOT EXISTS reposts (
  story      TEXT NOT NULL,          -- site post id: 'r<key>' talking point, 'u<id>' reader post, or an article id
  user_id    INTEGER NOT NULL,
  created    INTEGER NOT NULL,
  PRIMARY KEY (story, user_id)
);
-- 29 Dec 2026 (Mak): names of people who liked. ONLY likes sent by an app that tells the reader so (`named`); older likes stay without a name.
CREATE TABLE IF NOT EXISTS like_names (
  story      TEXT NOT NULL,
  user_id    INTEGER NOT NULL,
  created    INTEGER NOT NULL,
  PRIMARY KEY (story, user_id)
);
CREATE INDEX IF NOT EXISTS like_names_user ON like_names (user_id);
CREATE INDEX IF NOT EXISTS reposts_user ON reposts (user_id, created);

-- A reader's own profile page, set up once after the first sign-in (a row here = set up done).
-- The chosen name is also copied into users.name; Telegram sign-in then no longer overwrites it.
CREATE TABLE IF NOT EXISTS profiles (
  user_id    INTEGER PRIMARY KEY,
  bio        TEXT NOT NULL DEFAULT '',
  updated    INTEGER NOT NULL
);

-- Reader photos/videos (6 Dec, "Import files"): stored in Cloudflare R2 (binding MEDIA), one file per post.
CREATE TABLE IF NOT EXISTS uploads (
  key        TEXT PRIMARY KEY,         -- R2 object key, served at /m/<key>
  user_id    INTEGER NOT NULL,
  type       TEXT NOT NULL,            -- 'image' or 'video'
  bytes      INTEGER NOT NULL,
  post_id    INTEGER,                  -- set when used in a post
  created    INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS uploads_user ON uploads (user_id, created);
CREATE INDEX IF NOT EXISTS uploads_post ON uploads (post_id);

-- The editor's own titles for radar stories (6 Dec, "⋯ → Edit" on any story); summaries stay in story_edits.
CREATE TABLE IF NOT EXISTS story_titles (
  story      TEXT PRIMARY KEY,
  title_km   TEXT NOT NULL DEFAULT '',
  title_en   TEXT NOT NULL DEFAULT '',
  updated    INTEGER NOT NULL
);

-- 7 Dec: account management (Mak). Verified badges given by the editor on request; 18+ confirmation;
-- the editor's private notes and a log of moderation actions; small key/value store (alert times).
CREATE TABLE IF NOT EXISTS badges (
  user_id    INTEGER PRIMARY KEY,
  kind       TEXT NOT NULL,          -- journalist, official, business, organisation
  created    INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS badge_requests (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id    INTEGER NOT NULL,
  kind       TEXT NOT NULL,
  about      TEXT NOT NULL,          -- who they are, in their words
  proof      TEXT NOT NULL DEFAULT '', -- a public link that shows it (office page, press card post…)
  status     TEXT NOT NULL,          -- pending, approved, declined
  created    INTEGER NOT NULL,
  decided    INTEGER
);
CREATE INDEX IF NOT EXISTS badge_requests_status ON badge_requests (status, created);
CREATE TABLE IF NOT EXISTS consents (
  user_id    INTEGER PRIMARY KEY,
  adult      INTEGER NOT NULL,       -- 1 = confirmed 18 or older
  at         INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS mod_notes (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id    INTEGER NOT NULL,       -- the member the note is about
  text       TEXT NOT NULL,
  by_user    INTEGER NOT NULL,
  created    INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS mod_notes_user ON mod_notes (user_id, created);
CREATE TABLE IF NOT EXISTS mod_log (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  actor      INTEGER NOT NULL,
  action     TEXT NOT NULL,
  user_id    INTEGER,
  post_id    INTEGER,
  detail     TEXT,
  created    INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS mod_log_user ON mod_log (user_id, created);
CREATE TABLE IF NOT EXISTS meta (
  k          TEXT PRIMARY KEY,
  v          TEXT NOT NULL
);

-- Share cards for readers' posts (7 Dec): a 1200×630 picture the writer's (or editor's) browser draws,
-- stored in R2 at cards/p<id>.jpg, shown when the post's link is pasted on Facebook, Telegram…
CREATE TABLE IF NOT EXISTS post_cards (
  post_id    INTEGER PRIMARY KEY,
  v          INTEGER NOT NULL            -- time made; also the ?v= that makes Facebook fetch a new card
);

-- Follow (8 Dec): who follows whom. Bell (8 Dec): notifications for one member, and announcements from the editor to all.
CREATE TABLE IF NOT EXISTS follows (
  follower   INTEGER NOT NULL,
  followee   INTEGER NOT NULL,
  created    INTEGER NOT NULL,
  PRIMARY KEY (follower, followee)
);
CREATE INDEX IF NOT EXISTS follows_followee ON follows (followee, created);
CREATE TABLE IF NOT EXISTS notes (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id    INTEGER NOT NULL,          -- who gets it
  kind       TEXT NOT NULL,             -- follow, like, repost, comment, reply, approved, removed, badge_ok, badge_no
  actor_id   INTEGER,                   -- who did it (null = the site/editor)
  story      TEXT,                      -- 'u<id>' / 'r<key>' it is about
  text       TEXT,                      -- short excerpt (comment)
  created    INTEGER NOT NULL,
  seen       INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS notes_user ON notes (user_id, created);
CREATE TABLE IF NOT EXISTS announcements (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  text_km    TEXT NOT NULL,
  text_en    TEXT,
  link       TEXT,
  created    INTEGER NOT NULL,
  removed    INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS ann_seen (
  user_id    INTEGER PRIMARY KEY,
  last_id    INTEGER NOT NULL
);

-- Chat (8 Dec, Mak agreed the 5 rules): mutual follows only, text and links only, block/report,
-- same checks as posts, messages kept 6 months at most (bell reminder 2 weeks before).
CREATE TABLE IF NOT EXISTS chats (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  a          INTEGER NOT NULL,          -- smaller user id
  b          INTEGER NOT NULL,          -- larger user id
  created    INTEGER NOT NULL,
  last_at    INTEGER NOT NULL,
  warned     INTEGER NOT NULL DEFAULT 0,  -- messages up to this time were announced for deletion
  UNIQUE (a, b)
);
CREATE TABLE IF NOT EXISTS messages (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  chat_id    INTEGER NOT NULL,
  sender     INTEGER NOT NULL,
  text       TEXT NOT NULL,
  created    INTEGER NOT NULL,
  status     TEXT NOT NULL DEFAULT 'sent',   -- sent | held (phone number / money words, editor checks) | removed
  held_why   TEXT,
  seen       INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS messages_chat ON messages (chat_id, id);
CREATE INDEX IF NOT EXISTS messages_time ON messages (created);
CREATE TABLE IF NOT EXISTS chat_blocks (
  blocker    INTEGER NOT NULL,
  blocked    INTEGER NOT NULL,
  created    INTEGER NOT NULL,
  PRIMARY KEY (blocker, blocked)
);
CREATE TABLE IF NOT EXISTS chat_reports (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  chat_id    INTEGER NOT NULL,
  reporter   INTEGER NOT NULL,
  reason     TEXT,
  created    INTEGER NOT NULL,
  status     TEXT NOT NULL DEFAULT 'open'    -- open | done
);
CREATE TABLE IF NOT EXISTS chat_ok (
  user_id    INTEGER PRIMARY KEY,           -- accepted the chat rules
  created    INTEGER NOT NULL
);

-- Pages (9 Dec, Mak): organisations' accounts. For now only the site's own: Bang Sport Daily ('bsd') and the radar
-- ('radar'); names and details live on the site. Readers follow a Page like a person.
CREATE TABLE IF NOT EXISTS page_follows (
  user_id    INTEGER NOT NULL,
  page       TEXT NOT NULL,
  created    INTEGER NOT NULL,
  PRIMARY KEY (user_id, page)
);
CREATE INDEX IF NOT EXISTS page_follows_page ON page_follows (page);

-- Pages of organisations, created by a signed-in member (Mak, 9 Dec: "Create a Page" Part 1).
-- Not visible until the editor approves; the badge comes with approval. One person owns at most 3 Pages.
-- owner NULL = the owner deleted their account and the editor holds the Page (nothing lost).
CREATE TABLE IF NOT EXISTS pages (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  owner      INTEGER,
  name_km    TEXT NOT NULL,
  name_en    TEXT NOT NULL DEFAULT '',
  handle     TEXT NOT NULL UNIQUE,   -- @handle, lower case
  kind       TEXT NOT NULL,          -- journalist (news outlet), official, business, organisation = the badge
  logo       TEXT,                   -- uploads.key of the logo (R2)
  site       TEXT NOT NULL,          -- website or official Facebook page
  about      TEXT NOT NULL DEFAULT '',
  status     TEXT NOT NULL,          -- pending, live, declined, removed
  why        TEXT,                   -- the editor's reason when declined/removed
  created    INTEGER NOT NULL,
  decided    INTEGER
);
CREATE INDEX IF NOT EXISTS pages_status ON pages (status, created);
CREATE INDEX IF NOT EXISTS pages_owner ON pages (owner);

-- Create a Page Part 2 (Mak, 12 Dec): admins, «Post as: Me / Page», handover. New tables only (no column changes).
-- The owner stays in pages.owner; admins (at most 5) can post and comment as the Page; only the owner adds/removes
-- admins and hands the Page over. An admin can leave. If the owner deletes their account, the longest-serving admin
-- becomes the owner; with no admin, the editor holds the Page (Part 1).
CREATE TABLE IF NOT EXISTS page_admins (
  page_id    INTEGER NOT NULL,
  user_id    INTEGER NOT NULL,
  added_by   INTEGER,
  created    INTEGER NOT NULL,
  PRIMARY KEY (page_id, user_id)
);
CREATE INDEX IF NOT EXISTS page_admins_user ON page_admins (user_id);
-- a post made as a Page (posts.user_id = the person who wrote it, for the editor; readers see only the Page)
CREATE TABLE IF NOT EXISTS post_pages (
  post_id    INTEGER PRIMARY KEY,
  page_id    INTEGER NOT NULL,
  user_id    INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS post_pages_page ON post_pages (page_id);
CREATE TABLE IF NOT EXISTS comment_pages (
  comment_id INTEGER PRIMARY KEY,
  page_id    INTEGER NOT NULL
);

-- Page traffic light (Mak, 12 Dec): the Page carries responsibility for its posts. Green goes live, Yellow waits for
-- another owner/admin of the same Page, Red is frozen for the editor. Each Page post the editor removes is a strike;
-- 3 strikes in 30 days pause the Page until the editor resumes it.
CREATE TABLE IF NOT EXISTS page_strikes (
  page_id    INTEGER NOT NULL,
  post_id    INTEGER NOT NULL,
  created    INTEGER NOT NULL,
  PRIMARY KEY (page_id, post_id)
);
CREATE TABLE IF NOT EXISTS page_freeze (
  page_id    INTEGER PRIMARY KEY,
  why        TEXT,
  created    INTEGER NOT NULL
);

-- Bayon (12 Dec): the editor's decisions on videos — show (a tier-B video goes live) or hide (any video comes off)
CREATE TABLE IF NOT EXISTS bayon (
  vid        TEXT PRIMARY KEY,           -- YouTube video id
  action     TEXT NOT NULL,              -- show | hide
  by_user    INTEGER,
  created    INTEGER NOT NULL
);

-- Trips (14 Dec 2026): the editor's check of places along the routes — 'ok' (✓ checked) or 'hide'
CREATE TABLE IF NOT EXISTS trip_marks (
  place TEXT PRIMARY KEY,
  state TEXT NOT NULL,
  updated INTEGER NOT NULL
);

-- Topics added by members from the post box (Mak, 16 Dec 20:19: "add more", e.g. Agro-business). Live at once; the
-- name passes the word checks; 2 new topics per member a day; the editor can rename or hide. Posts use topic "x<id>".
CREATE TABLE IF NOT EXISTS topics_custom (
  id       INTEGER PRIMARY KEY AUTOINCREMENT,
  name     TEXT NOT NULL,
  name_low TEXT NOT NULL UNIQUE,
  creator  INTEGER,
  created  INTEGER NOT NULL,
  hidden   INTEGER NOT NULL DEFAULT 0
);

-- 18 Dec (Mak: "add more" in the Page type): a type the creator writes in («ក្លឹបកីឡា»…). The Page gets the Organisation
-- badge (pages.kind = 'organisation'); the written type is shown on the Page.
CREATE TABLE IF NOT EXISTS page_types (
  page_id INTEGER PRIMARY KEY,
  label   TEXT NOT NULL
);

-- 20 Dec (Mak): a member's topic is shown in the reader's language — Khmer on the Khmer site, English on the English
-- site. The name the member wrote is kept in topics_custom; the other language is translated automatically (Gemini)
-- and the editor can correct both in Moderation → Member topics. by = 'ai' or 'editor' (the editor's names win).
CREATE TABLE IF NOT EXISTS topic_names (
  topic_id INTEGER PRIMARY KEY,
  name_km  TEXT NOT NULL,
  name_en  TEXT NOT NULL,
  by       TEXT NOT NULL DEFAULT 'ai',
  updated  INTEGER NOT NULL
);

-- 20 Dec (Mak: "it has to be off the GitHub once after deleted post"): readers' share cards live in R2 (rcards/<card>.jpg),
-- not in the public git repository. Made by the "Share cards" job; served at /rc/<card>.jpg only while the post is public.
-- sig = a hash of what the card shows (no words stored); meta = the words of a shared social post for the preview text.
CREATE TABLE IF NOT EXISTS reader_cards (
  card    TEXT PRIMARY KEY,
  post_id INTEGER NOT NULL,
  sig     TEXT NOT NULL,
  meta    TEXT,
  v       INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS reader_cards_post ON reader_cards (post_id);

-- 21 Dec (Mak): DEALS TEST — a separate page (taprom.com/deals/), not part of the app yet. Small sellers post their own
-- deal (their own photo); the editor approves; buyers order through Telegram (a chat with the seller's order-taker).
CREATE TABLE IF NOT EXISTS deals (
  id        INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id   INTEGER NOT NULL,
  kind      TEXT NOT NULL DEFAULT 'street',   -- street | shop
  title     TEXT NOT NULL,                    -- what is sold
  price     TEXT NOT NULL,                    -- today's price as the seller writes it (៛ or $)
  old_price TEXT,
  area      TEXT NOT NULL,                    -- Khan (district) in Phnom Penh
  place     TEXT NOT NULL,                    -- commune / landmark
  hours     TEXT,
  orders_tg TEXT,                             -- Telegram username of whoever takes orders (without @)
  phone     TEXT,
  photo     TEXT,                             -- uploads.key (uploads.post_id = -deal id)
  status    TEXT NOT NULL DEFAULT 'pending',  -- pending | live | paused | sold | removed (by the editor) | deleted (24 Dec)
  created   INTEGER NOT NULL,
  expires   INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS deals_live ON deals (status, expires);

-- 22 Dec (Mak): DEALS TEST, step 2 — video or photo, an optional link to the seller's Facebook/TikTok post, the exact
-- place (lat/lon), the price as a number for totals, and up to 30 days. Separate table (the deals table stays as it is).
CREATE TABLE IF NOT EXISTS deal_more (
  deal_id    INTEGER PRIMARY KEY,
  media_type TEXT,               -- image | video
  link       TEXT,               -- https link to the seller's own post (Facebook, TikTok, Instagram, YouTube, Telegram)
  lat        REAL,
  lon        REAL,
  price_num  REAL,               -- today's price as a number, in `currency`
  currency   TEXT                -- KHR | USD
);
-- 22 Dec (Mak): a deal posted AS a member's Page (owner or admin) → the shop's name and logo; all its deals on one shop page
CREATE TABLE IF NOT EXISTS deal_page (
  deal_id    INTEGER PRIMARY KEY,
  page_id    INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS deal_page_page ON deal_page (page_id);
-- 24 Dec (Mak): a linked post alone is enough; it may be another person's (food reviewer) → credit, shop name, orders only once
-- the seller agreed; "checked" = the day the price and hours were last confirmed. Taps: numbers only.
CREATE TABLE IF NOT EXISTS deal_link (
  deal_id    INTEGER PRIMARY KEY,
  link_owner TEXT,               -- own | other
  link_by    TEXT,               -- whose post it is (credit)
  shop_name  TEXT,               -- the shop shown in the post
  agreed     INTEGER NOT NULL DEFAULT 0,
  checked    INTEGER,
  map_url    TEXT                -- the shop on Google Maps, when its link holds no LAT, LON
);
CREATE TABLE IF NOT EXISTS deal_taps (
  deal_id    INTEGER NOT NULL,
  day        TEXT NOT NULL,      -- Cambodia date
  kind       TEXT NOT NULL,      -- map | order | play | tg
  n          INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (deal_id, day, kind)
);
-- 24 Dec 21:54 (Mak): the smallest number for an order — set by the editor per offer; without a row the site's own setting counts (bot_settings: phsar_min_khr)
CREATE TABLE IF NOT EXISTS deal_min (deal_id INTEGER PRIMARY KEY, min_qty INTEGER NOT NULL);
-- 24 Dec 17:10 (Mak): posting management — the last thing done to an offer, by whom, and the editor's reason when taken down
CREATE TABLE IF NOT EXISTS deal_admin (
  deal_id    INTEGER PRIMARY KEY,
  reason     TEXT,
  action     TEXT,
  by_user    INTEGER,
  at         INTEGER
);
-- Orders: every order comes to ONE order desk first (a private Telegram group + the web desk), then goes to the seller.
CREATE TABLE IF NOT EXISTS orders (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  deal_id    INTEGER NOT NULL,
  qty        INTEGER NOT NULL,
  phone      TEXT NOT NULL,
  name       TEXT,
  area       TEXT,
  address    TEXT,
  lat        REAL,
  lon        REAL,
  unit       REAL NOT NULL,      -- price of one, in currency
  currency   TEXT NOT NULL,      -- KHR | USD
  delivery   REAL NOT NULL,      -- flat delivery: $1 or ៛4,000
  total      REAL NOT NULL,      -- unit × qty + delivery (cash on delivery)
  buyer_tg   TEXT,               -- Telegram id when ordered inside Telegram (for status messages)
  buyer_user INTEGER,
  ip_hash    TEXT,
  status     TEXT NOT NULL DEFAULT 'new',   -- new | accepted | sent | seller_ok | seller_no | delivering | done | cancelled
  note       TEXT,
  created    INTEGER NOT NULL,
  updated    INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS orders_status ON orders (status, created);
-- 24 Dec 22:23 (Mak): the buyer's order invoice — a random waiting number 1–100 (never the same as another open order's) and the
-- secret key of the invoice page; by_buyer = the buyer cancelled it
CREATE TABLE IF NOT EXISTS order_invoice (
  order_id   INTEGER PRIMARY KEY,
  no         INTEGER NOT NULL,
  token      TEXT NOT NULL UNIQUE,
  by_buyer   INTEGER NOT NULL DEFAULT 0
);
-- the order bot: settings (desk group chat id, webhook secret) and who has started the bot (so it may message them)
CREATE TABLE IF NOT EXISTS bot_settings (k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS bot_users (tg_id TEXT PRIMARY KEY, role TEXT, started INTEGER NOT NULL);

-- 22 Dec (Mak): «សួរតាព្រហ្ម» — the AI information desk (PRIVATE: editors only at first). One row per question:
-- counts the daily limits, and the unanswered questions show the editor which official pages to add to the library.
CREATE TABLE IF NOT EXISTS ask_log (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id    INTEGER NOT NULL,
  q          TEXT NOT NULL,
  lang       TEXT,
  covered    INTEGER NOT NULL DEFAULT 0,
  sources    TEXT,
  created    INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS ask_log_user ON ask_log (user_id, created);
CREATE INDEX IF NOT EXISTS ask_log_created ON ask_log (created);
-- 22 Dec 20:39 (Mak): the editor's CHECKED answers for «សួរតាព្រហ្ម», written on the Ask page; used first
CREATE TABLE IF NOT EXISTS ask_notes (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  title      TEXT NOT NULL,
  text       TEXT NOT NULL,
  lang       TEXT,
  url        TEXT,
  checked    TEXT NOT NULL,
  by_user    INTEGER,
  created    INTEGER NOT NULL
);
-- 25 Dec (Mak): «ឯកសារកម្ពុជា / Cambodia Publications» — the editor's own corrections and decisions on an entry of docs/publications.json
CREATE TABLE IF NOT EXISTS pub_marks (
  pub        TEXT PRIMARY KEY,
  state      TEXT NOT NULL DEFAULT 'draft',   -- draft | ok (checked by the editor) | hide
  sum_km     TEXT,
  sum_en     TEXT,
  by_user    INTEGER,
  updated    INTEGER NOT NULL
);
-- 29 Dec (Mak): the editor's own Khmer title of an entry (a table of its own, so the live table above needs no change)
CREATE TABLE IF NOT EXISTS pub_titles (pub TEXT PRIMARY KEY, title_km TEXT NOT NULL, by_user INTEGER, updated INTEGER NOT NULL);

-- 26 Dec: answers of open services kept for Ask (OpenStreetMap asks us to; also OpenAlex). Only place and author names, never a question.
CREATE TABLE IF NOT EXISTS ask_cache (k TEXT PRIMARY KEY, v TEXT NOT NULL, at INTEGER NOT NULL);

-- 30 Dec (Mak): what a linked website or document says about itself (title, text, address of its picture), for the card under a post
CREATE TABLE IF NOT EXISTS link_cards (url TEXT PRIMARY KEY, ok INTEGER NOT NULL, card TEXT, tries INTEGER NOT NULL DEFAULT 1, at INTEGER NOT NULL);

-- 30 Dec 15:47 (Mak): PDF documents, uploaded only as a Page that the editor allowed (page_docs). scan: wait | ok | bad; nobody can open a file before ok
CREATE TABLE IF NOT EXISTS page_docs (page_id INTEGER PRIMARY KEY, by_user INTEGER, created INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS doc_files (
  key        TEXT PRIMARY KEY,         -- uploads.key
  page_id    INTEGER NOT NULL,
  user_id    INTEGER NOT NULL,
  name       TEXT NOT NULL,            -- shown on the card
  rights     INTEGER,                  -- when «we own this or have permission» was ticked
  scan       TEXT NOT NULL DEFAULT 'wait',
  why        TEXT,                     -- why the file was refused
  pages      INTEGER,
  links      TEXT,                     -- websites the PDF links to (for the editor)
  hold       TEXT,                     -- the Page rule's own reason to wait (words, links)
  approved   INTEGER,                  -- when it first became public
  cleared    INTEGER,                  -- the editor looked at it after a report
  created    INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS doc_files_page ON doc_files (page_id, created);
CREATE INDEX IF NOT EXISTS doc_files_scan ON doc_files (scan);

-- 31 Dec 2026 (Mak: a backend that people without technical skills can use): the Desk, docs/desk/, server/src/desk.js.
-- What a person wrote about an entry (now: Opportunities). `data` = only the fields that differ from the file made by the robots; own = 1: made by hand, in no file.
CREATE TABLE IF NOT EXISTS desk_items (kind TEXT NOT NULL, id TEXT NOT NULL, own INTEGER NOT NULL DEFAULT 0, data TEXT NOT NULL, rev INTEGER NOT NULL DEFAULT 1, by_user INTEGER, updated INTEGER NOT NULL, PRIMARY KEY (kind, id));
-- one draft for each entry; state: draft | sent (waits for the owner) | back (the owner sent it back with a note)
CREATE TABLE IF NOT EXISTS desk_drafts (kind TEXT NOT NULL, id TEXT NOT NULL, own INTEGER NOT NULL DEFAULT 0, data TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'draft', note TEXT, by_user INTEGER NOT NULL, updated INTEGER NOT NULL, PRIMARY KEY (kind, id));
-- every change, who and when; `before` = how it was, for «undo»
CREATE TABLE IF NOT EXISTS desk_log (n INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, id TEXT NOT NULL, title TEXT, action TEXT NOT NULL, before TEXT, by_user INTEGER, created INTEGER NOT NULL);
-- helpers: they write and send; only editors (EDITOR_TG_IDS) publish
CREATE TABLE IF NOT EXISTS desk_people (user_id INTEGER PRIMARY KEY, role TEXT NOT NULL DEFAULT 'writer', added_by INTEGER, created INTEGER NOT NULL);
-- 31 Dec 2026, 17:44 (Mak: "make sure data and system security"): the Desk's second lock. A one-time code to the person's own Telegram opens it for 12 hours.
-- Only fingerprints (SHA-256) are kept, never the code or the key itself.
CREATE TABLE IF NOT EXISTS desk_codes (user_id INTEGER PRIMARY KEY, code TEXT NOT NULL, tries INTEGER NOT NULL DEFAULT 0, expires INTEGER NOT NULL, sent INTEGER NOT NULL, hour INTEGER NOT NULL, n INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS desk_doors (h TEXT PRIMARY KEY, user_id INTEGER NOT NULL, created INTEGER NOT NULL, expires INTEGER NOT NULL);

-- 2 Jan 2027 (Mak): the Share kit (docs/kit/, editors only). Only numbers are kept: which opportunity, which channel, which day. Nothing about the person.
CREATE TABLE IF NOT EXISTS kit_hits (id TEXT NOT NULL, ch TEXT NOT NULL, day TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (id, ch, day));
-- what was posted by hand already, and the preview picture of each opportunity's own link (R2: kit/<id>.jpg; sig = the facts it was drawn from)
CREATE TABLE IF NOT EXISTS kit_posts (id TEXT NOT NULL, ch TEXT NOT NULL, at INTEGER NOT NULL, by_user INTEGER, PRIMARY KEY (id, ch));
CREATE TABLE IF NOT EXISTS kit_cards (id TEXT PRIMARY KEY, v INTEGER NOT NULL, sig TEXT);
