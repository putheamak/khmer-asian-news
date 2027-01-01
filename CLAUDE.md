# Khmer-Asian News — notes for Claude

- **Start of every session: read `RULES.md` (Mak's rules) and the newest `HANDOVER-*.md` before doing anything.**
  Newest: `HANDOVER-2026-12-29.md` (28–29 Dec: what was done, what waits for Mak, the 30 Dec price comparison), then `HANDOVER-2026-12-27.md` (state of the whole site, how to test), `HANDOVER-2026-12-25.md`, `HANDOVER-2026-12-23.md`.
  Add every new rule Mak gives to `RULES.md` in the same session. Never undo a rule without asking Mak.
  Follow the "Lessons of 5 Dec 2026", "Lessons of 23–25 Dec" "Lessons of 26 Dec" and "Lessons of 28 Dec" in RULES.md: stories live on time, new looks new, no excuses, prove before
  saying "published".
  To see the LIVE site as a reader does (embeds included): run the "Site screenshots (read only)" workflow, then
  `git clone -b site-shots` the screenshots (the sandbox cannot open the site or Facebook itself).

- Khmer-lens Southeast Asia news, Khmer first, English second. Owner/editor: Mak (putheamak).
- Current stage (29 Dec): live at taprom.com — radar with AI summaries, reader posts, Pages, Bayon, Watch, five guide pages; Opportunities (new calls wait in a private box for Mak); Phsar Thmei, Ask and Cambodia Publications are private tests (before any change to Ask: RULES.md 25 Dec 22:59). First copied from
  putheamak/bang-sport-daily, but this repository never shares data with it.
- **News summaries (1 Jan 2027):** Claude writes them twice a day (07:46 and 16:46), NEWS-DAILY.md; the paid Gemini stays off until Mak says "yes, we go paid again".
- **Share kit** (2 Jan, docs/kit/, private): pictures, words and counted links to share opportunities by hand; RULES.md 2 Jan 01:11.
- **The Desk** (31 Dec, docs/desk/, private): content kept by people with forms; RULES.md 31 Dec 16:40. What a person wrote there wins over the files.
- The radar never covers sport (Bang Sport Daily does), party politics, crime, celebrities, betting, or financial tips.
  Readers MAY post sport (topic "កីឡា / Sport", 6 Dec); Cambodian stories from bangsportdaily.com may be linked later.
  Scam warnings are in scope. Border/military/land stories are listed with ⚠️ and need extra care.
- Facebook is not read automatically (Meta terms); Facebook signals come only from tips.yaml.
- Most behaviour is in config.yaml; change settings there before changing code. Run `python -m pytest` after changes.
- Free for readers; NOT open source: code visible on GitHub, all rights reserved (COPYRIGHT), heading for a business
  (6 Dec). Never add an open-source licence or call it open source. Not built for Google AdSense. Photos and video follow MEDIA_POLICY.md:
  embed the original post (Telegram/Facebook/YouTube…) with credit, or free-licence/official/permitted media.
  Never re-host others' photos (credit is not permission). Never use AI to generate any image or video.
- Ministry of Information registration is not done yet; the editor will handle it before the newsroom publishes.
