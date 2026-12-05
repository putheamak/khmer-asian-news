# Mak's rules for Khmer-Asian News — read this first, every session

Every rule below was asked for by Mak (the editor). Each one is already built into the code or `config.yaml`.
Before changing anything, read this file and the newest `HANDOVER-*.md`. Never undo a rule without asking Mak.
When Mak gives a new rule, add it here (with the date) in the same session.

## What we publish
- Khmer first, English second. Southeast Asia focus; Cambodia and Southeast Asia are primary, global news allowed.
- Never: sport (Bang Sport Daily does it), party politics, crime, celebrities, betting, financial tips. Scam warnings are fine.
- Border, military, weapons, land stories are ⚠️ sensitive: editor's Telegram only, never on the website.
- Do not cover FASMEC. Political parties are on the skip list (3 Dec).

## Talking points (radar) on the website
- Every scheduled run publishes automatically. Mak never has to ask (4 Dec).
- Runs: 06:47 and 16:47 Cambodia time, started by the Cloudflare timer (GitHub timer is a backup) (5 Dec).
- New topics per run: up to 8, region quota 40% Cambodia, 40% Asia (incl. Southeast Asia), 20% Western (4 Dec).
- No repeats: the same news (or reactions/congratulations about it) joins the earlier story, never a second post (4 Dec).
- New topics must be today's news (newest headline at most 24 h old) (4 Dec).
- Outlets: every story on the site needs **at least 2 independent outlets**; new Cambodian topics need 3
  (2 if one is state media). One outlet is not strong enough (5 Dec).
- Show when the story appeared on our site; old stories keep their place.

## AI summaries (Gemini)
- Automatic and clearly labelled "AI summary, checked against the headlines below" (3–4 Dec).
- Written only from the outlets' headlines and descriptions; 3–5 sentences, Khmer and English.
- Must pass: code check (numbers, names) + AI fact check; one rewrite allowed; otherwise not published (4 Dec).
- Keep the strength of the outlets' words: turmoil ≠ crisis (ផលលំបាកសេដ្ឋកិច្ច, not វិបត្តិ). Use `terms:` and `names:` (4 Dec).
- Must be understandable to an ordinary Cambodian reader: explain acronyms/programmes in plain words (5 Dec).
- When the rules change, published summaries are re-checked automatically.
- Cost: hard limit $1 a day; exact tokens recorded daily (`data/ai_usage.json`, public page `ai-usage.html`);
  light thinking for simple jobs (photos, repeats). Be honest about cost; the key is shared with Bang Sport Daily.

## Photos and video (MEDIA_POLICY.md)
- One photo per post, but **no photo is better than a wrong one** (4 Dec).
- Order: embed the outlet's own post (Telegram photo > YouTube > Telegram video) → topic photo from Unsplash/Pexels,
  only if the AI confirms it fits → otherwise no photo. City/place photos are off (wrong ones: meteorite, Wat Phnom).
- Never copy photos from news websites, even with credit. Never AI-generated images.
- No stock photo for a specific culture/ceremony (Khmer wedding, Sangkran), nor for news of deaths or disasters.
- **A photo is never used for two stories, and a story keeps its photo once it has one** (5 Dec).

## Website behaviour
- Buttons must never make the page jump ("float"): update only the button, never redraw the page (4–5 Dec).
- Menus (⋯) open in place and close when tapping outside (5 Dec).
- Reader posts: ⋯ menu with Edit / Delete (own posts; editor: all), Copy link, Report (5 Dec).
- Every post (radar, articles, reader posts) has the same 5 buttons below it, in this order (5 Dec):
  ពិភាក្សា Discuss · ផុសឡើងវិញ Repost (to the reader's own profile, sign-in needed) · ចូលចិត្ត Like · រក្សាទុក Save ·
  ចែករំលែក Share (to Telegram, Facebook, copy link; the phone's share menu on phones).
- Reader pages (5 Dec): right after the first Telegram sign-in the reader sets up their page once (name readers see +
  short "about me", no phone numbers/links; photo from Telegram). Signing in again never asks again and never
  overwrites the chosen name. "Edit page" changes it later. Tab "👤 ទំព័រខ្ញុំ My page" sits next to ថ្មីបំផុត.
  The page has two tabs: ការផុស Posts and 🔁 ការផុសឡើងវិញ Reposts — every repost (radar stories and reader posts)
  shows there, and the green Repost button follows the reader on every device.
- Like button shows "ចូលចិត្ត / Like" (4 Dec). YouTube opens in a large player that works on phones (4–5 Dec).
- Sources open a small card inside the site first (4 Dec). Trending shows top 5 + "Show more" (4 Dec).

## Watch tonight
- From 19:00. Series only if episodes play in order from Episode 1; otherwise not shown (3 Dec).
- Videos that cannot play here (age-restricted, embedding off, blocked) are skipped.

## Working with Mak
- Explain honestly, in plain words; show proof (numbers, logs) when asked about cost or results.
- Secrets/tokens go only into GitHub secrets, never into chat.

- Timed runs never depend on GitHub's own timer (5 Dec: "do not excuse GitHub not running"). The hourly Cloudflare
  timer starts the radar at 06:47 and 16:47 plus backups at 07:47, 08:47, 17:47, 18:47, and Watch tonight at 18:47
  plus a 19:47 backup (GitHub's timer is only an extra layer). A backup skips only if that same slot already ran:
  a run started by hand earlier in the day must never cancel the next timed run.
