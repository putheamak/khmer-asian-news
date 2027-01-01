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
- Runs: 06:47 and 14:47 Cambodia time (2nd slot moved from 16:47 on 5 Dec so readers get it in the afternoon), started
  by the Cloudflare timer (GitHub timer is only an extra layer).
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
- Looks like YouTube (7 Dec): each video shows its YouTube thumbnail (loaded from YouTube, never re-hosted); on a
  computer, resting the mouse on it plays a silent moving preview. Phones get no auto preview (saves readers' data).
- Channels Mak adds by link are added as he asks (7 Dec: KOOL ដ្រាម៉ា Khmer Dub, KUKAN Drama Channel).

## Working with Mak
- Explain honestly, in plain words; show proof (numbers, logs) when asked about cost or results.
- Secrets/tokens go only into GitHub secrets, never into chat.

- Timed runs never depend on GitHub's own timer (5 Dec: "do not excuse GitHub not running"). The hourly Cloudflare
  timer starts the radar at 06:47 and 14:47 plus backups at 07:47, 08:47, 15:47, 16:47, and Watch tonight at 18:47
  plus a 19:47 backup (GitHub's timer is only an extra layer). A backup skips only if that same slot already ran:
  a run started by hand earlier in the day must never cancel the next timed run.

## Lessons of 5 Dec 2026 — every agent/session must work by these
1. **Live means live, on time.** Each slot's stories are on the website within minutes of the run finishing,
   and never later than the slot's last backup + 15 min (morning ≤ 09:00, afternoon ≤ 17:00). Nothing waits for Mak.
2. **New must look new.** A story's time on the site is when it ARRIVED on our site (radar.json `published` = the
   run's time), never the outlet's article time. Stories from the latest run carry "🆕 ទើបបន្ថែម" for 12 hours and come
   first in ថ្មីបំផុត. The Telegram digest starts with "🆕 N new stories are live" (or says plainly that there are none).
3. **No excuses — not GitHub, not anything.** A missed run is our design's fault and gets fixed the same day.
   Never blame a tool; say what went wrong in our setup, fix it, and add the lesson here.
4. **Check before saying "done/published".** Prove it from the run log + the Pages deploy + the data file (count of
   new stories), and say plainly what could not be checked (e.g. the live page from the sandbox).
5. **A run started by hand never cancels a timed run** (the skip test is "did THIS slot already run?").

- Facebook in posts (6 Dec): a shared Facebook post/reel/video opens by itself (no tap), at its real size — photo or
  video centred, reels upright, the whole caption shown (Facebook's own embed code). App "share" links are turned
  into the post's real address; if that fails the card offers "Open on Facebook", never an empty box.
6. **Every run must bring new stories when new stories exist** (6 Dec). The site chooses its new stories from ALL
   stories with 2+ outlets (the "pool"), skipping what is already on the site — never only from the digest's
   short lists. A run that finds many stories but adds 0 is a fault to fix the same day.
- Party politics abroad is out too (6 Dec): elections, second terms, party leaders and party names (UMNO, DAP, PAP,
  Pheu Thai, Golkar…) are skipped; a story on the site that the rules now exclude leaves the site at the next run.
- A shared Facebook link opens on the site right after posting (6 Dec): the server tries 3 times while posting,
  the page asks again at once (0/4/10/25 s) and opens the post in place; the hourly repair is only a last net.
- Posting (6 Dec): one "New post" button only (the separate "ផុស from social" button is gone). The composer has
  "# " inside the text box, and tools "🖼️ Import files" (one photo or video per post), "＃ Add #", "🔗 Add link".
  Hashtags in posts are tappable and search the site. Photos are resized to 1600 px and re-saved (location data
  removed); videos up to 50 MB / 3 min. A new member's photo/video waits for the editor; trusted members' show at once.
  Readers' own files are stored in Cloudflare R2 (needs R2 enabled on the account).
- Embeds fit every screen (6 Dec): Facebook posts/reels are centred and never cut off on small phones (320 px),
  phones, tablets and computers; posts at most 500 px wide, reels upright. Checked with "Site screenshots" on
  320/360/412/768/1024/1366 px (width, centre and height measured).
- Phones first (6 Dec): every screen size must look right, not only the computer. Under each post the buttons
  (ពិភាក្សា · ផុសឡើងវិញ · ចូលចិត្ត · រក្សាទុក · ចែករំលែក) span the post's width, centred, whole words on one line
  (text size follows the screen). Facebook captions must be readable in dark mode and in a browser's own night
  mode (Vivo, Samsung…): no white box behind Facebook in dark mode.
- Smooth like Bluesky (6 Dec): grey placeholder cards first, the feed drawn ONCE at start-up (not redrawn as data
  arrives), 15 posts at a time with more added while scrolling, Facebook/Telegram embeds load only near the screen
  with their space kept (no jumping), new posts/stories shown as a "↑ ប៉ុស្តិ៍ថ្មី" button instead of moving the page.
  Check with "Site screenshots" (speed.json: first post, kB, layout jumps < 0.1, freezes).
- Sport (6 Dec, Mak): readers may post sport — it is a 6th topic "កីឡា / Sport" for reader posts only, listed on the
  About page and allowed by the Terms. The radar still never picks up sport (Bang Sport Daily covers it); some
  Cambodian stories from bangsportdaily.com will be linked on the site later.
- About page (6 Dec): editor shown as "Mak" only; the "free and open source" section is removed.
- Site wording (6 Dec): when Mak corrects text, change ONLY the Khmer (use his wording exactly); keep the English as
  it is until he asks. Done so far: policy.html (Sources, AI use, Photos and video, Corrections, Independence), privacy.html (main list; account, delete-account and age/badge items 7 Dec), terms.html (main list).
- Code and business (6 Dec): Mak is moving Khmer-Asian News toward a business. The repository stays public (free
  hosting/automation, transparency) but is NOT open source: no licence, COPYRIGHT file = all rights reserved. The
  site never says "open source"; Terms say "Ownership: all rights reserved, code visible for transparency".
  Later: move moderation word lists to a hidden setting if they are abused; go private (GitHub Pro) when the
  business needs it.
- YouTube playlists (6 Dec): a shared playlist shows YouTube's own player by itself when it comes near the screen
  (picture + title, no empty box); it plays only when the reader taps ▶. Single videos keep their picture + ▶.
- Editor edits radar stories by hand (6 Dec): "⋯" on every radar story. Editor sees ✏️ កែសម្រួល (title + summary,
  Khmer and English, prefilled), 🙈 លាក់រឿងនេះ (gone for readers, editor still sees it), ↩️ show again / back to the
  original. The edit is stored on the server (story_edits + story_titles) and the radar never overwrites it; the
  story shows "✏️ កែតម្រូវដោយនិពន្ធនាយក" instead of the AI label. Readers' "⋯": copy link, report a mistake.
- Sport content (7 Dec): two ways, both tagged #កីឡា and counted in the Sport feed: (1) Mak's own posts of sport links;
  (2) on Mak's request, a brief of a bangsportdaily.com article, written by Claude (AI) in Khmer + English into
  docs/sport.json, shown by the "Bang Sport Daily" account with "សង្ខេបដោយ AI ពីអត្ថបទ Bang Sport Daily", the
  article's own credited photo and a "read the full article" link. Mak can correct it with ⋯ → ✏️. The radar still
  never picks up sport. Topic counts include readers' posts.
- Stories written by Claude (asked 12 Dec 18:41): (1) Bang Sport Daily briefs in docs/sport.json (Svay Rieng–Hanoi,
  Crown–Svay), shown by the Bang Sport Daily account, label «សង្ខេបដោយ AI ពីអត្ថបទ Bang Sport Daily», topic #កីឡា; kept
  until removed from the file. (2) Radar summaries rewritten by Claude on 9 Dec (ai = claude-… in docs/radar.json:
  Oman–Singapore, judges, Maybank), same AI label as Gemini's; they stay 14 days like all radar stories (archive_days).
  12 Dec fix: a file that arrived after the first drawing (slow network) was never drawn → they showed on one
  refresh and not the next; now the page redraws (only when the reader is at the top).
- Editorial account «Khmer-Asian News» (Mak, 12 Dec 19:01): the 3 hand-written explainers of 3 Dec (tourism 52%,
  Aon $1bn data-centre insurance, Khmer wedding on UNESCO list), written by Claude as examples and built into
  index.html, were TAKEN OFF (not editor-checked, no AI label, in the site's own name before Ministry registration).
  Text kept in archive/editorial-2026-12-03.txt (not on the website). The account stays for later: AFTER the
  Ministry registration, rare (1–2 a week) "what it means for Cambodia" editorials by Mak — written by him, or
  drafted by Claude and checked by him, with a clear byline («និពន្ធដោយ Mak» / «ព្រាងដោយ AI ពិនិត្យដោយនិពន្ធនាយក»).
  The radar stays the main channel (3 runs a day); Bang Sport Daily briefs stay as they are.
- App-like, no refresh button (7 Dec): the reader's own changes show at once everywhere (e.g. a new name on all their
  posts); every minute and on returning to the tab the site quietly syncs counts and story edits in place, new
  posts/stories come via "↑ ប៉ុស្តិ៍ថ្មី"; pull down at the top refreshes without reloading; a newly published
  version is switched in when the reader returns to the tab (same page, same scroll position).
- Accounts and moderation (7 Dec, Mak):
  - Sign-in stays Telegram only (Telegram verifies a real phone number; the site never stores the number).
  - 18+ only: set-up asks "ខ្ញុំមានអាយុ ១៨ ឆ្នាំ ឬលើស"; posting/commenting needs it (older members confirm once).
  - "លុបគណនីរបស់ខ្ញុំ" on My page deletes posts, comments, reposts, files and the account; a banned member keeps a
    blank record so the same Telegram account cannot come back.
  - Verified badge "✔ អ្នកសារព័ត៌មាន / ស្ថាប័នរដ្ឋ / អាជីវកម្ម / អង្គការ" on request (who + proof link), checked by
    the editor by hand; never ask for ID cards.
  - Moderation page has 3 tabs: រង់ចាំពិនិត្យ (queue) · សមាជិក (members: search, filters, each member's posts,
    comments, private notes, trust/ban/unban, badge, action log) · សំណើសញ្ញា (badge requests).
  - Telegram alerts to the editor from the post server: at :47 each hour when something new waits (posts, comments,
    reports, badge requests) and a daily summary at 21:47 Cambodia.

## Tabs on a computer (7 Dec)
- Any row that swipes left-right on a phone must also move on a computer: ‹ › arrows, mouse wheel and drag.

## Icons (7 Dec)
- All buttons, labels and menus use the site's own modern line icons (svg, same style as the side menu), never emoji.
  New UI needs an icon: add it to IC in index.html and use ic("name"). Emoji inside story text and country flags stay.

## Share links (7 Dec)
- Copy link / Share give https://khmerasian-api.putheamak.workers.dev/s/<id>: Facebook, Telegram, X… see a big card
  (Khmer headline on the site colours, docs/cards/<id>.jpg); people are sent straight to the story.
- Cards are typography only (no photos of others, no AI images). The radar makes them each run; "Share cards" workflow by hand.
- Card looks (Mak, 7 Dec): story with a photo = photo card (photo full size, headline over it, photo credit on the card);
  no photo = text card. Tagline on cards: "ព័ត៌មានអំពីអាស៊ីអាគ្នេយ៍ តាមរយៈទស្សនៈវិស័យខ្មែរ" (Mak's words).
- PREVIEW RULES FOR READERS' POSTS (Mak, 7 Dec 19:11) — what Facebook/Telegram show when a post's link is pasted:
  1. Uploaded photo -> the photo itself, no words over it.
  2. Uploaded video -> a frame of the video with a ▶ (portrait video: blurred sides like Facebook), no words over it.
  3. Shared YouTube link -> YouTube's own picture of the video.
  4. Shared Facebook / Telegram / TikTok / Instagram / Bluesky post -> CHANGED by Mak 9 Dec 14:48: OUR words card (same
     site template as other cards) with the reader's words, or the original post's words, and "ចែករំលែកពី <platform> ·
     <who>". Never the original's photo (MEDIA_POLICY). The link stays ours (no more sending Facebook to the original:
     Bluesky's own preview was a bare "bsky.app" box). People who tap the link come to our site.
  5. Words-only post (no photo, video or social link) -> the only case with a words card on the site colours.
  Headline-over-photo cards are for the site's own stories (radar, Bang Sport Daily) only.
  Cards (video frames, words cards, story cards) are made by the "Share cards" job, never by readers' browsers; the post
  server starts it when a post goes public or is edited. Proof: "Share link check" with id = all -> data/share-report.md
  lists every story and post as ✅ / ↪ / ❌ (since 9 Dec every shared social post must be ✅, not ↪). Run it before saying sharing works.
- Share links follow the page language and the editor's hand edits (Mak, 7 Dec): copied on the Khmer site = Khmer card
  and Khmer words; on the English site (?l=en) = English card (<id>.en.jpg) and words, and it opens the English site.
  An edit or undo by the editor remakes the cards at once (the post server starts "Share cards").

## Sharing confirmed (Mak, 7 Dec 20:42) — keep it this way
- Mak tested the share links on Facebook and confirmed they work. This setup is now the standard; do not change it
  without asking Mak: /s/<id> links, story cards (headline over photo / words card, Khmer + English), readers' posts
  by the PREVIEW RULES above, cards made only by the "Share cards" job, fresh ?v= on every copied link.
- After any change that touches sharing: run "Share link check" (id = all); all links must be ✅ or ↪ before saying done.
- When testing a link Facebook has already seen, change the ending (?v=t2…): Facebook keeps its first copy.
- Phones (Mak, 7 Dec 20:59): Share opens the same row as on computers (Telegram · Facebook · Copy link · More…). The
  Facebook button uses facebook.com/sharer with the story's own link. "More…" = phone share menu with the link only
  (sending a title too made the Facebook app keep showing the first story).

## Evening radar run (Mak, 7 Dec 22:57)
- Three runs a day: 06:47 (8 new), 14:47 (8 new), 18:47 evening (UP TO 5 new, never padded with weak stories) = about 20 a day.
  Evening backups 19:37 and 20:27 (GitHub) plus the Cloudflare timer at 19:47 and 20:47. Same skip rule: a backup does
  nothing if the radar already ran since 18:32.
- A quiet evening with fewer than 5 good stories is honest, not a failure (the "every run must bring new stories"
  lesson applies in full to the morning and afternoon runs). Review after two weeks (around 21 Dec).
- Watch has its own run queue (it starts at the same minute as the evening radar).

## Bluesky links and My page (Mak, 8 Dec)
- A Bluesky post link (bsky.app/profile/…/post/…) opens Bluesky's own embed by itself, like Facebook posts; shared
  links send preview apps to the original Bluesky post.
- A new post shows on My page at once after posting (no refresh).

## Follow and the bell (Mak, 8 Dec)
- Follow: "· តាមដាន" next to a member's name on posts, a Follow / Following button and follower counts on profiles,
  and a "តាមដាន" (Following) tab on the home page with posts from people you follow. Up to 200 follows a day.
- Bell (top right; the "write an announcement" box is a small editor-only button, 8 Dec): notifications for follows, likes and reposts of your post (once per person), comments and
  replies, your post approved or removed, badge decisions; plus announcements from the editor to all readers
  (written from the bell page; readers who are not signed in see announcements only). Red count = unread;
  opening the bell marks them read. Checked every minute while the site is open.

## Chat (Mak agreed, 8 Dec 21:59) — the 5 rules, shown to every member before their first chat
1. Mutual follow only: you can message someone only when you both follow each other.
2. Text and links only (no photos or files).
3. Block and report on every chat. Only a reported chat lets the editor see its latest 30 messages; otherwise
   nobody, including the editor, reads private messages.
4. Same checks as posts: messages with a phone number or money/transfer words are held until the editor lets them
   through (Moderation → សារ). New members: 30 messages a day; trusted members: 300.
5. Messages are kept on Cloudflare for 6 months at most, then deleted automatically (daily at 09:47 Cambodia).
   Each member gets a bell notice at least 2 weeks before their old messages are deleted.
- The rules are shown in full and must be accepted ("ខ្ញុំយល់ និងយល់ព្រម") before the first chat, are in the Terms and
  Privacy pages, and a short reminder sits at the top of every chat. Never weaken these without asking Mak.


## Discussion and chat speed (Mak, 8 Dec 22:21)
- Every comment has Reply (replies to replies stay in the same thread, start with "@name", and that person is told).
  Report shows on other people's comments, Delete on your own (the editor sees Delete on all).
- An open discussion updates by itself: every 5 s, every 20 s after 2 quiet minutes, paused when the tab is hidden;
  the writing box is never touched. Open chat: every 2.5 s, 8 s after a quiet minute. Bell and chat counts: every 20 s
  and at once when you come back to the tab.
- Profiles (8 Dec 23:01): the follower / following counts open lists of those members (each with Follow); every
  member name and picture (posts, comments, chat, lists) opens that member's page; profile buttons all the same style.

## Mak's 4 tips for AI summaries (9 Dec 10:53, confirmed 11:05: ADD them to the usual way, nothing new)
The usual writing rules stay exactly as before; these 4 tips are added on top (PROMPT in brief.py):
1. No repeating: each sentence a new key point. No restating the headline, no sentence only about which outlet
   reported it, no "no direct link to Cambodia reported yet" filler (end with another key point instead).
2. Key takeaways in plain Khmer: turn hard phrases into their meaning; natural Khmer, never word-for-word.
3. Who is who: an unknown company/fund/organisation gets, in brackets, what it is and its home country,
   e.g. GIC (Singapore's state investment fund), LIC (India's state life-insurance company).
4. Explain group names, e.g. ASEAN-6 = the six largest ASEAN economies (Indonesia, Thailand, Singapore, Vietnam,
   Philippines, Malaysia).
- Background in brackets may come from general knowledge only when certain; the news itself only from the outlets.
- 9 Dec 11:05: Claude rewrote the 5 summaries of the 06:47 run by these tips (chips, GIC/LIC/Oyo, judges,
  Oman–Singapore, Maybank; marked `rewrite` in docs/radar.json) for Mak to check, Khmer first. The Singapore deposit-
  rates story was not rewritten: it leaves the site at 14:47 (financial tips).

## Khmer wording changes by Mak (11 Dec 23:20) — Khmer only, English unchanged
- Story edit box button: «រក្សាទុក» (key `edSave`; the profile set-up keeps «រក្សាទុកប្រវត្តិរូប»).
- AI label under summaries: «ការសង្ខេបដោយ AI អាចមានកំហុសឆ្គង សូមផ្ទៀងផ្ទាត់ជាមួយចំណងជើងប្រភពខាងក្រោម».
- Topic photo label: «រូបតំណាង (មិនមែនរូបព្រឹត្តិការណ៍)»; the Policy page quotes it as «រូបតំណាង» too (Mak, 23:33).
- Save buttons (Mak, 11 Dec 23:33): "Save" = «រក្សាទុក» (general, e.g. story edit box); "Save my profile" =
  «រក្សាទុកប្រវត្តិរូប» (a person's profile); "Save my page" = «រក្សាទុកក្នុងទំព័រ» (an organisation's Page only).
- Profile (Mak, 11 Dec 23:48): Bluesky/X-style header — blue cover band, large photo overlapping it, ONE main button
  "Edit profile" «កែប្រវត្តិរូប», and a "⋯" menu with Create a Page, Request a verified badge, Sign out and (below a
  line, red) Delete my account. Other people's profiles: Follow (+ Message) in the same place. English tab "My account"
  = «គណនីខ្ញុំ»; English "Edit profile" = «កែប្រវត្តិរូប»; "1 follower" singular in English.
- Trending box «កំពុងពេញនិយម» (Mak, 12 Dec 00:01): each story is a soft rounded row with a small ">" arrow. Computers:
  hover = grey background, blue title, arrow turns blue. Touch screens: tap = grey flash (no hover). No underline
  (it cuts Khmer letters below the line). Keyboard: Tab + Enter opens a story.
- Trending on phones/tablets (Mak, 12 Dec 00:04): screens ≤1100px (no right column) get «កំពុងពេញនិយម» as a row of
  swipe cards at the top of «សម្រាប់អ្នក» only (not Latest/Following/topics/search results), up to 8 stories, same
  order as the right-hand box (trendList()). Hidden on computers. Phones have no search box yet — not built.
- Badge (Mak, 12 Dec 00:09): «កំណែសាកល្បង» = "Trial version" in English (not "Preview"; Preview = «ផ្ទាំង»).
- Search icon (Mak, 12 Dec): beside the message and bell icons on every screen. Phones/tablets: opens a search bar
  over the header (back arrow closes and clears it; results filter as you type). Computers: jumps to the
  right-column search box, which stays HIDDEN until the icon is clicked (Mak, 12 Dec 00:24: no duplicate search);
  it hides again when empty and you click away, or with Esc; it stays open while it holds a search. Phones ≤480px: smaller round icons and the language switch shows only the OTHER language
  (EN or ខ្មែរ) so the page title fits in full.
- WARNING: tools/pages.py is OUT OF DATE for about/privacy/terms/policy (Mak's finished wording lives in the HTML).
  Never regenerate those pages with it; edit docs/*.html directly (11 Dec: regenerating would have undone Mak's text).

## Khmer wording: «យើងខ្ញុំ» (Mak, 9 Dec 12:23)
- When the site speaks about itself, write «យើងខ្ញុំ», never «យើង» — on every page, menu, button and message.
  The only «យើង» kept: «តើមានន័យយ៉ាងណាសម្រាប់យើង?» on radar stories, where "us" means all Cambodians incl. the reader.
- Privacy page items «សារ (ការជជែកឯកជន)» and «ខ្លឹមសារពីភាគីទីបី» are now Mak's wording; English updated to match (Mak, 12:31). Terms page: no change needed.
- Note: tools/pages.py is OLDER than the live docs/*.html pages (it lacks messages, age check etc.). Edit the
  docs/*.html pages directly; do not run tools/pages.py or the newer pages are lost.

## Screens (Mak, 9 Dec 12:51)
- The site must fit every phone and tablet, portrait and landscape. The right column (search, ថ្មីៗ list) stays fixed
  (sticky) beside the feed and never runs off the screen. Tablets 1101–1239px wide get narrower side columns.
- Before pushing a layout change, check these widths in a real browser (no sideways scrolling, nothing cut off):
  360, 390, 430, 780 (phone landscape), 768, 820, 1024, 1112, 1138, 1180, 1194, 1280, 1366, 1440.
- Phones (Mak, 10 Dec 15:19): check SIGNED IN too (4 tabs + chat + bell + editor's 6th button), in Khmer and English,
  with a Khmer font installed (fonts-noto-core) — the signed-out check missed «គណនីខ្ញុំ» running off the edge.
  On phones the tabs share the width (no hidden tab), html/body overflow-x:clip, Facebook boxes shrink to fit.
- 9 Dec 14:47 run (first with the 4 tips): 4 of 8 stories published; the stricter check rejected 5. Two were false
  alarms ("United States" when outlets wrote "US") — country/nationality words are now allowed as background.
  Watch the next runs: if the tips keep cutting stories below target, tell Mak (quality vs number of stories).
- Share link endings for reader posts moved from ?v=j… to ?v=k… (9 Dec) so Facebook drops its old copy of the original preview.

## Watch tonight (Mak, 9 Dec 15:42)
- KOOL ដ្រាម៉ា (Khmer Dub) first: its series lead the picks (`first: true`; Khmer-made series still come before it).
- KUKAN Channel OFF (Chinese audio). Watch is for shows a Cambodian viewer can follow.
- Each channel has `audio:` (km = Khmer incl. Khmer dub). Not Khmer (English films/trailers, Korean) -> the player asks
  YouTube for Khmer subtitles (cc_load_policy=1&cc_lang_pref=km&hl=km). YouTube shows them only when the video has a
  Khmer track or can auto-translate; the badge says «អក្សររត់ខ្មែរ (CC)», never a promise.
- Page design: cinema look (dark), «ជម្រើសពិសេសយប់នេះ» big pick on top (first pick = KOOL when it has one), then
  rows of covers: បន្តមើល (episode saved in the reader's browser), រឿងភាគនិយាយខ្មែរ, រឿងភាគបរទេស, film, trailers,
  ពីយប់មិញ. Tap a cover -> it becomes the big player. Before 19:00: countdown + last night's picks.
- Badges: «និយាយខ្មែរ», «អក្សររត់ខ្មែរ (CC)», «ផលិតកម្មខ្មែរ», «EP 1–n».
- 9 Dec 16:02 fixes (Mak): (1) English films still showed English subtitles — cc_lang_pref only works with a real
  Khmer track. Now the page also asks YouTube's player to AUTO-TRANSLATE subtitles into Khmer (postMessage
  setOption captions track + translationLanguage km; unofficial, may be ignored) and shows a visible tip: ⚙ →
  Subtitles → Auto-translate → Khmer. (2) "Tiger Cubs" could not play: Episode 2 was a YouTube Premiere scheduled for
  15 Dec. A scheduled Premiere / live video is NOT released: the series stops before it (page check
  LIVE_STREAM_OFFLINE/isUpcoming + API liveBroadcastContent=upcoming, also for stored episodes).
- Movie night = Hollywood first (Mak, 9 Dec 16:07). Order (`rank`): Warner Bros. official free full films
  (Warner Bros. Entertainment + Warner Bros. Classics, "Full Movie" titles, Cambodia region check) → Hollywood
  classics from the Internet Archive (`watch: classics:` list, 1950 or earlier, public domain; played in archive.org's
  player, each once) → Korean Classic Film. Classics have English audio and NO Khmer subtitles (Archive player).
- Classics: only the full film (no 'short/clip/trailer/excerpt' copies, runtime ≥ 40 min when listed) (9 Dec).
- Sport story pictures (Mak, 9 Dec 16:21): a photo from a club's official Facebook page is never copied onto the site
  (MEDIA_POLICY); put the official post's link in docs/sport.json `embed:` and the story shows that post embedded
  (Facebook/Telegram/YouTube) instead of `photo`. Svay Rieng Hanoi story: Hanoi skyline replaced by Morodok Techo
  Stadium photo, then (16:27) the club's official post facebook.com/pkrsvrofficial/posts/… embedded. Facebook "share/p/…"
  links are turned into the real post address by tools/sport_embeds.py in the "Share cards" job.

## Names on the site (Mak, 9 Dec 16:47)
- Menu/page «ប្រធានបទថ្មីៗ» → «ព័ត៌មានថ្មីៗ»; the radar account «រ៉ាដាប្រធានបទថ្មីៗ» → «រ៉ាដាដំណឹងថ្មីៗ» (Khmer only;
  English unchanged). Also in Editorial policy and Sitemap.
- The line «រ៉ាដារកឃើញរឿងនេះដោយស្វ័យប្រវត្តិ (គ្មាន AI)…» is removed from stories and from the top of ព័ត៌មានថ្មីៗ
  (it read as "no AI" next to the «សង្ខេបដោយ AI» label). How the radar and AI work stays explained in the Editorial
  policy; the AI label on each summary stays.

## Accounts and Pages (Mak, 9 Dec 18:12)
- People have an ACCOUNT; organisations have a PAGE («ទំព័រ» / Page). For now only the site's own Pages: Bang Sport
  Daily (badge ✔ អ្នកសារព័ត៌មាន, website bangsportdaily.com) and the radar «រ៉ាដាដំណឹងថ្មីៗ» (a Khmer-Asian News Page).
- A Page: name + «ទំព័រ» label + badge, @handle, about, website, follower count, Follow button, its stories. Tap the
  name on any story to open it. Readers follow a Page like a person (server table page_follows, /api/pages,
  POST /api/pages/<slug>/follow); followed Pages' stories appear in «តាមដាន» and new ones ring the bell
  («ការផុសថ្មីពី …», last 3 days; seen when the bell is opened; kept in the reader's browser).
- Never create Pages for outlets the radar quotes (Khmer Times, Fresh News…): that would look as if they publish here.
  Outside organisations get a Page only on request, through the verified-badge flow, approved by Mak — and ideally
  after the Ministry of Information registration.
- One headline everywhere (Mak, 9 Dec 20:41): when the editor corrects a story (⋯ → ✏️), the corrected headline is
  used everywhere it shows — the story, the bell («ការផុសថ្មីពី…»), «កំពុងពេញនិយម», search, share cards and share
  links (function ttl() / storyText() on the site; cards.py and the post server read the same edits).
- Account wording (Mak, 9 Dec 21:08): «ទំព័រ» now means only an organisation's Page. A person's own: «គណនីខ្ញុំ»
  (was ទំព័រខ្ញុំ), «កែប្រវត្តិរូប» (was កែទំព័រ), and «ប្រវត្តិរូប» in setup/profile wording (រៀបចំប្រវត្តិរូបរបស់អ្នក,
  រក្សាទុកប្រវត្តិរូប, ប្រវត្តិរូបអ្នកប្រើ…). Also Privacy and Terms. English unchanged.
- Badges (agreed 9 Dec): people keep person-type badges (✔ អ្នកសារព័ត៌មាន); «ស្ថាប័នរដ្ឋ», «អាជីវកម្ម», «អង្គការ» are for
  Pages. Accounts that already have one keep it until they create a Page (then it moves to the Page). Apply when
  "Create a Page" (account → «បង្កើតទំព័រ» → editor approval) is built.

## Create a Page — Part 1 (built 9 Dec 21:50, Mak's approved flow of 21:17)
- Account «គណនីខ្ញុំ» → «បង្កើតទំព័រ» → one form: name Khmer (+ English), @handle (a–z 0–9 _ ., 3–30, unique; names
  of our own Pages reserved), type (ស្ថាប័នសារព័ត៌មាន / ស្ថាប័នរដ្ឋ / អាជីវកម្ម / អង្គការ = the badge), logo (optional,
  own upload, 512 px), website or official Facebook page (https), one line "about" (no links/phone numbers).
- A request is NOT visible until the editor approves (Moderation → «សំណើទំព័រ»: choose/correct the badge, approve,
  decline with a reason, remove a live Page). Telegram alert «🏢 new Page request(s)» at :47. Owner gets a bell note.
- One person owns at most 3 Pages (waiting + live). The owner may withdraw a waiting/declined request.
- Badges: the person's badge request now offers only ✔ អ្នកសារព័ត៌មាន; government/business/organisation badges come
  only with a Page. On approval, an owner's old ស្ថាប័នរដ្ឋ/អាជីវកម្ម/អង្គការ badge moves to the Page (removed from the person).
- Owner deletes their account: waiting requests are deleted; live Pages stay, held by the editor (owner empty), logo kept.
- Page slugs are p<id>; the site reads members' Pages from /api/pages (info) — nothing hard-coded. Followable like bsd/radar.
- Part 2 built 12 Dec (see below).
- New Khmer wording for this feature was written by Claude — Mak to check it (change only the Khmer, his words).

## Create a Page — Part 2 (built 12 Dec, agreed scope of 9 Dec)
- Admins: the owner adds up to 5 admins by their @username (member must have confirmed 18+); the admin hears it on the
  bell («បានបន្ថែមអ្នកជាអ្នកគ្រប់គ្រងទំព័រ»). Only the owner adds/removes admins; an admin can leave («ចាកចេញពីទំព័រ»).
  Account → «ទំព័ររបស់ខ្ញុំ» → «គ្រប់គ្រង» (owner) / «ចាកចេញពីទំព័រ» (admin). The 3-Page limit counts owned Pages only.
- «Post as» («ផុសជា» / «បញ្ចេញមតិជា»): owners and admins choose Me or a live Page when posting or commenting. Readers
  see only the Page (name, logo, badge, @handle) — in the feed, the story header, search, share previews and the bell.
  The editor still sees who wrote it («ផុសដោយ …»). The writer's own review rules still apply (a new member's post as a
  Page waits for the editor). A Page's posts show on the Page, in Following for its followers, and never on the
  admin's own profile. Any owner/admin of the Page may edit or delete its posts and comments.
- Handover: the owner gives the Page to one of its admins (tap twice to confirm); the old owner stays on as an admin.
  The new owner must have fewer than 3 Pages.
- Owner deletes their account: the longest-serving admin becomes owner (bell «អ្នកឥឡូវជាម្ចាស់ទំព័រ») and the Page's
  posts stay; with no admin the editor holds the Page (Part 1) and can give it to an admin later (Moderation → Pages).
- A removed Page hides its posts and comments. Pages still cannot chat (messages stay person-to-person).
- Database: new tables page_admins, post_pages, comment_pages (no column changes). Test: server test 20.
- New Khmer wording written by Claude — Mak to check (change only the Khmer, his words).

## Page traffic light — shared responsibility (Mak, 12 Dec 14:34; replaces "new member's Page post waits for the editor")
- The editor cannot approve hundreds of Page posts a day. A Page carries responsibility for its posts; the system
  checks every post and comment made as a Page (free word rules in server/src/index.js: RED_WORDS, YELLOW_WORDS,
  POLITICAL, phone numbers, links — tune the lists there; AI checks can come later if Mak wants to pay for them):
  - 🟢 GREEN — nothing risky found → live at once, whatever the writer's own trust.
  - 🟡 YELLOW — political words, phone number, money-transfer/account words, drug/weapon words, a link to a website
    other than the Page's own (shared Telegram/YouTube/TikTok/Facebook/Instagram/Bluesky posts are fine), or a
    photo/video from a writer who is not trusted yet → waits for ANOTHER owner/admin of the same Page (bell
    «បានផុសអ្វីមួយ ដែលរង់ចាំអ្នកពិនិត្យ», account → «ទំព័ររបស់ខ្ញុំ» → «ពិនិត្យ (n)» → «បង្ហាញ» / «លុប»). Nobody
    approves their own post. A Page run by one person sends Yellow to the editor's queue.
  - 🔴 RED — gambling/betting, scam promises, adult content, threats/hate → frozen at once for the editor; the owner
    is told on the bell.
- Strikes: every Page post the editor removes is a warning («ការព្រមាន n/3», owner told). 3 warnings in 30 days pause
  the Page automatically (it cannot post or comment; owner told); the editor resumes it in Moderation → Pages
  («បើកវិញ», warnings cleared).
- People posting as themselves keep the old rules (new members' posts wait for the editor until trusted).
- Khmer wording for this was written by Claude — Mak to check. Server test 21.

## Bayon «បាយ័ន» — video library of knowledge (agreed 12 Dec 13:38; build right after Create a Page Part 2)
- A Reels/Shorts/TikTok-style page of knowledge videos: science, earth & space, history, economy, discoveries,
  technology & AI, drones, robots, sport knowledge — Khmer and English, about Cambodia and the world. Menu item
  «បាយ័ន / Bayon» below «ព័ត៌មានតាមប្រធានបទ».
- Sources: YouTube first (embedded player only, never downloaded or re-hosted; credit + link to the channel; videos
  whose owner blocked embedding are skipped). TikTok/Facebook Reels only by hand with a link.
- Channel list in two tiers chosen by Mak: A (broadcasters, science bodies) go live automatically; B (Khmer creators)
  wait in Mak's review list (one tap). Left out: conspiracy/pseudoscience, children's channels, and other people's
  AI-made videos (agreed). Sport: knowledge only (science/history of sport); sport news links to bangsportdaily.com.
- Collection: each channel's free YouTube feed checked on the radar runs + YouTube's free API for length/embeddable/
  kids/views. Short videos in the swipe player; long documentaries as cards. No Gemini (creators' own titles).
- Speed: a video shows its picture first and loads the player only when watched.
- Built 12 Dec: khmerasian/bayon.py (config.yaml `bayon:` = channels A/B, topic words, skip/AI-made/sport-news words,
  hide list), runs with every radar run (step "Bayon videos", never holds up the news) and on demand
  (Actions → "Bayon now", which also lists channels found ✅/❌). Library: data/bayon.json (up to 1,500, best kept);
  site: docs/bayon.json (best 500). Site menu «បាយ័ន» (6th icon on phones): «វីដេអូខ្លី» swipe player (9:16, plays on
  tap, stops when swiped away) and «ឯកសារ» grid; topic chips (វិទ្យាសាស្ត្រ, ផែនដី និងអវកាស, ប្រវត្តិសាស្ត្រ,
  សេដ្ឋកិច្ច, បច្ចេកវិទ្យា និង AI, ការរកឃើញ, ចំណេះដឹងកីឡា) and ខ្មែរ/English. Editor: «ពិនិត្យ (n)» with «បង្ហាញ» /
  «លាក់» (stored on the post server, /api/bayon); «លាក់» also takes any A video off. Credit «វីដេអូរបស់ <channel> ↗».
- Starting channels (Claude's proposal, Mak to confirm A/B in config.yaml): A = RFI Khmer, VOA Khmer, NASA, ESA,
  Kurzgesagt, TED-Ed, DW Documentary, National Geographic, CNA Insider, Veritasium; B = the six Khmer creators Mak sent.
- Khmer wording for Bayon written by Claude — Mak to check.
- First fill (12 Dec 16:00): 15 of 16 channels found; 205 videos (117 A live incl. 42 Shorts, 88 B waiting).
  Open items: RFI Khmer's @handle "@RFIKhmer" is wrong (Mak to send the channel link); VOA Khmer "@VOAKhmer" is an
  old account with 2011 news → `disabled: true` (YAML: never use `off:` as a key, it reads as false); few
  technology/AI videos (add channels). B channels seen: Your Perspective = aliens/paranormal; IMAGINE IF = Cambodia–
  Thailand border/boycott and war analysis (sensitive); VANNY Reading = self-help, not knowledge — Mak decides.
- 12 Dec 16:06 (Mak): RFI Khmer = @RFI_Km (tier A, `only_topic_words`: only titles matching a knowledge topic, never its
  news programmes/politics — `news_words`; with the API key it reads its last 200 uploads, `api_pages: 4`);
  Business Cambodia @business-cambodia (B: entrepreneurship + history; its channel says it reposts others' videos —
  check each); បុរាណកាល @បុរាណកាល (B: Khmer history). 237 videos after this run.
- YOUTUBE_API_KEY added by Mak 12 Dec 16:45 (Google Cloud project "Default Gemini Project", key restricted to YouTube
  Data API v3; no charge, free daily quota). First API run: 835 videos in the library, 500 on the site, 160 Shorts.
- RFI Khmer (12 Dec 17:10): its uploads are almost all news, so it is tier B with only space/science titles; its
  knowledge series comes from PLAYLISTS Mak chooses (`playlists:` in config.yaml → those videos are tier A, live).
  A channel moved between A and B moves its videos too.
- RFI playlists (Mak, 12 Dec 17:17–17:18): PL1ie9jay6H_Cj21DOY3D3N7JR1Vd6MWmA (science/space, 139 videos) and
  PL1ie9jay6H_D1oAaKzGZt4xMHb0Cf8T7D (health → new topic «សុខភាព / Health»). A playlist can set its topic:
  `{id: PL…, topic: health}`.
- Ranking (12 Dec): knowledge does not go stale — age costs at most 1 point; Khmer videos +1 (Khmer-first site);
  trusted (A) +2; then views per day. On the site: at most 100 per channel and 40 per channel+topic; 600 in all.
  News broadcasts («កម្មវិធីព័ត៌មាន…») are never in Bayon, even inside a chosen playlist (skip_words).
- Bayon layout (Mak, 12 Dec 18:28): screens ≥700px show Shorts as a grid (3 per row on a PC) instead of one tall
  player; phones keep the swipe player. On a mouse computer the chip rows wrap (a mouse cannot swipe them).
  Order: a new order every day (Cambodia date), the same for everyone all day, better videos more often near the top.
- Bayon grid (Mak, 12 Dec 20:31, measured): «វីដេអូខ្លី» and «ឯកសារ» use the same grid on screens ≥700px — 3 per
  row, 12px gap, edges in line with the chips (at 1384px: cards 181px, edges 409–975). Live streams are left out.
- Bayon name and icon (Mak, 12 Dec 20:35): Khmer menu/page name «បណ្ណាល័យបាយ័ន» (English stays "Bayon"). Icon = our own
  line drawing of a Bayon face tower (stepped tiers, smiling face), drawn by hand in code — not a photo, not AI-made.
- YouTube answers GitHub's servers with "503" on most feed requests and a "not a bot" wall on the playability check
  (the Watch page has the same problem). Bayon retries the feed; the real fix is the free YOUTUBE_API_KEY secret
  (Google Cloud → enable "YouTube Data API v3" → API key → GitHub secret YOUTUBE_API_KEY): it also gives length,
  kids' flag and embeddable, and helps Watch tonight.
- Before launch: a short message to each Khmer creator ("we feature your videos with credit"); later a "Bayon partner"
  badge. Order agreed: 1) Mak picks 10–20 channels A/B (Claude proposes a starting list), 2) build, 3) run 1–2 weeks.

## Watch tonight checks (Mak, 9 Dec 21:51)
- Khmer subtitles on English films: Mak confirmed they WORK on his phone (auto-translate request). Keep it.
- "Hollywood classic could not be played": a classic is picked only if the Archive copy really plays —
  `archive_playable()` checks archive.org/metadata: not dark/restricted, and a browser video file (MP4/h.264/WebM/Ogg)
  of at least 40 minutes. A dead copy is skipped for the next most-watched copy; if none plays, the film is not shown.

## Cost, search, wording (Mak, 9 Dec 22:10)
- AI summaries: LIGHTER thinking for writing and fact-checking (config `brief: thinking: {write: medium, check: medium}`),
  but quality is still a must: code check + AI fact check + one rewrite stay exactly as before, and Mak corrects by hand
  (⋯ → ✏️) after a story is live. Watch passed/failed and cost in ai-usage for a few days; if quality drops, tell Mak
  and go back to full thinking (remove the line).
- Gemini 3.6 Flash introductory price ends 31 Dec 2026 ($0.75/$3.75 → $1.50/$7.50 per 1M tokens): Mak wants to discuss
  and act BEFORE January (the $1/day limit, own key, Bang Sport Daily's few cents). Raise it with Mak by ~20 Dec.
- Search looks in each story's headline AND text (Khmer + English), incl. Bang Sport Daily briefs (Shopee Cup etc.).
  Mak wants Khmer-Asian News and Bang Sport Daily linked to each other (collaboration).
- Privacy and Terms Khmer wording: DONE by Mak (9 Dec afternoon). No open wording items there.
- Brand name / domain / logo: Mak decides within 1–2 days (from 9 Dec).

## Real outlets only (Mak, 9 Dec 22:35 — quality first)
- Weak sources (config `weak_sources`: finance apps, aggregators/reposters, press-release reprints, statistics/blog
  sites, very small local sites) may show as extra links but NEVER count toward "at least 2 independent outlets".
  First check for every story = 2 REAL outlets. On 9 Dec this removed 4 of 92 stories (ADB road, Maybank ASEAN-6,
  ASEAN declarations, flying car Bali) at the next run.
- Critical news with ONE real outlet (Mak agreed 9 Dec 22:40; config `radar: critical_single`). All must be true:
  1. the one outlet is strong: state media (TVK, AKP), an official government/ministry site, a wire agency (Reuters,
     AFP, AP) or a `trusted_single` regional outlet (CNA, Straits Times, Bangkok Post…);
  2. the subject is critical for readers now: scam warning, disaster/severe weather, health alert, official rule or
     price change that affects people (visa, work permit, tax, fuel/electricity price, power cuts…);
  3. labelled «ប្រភពតែមួយ / Single source» on the site (badge + sentence above the source);
  4. Mak is told at once: first line of the run's Telegram report «⚠️ SINGLE-SOURCE critical story is live»;
  5. at most 2 a day. When a second real outlet reports it, it joins the story and the label goes.
  Border/military/land (⚠️) stays off the website even if critical. Same AI summary checks as every story.
- Editor's decision wins (Mak, 9 Dec 22:49, ADB Siem Reap road story "is considerable"): a story Mak corrected by hand
  (⋯ → ✏️, server story_edits / state "edited") is NEVER removed by the outlet-count rules (2 real outlets / weak
  sources). The skip list, ⚠️ sensitive and the 14-day archive still apply. To drop it: ⋯ → hide.
- Old stories stay (Mak, 9 Dec 22:56): stories published before `radar: weak_rule_since` (9 Dec 23:00 Cambodia) keep
  the old count and stay on the site even with weak sources. The 2-real-outlets rule applies to stories from 10 Dec on.
  Mak reviews the progress on 10 Dec.
- Reprints (Mak's word «បោះផ្សាយឡើងវិញ», 9 Dec 22:56): weak sources are shown under a story with a small
  «បោះផ្សាយឡើងវិញ / Reprint» tag and are NOT counted in "N independent outlets" (radar.json refs `weak: true`).

## AI summary failures (11 Dec, checked from the run logs 9–11 Dec)
- 9–11 Dec: 25 summaries published, 38 lost (42 failed even after the rewrite). Top reasons on the final try: the
  required "what this means for Cambodia/SEA" sentence added meaning the outlets did not give (≈20), padding that
  repeats the headline to reach 3 sentences (≈12), missing who-is-who brackets (≈10). Proposals put to Mak.
- Fixed false alarms of the code check (11 Dec): spelled-out short forms the outlets used (MME → Ministry of Mines
  and Energy, Fed, WB, IMF, USDA, AMRO) are allowed; numbers inside background brackets (ASEAN+3) are left to the AI
  checker; Khmer decimal comma ៧,៥ = 7.5; ordinals (eighth = 8). Made-up names and numbers are still caught.
- Mak's answers (11 Dec 12:20): KEEP 3–5 sentences. KEEP medium thinking and watch cost + passes for 1 more day (to
  12 Dec): full thinking costs much more for the same quality; his worry is the lower NUMBER of published stories.
  The "what this means for Cambodia/SEA" last sentence: Mak said follow what was agreed on 10 Dec around 23:00 —
  that talk is not in the repo or the handovers; Claude asked Mak to restate it (11 Dec). Do not change the
  sentence rule until it is written here.
- The 10 Dec evening chat is lost (gone from Mak's chat list too) and no code from it reached the repo (no commits
  between 10 Dec 15:26 and 11 Dec 11:42 except the bots). Mak recalls (11 Dec 12:35): Create a Page Part 1 + Part 2
  (admin management, on request); editor's corrections must update shared cards (built 7/9 Dec); weekly speed check
  (built: Monday 09:13). Part 2 is NOT built yet. Lesson: write every agreed rule into RULES.md during the chat,
  not only at the end, so a lost chat loses nothing.
- 11 Dec 06:47 run: 12 summaries tried, 2 published, 10 failed after the rewrite; 3 of the 10 began with code-check
  false alarms (IMF, World Bank, MME), fixed 11 Dec 12:02. Gemini bills every call, failed ones too (no refund for
  failing our check): ≈ $0.28 of the morning's $0.34 went on summaries that were not published.

## "What this means" sentence + cutting failed summaries (Mak, 11 Dec 13:07 — trial until Sunday 13 Dec)
Agreed rules (PROMPT and CHECK in brief.py):
1. The last sentence says what the news means for Cambodia / Southeast Asia ONLY with a real link: the outlets say
   it, or a well-known certain fact links it (Cambodia uses the US dollar widely → a US Federal Reserve rate rise can
   make dollar loans here dearer; Cambodia is an ASEAN member → an ASEAN rule applies to it). Use "can/may", never
   predict ("will…").
2. Global news gets that sentence only when it strongly affects the world economy or people in the region.
3. Never empty sentences: "this highlights / reflects / marks a milestone / underlines / shows the importance of…".
   No real link → end with another key point from the outlets.
4. Still 3–5 sentences (Mak, 11 Dec): short sentences, each a DIFFERENT fact from the outlets; never pad by
   repeating the headline.
5. Khmer dates, months and number words in Khmer (ថ្ងៃទី៧ ខែធ្នូ, ៧,៥ ពាន់លានដុល្លារ); no English word left untranslated
   except names and short forms; official names exactly as in `names:`.
6. Region quota unchanged: Cambodia 40%, Asia incl. Southeast Asia 40%, Western 20%.
Cost logic ("cutting failures is the only way to cut the waste" — Gemini bills every call, failed ones too):
7. First try: the code check AND the AI fact check both run, so the one rewrite fixes ALL problems at once.
8. The rewrite EDITS the first version (keeps what was right, changes only what the checker named, adds nothing).
9. A story that failed is NOT paid for again with the same outlets (data/ai_failed.json, kept 3 days). It gets one
   more try only when a new outlet reports it, or when the writing rules change (`PROMPT_V` in brief.py, now 3).
10. Medium thinking stays (Mak, 11 Dec): his view is that full thinking costs much more for the same quality.
Review: Mak checks results from the 11 Dec 14:47 run until Sunday 13 Dec, then we align again. Measure per day
in data/ai_usage.json: published ÷ tried (11 Dec morning: 2 of 12 = 17%) and $ per published story (10 Dec $0.085;
6–8 Dec about $0.02).
12 Dec 18:06 (Mak: "#1 go ahead" = keep cutting failed summaries): 12 Dec so far 15 published, 5 failed (75%,
$0.035 per published story). Two more false alarms fixed: a spelled-out short form after another word
("China Greater Bay Area" = GBA) and an official name with a plain word before it or its short form in brackets
(«អង្គការ យូណេស្កូ (UNESCO)» = «យូណេស្កូ»). Headline repeats (padding to 3 sentences) left for the Sunday review.
Photos cost about 3% of Gemini spend (12 Dec): Mak wants photo cost cut 20–30% per summary without losing unique
photos — built 12 Dec 18:28 (Mak: go ahead): the writer gives the photo search words (or "none") in the same call,
  so the photo step's own word call is skipped (about half the photo calls). The fit check stays; photos stay unique.
Fallback agreed by Mak (11 Dec 13:32), decided at the Sunday 13 Dec review:
11. If the trial still costs more per published story than 6–8 Dec (about $0.02) AND quality is lower, go BACK to
    the 6–8 Dec way: writer/checker wording of commit 9f33b6b (brief.py PROMPT and CHECK, before Mak's 4 tips of
    9 Dec) and full thinking (remove `thinking:` in config.yaml, commit a9397e7). Keep the 11 Dec code-check
    false-alarm fixes and the no-paid-retry logic (they change no rule, only stop waste). Ask Mak before switching.
12. Then improve step by step after reading what Gemini's summaries get wrong. Option Mak raised: Claude finalises
    each summary and Mak edits on the site afterwards (as on 9 Dec 11:05) — to discuss on Sunday (it uses Mak's
    Claude limit).

## Speed — like Facebook / Bluesky (Mak, 10 Dec 11:08)
- Opening the site: the phone keeps the last feed, account, counts (localStorage `kan_snap`, only for the same
  signed-in session; cleared on sign-out) and a copy of the site + stories files (service worker `sw.js`). The page
  is drawn from these at once; fresh data replaces them quietly. The feed is redrawn ONLY if something changed (a
  redraw reloads Facebook posts); otherwise counts are patched in place. New stories at the top come in by
  themselves in the first seconds, later behind "↑ New posts". A new site version switches in once (no loops).
- All server requests at start go out at the same time (not "me" first).
- Posting: the server waits at most 3 s for Facebook to turn a share link into the post's address, then saves the
  post and finishes in the background (plus the hourly repair); share cards are made in the background. The new
  post is shown at once on the page; the feed refreshes quietly behind it.
- "My account" opens at once from what the phone already has, then refreshes; the Pages list loads at the same time.
- Server runs next to its database (Cloudflare Smart Placement), so the many database steps of one request are fast.
- Facebook's player starts loading as soon as the feed has a Facebook post.
- Measured (local, every server request slowed 0.7 s): open again 2.3 s → 0.08 s; first open 2.4 → 1.6 s;
  new post shown 1.5 → 0.8 s; My account 1.5 → 0.04 s. Checks: "Server speed (read only)" and "Site speed (read only)".

## Speed rule — always faster, never slower (Mak, 10 Dec 12:17, for launch in January and after)
Mak: "better but not what I expected — make a rule to enhance the site speed more, consistently, for the future".
1. Speed is a feature. Every change must keep the site as fast or make it faster. A new feature that makes it
   slower is not finished. Measure before and after with "Site speed (read only)" and "Server speed (read only)".
2. Budget (phone on 4G, checked every Monday 09:13 by the scheduled speed check; over budget = it fails and GitHub
   e-mails Mak): first visit, first post on screen ≤ 2.0 s; return visit ≤ 1.0 s; layout jumps (CLS) ≤ 0.1.
   Targets inside the site: My account ≤ 0.5 s, own new post on screen ≤ 1 s, no empty boxes (loading shine).
   If over budget: fix speed FIRST, before new features. Change the numbers only with Mak's OK.
3. Never wait on someone else's server before showing our own content (Facebook, Telegram, GitHub, AI): show ours
   first, finish theirs in the background. Facebook/Telegram/YouTube embeds load ~2 screens before they are seen
   and show a shine, never an empty box.
4. Draw once: redraw the feed only when something changed (redraws reload embeds). Keep the phone's copy
   (snapshot + service worker) and update quietly. All start-up requests in parallel.
5. Before the January launch (to do, in this order, with Mak's OK where it costs money):
   a. a copy of the database in Asia (D1 read replication) or move it to Asia — the database is in the US today;
   b. the site on its own domain through Cloudflare (Asian servers), when the brand name is chosen;
   c. smaller first download (index.html 260 kB, radar.json 480 kB): send only the first stories at start, the rest
      when the reader scrolls;
   d. test on Mak's phone (vivo, 4G) with a screen video like the one of 10 Dec, before and after.
- Site logo (Mak, 12 Dec 21:03): the compass picture Mak gave ("taprom-app-icon-hd.png") is the site logo — left
  menu, page headers, the Khmer-Asian News account, browser tab (logo-32.png) and phone app icon (icon-192/512.png).
  Mak's own file; resized only, never redrawn or changed by AI. The old blue house logo is in git history.
- All pages line up (Mak, 12 Dec 21:03): a short page (e.g. «បានរក្សាទុក») has no scrollbar and the layout jumped 7px;
  `html{scrollbar-gutter:stable}` keeps the place for the scrollbar on every page. Measure on a new page.
- «សម្រាប់អ្នក» order (explained 12 Dec): score = outlets×0.6 (max 8) + topics you read + our own story 2 + official
  0.5 − 1 point per 4 hours of age. So a 7-outlet story 6h old sits above a 1-outlet story 2h old. «ថ្មីបំផុត» = time only.
- Taprom (Mak, 12 Dec 21:41): "Taprom" is the site's domain; the compass logo belongs to it. Tomorrow (13 Dec): move
  the site to the Taprom domain and finish the remaining design tasks. Also 13 Dec: the AI summary trial review.
- Feed order for members' and Pages' posts (Mak, 12 Dec 22:12): saved for 13 Dec — see HANDOVER-2026-12-12.md item 4.
  Explain the order to readers in plain words (tab line + About page), never publish exact point numbers.

## Bayon full screen — one video per screen (Mak, 13 Dec 12:30)
- Mak (phone + tablet): the videos were too small to watch. Now Bayon shows covers in a grid (2 per row on phones,
  1 documentary per row on phones, 3 per row from 700px) and TAPPING A COVER OPENS THE FULL-SCREEN PLAYER: one video per
  screen like Facebook Reels / TikTok, black background, swipe up/down (mouse wheel / ↑ ↓ keys on computers) for the
  next one; only the video on screen plays. Portrait and landscape: Shorts 9:16 and documentaries 16:9 are as big as the
  screen allows (measured: Shorts 82% of a 390×844 phone; documentaries ~68% of a sideways phone, with the title and
  buttons in a narrow column beside them; YouTube's own full-screen button still gives 100%).
- Under each video: ពិភាក្សា Discuss · ចូលចិត្ត Like · រក្សាទុក Save · ចែករំលែក Share (Mak's list: no Repost) — the same
  buttons as posts, stored on the post server under id "by-<YouTube id>". Discuss opens a sheet over the video (same
  comments, sign-in, live updates). Saved videos show in «បានរក្សាទុក» and open the player. The phone's Back button
  and Esc close the player. Share links /s/by-<id>: preview = YouTube's own picture of the video (preview rule 3) with our
  title + credit; tapping the link opens the player at that video.
- YouTube may show its own ads before some videos (e.g. an ABA Bank ad on an RFI video, 12 Dec). They are YouTube's,
  inside YouTube's player; we cannot remove them and we earn nothing from them.

## Share from anywhere — "+ ផុសទៅ ខ្មែរ-អាស៊ី" (Mak, 13 Dec 12:30, like Flipboard's "+ Flip it")
- Page share.html («ផុសពីគ្រប់ទីកន្លែង», footer + sitemap): (1) computers: a bookmark button to drag to the bookmarks bar;
  on a Facebook post (or any page) one click opens our post box with the link filled in (on Facebook's home feed it asks
  for the post link); only the link is sent, never the page title. (2) Android: install the site as an app, then
  Facebook → Share → More/Share via → ខ្មែរ-អាស៊ី (manifest share_target, built earlier). (3) iPhone/iPad: Copy link →
  New post → Add link → «បិទភ្ជាប់» (new Paste button next to the link box; a how-to link sits under it).
- Honest limits (told to Mak): Facebook does not let any website add itself to Facebook's own "Share to" row; Apple does
  not let websites into the iPhone share menu (only a real App Store app could). A Chrome extension is possible later.
- The bookmark is built from share.html's own address, so it follows the site to the Taprom domain — but readers who
  saved the OLD bookmark must drag it again after the move (say so on the move day).
- Khmer wording for both features written by Claude — Mak to check (change only the Khmer).
- Android share fixed (Mak, 13 Dec 13:41: "sharing through the phone did not work"): Android/Chrome sends a share like a
  form, which REPLACES the action's own "?share=1", so the site never saw it. Now the manifest action is "./" (id "./")
  and the site opens the post box whenever ?url= / ?text= / ?title= arrive (tested: Facebook app link in text, Chrome
  link in url, Telegram text + link, the bookmark). A page title is dropped when a link comes separately (not the
  reader's words). Phones that installed the app before this must uninstall + install again (Chrome → ⋮ → Install app;
  "Create shortcut" never appears in the share menu).
- iPhone: Apple lets no website into the share menu by itself. share.html now gives (a) Copy link → «បិទភ្ជាប់» and
  (b) a one-time Apple Shortcuts recipe ("Show in Share Sheet" → URL Encode → URL <site>?share=1&url=… → Open URLs).
  Not tested on a real iPhone (Mak has Android only) — ask an iPhone user to try it before launch.
- Facebook posts load smoothly (Mak's phone video, 13 Dec 14:04 — the Steven Bartlett post): seen frame by frame, the
  box was EMPTY ~4 s (the shine stopped as soon as Facebook inserted its still-blank frame), then Facebook drew it
  narrow and ~0.5 s later wide and taller (a jump). Now: (1) the shine + "Facebook …" stay until the post is really
  drawn (class "ready"), stronger in dark mode; (2) the post fades in only once Facebook's frame has reached its final
  width and kept its size 350 ms (at most 3.5 s); (3) each post's drawn height is remembered on the phone (localStorage
  kan_fbh, newest 300) and used as its space next time; (4) the page warms up the connection to Facebook at start
  (preconnect connect.facebook.net / www.facebook.com / static.xx.fbcdn.net). Facebook's own loading time on 4G
  (~2–4 s) stays: it is Facebook's server, not ours — the reader now sees "loading", never an empty or jumping box.
- Every social app the same way as Facebook (Mak, 13 Dec 14:23 — a TikTok post showed only "▶ tap to view"):
  (1) Short share links are turned into the real post address by the post server — Facebook share/fb.me (as before),
  TikTok vt./vm.tiktok.com and tiktok.com/t/, Instagram /share/ and instagr.am, X t.co — when posting (≤3 s, then in the
  background), on the page's request (fix-link: the reader sees the shine meanwhile) and hourly; the post's platform
  is stored again (t.co → x). Test: server/test/fb.test.mjs. (2) TikTok, Instagram, Telegram, X and Threads posts open
  BY THEMSELVES near the screen with the same loading as Facebook: shine until loaded and sized (apps report their
  height by message), then fade in; height remembered on the phone (kan_fbh). Frames = each app's official embed:
  TikTok Embed Player (player/v1, fixed 9:16, never jumps), Instagram /embed/captioned/, Telegram ?embed=1 (dark in
  dark mode), X platform.twitter.com/embed/Tweet.html (dnt), Threads /embed. (3) New platforms X (x.com/twitter.com
  status), Threads and WhatsApp channels (whatsapp.com/channel/…) are social posts, not "websites" (no Yellow hold,
  our words share card). WhatsApp has no public embed: its card says "Open on WhatsApp". YouTube keeps its own
  picture + ▶ (fastest); Bluesky as before.
- Measured 13 Dec with slow fake apps: no empty box, no jump after a post appears, the vt.tiktok.com link repaired
  and played; real apps can only be checked on a phone / with "Site screenshots".
- Lesson (13 Dec, live speed check failed: layout jumps 0.211 > 0.1): a post whose short link is still being repaired
  must already have the space of its app's player (shortCls: TikTok/Instagram/Facebook reel/video/post). A 120 px box
  that became a 620 px TikTok player pushed the page down. Reproduced locally 0.226 → 0 after the fix.
- TikTok = Option B (Mak, 13 Dec 16:01): TikTok posts show TikTok's own picture (+ "@author · title") with ▶; the heavy
  TikTok player (~1.7 MB, page busy ~4 s) loads only after a tap, in the same 9:16 box (no jump). Picture + title from
  TikTok's official oEmbed via GET /api/tt?url= (post server, cached 6 h); the picture stays on TikTok's servers, like
  YouTube's own picture (MEDIA_POLICY: never re-hosted).
- Full screen for every video post (Mak, 13 Dec): a «⛶ ពេញអេក្រង់» button in the card header of Facebook videos/reels
  (incl. share/v, share/r), TikTok and Instagram reels (YouTube already opens in its theatre). It opens the Bayon-style
  black player, the video as big as the screen allows (measured: tall videos 82% of an upright phone, Facebook video
  68% of a sideways phone, 88% of a computer screen), Back/Esc closes; «ពេញអេក្រង់ទូរស័ព្ទ» asks the phone for the whole
  screen and turns wide videos sideways where the phone allows (Android; iPhone keeps the in-page full screen).
  Facebook's own embedded player ignores data-allowfullscreen (no ⛶ inside it) — that is why we add ours.
- What is drawn INSIDE an app's frame (e.g. how Facebook crops a link picture, or a blank strip next to a photo in a
  Facebook photo post) is that app's own layout; we cannot move it. We control the box, its centring and full screen.
- TikTok picture (13 Dec, Posts check): TikTok's oEmbed answers data-centres (Cloudflare, GitHub) with only its embed
  code — no picture, no title. TikTok allows web pages to ask it directly (CORS *), so the READER'S browser asks TikTok
  first, then our /api/tt; the picture loads with no referrer. Without a picture the card shows a TikTok-style
  background, ▶ and "@author · caption" taken from the text of TikTok's embed code. The live screenshot job runs in a
  data-centre, so whether readers' phones get the picture can only be seen on a real phone.
- Facebook POST that holds a video (Mak, 13 Dec 16:37 — Honey Hoeun's "Airport architecture" post: a tall video at the
  left of a wide white frame). Checked on Facebook itself (tools/fb_video_probe.mjs in the read-only Posts check):
  Facebook's page says og:type "video.other" for such posts, but its VIDEO player refuses /posts/ addresses (posts 21,
  26: not playable) and the page gives no video number; reel/videos links play (posts 20, 22, 24). So the post layout
  is Facebook's and cannot be changed by us. Fix: when a reader posts (or edits to) a Facebook /posts/ link that
  Facebook marks as video, the site shows a 12-second tip: copy the video's own link (tap the video → Share → Copy
  link) and edit the post. Video links show centred on black with «⛶ ពេញអេក្រង់».

## 13 Dec evening (Mak's phone video 22:07 + screenshots)
- ONE style for videos (Mak: "video posts must fit like posts with a photo"): Facebook videos/reels use Facebook's video
  player WITHOUT its caption — with the caption Facebook ignores our width (~285 px of 380); without it the video fills
  the card, wide or tall (tested 362/364 px). The reader's own words stay above. This changes the 6 Dec "full caption
  visible" for VIDEO links only (posts with photos/text keep Facebook's caption) — told Mak; easy to undo.
  Loading space = the video's shape (16:9, reels 9:16) so nothing jumps.
- TikTok (Mak: "I thought it was the picture of the story"): TikTok gives websites no picture any more, but its own
  player shows the cover — so the player now loads by itself when a TikTok post is at least half on screen (only the
  ones a reader looks at; tap before that = play at once). The light card shows until the player has loaded.
- Bayon full screen: YouTube's picture stays under the player until it has loaded (was 3–4 s of black); title moved
  out (YouTube shows it) → one line credit + buttons, so the video is as big as the screen's shape allows (Shorts =
  full width = 82% of an upright phone; filling 100% would cut the video's sides).
- Phone tabs never squeeze (cut names «វិនិយោ…»): a long tab row swipes; home's 3 tabs still share the width.
- The phone's Back button (Mak: "it closed the app"): every move between pages is kept in history — Back returns to the
  previous page at its scroll position; full-screen players and the post box close first; switching tabs/topics on
  the same page is not a new page. On Home: first Back = top + refresh («កំពុងផ្ទុកថ្មី…»), a second Back within 4 s
  leaves (like Facebook). The page's own ← button does the same as the phone's Back.
- Speed lesson (13 Dec, live check after the change above: page busy ~6 s, Facebook downloaded ~3.7 MB of video in
  advance): VIDEO players (Facebook videos/reels, TikTok, Instagram reels) start only ~300 px before they reach the
  screen; photo/text posts keep starting ~2 screens early.
  Correction the same evening (live CLS 0.515): only players whose SIZE is known in advance may load late — Facebook
  reels (always 9:16 at full width, space reserved exactly incl. padding) and TikTok (9:16). Facebook /videos/ links
  can be wide or tall, so they keep loading early, off-screen. Local scroll test: CLS 0.002 (phone).
  Second correction (live CLS 0.382): a Facebook /reel/ link can hold a WIDE video, so no Facebook video shape is
  certain — ALL Facebook videos load early (off-screen) again; only TikTok (always 9:16) loads late. Cost accepted:
  Facebook's player downloads some video in advance.
- Bug of 13 Dec 23:40 (Mak: "Full screen not working at all" — a black screen): the Bayon rule "frame invisible until
  loaded" also hid the ⛶ player, which was never marked loaded. Fixed (marked on load, at most 4 s). Lesson: a check
  must prove the video is SEEN (opacity), not only its size — "Site screenshots" ONLY=fullscreen now presses ⛶ on real
  video posts and reports visible + size.
- ⛶ takes the video's TRUE shape from how its player is drawn in the feed (live 13 Dec: RFI's /reel/ link holds a wide
  video and got a tall frame — small video at the top). Wide → 84% of a computer screen; tall → full height.
- ⛶ = the SAME player fills the screen (Mak, 14 Dec 00:23: our ⛶ opened a SECOND copy that waited for ▶ while the post's
  player kept playing with sound). Now the post's own player box is lifted over the page and scaled to the screen —
  never moved or reloaded, so playback and sound continue; where allowed (computers, Android) it also takes the whole
  screen and turns wide videos sideways. Back / Esc / ‹ puts it back in the post at the same place on the page. The
  separate black viewer is only a fallback for a player not drawn yet. Facebook's own ⛶ inside its player stays.
- Radar 13 Dec 18:47 published 0 stories: 3 new stories found, all 3 AI summaries failed the check twice (one fair:
  Khmer "will sign" vs English "expected to sign"; one wrong: «វិមានសេតវិមាន» IS the White House; two for background
  sentences not in the sources). Added official Khmer names for the White House, UN, EU, World Bank, IMF, ADB, WTO.
- 14 Dec 00:47 (Mak): ⛶ on Facebook videos still not working for him (TikTok OK) although the live check passes —
  first job of the next session (HANDOVER-2026-12-14.md). Speed margin (return visit first post vs 1.0 s) next.

## 14 Dec — ⛶ on Facebook videos fixed (found in code; reproduced locally)
- Cause 1: the "Facebook post fits the new screen width" re-draw (resize handler) also hit the ⛶ player. Turning the
  phone sideways (or any resize ≥40 px) ~0.4 s after ⛶ threw the player away and loaded a new one: video stopped, ‹ gone,
  new player too big for the screen. TikTok was never in that list — that is why TikTok worked. Now: no re-draw while ⛶
  is open; after ⛶ closes the sizes are checked again for the screen we came back to; closing also unlocks the rotation.
- Cause 2: closing ⛶ (‹, Esc, the phone's own gesture) or Bayon calls Back; that Back was then read as "Back on Home"
  → jump to top + refresh, reloading every Facebook post. Now marked as "Back closed a player" (NAVSKIP).
- Lesson: the live check never resized the window, so it passed. "Site screenshots" ONLY=fullscreen now also turns the
  phone sideways while ⛶ is open and checks the SAME frame is still there with ‹ (after_turn). Local test:
  same frame + ‹ after turning sideways, back in the post, no refresh (phone and computer).

## 14 Dec afternoon (Mak's two screen videos of 14:29 + message 15:00)
- ⛶ works like Bayon: the post's own player is lifted over the page and fitted to the screen, INSIDE the page only.
  No automatic phone full screen and no automatic turning sideways any more (both broke on turning: player reloaded
  small / paused, then the page restarted). The reader turns the phone if they want; the video follows. Facebook's own
  ⛶ inside its player still gives the phone's full screen.
- Back = the previous page exactly as it was, for the whole site (Mak: "go to where they were, not refresh the whole
  site; Back applied all at once"). Leaving a page keeps it hidden (last 3 pages, box #col renamed, never moved, so
  players are not reloaded); Back shows it again at the same scroll position. Changing language/account forgets them.
  Back closes every pop-up first: post box, Bayon, ⛶, YouTube theatre, source card, ⋯ menus.
  On Home: first Back goes to the top (NO refresh — replaces the 13 Dec "top + refresh"); at the top it says
  «ចុច ត្រឡប់ក្រោយ ម្ដងទៀត ដើម្បីចាកចេញ» and a second Back within 4 s leaves. New posts still come in by themselves
  / behind "↑ New posts".
- Where they were last time: the place (page, story, scroll) is saved every time the reader leaves the site/app; if
  the phone reloads the page (app closed in the background, update), the reader comes back there within 30 minutes.
  Opening fresh after that (or a share link) starts at Home as before.
- Local tests: tools/local/check_back.py and check_fullscreen.py (see tools/local/README.md).

## Speed — lighter start (Mak, 14 Dec 15:00: "still just over budget — can we go lighter?")
- radar.json had grown to 704 kB (+~65 kB a day: every story stays live) and the page read ALL of it before the first
  post, and again EVERY MINUTE to look for new stories. Now the radar also writes (radar.py write_site_parts):
  radar-new.json = newest 40 stories, compact (163 kB, 46 kB over the network) — drawn at once, checked every minute;
  radar-old.json = all older ones — fetched only when needed (reader near the end of the feed, search, a topic, Saved,
  the radar tab, a profile/Page, a link to an old story). radar.json stays complete (post server, share cards, reports).
  Setting: config.yaml radar.site_first (default 40). Service worker cache kan-v2.
- The first paint draws 6 posts (was 15); the next ones are added right after it, far below the screen.
  The HTML of a post is made only when it is shown (it was made for every post on each drawing).
- Measured locally (4x slower CPU, 150 ms latency): return visit first post 0.74 → ~0.5 s; first visit 2.06 → 1.25 s.
- Still heavy, not changed (Mak's choice): Facebook/TikTok players download video in advance (first visit ~6.7 MB,
  phone busy ~5 s). Lighter option offered: video posts as tap-to-play cards. Also possible later: move the page's
  340 kB code into its own file so phones keep it compiled (~0.3 s less on a slow phone).

## 14 Dec 16:36 — Mak's choices
- Radar checker: OPTION A, quality still a must. The writer may add ONE short background sentence (general,
  well-known, certain: what a group/body/event is, e.g. «G20 គឺជាក្រុមនៃសេដ្ឋកិច្ចធំៗទាំង ២០ របស់ពិភពលោក។»), in its own
  fields (background_km/en). Code guards: both languages, one sentence each, ≤30 English words. The news sentences keep
  every strict check (code + AI). The AI checker judges the background on its own, strictly ("BACKGROUND:" problems):
  if ONLY the background fails, it is dropped and the checked news is published (no paid rewrite). On the site it
  sits after the first sentence (5 sentences at most); stored also as bg_km/bg_en so re-checks see news and background
  apart. Report line says "(+1 background sentence)". PROMPT_V 4: stories that failed over this get one more chance.
- Lighter package, video posts: a Facebook video shared by a reader is a light card — the video's OWN picture + title
  (Facebook's link-preview picture via /api/fb; stays on Facebook's servers, nothing copied) with ▶ and a small "f".
  Nothing of Facebook loads until the tap; then Facebook's video player (plugins/video.php, no Facebook script) takes
  the card's exact place and size and plays. ⛶ on a card starts the player and lifts it. No picture from Facebook →
  the player as before (never an empty card). The card's shape is remembered per phone (no jump next time).
  TikTok unchanged (TikTok gives websites no picture; its player loads when the post is half on screen).
- Khmer wording of «ចុច ត្រឡប់ក្រោយ ម្ដងទៀត ដើម្បីចាកចេញ»: Mak will say.

## 14 Dec evening — Trips «ផែនការដំណើរ» (Mak: two kinds of search; route with check points; "build the holistic process")
- Two kinds of search: 🔍 offers «ស្វែងរកក្នុងគេហទំព័រ» (keyword search, as before) and «ផែនការដំណើរ» (opens Trips).
  Trips is also in the left menu on computers; the phone's bottom bar stays at 6 buttons.
- Process: Mak edits trips.yaml (routes: start → stops → destination; his own places under "add"; route videos under
  "videos") → workflow "Trips" (weekly Monday 03:23 + whenever trips.yaml changes; own queue, never delays the radar)
  draws the road (OSRM on OpenStreetMap roads) and collects places within 2 km from OpenStreetMap (fuel, café, food,
  stay, community homestay, market, places to see, shops, leisure), spread along the road (best 3 of each kind per
  20 km), → docs/trips.json (list) + docs/trips/<id>.json (one route, loaded only when opened).
- Quality: nothing invented. OpenStreetMap places show «មិនទាន់ពិនិត្យ» until the editor taps «✓ ពិនិត្យរួច» on the site
  (or «លាក់» to hide; «ដកវិញ» to undo) — stored on the server (trip_marks). Mak's own places show as checked. Every
  route shows the OpenStreetMap credit and "check before you travel".
- Each place: Google Maps link, YouTube and TikTok search links (videos already on the internet), opening hours if
  known. The map (Leaflet + OpenStreetMap tiles) loads only on a route page.
- Next steps (agreed approach): Mak checks places on the main routes; add community homestays / Pages of local
  businesses as checkpoints; THEN the AI trip assistant in Khmer — it may only choose from checked places.
- First 7 routes (town centres, Mak may move them): Phnom Penh → Siem Reap, → Kampot → Kep, → Sihanoukville,
  → Battambang, → Kratie, → Mondulkiri; Siem Reap → Preah Vihear Temple.
- First live run (14 Dec ~20:00): all 7 routes, 94–238 places each. Shown: distance only — the free routing service's
  travel times were far too short for Cambodian roads (2 h 18 for Phnom Penh → Kep), so no time is shown rather than
  a wrong one. No suggestions in the first 8 km (still inside the start city; start_skip_km), the destination kept.
- OpenStreetMap has almost no community homestays on these roads (0–3 per route): Mak adds them under "add".

## 14 Dec 20:24 — Trips step 1 finished (Mak's 5 points)
1. Map buttons (top right, 40 px for fingers): «ទីតាំងរបស់ខ្ញុំ» live location (blue dot + accuracy; "you are at km X of
   this route" / "N km from this route"; the location stays on the phone, never sent), «ពេញអេក្រង់» (in-page like Bayon;
   Back / Esc / the button close it; mouse-wheel zoom only in full screen), «មើលផ្លូវទាំងមូល». +/− zoom; phones: pinch to
   zoom, one finger to move.
2. National road numbers under the route name («ផ្លូវជាតិលេខ ៦», Khmer digits in Khmer), from the map's road numbers
   (OSRM steps 'ref', ≥8% of the distance); trips.yaml "roads:" overrides.
3. Chips: on computers they wrap onto lines (a mouse cannot swipe); on phones one swipeable row with a fade at the edge.
4. Google: Google's place data may not be copied/stored or shown on a non-Google map (terms) and costs per lookup, so it
   is NOT merged. Instead (free, always up to date): «បើកផ្លូវនេះក្នុង Google Maps» (directions with the route's points)
   and «ស្វែងរកក្នុងតំបន់ផែនទីខាងលើ តាម Google Maps» buttons (fuel, café, food, stay, homestay, market, places to see)
   that search Google Maps in the area the reader is looking at (or near them after «ទីតាំងរបស់ខ្ញុំ»).
5. [CHANGED 21:05, see below] The OpenStreetMap list was hidden from readers (only ✓ places) — no longer.
   places), on the map and in the list. The editor sees "places to check" below, with ✓ / hide.
- Trips workflow: if the free places service is busy, a route keeps its last places but gets the new road line/numbers.
- 14 Dec 21:05 (Mak, replaces point 5): readers SEE ALL OpenStreetMap places of every type along the road again (map
  dots + list by km, counts on the route cards); each place links to «📍 Google Maps» for up-to-date details. «✓ បានពិនិត្យ»
  marks the editor's checked places (bigger dots); places the editor hides stay hidden from readers.
- 14 Dec 21:33 (Mak): NO list under the map — every place stays ON the map (dots). The type filter is INSIDE the map:
  4th button (funnel) under my location / full screen / whole route opens a panel «ប្រភេទកន្លែង»: All + each type with
  its count; tap types to show/hide their dots (several at once). Tapping a dot opens a pop-up in the map: name, type,
  km, opening hours, ✓ checked / not yet checked, «📍 Google Maps · ព័ត៌មានថ្មីបំផុត» (up-to-date details), YouTube,
  TikTok; the editor's ✓ / hide / undo are in the pop-up. The map is taller (up to 68% of the screen).
- 14 Dec 23:30 (Mak): Trips ALSO has a button in the phone's bottom bar (7 buttons, 51 px each at 360 px; replaces the
  earlier "phone bar stays at 6"). It is still reachable through 🔍 → «ផែនការដំណើរ».

## 15 Dec — Taprom live: https://taprom.com
- taprom.com bought at Namecheap (next domains: buy directly on Cloudflare); nameservers moura/noor.ns.cloudflare.com;
  Cloudflare Free plan; AI training crawlers: Mak's choice in Cloudflare.
- The site (docs/) is published to Cloudflare Pages project "taprom" by workflow "Site to Cloudflare Pages" on every
  change to docs/; custom domains taprom.com + www.taprom.com. GitHub Pages still publishes the old address, whose pages
  send readers to the same page on https://taprom.com (www. too).
- Share links (/s/…), share cards, sitemap.xml, og:image and live checks use https://taprom.com/. The post server allows
  taprom.com, www, taprom.pages.dev and (during the move) the old address.
- Telegram sign-in: Mak sets @BotFather /setdomain → taprom.com. Readers sign in once again on taprom.com; the installed
  app opens taprom.com — reinstalling once from taprom.com gives the cleanest app.
- 15 Dec 12:00 — FIXED a move-day break: Cloudflare Pages sends /index.html on to "/" (GitHub did not). The service
  worker saved that redirect, and a browser refuses a saved redirect as the page → the 2nd visit / installed app could
  not open taprom.com (ERR_FAILED). Now the page is fetched at "/", redirects are stored as the final page only
  (sw.js clean()), cache kan-v3. Local check: tools/local/check_sw_redirect.py (fails before the fix, passes after).
- www.taprom.com: needs its own Custom domain in the Pages project (had no DNS record at 11:55).
- 15 Dec 12:20: www.taprom.com Active too. Live check: old address → https://taprom.com/about, www.taprom.com/policy.html →
  https://taprom.com/policy, taprom.com shows posts; speed first 1.53 s / return 0.59 s, CLS 0. Move finished.
- 15 Dec 15:40 — FIXED: robot commits (radar, share cards, Trips, Watch, Bayon) did not reach taprom.com since the move
  (a GITHUB_TOKEN commit never starts another job; GitHub Pages had its own route). "Site to Cloudflare Pages" now also
  runs after each of those jobs (publishes only if docs/ changed) + a daily 05:17 safety publish. Lesson: after any
  hosting change, prove a ROBOT update reaches the live site, not only a hand push.

## 15 Dec 21:22 (Mak) — tab count, taprom.com on shares, Tiger Cubs, Bayon swipe
- Browser tab shows "(N) Khmer-Asian News" like "(1) Facebook": N = AI summaries published by the LATEST radar run, while
  the reader has not seen that run (seen = Home feed open 10 s, or one of them opened). Background: radar-new.json checked
  every 5 min. Installed app: number on the icon where the phone supports it (setAppBadge).
- Share links show taprom.com: the post server also answers https://taprom.com/s/* (Worker route on the taprom.com
  zone); the page builds share links on taprom.com (old workers.dev/s/ links still work).
- Every share card carries "taprom.com": words card (under the name), photo card and video card (brand pill top left).
  cards.py DESIGN "taprom-1" redraws all cards.
- Watch tonight: config watch.pin — pinned series get ONE MORE slot on top of the usual 3, shown from Episode 1 as soon as
  it is out, still only in order. First pin: TVB Cambodia "Tiger Cubs" (បេសកកម្មក្រុមខ្លាហោះ, 13 episodes from 15 Dec).
- Bayon (and Trips) chip rows: on screens narrower than 700 px they always swipe left-right (some Android phones report a
  mouse-like pointer and got the wrapped computer layout); wider screens with a mouse wrap them.
- 15 Dec 22:00: route taprom.com/s/* → khmerasian-api added by Mak in Cloudflare (taprom.com → Workers Routes); it is NOT in
  wrangler.toml (the deploy key may not manage taprom.com routes). Share links are built on https://taprom.com/s/…;
  Facebook/Telegram previews get taprom.com link + card; people are sent to taprom.com/#<story>.

## 16 Dec (Mak, 11:31) — Back message, Part 2, Bayon additions, Trips on hold
- «ចុច ត្រឡប់ក្រោយ ម្ដងទៀត ដើម្បីចាកចេញ»: Mak approved the wording as it is. It is a short message (toast, 4 s), not a
  button: on Home, at the top, after one Back. All toasts may now use the full screen width (minus 16 px each side), so
  Khmer stays on one line instead of breaking inside a word (it broke «ម្ដង|ទៀត» at half width).
- "Create a Page" Part 2 was already BUILT on 12 Dec (see "Create a Page — Part 2"); the 14/15 Dec handovers listed it as
  open by mistake. Lesson: before calling something "to do", check RULES.md for "built".
- Bayon additions (Claude's proposal, Mak may move A/B in config.yaml): technology & AI, robots, drones and sport
  knowledge were nearly empty (tech 10 of 600, sport 0). A: Computerphile, IBM Technology, IEEE Spectrum, Real
  Engineering, Boston Dynamics. B (editor checks each): Two Minute Papers and Google DeepMind (may show AI-made clips —
  the "no other people's AI-made videos" rule), DJI (drones; product adverts), Olympics and Tifo Football (sport
  knowledge only, `topics: [sport]`; highlights / live / "vs" skipped — sport news stays with Bang Sport Daily).
  Topic words: more tech words incl. plurals (robots, drones…: English words match whole words only); sport words
  stay specific (never "explained"/"history of" alone — they would pull science videos into Sport).
- Trips: ON HOLD until Mak has checked the places on the main routes.
- 16 Dec 12:00 — FIXED right after the first run with the new channels: the new English A videos ranked higher and pushed
  Khmer B videos off the site (Khmer 210 → 79; history 94 → 32). Now B videos have their own room: `site_max_b: 250`
  inside the same `site_max: 600` (page stays as light), and `library_max_b: 800` apart from `library_max: 1500` (A).
  [REPLACED 12:15, see next line]
- 16 Dec 12:15 — the B room was then taken by the new ENGLISH B channels (DJI, Olympics, Two Minute Papers) and RFI
  Khmer's playlist videos (tier A) fell to 5. Khmer-first is about LANGUAGE, not tier: Khmer videos of any tier have
  their own room — `site_max_km: 300` inside `site_max: 600`, library `library_max_km: 900` apart from `library_max:
  1500`. And every topic gets its best `topic_min: 20` per language first, so no chip is empty (sport, tech).
  Result on the same library: 600 = Khmer 300 + English 300; science 122, history 120, space 113, economy 69, health 56,
  tech 53, discovery 47, sport 20 (before today: tech 10, sport 0, Khmer 210). Tests: test_b_videos_keep_their_room,
  test_every_topic_gets_room.
  Lesson: after adding channels, compare Khmer / topic counts on the site before and after.
- Tifo Football: @TifoFootball_ not found — left in config as `disabled: true` until the right @handle is known.
  Sport knowledge on the site comes from the Olympics (B): readers see them only after Mak taps «បង្ហាញ» in «ពិនិត្យ».
- 16 Dec 12:30 — lighter Bayon file: docs/bayon.json no longer carries each video's description (the page never shows
  it; the library keeps it for topics). 422 kB → 196 kB (44 kB over the network) — lighter than before today (332 kB).

## 16 Dec 12:37 (Mak) — one card template, Taprom logo, wording, 3 Bayon channels
- Share cards: ONE template for every card (words, photo, video): the same brand pill top left = up-to-date Taprom
  compass "TR" logo (docs/icon-192.png, embedded) · «ខ្មែរ-អាស៊ី» | taprom.com; topic pill; red line at the bottom.
  The words card's slogan «ព័ត៌មានអំពីអាស៊ីអាគ្នេយ៍ តាមរយៈទស្សនៈវិស័យខ្មែរ» is REMOVED (Mak). The old house drawing
  is no longer on any card. cards.py DESIGN "taprom-2" redraws all cards. (Code: the logo is filled in LAST — its
  data contains "PC", "FS", "BG".)
- Wording (Khmer only; English unchanged): «កំពុងពេញនិយម» → «ដំណឹងថ្មីៗពេញនិយម»; AI note → «ការសង្ខេបដោយ AI
  អាចមានកំហុសឆ្គង សូមផ្ទៀងផ្ទាត់ជាមួយប្រភពខាងក្រោម».
- Bayon channels from Mak: Tifo Football by The Athletic = @Tifo (A, sport knowledge; highlights/live/"vs" still
  skipped); Boston Dynamics stays A; The Diary Of A CEO @TheDiaryOfACEO (B — long interviews where some guests make
  health/money claims; Mak may move it to A).

## 16 Dec 15:01 (Mak) — app updates, share links open the post, sharing like Facebook/TikTok
- Installed app on computer/tablet (Mak: did not update without F5; the phone did): a new site version is now switched in
  by itself when the reader is idle 30 s (not writing, not typing, no video playing, not full screen) or when the
  window gets focus again; the new page is put in the app's copy FIRST, then the app reloads at the same place.
- Share links must open THE POST, never Home (Mak: the Messi link went to Home). Cause: at start-up the link's
  "#u<number>" was checked before the readers' posts were in, and only the 50 newest are loaded. Now the site waits for
  them and fetches an older post on its own (GET /api/posts/<id>, public posts only). Same for every shared post.
- RULE (Mak): a video uploaded on the site is shared out AS A VIDEO. Share → «▶ ចែករំលែកវីដេអូ» gives the video file
  itself to the phone's/computer's share menu (Facebook, TikTok, Telegram… post it as their own video); where a browser
  cannot share files — and on computers, whose share panel has no Facebook/TikTok — the video is downloaded to post by hand. The /s/ link page also carries og:video (apps that play a
  video link show it as a video; Facebook does not play other sites' video links — it shows the picture).
- RULE (Mak) — REPLACES the 9 Dec rule for these posts: a post that shows someone's Facebook/TikTok/Instagram/YouTube/X/
  Telegram/Bluesky/Threads post is shared OUT (Facebook, Telegram, phone share menu) with THAT post's own link, so the app
  shows its own video/photo "the same as Facebook, TikTok… do it". «ចម្លងតំណ» (copy link) still gives our taprom.com
  link with our card. Photo/words posts and AI summaries keep our card.
- Khmer wording added (Mak may correct): «ចែករំលែកវីដេអូ», «កំពុងរៀបចំវីដេអូ…», «វីដេអូរួចរាល់ — ចុចម្តងទៀត»,
  «បានទាញយកវីដេអូ — បង្ហោះវានៅ Facebook, TikTok…», «មិនអាចចែករំលែកវីដេអូបានទេ».
- Server tests: the two share-link tests still expected the old github.io card address → now taprom.com (15 Dec move).

## 16 Dec 15:59 (Mak, video from Facebook's browser) — links straight to the post, sign-in brings readers back, stay signed in
- Opening a shared link must go STRAIGHT to the post: no Home on the way (Mak saw Home for a moment, then the post, in
  Facebook's browser). The grey loading cards stay until the linked post is ready (linkWait); Home only if it is not
  found within 8 s. Tested: before = Home with 6 posts, then the post; now = loading cards, then the post.
- After signing in (or signing up) the reader comes BACK to the post they were reading, to discuss it. The place is kept
  when the sign-in box opens (15 min). Inside Facebook/Messenger/Instagram/TikTok/LINE/Zalo browsers Telegram's window
  cannot answer the page, so there sign-in uses Telegram's redirect (taprom.com/?tgback=1&…) and finishes on the site.
  The first profile set-up no longer jumps to the reader's own page — they stay on the post (own page only when they
  signed in from «គណនីខ្ញុំ»).
- Readers STAY signed in (Mak: "it left by itself"). Cause: any failed check (weak connection, phone waking up offline,
  slow server) deleted the saved sign-in. Now it is forgotten ONLY when the server says it is no longer valid; otherwise
  it is kept and checked again in 15 s. A sign-in in use renews itself: 60 days from the LAST visit (like Facebook).
  Not a security problem: the sign-in is a random key kept only on that phone; «ចាកចេញ» (sign out) and deleting the
  account still end it at once, and the editor's ban ends all of a reader's sign-ins.
- 16 Dec 16:39 (Mak's 2nd video, Facebook Lite: after «Log in as…» the page came back on HOME): the post to return to now
  travels IN the address Telegram sends the reader back to (taprom.com/?tgback=1&back=u23&…), because Facebook's browser
  may not keep the site's memory between the two pages. Read before start-up → the address becomes #u23 and the post
  opens like a shared link (loading cards, no Home). «កំពុងចូលគណនី…» shows while the sign-in finishes; an app update
  waits until it is done. Tested with the site's memory wiped: loading cards → the post, signed in.

## 16 Dec 18:06 (Mak) — "report a mistake" on AI summaries (audit #1)
- Mak's 2 accounts (P Garuda Mak, Oudom Puthireach) are editors (their Telegram IDs are in EDITOR_TG_IDS): their reports
  are fine. The loophole was the counting: one person counted twice (once signed out, once signed in).
- Now: a summary is hidden automatically only when 2 DIFFERENT signed-in members (not banned) report it, or at once when
  an editor reports it. Reports made signed out are kept and counted for the editor but never hide a summary by
  themselves. Banned accounts cannot report (or like) — refused by the server even if they sign in again.
- Telegram alert to the editors is a MUST: an immediate message when a summary is hidden (with the link to the story),
  and "report a mistake" counts in the hourly and the evening alerts.
- Tests: server "16 Dec: a summary is hidden only by 2 different signed-in members or an editor; banned cannot report";
  fb.test editor alerts include summary reports.

## 16 Dec 18:21 (Mak) — single-source exception made stricter (audit #2)
- Found: 15 single-source stories live, all through the 9 Dec "critical" exception; most not urgent (IPOs, a battery
  plant, company tax charges, a Thai party-politics story). Causes: generic keywords ("tax", "warning", "alert",
  "visa"), matching inside words ("visa" in "Visayas"), checking every outlet's description, the politics list missing
  "Democrat Party", and the 2-a-day limit counted by the outlet's time.
- Now (config `critical_single`): WHOLE-word keywords ("x*" = word start; Khmer as written), in the story's own headline
  + the lead outlet's description only. `keywords` = scams, disasters/severe weather, health alerts, recalls (any
  country). `keywords_cambodia` = visa/work permit/entry rules, fuel/electricity prices, power/water cuts, new tax/tax
  hike, minimum wage — ONLY when the story is about Cambodia. Never party politics. 2 a day, counted by the day WE
  published (Cambodia time). Replay on the 15: only 2 would pass (Cambodia–Korea scam cooperation; flood food aid).
- RULE (Mak): sources must be readable in Cambodia. Thai news sites are blocked here (`radar.blocked_in_cambodia`:
  Bangkok Post, Nation Thailand, Thai PBS, Khaosod, Thairath, Matichon, Thaiger, any .th…). Such an outlet can never be
  a single source; a story whose references are ALL on blocked sites is not published; readable references are listed
  first. Tests: tests/test_critical_16dec.py.
- Already-live stories were NOT removed (editorial decision for Mak).

## 16 Dec 19:15 (Mak) — Page traffic light: editing, whole words, RED alerts and auto-pause (audit #5)
- Mak remembers the colours as Green (OK) / Blue (consider to improve) / Red (ban account/Page). Built on 12 Dec as
  🟢 GREEN / 🟡 YELLOW (another admin of the Page checks) / 🔴 RED (frozen for the editor). Names kept until Mak decides.
- FIX: editing NEVER publishes a held post (before: a Page post frozen RED, waiting YELLOW or hidden by reports went
  live when edited to clean words). It stays held in the same queue; only a new RED replaces the old reason. A live post
  edited into YELLOW/RED is held (team told / editor told). Only the editor's own edits go live at once. A paused Page
  cannot edit either.
- RED, stricter (Mak: Red = the Page/account is in trouble): the editor gets a Telegram message AT ONCE for every RED post;
  2 RED posts within 7 days PAUSE the Page automatically (cannot post, comment or edit; owner told) until the editor
  resumes it. BANNING stays the editor's decision (Moderation → Pages / Members) — a word list can be wrong.
- Word lists (RED_WORDS, YELLOW_WORDS, POLITICAL; also personal posts and comments) match WHOLE English words:
  "begun", "method", "drugstore", "something" no longer trigger "gun", "meth", "drug". Khmer words match as written.
- Tests: server "16 Dec (audit #5)…" and the 12 Dec traffic light test (now 2 reds pause).

## 16 Dec 20:19 (Mak) — brand lockup «តាព្រហ្ម» over «ខ្មែរ-អាស៊ី»
- The brand mark is «តាព្រហ្ម» (large, Moul) with «ខ្មែរ-អាស៊ី» (small) below, as in Mak's picture: site header, share
  cards (cards.py DESIGN "taprom-3", all cards redrawn), installed-app name (short name «តាព្រហ្ម»), link previews
  (og:site_name/title, /s/ pages) and the news account name «តាព្រហ្ម ខ្មែរ-អាស៊ី». English stays "Khmer-Asian News".
- Sentences that mention «ខ្មែរ-អាស៊ី» (e.g. "leaving ខ្មែរ-អាស៊ី…", about/privacy/terms pages) were NOT changed — Mak decides.

## 16 Dec 20:19 (Mak) — members add topics «+ បន្ថែម» (e.g. Agro-business)
- In the post box, after the topic chips: «+ បន្ថែម» → a name box → «បង្កើត». The new topic is selected at once and
  appears in «ព័ត៌មានតាមប្រធានបទ» (Topic feeds) like the built-in topics. Mak chose: ANY signed-in member, live at once.
- Safety: name 2–30 letters, no links/long numbers/@; refused if it has RED, YELLOW or political words (whole words);
  2 new topics per member a day (editor unlimited); the same name (any case) reuses the existing topic; built-in names
  cannot be added again. The editor can hide/show/rename a topic: POST /api/mod/topics/x<id> {action: hide|show|rename}
  (no button yet — ask Claude, or add one to Moderation later). Hidden topics disappear and cannot be used.
- Shown: the 10 most-used new topics in the post box and 12 in Topic feeds/tabs (most posts first); any other topic is
  reached by typing its name in «+ បន្ថែម». Server table topics_custom (schema.sql); posts use topic "x<id>".
- Khmer wording by Claude (Mak to check): «+ បន្ថែម», «ឈ្មោះប្រធានបទថ្មី ឧ. កសិ-ពាណិជ្ជកម្ម», «បង្កើត»,
  «បានបង្កើតប្រធានបទថ្មី», «ប្រធានបទនេះមានរួចហើយ — បានជ្រើសរើសវា», «សូមសរសេរឈ្មោះប្រធានបទ».
- tools/local/check_back.py: scrolls a «ពិភាក្សា» button into view first (long stories left none on screen).

## 16 Dec 20:43 (Mak) — installed app did not update by itself (5 minutes)
- Causes: (1) his app's copy was older than the 16:05 auto-update; (2) "idle 30 s" never happens while reading/scrolling;
  (3) the old check (page's ETag) took the NEW version as "current" when the page opened from the app's old copy.
- Now: the "Site to Cloudflare Pages" job stamps index.html (`const BUILD="__BUILD__"` → hash of the page) and writes
  docs/version.json. The app compares them every 20 s–1 min, on focus and when it comes back. A newer version shows
  «🔄 មានកំណែថ្មី — ចុចដើម្បីធ្វើបច្ចុប្បន្នភាព» at the top (tap = update now, reader stays in the same place) and still
  switches in by itself when idle 30 s or when the window gets focus. Never edit the `const BUILD="__BUILD__"` line by hand.
- The window title of an installed app (from manifest.webmanifest) is refreshed by Chrome itself, usually within a day.

## 17 Dec — readers' posts beyond the newest 50 (audit #3)
- Found: the server gave only the newest 50 readers' posts and the site loaded them once, so older posts never showed in
  Home, Latest, a topic, search or a #hashtag (yesterday's site on 78 posts: Home 50 of 78, topic 25 of 31, an old post
  not found by search).
- Now: /api/feed pages by `before=<created>&bid=<id>` (the id keeps posts of the same second; order created, id) and says
  `more`. `topic=` and `q=` (words or #hashtag, in the text or the writer's / Page's name; % and _ are plain letters)
  work for older posts too. The site asks for the next 50 when the reader nears the end of the feed (like the radar's
  older stories) and at once for a topic/search/#hashtag when fewer than 20 are on hand. A post shows only when every
  newer post of that view is loaded, so the feed has no gaps; «↑ ថ្មី» and refreshes keep the pages already loaded.
- Start-up is unchanged: one /api/feed request, the same 50 posts (measured 5×: first open 1351 → 1367 ms, return
  563 → 552 ms = noise). Reader cards carry `data-u="<id>"`.
- Checks: server test "17 Dec (audit #3)…"; `tools/local/check_reader_paging.py docs` (local server, phone size).
- Not paged yet (still the newest 50/100): the Following tab, a Page's feed, a member's own page (100). Say if needed.

## 17 Dec 15:08 (Mak) — answers to the 16 Dec questions
- Single-source: hide ONLY the 2 Bangkok Post stories (85544c80d6 excise tax on supplements, 764e6ac9b1 coffee farming
  near the Thai-Laos border) — done with the new editor tool "Hide or show a radar story (editor)" (story-hide.yml,
  keys + hide/show). The other 11 stay live.
- Traffic light: keep 🟡 YELLOW (not Blue).
- Brand in sentences: «តាព្រហ្ម ខ្មែរ-អាស៊ី» everywhere the site names itself in Khmer — sentences, page titles, the
  About/Privacy/Terms/Policy/Sitemap/AI-usage/Share pages, the bookmark button «+ ផុសទៅ តាព្រហ្ម ខ្មែរ-អាស៊ី», Bayon link
  previews. The header lockup (big «តាព្រហ្ម», small «ខ្មែរ-អាស៊ី») and English wording stay as they are.
- Khmer wording of 16 Dec (topics «+ បន្ថែម», «🔄 មានកំណែថ្មី…», video sharing, «កំពុងចូលគណនី…»): approved by Mak.
- Facebook Lite sign-in test: Mak will report after testing.
- Moderation → «ប្រធានបទសមាជិក» (Member topics), EDITORS ONLY (Mak's 2 accounts in EDITOR_TG_IDS; members and Page
  admins never see it): every member topic, hidden ones too, with posts count, date and who added it; rename (same checks
  as a new name; refused if another topic or a built-in topic has the name), hide, show again. Server GET /api/mod/topics.
  Checks: server test "17 Dec: Moderation → Topics…", tools/local/check_mod_topics.py.

## 17 Dec — audit #4: post server on taprom.com (waiting for Mak's Cloudflare step)
- Plan: taprom.com/api/* and taprom.com/m/* answered by the post server (Workers Routes, added by Mak like taprom.com/s/*
  on 15 Dec), then the site on taprom.com talks to its own address instead of khmerasian-api…workers.dev: one connection
  for the phone instead of two (faster first open on 4G) and no workers.dev address for networks that block it.
  workers.dev stays working for github.io, old pages and tools.
- Proof before switching: "Domain check (read only)" → lines "API /api/feed …" must show content-type application/json
  (17 Dec: still the site page, text/html — routes not added yet). Only then change `const API` in docs/index.html.
- 17 Dec 15:29: Mak added the routes (taprom.com/s/*, /api/*, /m/* → khmerasian-api). Domain check: /api/feed, /api/topics,
  /api/story-flags = application/json from the post server; /m/ = the server's 404. Switched: on taprom.com `API` =
  the site's own address; elsewhere (local checks, previews) workers.dev. The preconnect to workers.dev is removed.
  Rehearsed locally as https://taprom.com: every request to taprom.com only, posting 201, Moderation, scrolling.
- FIX found in that rehearsal (audit #3 code of this morning): with many posts, Latest showed posts twice (418 cards,
  313 posts) — several scrolls waited on the same download and each queued its posts. Now a download's posts are queued
  once (same guard for the radar's older stories). check_reader_paging.py now passes with 314 posts.
  Lesson: test paging with several hundred posts, not just over 50.

## 17 Dec 16:41 (Mak) — Watch tonight follows TVB's YouTube page; series rotate; Bayon renews its top every day
- RULE: Watch tonight is UP TO DATE with the channels' YouTube pages. An episode that PREMIERES by tonight's opening (19:00)
  is tonight's new episode (YouTube API: scheduled/actual start of the Premiere). The big pick opens AT TONIGHT'S NEW
  EPISODE (e.g. 17 Dec: Tiger Cubs 05/13; the same every day), unless the reader already went further tonight; the episode
  buttons still go back to Episode 1. A Premiere after 19:00 waits for the next night. Still only in order from Episode 1.
  Why it was stuck on 1–2: at 18:48 on 16 Dec Episode 3 was mid-Premiere and Episode 4 not started, so "not out yet" cut
  the series at 2, and the 19:47 backup skipped because the slot had run.
- FIX: only ONE regular series was picked instead of 3 (the slot count `n` was overwritten by the episode loops).
- TVB Cambodia's playlists (its series pages) are read (config `playlists: true`, newest 25), so whole series are found
  even when Episode 1 is months old.
- RULE (rotation): reruns and backups on the same day keep the same picks (17 Dec: a 2nd run picked other series). A regular series stays at most 4 nights in a row (`rotate_days`), then rests 7 days (`rest_days`) and
  another series takes its place — Khmer-made first, KOOL, Khmer audio, the one shown fewest nights first. A series shown
  last night keeps its place until it rests. Pinned series (Tiger Cubs) are not rotated; remove the pin when it ends.
  Seeded from git history: Apple Colada 5–12 Dec, «ស្រមោលក្បត់» 12–16 Dec (5 nights → rests until 23 Dec).
  Tonight (simulated): Tiger Cubs (pinned) · «កញ្ញាម្ទេសខ្មាំង» (Hang Meas) · KOOL «ចាញ់ស្នេហ៍មេបញ្ជាការ» · TVB
  «ជម្លោះរាជវង្សឆេង» (Succession War). Tests: tests/test_watch_tonight.py.
- RULE (Bayon, Mak — "renew the suggested videos on top every day, either Shorts or Documentary, Khmer and English; never
  the same video staying on top"): a TOPIC OF THE DAY (topics take turns, never the same two days running, the same for
  everyone all day; shown as «✨ ប្រធានបទថ្ងៃនេះ៖ …»); the top 8 of Shorts and of Documentaries come from that topic,
  Khmer and English taking turns, topped up from other topics when it has fewer; none of yesterday's top 8 can be in
  today's top; the rest follow a daily order where the score counts less than before (it was squared, so the same
  strong videos won every day). When a topic chip is chosen there is no topic of the day. Few Khmer Shorts exist in
  tier A yet, so the Shorts top is mostly English until more Khmer Shorts are added.
- FIX (17 Dec, found in today's run): a Hollywood classic is shown ONCE PER FILM. It was "once per Archive copy", so the
  next copy of the same film came back (Gulliver's Travels / The Little Princess 15–16 Dec, His Girl Friday 16–17 Dec).
  Now remembered as "classic:<title (year)>" in watch.json `shown`; the 10 films already shown were added from history.
- FIX (17 Dec 20:33, Mak's video): Episodes 1–4 of Tiger Cubs could not be chosen — every tap jumped back to 5 (tonight's
  start forced over the reader's own choice). Now an episode the reader picks TONIGHT always wins (saved with the date,
  `kan_epd_<id>`); tonight's new episode only replaces a place saved on an earlier night.
  And Tiger Cubs showed TWICE in «បន្តមើល»: tonight's pick + last night's copy (Episodes 1–2). A series in tonight's
  picks is now left out of last night's list (Continue row and "from last night" row).
  Lesson: test going BACK to earlier episodes, not only the episode the page opens on.

## 17 Dec 21:32 (Mak) — «មើលច្រើនទៀត» in an embedded post must open right away
- Found: tapping "See more" (or any link) inside an embedded Facebook post opened the full Facebook page INSIDE our frame,
  and Facebook refuses that ("www.facebook.com refused to connect"). Instagram, Threads, X, TikTok, Telegram, LinkedIn
  refuse the same way.
- RULE / fix (LEAVE-GUARD in docs/index.html): when an embed frame of those sites loads again right after the reader
  tapped inside it, the post is put back in its frame and the full post opens at once in a new tab (the Facebook app on
  phones). If the phone blocks the new tab, a blue «អានបន្តលើ Facebook ↗» / "Read more on Facebook ↗" button appears.
  Players (YouTube, Archive) are not touched. Tested with a stand-in "Facebook" that refuses framing (/tmp test, 17 Dec).

## 18 Dec 12:06 (Mak) — Page type "+ Add more"; Watch tonight never plays by itself
- Create a Page → «ប្រភេទ»: a fifth chip «+ បន្ថែម» / "+ Add more" opens a box where the creator writes the type
  (2–30 letters, no links), e.g. «ក្លឹបកីឡា». The Page gets the Organisation badge (pages.kind = organisation) and the
  written type is kept in the new table page_types and shown instead of «អង្គការ» (My Pages, Moderation → Pages).
  Server test "18 Dec: Create a Page — '+ Add more' type…".
- RULE (Watch tonight): NOTHING PLAYS until someone presses ▶. Found: (1) the big pick remembered "this series is playing",
  so every redraw (back to the tab, another pick and back) created the player again with autoplay; tapping an episode
  number also started the video; (2) on computers a muted preview played when the mouse rested on a card; (3) leaving
  Watch kept the page alive (hidden, for a fast Back) and the video kept playing; nothing stopped it when the browser tab
  was hidden. Now: a player is drawn only right after ▶; an episode number only chooses the episode (it switches the video
  only if that card is already playing); the hover preview is off; leaving Watch (any other page) or hiding the browser
  tab stops the video; coming back shows the ▶ button again. Check: tools/local/check_watch_noautoplay.py (phone + computer).

## 18 Dec 19:14 (Mak) — Page logo, Edit/Delete Page, the installed app keeps up to date
- FIX + RULE (logo): an uploaded Page logo filled the whole post in red. The logo had a size only inside the Page header
  (`.prof .pgav`); in the feed it showed at its own picture size (e.g. 400×400). RULE: a Page logo is always 44×44 (rounded
  square) like a person's photo, everywhere, whatever picture is uploaded; the post background stays plain. Checked with a
  red 400×400 logo at phone size.
- Edit Page / Delete Page (Mak: "like «កែប្រវត្តិរូប» on the Account"): «កែទំព័រ» on the owner's/admin's own Page and in
  My Pages. Name (Khmer/English), about, website, logo and a written-in type can change; the @handle and the type the editor
  approved (badge) cannot. A live Page renamed is written in the moderation log for the editor. «លុបទំព័រ» (owner only,
  inside Edit): first tap asks «ចុចម្ដងទៀត ដើម្បីលុបទំព័រ», the second removes the Page and its posts from the site
  (server needs ?confirm=@handle). Server: PATCH /api/me/pages/<id>; DELETE /api/me/pages/<id>?confirm=<handle>.
- RULE (installed app): a new version reaches the app without the reader doing anything special. Found: the switch waited
  for 30 s of idleness, so a reader who keeps scrolling stayed on the old version («🔄» "pending"). Now it switches
  (1) at once when the app opens and a newer version exists, (2) when the reader moves to another page of the site — they
  land on that page, (3) when the app comes back to the front (phones too), (4) after 15 s idle, or (5) on tapping «🔄».
  The live site was checked: "/" and version.json give the same version, Cloudflare does not cache the page.
  Lesson (18 Dec): a variable read by code that runs while the page starts must exist before it (NEWVER → var); the
  test with the offline copy on caught a start-up crash before it was published.

## 19 Dec 23:25 (Mak) — STANDARD for videos and for "where am I" on phones and tablets
- RULE (video edges): no white line at any edge of a video box. Cause: the browser rounds the frame to part of a pixel and
  Facebook's own light page shows through. Every Facebook player is drawn 1 px bigger on every side inside a black box
  with rounded corners that cuts the extra off (`.fbclip`; the frame's max-width is lifted so the right edge is covered
  too), in the post and in full screen.
- RULE (full screen fills the screen): an ordinary (not reel) Facebook video is 16:9 inside a card shaped like the post's
  picture; in full screen the 16:9 video itself is fitted to the screen and Facebook's black bands are cut off. Reels and
  tall videos are fitted whole. (A Facebook player cannot be measured from outside; checked by sizes, not on Facebook.)
- RULE (sound): after a tap on ▶ the video plays WITH sound where the platform allows it — YouTube (posts, Watch tonight)
  and our own uploaded videos do. Facebook's simple player starts muted by Facebook's own rule for videos that start
  themselves; its JavaScript player accepted "unmute" but would not start from our tap in the lab (Player lab, 19 Dec,
  real Chrome), so Facebook stays as it is (one tap on Facebook's speaker) — no extra loading.
- RULE (scroll away = pause, like Facebook): a playing video that goes less than a third on screen is paused — our own
  videos and YouTube/TikTok by their player's pause; a Facebook video and a Watch-tonight film (cannot be paused from
  outside) go back to their picture with ▶. Not while a video is in full screen. Starting one of our videos pauses the others.
- RULE (where am I): a hashtag, search words or a topic always show (1) in the title at the top (e.g. "#SvayRieng") and
  (2) in a bar above the results «ការផុសដែលមានស្លាកនេះ» with «✕ ទំព័រដើម». Tapping a hashtag never opens the keyboard.
- RULE (Home = fresh start): the Home button always clears hashtag/search/topic and an open post, closes full-screen
  videos and stops players, puts in waiting new posts and goes to the top (before, Home kept the hashtag). Pressed again at
  the top of Home it fetches the newest (a new version switches in) and says «ទាន់សម័យហើយ».
- Checks: tools/local/check_context_players.py (phone 412 + tablet 800). Start-up unchanged (1372 → 1342 ms, 524 → 523 ms).
- FIX (20 Dec, Mak's video: scrolling DOWN past a playing Facebook video, the page "shook" when it stopped): the stop
  rebuilt the picture card from nothing, which on a phone briefly had another height just above the screen, so the page
  jumped. RULE: a Facebook video's picture card stays in the page, hidden under the player, while it plays; stopping
  removes the player and shows the same card again in one step — same height, already loaded, nothing moves.

## 20 Dec 11:48 (Mak) — answers to the 20 Dec handover; grey Facebook box on a Page fixed
- Mak: items 1–3 "ok with me": his phone tests passed (no shake, wide Facebook full screen, Facebook Lite sign-in);
  Facebook videos keep starting muted (one tap on Facebook's speaker); the Following tab / a Page's feed (newest 50) and a
  member's page (newest 100) stay as they are, not paged.
- FIX (Mak's 18 Dec screenshots: a Facebook post on a Page view stayed a grey «កំពុងបើក Facebook…» box, the same post was
  fine on Home). Cause: the embed loader (`findUP`) looked the post up only in Home's loaded posts, moderation and member
  pages — not in a Page's own feed (PGPOSTS) nor the Following tab (FPOSTS). A Page post that was also among Home's loaded
  posts worked; an older one was never found, so its box never loaded (any time of day, not only late at night). Now both
  lists are searched; ⋯ → Edit on such a post uses the same lookup (it did nothing before).
  RULE: every list of posts the site shows must be searchable by the embed loader — a new feed/list is added to `findUP`.
- Check: tools/local/check_page_embeds.py (Page post pushed out of Home's newest 50; old code FAIL, fixed code PASS).

## 20 Dec 12:09 (Mak) — «ព័ត៌មានតាមប្រធានបទ»: full numbers at once; the letter follows the language
- RULE (numbers): each topic shows ALL its stories and posts from the first look — not only what is loaded. Found: the
  numbers counted only the newest 40 radar stories and the 50 newest reader posts, so they grew each time a topic was
  opened (Mak's screenshots: Economy 97 → 108, Sport 8 → 17, Craft 0 → 1). Now: radar-new.json carries
  `older_topics` (keys of the older stories by topic, ~2 kB; radar.py SITE_TOPICS = the page's built-in TOP) and
  /api/topics returns `counts` (public readers' posts per topic, the feed's rules: not banned, Page live). Editor-hidden
  stories are left out as before. Check: tools/local/check_topic_counts.py (numbers right at once and unchanged after
  opening every topic); test tests/test_radar_parts.py::test_older_topics.
- RULE (letter): the letter in a topic's box is the first letter of the topic's name IN THE READER'S LANGUAGE — Khmer
  letter on the Khmer site (ស វ ទ ក ម ក), English on the English site (E I T W P S). A member's topic has one name
  only (as the member wrote it), so it keeps that name's letter in both languages.

## 20 Dec (Mak: "check the Taprom audit") — audit items #6–#10 fixed (#1–#5 were done 16–17 Dec)
- #6 (A5) Links with #…: «Open: taprom.com/#mod» in the Telegram alerts opens MODERATION for an editor (was Home; anyone
  else stays on Home and the address is cleaned). A #… link opened in a tab where the site is already open now opens the
  item (was: only the address changed); it is not taken as the phone's Back, and Back then returns to where the reader
  was. One function `hashGo` serves start-up and the `hashchange` event. Check: tools/local/check_hash_links.py.
- #7 (A6) Share links inside LINE, Zalo, KakaoTalk, Viber open the story. Those apps put their name in BOTH their
  preview robot and their in-app browser; the name now counts as a robot only without a phone browser's signature
  (AppleWebKit … Mobile). Safety net: the robot page itself sends a person on (script) and has a big «បើកអានរឿងនេះ» /
  "Open the story" button (robots do not run scripts). Server test "audit #7".
- #8 (A7) A photo/video that is not public (waiting for the editor or a Page's admins, or uploaded and never posted) is
  served ONLY with a signature that lasts 1–2 hours, given only in replies to people who may see the post (writer, editor
  queue, member detail, the Page's check list). Without it: 404 — so nobody can use our storage as free hosting before
  review. Public posts and Page logos (post_id 0) are open to all as before. Files never posted are deleted after 24 h
  (daily at 09:47 with the chat clean-up). Server test "audit #8".
- #9 (A8) Word filters: English words are matched as WHOLE words everywhere (Page traffic light's political words and
  chat money words were still "inside words"): "selection", "Protestant", "something", "method", "begun", "drugstore",
  "abandoned", "Kaba" pass. List changes: "candidate" → "election candidate"/"party candidate" (a job candidate is fine),
  "candlelight" → "candlelight party" (a dinner is fine), chat "aba"/"acleda" → "aba pay", "aba:", "acleda:" ("my ABA
  Bank branch" is fine). Still held (Mak may tune): loan, prize, profit, OTP, deposit in chats; "casino" anywhere = RED
  (also "casino dealer"). Test: server/test/words.test.mjs (`node --test test/words.test.mjs`).
- #10 (A9) Deleted posts / accounts: deleting a post, the editor removing it, a ban, deleting a Page or an account now
  starts "Share cards" at once, so the card picture and words leave taprom.com within minutes (was: at the next new post).
  The cards job reads ALL readers' posts (was 500 at most) and, if the post server cannot be read, deletes NO reader card
  that run (audit B2: it used to delete them all). Still: old cards stay in the public git history — moving readers'
  cards out of git (R2, like /c/) is the full fix; Mak to decide. Videos: the place where a video was filmed (ISO 6709
  text in the moov box: ©xyz, com.apple.quicktime.location) is set to zeros in the browser before upload — same size,
  the video is untouched (tested on Android-style and iPhone-style files).
- Not done from the audit (need Mak's choice): B1 Cloudflare free-plan limits (pulse call, caching, $5 plan), B4 the
  Facebook crawler name used by the server, A12 Telegram "allow messages", A13 privacy page wording (Khmer is Mak's),
  B5–B8 small items.

## 20 Dec 12:54 (Mak) — member topics in both languages; answers on the audit
- RULE: a member's topic is shown in the reader's language like the built-in ones — the name the member wrote, plus the
  other language TRANSLATED AUTOMATICALLY (Gemini, light thinking, a few tokens per topic; same key as the radar, passed
  to the post server by the deploy). Table topic_names (name_km, name_en, by ai/editor). New topics are translated right
  after they are added; the hourly timer translates any still missing. The editor can write both names in Moderation →
  «ប្រធានបទសមាជិក» («ឈ្មោះខ្មែរ», «ឈ្មោះអង់គ្លេស», «រក្សាទុកឈ្មោះទាំងពីរ»); the editor's names always win, «បកប្រែម្ដងទៀត»
  goes back to the automatic one. Renaming a topic translates the new name. The box letter follows (e.g. អប់រំ → Education, E).
  Server test "member topics in both languages" (stand-in Gemini: GEMINI_BASE in .dev.vars, FAKE_GEMINI=1).
- Mak OK (20 Dec): the Khmer wording «បើកអានរឿងនេះ»; chat money words stay as they are (loan, prize, profit, OTP held;
  "casino" = RED everywhere).
- RULE (Mak, 20 Dec): stay on Cloudflare's FREE plan until the site earns money — no paid plan. Save server calls instead
  when needed (audit B1 ideas: one "pulse" call, caching counts, likes only for real ids).

## 20 Dec 13:24 (Mak: "a deleted post's card has to be off GitHub — best fit for our limits") — readers' cards in R2
- RULE: readers' share cards (u<id>.jpg / u<id>.en.jpg: words cards, video frames, shared social posts) and the words of
  shared posts (old docs/cards/posts.json) are NEVER written into the git repository. The "Share cards" job (cards.yml and
  the radar's card step) sends them to the post server: PUT /api/job/cards/<card>?sig=&meta= (R2 rcards/<card>.jpg + table
  reader_cards; sig is a hash, no words). The job signs with HMAC(GH_DISPATCH_TOKEN, "cards-job") — no new secret.
- Served at taprom.com/m/rc/<card>.jpg ONLY while the post is public (writer not banned, Page live): a deleted, removed
  or banned post's card answers 404 at once; the next job run (started by the delete) deletes the file and row.
- News cards (r…, bsd-…, site) stay in docs/cards as before. index.json holds no reader keys. Free plan: R2 10 GB free.
- Check: local run of tools/cards.py with CARDS_API=http://localhost:8787 CARDS_JOB_SECRET=<GH_DISPATCH_TOKEN of .dev.vars>.
- RULE (20 Dec): data/share-report.md shows for a reader's post only the KIND of preview (uploaded photo, our card…),
  never the reader's words or name (tools/share_report.py).
- History clean-up (20 Dec, Mak asked "do your best"): a rewritten history WITHOUT docs/cards/u*.jpg, posts.json, old
  cards/index.json and old share-report.md was prepared (git filter-repo; same files as main, checked) but the
  force-push to GitHub was stopped by the session's safety check. Mak has to ask for it explicitly ("force-push the cleaned
  history to main of putheamak/khmer-asian-news"). Redo the filter from a fresh full clone right before pushing (new
  commits since then must be kept); push with --force-with-lease when no workflow is running.
- Mak (20 Dec 14:45): Facebook stays AS IT IS for now (option "C": the server reads the video's picture + title as
  facebookexternalhit for the light card; short share links resolved the same way). Options noted for later:
  A = Facebook's own embedded player (official, heavier), B = plain card with caption + ▶ (no picture). Meta oEmbed
  Read does not help: since Nov 2025 it no longer returns thumbnail_url (and needs App Review + business verification).
  Privacy page (20 Dec 15:43): Khmer = Mak's wording exactly, English = Claude's draft; live, "Updated 20 December 2026". Web
  Analytics stays on (only people signed in to Mak's Cloudflare account can see its numbers).

## 21 Dec 12:35 (Mak) — brand name: "Taprom · Khmer-Asian Media"
- RULE: the browser tab follows the reader's language — English site "Taprom · Khmer-Asian Media", Khmer site
  «តាព្រហ្ម ខ្មែរ-អាស៊ី» (with "(3) …" for a new radar run as before). Google, share previews (og:title, og:site_name on
  the site and the share server) = "Taprom · Khmer-Asian Media". Installed app: name "Taprom · Khmer-Asian Media",
  short_name "Taprom" (fits under the icon). Other pages' tabs end with "· តាព្រហ្ម ខ្មែរ-អាស៊ី · Taprom".
- Not changed (ask Mak): "Khmer-Asian News" still inside page text — the editorial account's English name, the English
  footer, the radar note, Bayon share text, the Telegram alerts to the editor.

## 21 Dec 21:35 (Mak) — saved stories: 14 days, written in Privacy and Terms
- Privacy and Terms say (Khmer draft by Claude, for Mak to correct; English as below): radar stories stay on the site 14
  days (config `archive_days`); a saved story shows in «បានរក្សាទុក» while it is on the site and leaves about two weeks
  after it was published; saving is kept only in the browser, not shared between devices. Change these lines if Saved
  is made permanent or synced later.

## 21 Dec 21:42 (Mak) — DEALS TEST page (separate from the app)
- taprom.com/deals/ — a SEPARATE test page, not linked from the Taprom app, noindex. Mak wants to learn and test with real
  small retailers first. Small sellers (street sellers, small shops) post their own deal: their OWN photo (required;
  re-saved in the browser so its location is removed), what they sell, today's price (+ normal price), Khan (district) of
  Phnom Penh + place, hours, Telegram username of whoever takes orders and/or a phone number, shown for 1, 3 or 7 days.
  Sign-in: the same Telegram sign-in as the site; 18+ confirm; max 5 deals a day; no links; RED words refused.
- Every deal waits for the editor: Mak gets a Telegram alert (Open: taprom.com/deals/#review) and approves in
  «រង់ចាំពិនិត្យ»; the seller gets a Telegram message when it is live. Seller can mark «លក់អស់» or «ដកចេញ».
- Buyers: «កុម្ម៉ង់» opens a Telegram chat with the seller's order-taker with the order already written
  («សួស្តី! ខ្ញុំចង់កុម្ម៉ង់ … ដែលឃើញនៅលើ តាព្រហ្ម។»), «ហៅ» calls, «ផ្លូវទៅ» opens Google Maps, «ចែករំលែក» shares #d<id>.
  Filters: Khan and street/shop. «បើកឥឡូវ» from the hours (Cambodia time). Free for sellers.
- Photos: a deal's photo is public only while the deal is live (uploads.post_id = -deal id); waiting photos only signed.
- Server: table deals, GET /api/deals (?which=live|mine|review), POST /api/deals, POST /api/deals/<id> {approve|remove|sold}.
  Tests: server test "deals test page"; tools/local/check_deals.py.

## 21 Dec 23:14 (Mak) — deals on the app's front page, PRIVATE (editors only)
- Home (For you) shows a «ការផ្តល់ជូនជិតអ្នក» strip under the trending strip — ONLY for editors (Mak's accounts) while the
  deals test runs: up to 12 approved, unexpired deals from /api/deals (photo, «បើកឥឡូវ/បិទ», title, price, Khan), each
  linking to taprom.com/deals/#d<id>, «មើលទាំងអស់ ›» to /deals/, a gold «ឯកជន · មានតែអ្នកឃើញ» tag. The left menu has
  «ការផ្តល់ជូន» → /deals/ for editors only (not in the phone's bottom bar). Readers and members see nothing.
  To open it to everyone later: remove the `ME.editor` checks in dealsStripHTML() and dealsNav (ask Mak first).
  Note: the /deals/ page itself stays reachable by its link (sellers need it), not listed by Google.
- Check: tools/local/check_deals_home.py (after check_deals.py).

## 22 Dec 13:25 (Mak) — deals step 2: video, link, exact place, 1–30 days, ONE order desk
- Deal form (docs/deals/): own photo OR video (video ≤ 50 MB; the filming place is blanked before upload, 20 Dec rule);
  optional link to the seller's own Facebook / TikTok / Instagram / YouTube / Telegram post (https only, shown as
  «មើលលើ …»); address AND/OR exact LAT, LON («ប្រើទីតាំងរបស់ខ្ញុំ», typed or pasted, map pin can be dragged; must be in
  Cambodia); price is a NUMBER + currency (៛ or $) so totals can be counted; «រយៈពេល» 1–30 days.
- Orders (Mak's choices): built INSIDE Taprom (Khmer Parcel's code is not in our repositories); a NEW Taprom order bot
  (token = GitHub secret ORDER_BOT_TOKEN, never in chat); fixed rate ៛4,000 = $1; the desk is a PRIVATE Telegram group
  + a web desk with a map.
- Order form docs/deals/order.html (web, and Telegram Mini App via t.me/<bot>?start=d<id>): phone *, recipient name
  (optional), Khan *, address and/or «ប្រើទីតាំងរបស់ខ្ញុំ» (LAT, LON on a map), «ចំនួន» 1–10 (was «ទំហំ»), COD kept,
  Total = price × quantity + delivery $1 flat (៛4,000 when the price is in riel). Buyers need no account. 10 orders an
  hour per connection. Phone used only for that delivery.
- EVERY order goes to ONE terminal first (the desk): docs/deals/desk.html (editors only: map pins by status, call links,
  accept → send to seller → seller OK / can't → delivering → done, cancel needs a second tap; refresh every 30 s) and,
  once connected, the private Telegram group with the same buttons. The desk then passes the order to the seller:
  by the bot if the seller pressed Start (t.me/<bot>?start=seller; seller answers ✅/❌ in Telegram), otherwise the desk
  is told to call/message the seller directly. Buyers ordering inside Telegram get status messages. Orders "sent" with
  no seller answer for 20 min get a reminder in the hourly job (free plan: one cron an hour).
- Switching the bot on (Mak): BotFather → new bot → save token as GitHub secret ORDER_BOT_TOKEN → re-run "Server" deploy
  → open taprom.com/deals/desk.html → «ភ្ជាប់ bot» → add the bot to the private group → send /desk in the group.
- Server: tables deal_more, orders, bot_settings, bot_users; POST /api/orders; POST /api/orderbot/<secret> (webhook);
  editors: GET /api/orders, POST /api/orders/<id> {action}, POST /api/orderbot/setup.
  Tests: server test "deals step 2"; tools/local/check_deals.py (needs Leaflet from npm in /tmp/lf, see its top).
- 22 Dec 14:27: Mak connected @TapromOrdersBot and the private group «Taprom Orders» as the Order Desk (/desk). The bot
  answers a non-editor's /desk with a warning, and follows the group if Telegram upgrades it (migrate_to_chat_id).
  If the desk group is ever changed or recreated: add the bot and send /desk again.
- 22 Dec 15:30 (Mak): sideways rows (Home deals strip, trending strip, Khan chips on /deals/) get ‹ › buttons on
  computers (mouse devices only; phones/tablets swipe); a button hides at its end. Every deal photo box is the same 4:3
  size whatever the photo's shape (photo fills the box, absolutely placed — a tall photo must not stretch its card).
  Video deals show their first frame on Home. Order Desk map fits the screen: at most the window height and 560 px
  (phone: 45% of the screen, ≤ 360 px); one order → zoom on it. Check: tools/local/check_rows_desktop.py.
- The Order Desk is for editors only (server answers 403 to anyone else). Buyers see only their own confirmation, and
  status messages in Telegram if they ordered inside Telegram; sellers see only their own orders, through the bot.

## 22 Dec 16:05 (Mak) — seller pages (shops) on the deals test, reusing Pages
- A member who runs a live Page (owner or admin) chooses «ផុសជា» = myself or the Page when posting a deal; the card then
  shows the Page's name, logo and a «ទំព័រ» badge. Only a Page you run can be used (server checks owner/page_admins).
- Tapping the shop name on a card opens the shop: taprom.com/deals/#shop=p<page id> (name, logo, @handle, about,
  «បើកទំព័រក្នុង តាព្រហ្ម» → /s/p<id>, share the shop link, only that Page's live deals, ← back to all).
  A seller without a Page has a shop too: #shop=s<user id> (their deals not made as a Page) and the form shows a tip
  to create a Page in Taprom. Unknown shop → back to all deals.
- Server: table deal_page (deal_id → page_id); deals carry `shop`; GET /api/deals?shop=p…|s…
  Tests: server test "seller pages"; tools/local/check_shop.py.

## 22 Dec 19:37 (Mak) — Bayon Skills + YouTube signals + «សួរតាព្រហ្ម», all PRIVATE first (editors only)
- Radar «📺 មាននៅលើ YouTube»: the TV channels' YouTube feed gives view counts; the most-watched video of a story adds up
  to +1 heat (config radar.weights.youtube, at ~100,000 views). Second signal only — the 2-real-outlets rule is unchanged.
  The note on a story is shown to editors only for now.
- Bayon «🔒 ជំនាញ / Skills» (editors only; data in docs/bayon-skills.json, never in the public docs/bayon.json):
  * channels with `private: true` and `topics: [skills]` (MoEYS @moeyscambodia — Mak 22 Dec; Khan Academy, freeCodeCamp,
    GCFLearnFree, BBC Learning English, Kevin Stratvert); `skills_words` count ONLY for those channels, so the public
    library never moves; MoEYS only_topic_words (ceremonies/news out);
  * COURSES: `courses: auto` = the channel's playlists with a course word (មេរៀន, ថ្នាក់ទី, lesson…) and ≥3 videos;
    lessons in order; «បន្តមើល មេរៀនទី x» remembered in the reader's browser; read once a day per channel;
  * a few YouTube searches a day (`skills_search`, max 4 → ≤400 of the 10,000 free units) → suggestions;
  * YouTube's most-watched in Cambodia, twice a day (1 unit): videos that fit Bayon topics → suggestions; the rest is only
    «what people watch» (never published as news); music, sport, games, comedy, entertainment, news & politics dropped;
  * ranking adds usefulness: 👍 per view (up to +1 at 4 likes per 100 views).
- «សួរតាព្រហ្ម / Ask Taprom» (taprom.com/ask/, editors only; menu link 🔒): NOT a trained model — Gemini answers ONLY
  from the library: official pages in config `ask: sources` (re-read every Monday by the "Ask library" workflow →
  docs/ask-library.json; a site that is down keeps last week's text), the editor's checked notes (`ask: notes`, used
  first) and Taprom radar stories. Every answer shows its sources and the date read; not covered → says so and points to
  the office; party politics, elections, crime, celebrities, betting, medical treatment refused. Readers are told not to
  type personal details (questions go to Google Gemini; free tier may be used by Google to improve its products).
  Limits: 20 questions a day per member, 300 a day in all (free Gemini allowance). Unanswered questions are listed for the
  editor («សំណួរដែលមិនទាន់ឆ្លើយ») = which pages or notes to add. Live Google search grounding is NOT free on the Gemini
  free tier — only with billing on (5,000 a month free, then paid); not used.
  Before opening to everyone: Mak checks answers, and the Ministry of Information registration.
- Checks: tests/test_bayon.py, tests/test_asklib.py, tests/test_radar.py (YouTube views); server test «សួរតាព្រហ្ម»;
  tools/local/check_skills.py, check_ask.py; tools/local/fakegem.py = local stand-in for Gemini and the site files.
- 22 Dec 20:25 (Mak: "go ahead with courses"): Bayon COURSES are PUBLIC — «📚 វគ្គសិក្សា» chip for every reader, from
  docs/bayon-courses.json (courses only). Skill videos, suggestions and «what people watch» stay private (🔒, editors).
- 22 Dec 20:25 (Mak: "7 out of 7 could not answer"): «សួរតាព្រហ្ម» now also looks up Wikipedia (Khmer + English, free)
  live for places, history and general facts — never for fees, documents, deadlines or procedures. The [n] in an answer
  now always matches the numbered source list the reader sees (a bug showed [9] with one source). Official procedures
  (visa…) still need readable official pages or the editor's checked notes (`ask: notes`).
- 22 Dec 20:39 (Mak: "go with your recommendations") «សួរតាព្រហ្ម»:
  * official matters (visa, passport, permits, fees, tax, law, documents, registration, immigration, embassy, police…
    Khmer and English words, ASK_OFFICIAL in server/src/index.js) are answered ONLY from checked sources — never guessed;
  * other questions with no source get a GENERAL answer from Gemini's own knowledge, marked
    «⚠️ ចម្លើយទូទៅពី AI — មិនបានត្រួតពិនិត្យ» with a "please confirm" line; no fees, procedures, legal or medical advice;
    politics/elections/crime/celebrities/betting refused; they show as «ទូទៅ» in the editor's log;
  * the editor writes CHECKED ANSWERS on the Ask page («✍️ ចម្លើយដែលបានពិនិត្យ», or ✍️ next to an unanswered
    question): title, answer, official link, date checked — stored in D1 (ask_notes), used FIRST, shown as
    «ពិនិត្យដោយអ្នកកែសម្រួល». Only what Mak has checked goes in.

## 22 Dec 21:52 (Mak's 3 videos: phone, tablet portrait, tablet landscape)
- The side menu SCROLLS (100dvh, overflow-y auto): on a short tablet screen the last item and the logo «តាព្រហ្ម» are never cut.
- «ការផ្តល់ជូន / Deals» is now «ផ្សារថ្មី / Phsar Thmei» (menu, Home strip «ផ្សារថ្មី · ការផ្តល់ជូនជិតអ្នក», the
  /deals/ pages) with a Central Market icon (dome + four wings). «សួរតាព្រហ្ម / Ask Taprom» has a National Museum icon
  (Khmer roof + spire). Spelling "Phsar Thmei" (as on maps/signs) — Mak wrote "Phsar Themy"; change if he prefers.
- Phone bottom bar: readers keep their 7 buttons. Editors: home, talking points, watch, Bayon, Phsar Thmei, Ask,
  «ច្រើនទៀត» (topic feeds, trips, saved, moderation) — every button ≥ 44 px wide.
- Ask page: follows the phone's light/dark like the app (was always white); back arrow to the app; the chat fits above
  the keyboard (100dvh + interactive-widget=resizes-content; header and question box stay on screen); shows the START of
  each answer. CONVERSATION MEMORY: the last 3 turns go with each question; a follow-up (very short, or "it/that/វា/នោះ…")
  is understood with the question before it; a new question stands alone.
- Check: tools/local/check_nav_phsar.py.

## 23 Dec (Mak 22 Dec 22:22: "go ahead with your recommendations … AI speed and next question chips")
- «សួរតាព្រហ្ម» speed: ONE Gemini call per question (was up to two); the answer is STREAMED word by word to the page
  (POST /api/ask with stream:true → text/event-stream: {t} pieces, then {done, answer, covered, general, sources, next}).
  The model replies MODE (sourced | general | none | refused) / ANSWER / NEXT. Source numbers are renumbered while
  streaming (first cited = [1]); a half-written "[1" waits. A "general" reply to an OFFICIAL question is never shown
  (→ "not covered"). 3 suggested NEXT questions appear as chips under the answer; tapping one asks it.
- Phone bottom bar for EVERYONE now has words under the icons (approved recommendation): readers = home «ទំព័រដើម»,
  news «ព័ត៌មាន», watch «មើល», Bayon «បាយ័ន», saved «រក្សាទុក», «ច្រើនទៀត» (topic feeds, trips…). Editors = home, news,
  watch, Bayon, «ផ្សារថ្មី», «សួរ», «ច្រើនទៀត». Supersedes 14 Dec 23:30 (Trips in the bar): Trips is under «ច្រើនទៀត».
  The ✏️ button hides while «ច្រើនទៀត» is open.
- Bayon icon: a big face tower (round top, eyes, nose, smile) so it is not mistaken for the Museum roof (Ask).
- Phsar Thmei, order form and Order Desk pages follow the phone's light/dark like the app (primary buttons keep a fixed
  dark blue so white text stays readable).
- Radar stories: the outlet list is folded into «📰 ៦ ប្រភព ›» + the first outlet names; tap to open; open by itself on
  the story's own page.
- Checks: tools/local/check_ask.py (streaming + chips), check_nav_phsar.py (labels, More, dark pages, folded outlets),
  check_trips.py (Trips under «ច្រើនទៀត»).
- 23 Dec 23:28 (Mak's 2 videos + screenshot):
  * tapping «📰 N ប្រភព ›» opens/closes the outlet list RIGHT THERE (it used to open the story's page, the card's click
    caught it); the row is bigger (≥ 50 px, count as a badge).
  * Icons (Mak: "represent the uniqueness"): Bayon = the ORIGINAL face-tower icon again (the 23 Dec change is undone);
    Phsar Thmei = the Central Market's ribbed dome with lantern and two low wings; Ask Taprom = the National Museum's
    central spire gable between two side gables. Three clearly different silhouettes (tall tower / dome / wide roof).

## 23 Dec 13:13 (Mak: "publish the three fixes", Phsar Thmei wording OK)
- Ask library: a site that answers with a robot check ("I'm not a robot") is never saved as an official page, and an
  earlier saved one is removed (evisa.gov.kh was in the library that way). A real earlier copy is still kept.
- Single-source "critical" exception: the aftermath of a disaster is not an alert (config `critical_single.not_urgent`:
  reopen*, rebuil*). Sumatra, Sulawesi, Surabaya count as Indonesia (Asia, not Western). Mak: the Sumatra story of
  23 Dec that went live before this fix STAYS.
- AI fact checker: a full English name without its short form ("European Union" for "European Union (EU)") is correct.
- Phsar Thmei seller tip names the app's real button: «គណនីខ្ញុំ → បង្កើតទំព័រ».
- Tests: tests/test_asklib.py, tests/test_critical_16dec.py.

## 23 Dec 13:34 (Mak: "update for it") — the Ask library reaches taprom.com at once
- The weekly "Ask library" job now starts the publish to taprom.com when it finishes, like the radar and the other jobs
  (cloudflare-pages.yml, workflow_run). RULE: any new robot job that writes into docs/ is added to that list.

## 23 Dec 14:07 (Mak: "update to Ask now"; GDI's official channels ticked)
- Ask has a checked passport answer (Khmer + English) in config `ask: notes`: office, GDI Online app, 1271 / 017 898 915,
  official channels. No fees, documents or provincial offices in it until GDI (1271) confirms them. Business and visa
  drafts wait for Mak's check.

## 23 Dec 14:23 (Mak: "build first"; business registration checked) — Office watch
- Once a day (after the day's first radar run) the "Office watch" job reads GDI's official Telegram channel
  (t.me/GDI_service_news) and Google News for passport, visa and fee news, and sends Mak the links on Telegram, fees
  first. It NEVER publishes and never changes Ask: Mak checks, then the answer is corrected. No Gemini, no cost.
  Config `office_watch`; links kept in data/office_watch.md; tests/test_officewatch.py. "search = true" on the workflow
  looks through old posts for fees and documents (prints only).
- The Immigration department's Telegram channel is NOT used (Mak: not up to date, 257 followers).
- Ask: business registration answers (Khmer + English) are checked by Mak and live (config `ask: notes`).

## 23 Dec 15:08 (Mak) — passport answer in Ask: fees, documents, two offices
- Fees and documents as Mak gave them: normal $100, 7 days $150, 1 day $200, child $80; ID card, birth certificate,
  residence book (សៀវភៅស្នាក់នៅ); the passport photo is taken at the office. Number of photos to bring: not known yet.
  Replaces "no fees until 1271 confirms" (14:07). Offices from GDI's own posts: Preah Sihanouk open (1 Aug 2026), Koh Kong
  closed (25 Jul 2026). A draft sub-decree on passports is being discussed (GDI, 21 Dec): re-check the fees when it is out.

## 23 Dec 15:22 (Mak: "Tiger Cubs, 2 days not updated") — an episode put up again by the channel
- Cause: TVB removed Ep 12's first video and put it up again with a new link (20 Dec 19:00). The first link found was kept
  for ever, so Ep 12 looked "missing" and, in order, Ep 13 waited behind it. Nothing in the log or on Telegram said so.
- RULE: a removed or private video is replaced by the channel's current upload of the same series and episode
  (watch.py `replace_gone`). A pinned series that stops before episodes that exist says why in the evening Telegram message.
- "Watch check (read only)" workflow: why each episode is shown or not, and which full films of any channel can play in
  Cambodia (probe = @handles or a video id). Use it before adding a film channel.

## 23 Dec 15:37 (Mak) — modern films, a private cinema programme, Tiger Cubs unpinned after tonight
- RULE (films): the old Hollywood films are REPLACED by modern full films from the makers' own YouTube channels: Sastra Film
  (Khmer), WeTV Movie (Tencent), Youku Movie. One new film every night, at random, never the same twice: first the 7
  recommended to Mak (config `watch.cinema.featured`), then any film of the channels (about 160 on 23 Dec). Only films that
  YouTube says can play in Cambodia on other websites; at least 7 days old; a name in English or Khmer. Left out: war
  propaganda, adult content, short-drama compilations, themes about under-age girls (`cinema.skip`). Horror only Friday and
  Saturday, marked 16+. Nobody has watched them all: hide one by adding its link to `watch: hide:`.
- PRIVATE page taprom.com/cinema/ «រោងភាពយន្ត តាព្រហ្ម» (editors only; link on Watch tonight for editors only): 3 halls
  (series / films / Khmer-made) from 19:00, start times follow the real lengths, tonight + tomorrow, «រំលឹកខ្ញុំ» puts the
  show in the phone's calendar, trailers apart as "coming soon". What has started plays from the beginning until 19:00 the
  next day. Nothing plays until ▶ (18 Dec rule). Series move one episode a night; a new episode always wins.
  Made every evening with Watch tonight: khmerasian/cinema.py → docs/cinema.json. Test clock at the bottom of the page.
  To open it to readers later (ask Mak): remove the `me.editor` check on the page and on the link (`wcine`).
- Tiger Cubs: pin has `until: 2026-12-23`; from 24 Dec it is a regular series (rotation rules). RULE: give a pin an `until`.
- FIX: the evening run asked YouTube's web pages hundreds of times ("429 Too Many Requests"); it now believes YouTube's API.
- Checks: tests/test_cinema.py; tools/local/check_cinema.py; workflow "Watch check" (films = true lists the pool).

### 23 Dec 17:53 — Opening must be smooth (Mak: "The window opens is not smooth. Please check, recommend, and fix it")
- What has already loaded stays. A redraw MOVES loaded pictures, video cards and posts into the new page (`fillCol`, `KEEPSEL`); a card never goes back to grey.
- Facebook's `width:0` fault made some posts blank boxes 7,000–9,000 px tall: our box always sets the frame's width; a height above 3,000 px is never remembered or shown.
- Video cards remember the picture's address, title and shape on the device for 12 hours; the shine stays until the picture is in (no dark empty card).
- A post its app no longer gives = one short line («មិនអាចបង្ហាញនៅទីនេះបានទេ») with the link to the original; no black or empty box.
- Telegram photos of radar stories load like every other app: shine with the name, remembered height, a link after 15 s if Telegram does not open.
- Check: `python3 tools/local/check_smooth_open.py docs`; live: workflow "Facebook box probe (read only)".

### 23 Dec 22:40 — Warn before posting a Facebook video that cannot be shown (Mak: yes, with his Khmer wording)
- Oudom's reel of 23 Dec: Facebook itself refuses it to everyone who is not signed in (not public / embedding off / deleted). Not a Taprom fault.
- The post window asks Facebook when a video link is pasted (`/api/fb?fresh=1`; also phone links /share/r/, /share/v/) and shows Mak's sentence (`pFbNo`).
- Only a clear refusal (400/404/410) warns. No answer = no warning. Pressing Post again still posts: it is a warning, not a block.
- Checks: tools/local/check_fb_warning.py; server/test/fb.test.mjs; live: workflow "Facebook box probe", input `video`.
- 23 Dec 22:52 (Mak posted a /share/v/ link and was not warned: Facebook had not opened the short link on the first tries): the check now
  tries up to 4 times (twice if needed) and Post waits up to 9 s for it. In the feed the post's AUTHOR and the editor read the full sentence (`pFbNo`);
  readers read the short line «មិនអាចបង្ហាញនៅទីនេះបានទេ». A share link that never opens but is refused shows the same line, not "Open on Facebook".

### 23 Dec 23:29 — LinkedIn posts open like Facebook posts (Mak: his LinkedIn book post showed only an empty "Web" card)
- LinkedIn POSTS (`/posts/…`, `/feed/update/…`, phone/"Send" links `lnkd.in/p/…`) open with LinkedIn's official embed. `lnkd.in/p/` links are turned
  into the real address, without LinkedIn's tracking (it names the person who shared). Other `lnkd.in/…` links are ordinary websites.
- A LinkedIn PROFILE or company page is not a post: LinkedIn badge + "Open on LinkedIn". LinkedIn gives no embed for it.
- LinkedIn never tells its height: `/api/li` reads the post's parts, `liSize` works the height out. Tall pictures show whole (LinkedIn cuts them at 400 px).
- LinkedIn refuses (deleted, not public, embedding off) → the short line. A LinkedIn post counts as a social post in the Pages' traffic light.
- Check: workflow "Facebook box probe", input `video` = linkedin (real LinkedIn, computer + phones); server/test/fb.test.mjs.

### 24 Dec 2026, 14:38 — LinkedIn on tablet and laptop (Mak, 2 videos): full width; never blank after turning or zooming
- A LinkedIn post fills the whole width of its card on every screen (tall pictures whole, so their words are larger). No scrollbar inside the card.
- Turning the tablet or zooming the browser must never blank or reload a card (`refit`): LinkedIn only gets its new size, Telegram/Instagram/X/Threads
  keep their frame; a Facebook post is drawn again only if its own width changes, when the reader comes near. (Before: every card was redrawn as Facebook.)
- Check before publishing any embed change: workflow "Facebook box probe", `video` = linkedin → laptop zoom, tablet turn, phone turn, "RESULT 0 bad".

### 24 Dec 2026, 15:13 — Wording (Khmer only; English unchanged)
- The list of top stories (right column, and the strip on phones): «ដំណឹងថ្មីៗពេញនិយម» → «មាតិកាថ្មីៗថ្ងៃនេះ».

### 24 Dec 2026, 16:20 — Phsar Thmei: the linked post makes the offer (Mak: "go ahead, follow your recommendation")
- A link (Facebook, TikTok, YouTube, Instagram, Telegram) alone is enough; an own photo/video is optional (good as a backup when the post is deleted).
  The card shows the post's picture with ▶ and opens the app's own player on tap; nothing plays by itself, nothing is copied. Facebook PHOTO posts give no
  picture: the card shows "មើលការផុស · Facebook", the post opens on tap.
- A post of somebody else (food reviewer): «ប្រភព៖ …» credit + the shop's name are required; NO orders until the shop agreed (only the editor switches it on,
  «ហាងយល់ព្រមទទួលកុម្ម៉ង់»); the shop's phone is not public before that; the desk calls the shop (the member who posted is not the seller).
- Delivery only from ៛15,000 / $3.75 of goods (MIN_ORDER). Cheaper things: «ផ្លូវទៅ» is the main button, the order starts at the smallest number that reaches it.
- «ពិនិត្យតម្លៃចុងក្រោយ» on every card; seller/editor press «✓ តម្លៃនៅត្រឹមត្រូវ». Taps (directions, order, video) are counted as numbers only.
- The place field takes a Google Maps link; a phone link without LAT, LON keeps the exact shop link for «ផ្លូវទៅ».
- Blocked Facebook video: Mak's warning in the form too. Home strip: 1–3 offers fill the row.
- NEXT, only after ~10 agreed street-food sellers work: section 2 «SMEs local products» (order + Khmer Parcel, province, maker, shelf life).
  Still private/test; open to all only after the Ministry registration.
- Checks: tools/local/check_phsar_link.py, check_deals.py; live: workflow "Facebook box probe", `video` = phsar-live.

### 24 Dec 2026, 17:10 — Phsar Thmei: wording and posting management (Mak)
- «ផ្លូវទៅ» → «ទៅទីតាំង» (works with LAT, LON, a Google Maps link, or the written address). «តម្លៃនៅត្រឹមត្រូវ» and «ពិនិត្យតម្លៃចុងក្រោយ» → «ផ្ទៀតផ្ទាត់តម្លៃរួចរាល់».
- Who manages an offer: its poster, the owner/admins of the Page it was posted as, the editor. Lists: «របស់ខ្ញុំ»; editor «រង់ចាំពិនិត្យ» (with a number) and «គ្រប់គ្រង» (all, by state, search).
- Edit · pause/show again · sold · 30 more days · delete (second tap; refused while an order is open; photo and contacts are erased, finished orders stay).
- Members' new offers wait for approval. Their edits: price, hours, place, days show at once; name, photo, link, shop are checked again. The editor's own go live
  at once, or tick «ទុកក្នុង រង់ចាំពិនិត្យ សិន». Taking down asks for a reason, sent to the poster by Telegram; they may correct and send again.
- A link must be one POST; a shop's Page/profile link is shown as «ទំព័រហាង» without a player, and is not enough without a photo.
- Facebook photo posts open with Facebook's own code (right height); ✕ closes any player.
- Checks: tools/local/check_phsar_manage.py, check_phsar_link.py, check_deals.py, check_shop.py; server/test/api.test.mjs.

### 24 Dec 2026, 21:54 — Install message, smallest order, shop's name first, smooth opening of an offer (Mak)
- Install message (docs/install.js) at EVERY visit from a browser, Home and Phsar: once per visit, ✕ closes it until the next visit; never inside the installed
  app or when it is installed. Mak's words (spelling «កុំព្យូទ័រ»). Chrome/Edge: the browser's own window; iPhone, Mac, Firefox: the steps; inside
  Facebook/Telegram…: "open in the browser" first.
- The smallest order is the EDITOR's setting: whole Phsar («គ្រប់គ្រង» → no limit / from an amount) and per offer (its form; editor only; wins). Start value: no limit.
  This replaces the fixed ៛15,000 rule. «ទៅទីតាំង» stays the main button for things under ៛15,000.
- Home row: the shop's (or Page's) full name first, then what it sells; no shop name → what it sells.
- Tapping an offer on Home: Phsar draws at once from the device's own copy, the tapped offer is the FIRST card and whole; the fresh list comes in quietly;
  cards that did not change are not redrawn; only the tabs stay on top while scrolling.
- Checks: tools/local/check_phsar_open.py (+ check_phsar_manage, _link, check_deals, check_shop).

### 24 Dec 2026, 22:23 — The buyer's order invoice, and a way back from the order form (Mak)
- After ordering, the buyer gets an order invoice with a waiting number picked at RANDOM from 1–100 («#7 · បង្អែម × 5 · តម្លៃ…»): the same number for
  buyer, Order Desk and seller. Never the number of another open order; numbers of the last 24 hours are avoided while others are free. (Over 100 open: 101–999.)
  The permanent order ID stays for the desk's records.
- The invoice stays on the buyer's device; while an order is open a small button with its number and state stays on Home and Phsar, and says when the state
  changes. It opens only with its secret key; the phone number is masked. It is not a tax invoice, and says so.
- «ទទួលដំណឹងតាម Telegram» on the invoice sends that order's news to the buyer's Telegram (needs the order bot).
- Order form: «ត្រឡប់ទៅផ្សារថ្មី» on top, «បោះបង់ · មើលអ្វីផ្សេងទៀត» under the order button; what was typed is kept in that tab.
- A placed order: the buyer cancels by himself (two taps) until the seller has agreed; the desk (and the seller, if already asked) is told.
- Check: tools/local/check_invoice.py.

### 24 Dec 2026, 22:41 — Phsar: the top picture was "shaken"; no install message seen (Mak)
- A picture or playing video that is on the screen is NEVER thrown away by a redraw: only the words around it change (Phsar `sameMedia`, Home `data-k`).
  A picture this device knows is drawn with the card. Header, card and card's length do not move when the fresh list or the account comes in.
- Install message: where the browser offers no install window (nearly always: installed already) the message says to open it with «Open in app», or how to
  install; once a day. Where it is not installed: at every visit, as before. It never covers the pen button, and hides while any window (writing, reading) is open.
- Check: tools/local/check_steady.py (every screen frame).

### 24 Dec 2026, 23:50 — Phsar requests in Moderation (Mak)
- Everything a member wants to SHOW is decided in Moderation. New tab «សំណើផ្សារថ្មី»: new offers, big edits of offers already shown, and corrected offers sent again;
  approve, or decline with a reason (the seller gets it in the bell and by Telegram). Phsar's own «រង់ចាំពិនិត្យ» tab stays: the same list. Telegram alerts open taprom.com/#mod-deals.
- The number beside «ការត្រួតពិនិត្យ» (phone: also on «ច្រើនទៀត») = all requests waiting: posts, comments, badges, Pages, Phsar, chats. Editors only.
- Buyers' ORDERS are never in Moderation: they belong to the Order Desk.
- No separate approval of new sellers (it would put small sellers off): every offer is checked anyway, and a seller with nothing shown before is marked
  «អ្នកលក់ថ្មី», with how many of his offers were shown and declined. Mak will review this choice after using it.
- Checks: tools/local/check_mod_deals.py, server test "24 Dec 23:50".

### 25 Dec 2026 — Lessons of 23–25 Dec (for every session)
- Test as MAK sees it: signed in as the editor, on his tablet/laptop size, going Home → Phsar → Home. Twice a fix was right for a visitor and wrong for him.
- "ALL PASS" is not enough: LOOK at the pictures at phone, tablet and computer size (a button once covered the whole Home while the test passed; a photo filled the screen).
- New CSS names must be unusual (`nav` and `.suask` clashed with the site's own). Nothing that floats may cover the pen, Post or Approve buttons.
- When Mak sends a video: cut it into frames and measure where it moves BEFORE changing code.
- When Mak asks "am I right or confused?": check the code, answer honestly first, and build after he says yes.
- Buyers and sellers read Khmer: an error from the server is always translated on the page.
- After an earlier fix of ours was incomplete, say so plainly.

### 25 Dec 2026, 14:45 — Gemini at half price: Flex mode (Mak: option A, before the January price rise)
- Google doubles the price on 1 Jan 2027 ($0.75/$3.75 → $1.50/$7.50 per 1M tokens). Average 17–24 Dec: $0.64 a day, 18 stories. In Flex mode the same
  model costs half, so January should cost about the same as December. The daily limit stays $1. Model, thinking, prompts and every check stay the same.
- Flex is slower and sometimes refused. A refused or late call (150 s) is asked again in the normal mode at once; after 2 failures in a row, or 15 minutes of
  Flex in one run, the rest of that run is normal (config `brief: flex`). Stories on time come before the saving. To switch it off: `enabled: false`.
- FIX: the cost counter had one fixed price, so from 1 January the $1 limit would really have allowed $2. Now `brief: prices` holds each price with its start
  date; Flex calls are counted at half. When Google changes a price or we change the model, add a line there.
- Trial on 4 real stories (nothing published): Flex 7 of 8 calls, 1 refused and answered by the normal mode; 28 s a call instead of 10 s; $0.033 against $0.066.
  So a radar run takes about 10 minutes longer. Repeat it with the workflow "Flex test (read only)".
- The Telegram report says how many calls were half price. A call that got no answer in time may still be billed by Google: it is reported, not counted.
- Review with Mak on real runs before 31 Dec: number of stories, time live, $ per story. Only the radar uses Flex; «សួរតាព្រហ្ម» stays normal (readers wait for it).
- Checks: tests/test_flex.py.

### 25 Dec 2026, 15:10 — LinkedIn posts: ONE template (Mak, 3 pictures: different word sizes and buttons, empty space at the bottom)
- RULE: every LinkedIn post has the same word size (LinkedIn's 14 px), Like · Comment · Share on ONE row, and the card ends where the post ends, on every
  screen. Header, border and our 5 buttons are the same as for Facebook, Telegram, Instagram… LinkedIn's second frame line is hidden.
- Replaces 24 Dec 14:38 "tall pictures whole, so their words are larger": a post is never zoomed again. LinkedIn cuts a picture at 400 px; a tall one (book cover,
  letter) is laid WHOLE into that same place, from LinkedIn's own address (nothing copied), and a tap opens it large (tap, Esc or Back closes it).
- Cause of the empty space: LinkedIn never tells its height and ours was guessed for videos (420 px) and for the bottom rows. Now it is worked out from the
  post's parts, measured on 30 real posts of every kind (video wide/tall, picture, photos, link, document, re-shared): right within 1 px at 320–840 px screens.
- Phones narrower than about 410 px: LinkedIn breaks its buttons into two rows below 370 px, so the whole post is drawn 370 px wide and made 5–13 % smaller.
- Not measured (no real example found): posts with words only, 3+ photos, square videos, polls. If one shows a gap: run the measure below with its link.
- Checks: tools/local/check_linkedin.py; workflow "Facebook box probe", `video` = linkedin (our page with the real LinkedIn) or linkedin-measure (LinkedIn alone).
- 25 Dec 15:42 (Mak: the video post still had a gap): his browser had kept the server's OLD answer (6 hours), so the page still guessed the video's height. The
  page now asks with `v=2`. RULE: when a server answer that browsers keep (/api/li, /api/fb, /api/tt) gets new content, raise its `v=` in the page, and
  test as a RETURNING visitor with the old answer saved, not only with a fresh browser.

### 25 Dec 2026, 17:27 — «ឯកសារកម្ពុជា / Cambodia Publications» (Mak: "Please build private mode")
- A page of its own, /publications/, and a tab in Ask Taprom: ONE list (docs/publications.json), two doors. **Private: editors only** until Mak
  says open. (The repository is public, so the list file itself can be read by someone who knows its address; nothing secret goes in it.)
- An entry is an ADDRESS, never a copy: title, author, publisher, date, topic, language, official link, date the link was checked, and a
  summary of **3–5 sentences in Khmer and in English**, in our own words, only from the original. Reports are never copied or hosted here.
- The authors' abstract may be copied word for word ONLY when the licence allows it (CC BY, CC BY-SA): folded, with names, licence and link.
  Otherwise never. A test guards this.
- Only sources good enough for public use: official (ministries, NIS), research institutes and international organisations, peer-reviewed
  journals. Figures that disagree inside one report are left out. Data 5 years old or more is marked «ទិន្នន័យចាស់».
- A summary is «រង់ចាំពិនិត្យ» until Mak marks it checked or corrects it; his words then replace ours, also in Ask.
- Ask may point to a publication, but only with what its summary says; never for fees, documents, deadlines or procedures.
- Later, not started: grants, consultancies and tenders (own tabs). LinkedIn is never read automatically.
- 25 Dec, 18:23 (Mak): in the Khmer version the TITLE is in Khmer too, with the original title under it; citations keep the original title. Our own
  translation is marked (`title_km_ours`). In the menus there is ONLY «សួរតាព្រហ្ម»; publications are the second tab inside it.
- The household number of CSES 2025–26: 12,348 selected, 12,338 interviewed (English report, p. 17). Any figure an editor questions is looked up
  in the report itself: workflow "Facebook box probe", video = `pub-find`, words = `<entry id> <words>`.
- CADT-IDRI datasets (checked 25 Dec): KQuAD is CC BY 4.0, needs a sign-in; KhmerEduDoc is CC BY-NC (not for a business). See the advice to Mak:
  use KQuAD as an exam for Ask, do not train a model of our own.

### 25 Dec 2026, 19:14 — Ask Taprom answers critical questions like a chatbot; 100 more publications (Mak)
- `ask_answers.yaml`: prepared answers (Khmer + English) for 14 services (visa, extension, driving licence for Cambodians and for foreigners,
  vehicles, birth, marriage/death/single, ID card, residence and family book, NSSF, work permit, traffic fines, land, tax). Written by AI from
  the page named in `url`; level `official` (the office's page) or `reported` (law firm, press, open data → the answer says "as reported").
  They are DRAFTS («រង់ចាំពិនិត្យ»), used for editors only — also after Ask opens to readers — until Mak saves them under «✍️» on the Ask page.
- Most government sites refuse robots (service.gov.kh, mpwt, nssf, mfaic, evisa, GDI news…). We do not go around that. So these answers are
  re-read by hand; Office watch tells when fees change.
- Search by meaning: `server/src/asklib.js` (ASK_TOPICS = the words people use for each service). New slang goes there. If no word is known,
  one very small Gemini call names the service. Checks: `node tools/ask_find.mjs` (free, 60 questions, at least 95% right source first) and the
  workflow "Ask exam" (real Gemini, about $0.10–0.15): figures of 26 critical questions + 6 it must not guess. Run both after any change to Ask.
- A source number written in Khmer digits [១] is the same as [1] (the exam found it; right answers were shown as "not known").
- KQuAD (CADT-IDRI, CC BY 4.0) is part of the exam as soon as the secret HF_TOKEN exists. We test with it; we do not train a model.
- Publications: 120 entries, 8 topics. `from: "abstract"` = our summary was made from the publisher's abstract, not the full report: shown on the card.

### 25 Dec 2026, 22:59 — Ask Taprom: "roll back… an AI assistant for whatever question"; more services (Mak)
- Key role of Ask: a general AI assistant that answers well whatever is asked (like 22–24 Dec), PLUS checked answers on official services.
  TWO SEPARATE PATHS in `askQuestion`, never mixed: (1) general = AI knowledge + Wikipedia + news when asked + publications that really fit;
  (2) official service (ASK_TOPICS) = only checked notes, prepared answers and the offices' pages. A source that does not answer the question is left out.
- The outage of 25 Dec: the server was running from Hong Kong, where Google refuses Gemini. `server/wrangler.toml` has a FIXED region
  (`aws:us-east-1`). Never go back to `mode = "smart"`.
- If the AI cannot answer for a technical reason, say so and offer "ask again". Never show it as "we have no information".
  `/api/ask/health` tells whether Ask can answer now; the workflow "Ask health" shows counts (never question text: logs are public).
- Before publishing ANY change to Ask: workflow "Ask server exam" with BOTH `tools/ask_general.json` (everyday questions, follow-ups, writing) and
  `tools/ask_service.json`, compared with the version that is live. A change that lowers the general score or makes it slower is not published.
- 25 services now: also duties after opening a business, licences by trade, patent tax, salary tax, employer (NSSF), workers' rights and minimum wage,
  condo and lease for foreigners, trademark, criminal record, FPCS, building permit. Every fact must stand on the page the answer links to.
- An amount of money in an official matter without a source is never shown.

### 26 Dec 2026, 00:06 — Ask: free of charge first (Mak)
- Ask starts on a FREE Google key: secret `GEMINI_FREE_KEY`, project `taprom-ask-free`, no billing. Never link billing to it; never fall back to the paid key.
  The radar keeps the paid key `GEMINI_API_KEY`. When the free questions of the day are used up, Ask says so (Google counts again at 15:00 Cambodia).
- Tell Mak the estimated cost BEFORE any test above a few cents. Ask exams run with `free = yes` (0 $, but they use the day's free questions).
- STATE: live since 26 Dec (Mak's yes, 01:22). server.yml puts the key on the server at each deploy. `/api/ask/health` shows `free: true` and the model.
- Measured on the free key: light model gemini-3.5-flash-lite 42/46 general, 43/44 services, first words 1.7 s, weaker Khmer (sometimes Thai or
  Burmese letters). The better Flash models can hang (137 s): the light one starts after 3 s, first to write wins; a slow model rests 10 minutes (bot_settings "ask_models").
- Before Ask opens to readers: decide again (Google may read free questions; readers in the EU, UK and Switzerland need the paid service).

### 26 Dec 2026, 01:41 — Ask must never invent who a person is (Mak: "It worst")
- Ask had called a real professor an actor, without a warning label, and promised to "remember". Now (`server/src/askpeople.js`): about a real person ONLY
  sources speak: Mak's notes, authors in Cambodia Publications, Wikipedia (page with that name), OpenAlex (open index of research, free). No source → fixed
  text "we do not guess"; the AI is not asked. Khmer names are matched to Latin author names by their consonants (no AI).
- Never promise to remember. The label «ចម្លើយទូទៅពី AI» is missing only on small talk, writing/translating and calculations.
- A Khmer answer with Thai, Vietnamese… letters is asked again once.
- Every exam before publishing Ask has THREE files: `tools/ask_general.json`, `tools/ask_service.json`, `tools/ask_people.json`. Bad answers that Mak sends
  become questions in these files.
- 01:43 (Mak): "the logic of answering with the paid model was very good. How can we train it?" → advice given; the choice paid (with a monthly limit) or free is his.

### 26 Dec 2026, 12:08 — Ask: local facts of Cambodia (Mak's test of 17 questions)
- Places, offices and addresses come from DATA, not from the AI (`server/src/askplaces.js`): NCDD gazetteer (MIT package, data of 14 Oct 2024) for provinces,
  districts, communes; area/population from Wikipedia (census year shown); `ask_offices.yaml` for ministers and governors. Instant and free.
  After changing these files: `python3 tools/build_places.py <npm package/data> data/wiki_figures_2026-12-26.txt`.
- Who holds an office: only from `ask_offices.yaml` with source and date. Not there (khan governors, most provincial governors) → "not confirmed, we do not guess".
  Check the list after every reshuffle and at least every 3 months. Khmer names wait for Mak's check.
- Addresses: OpenStreetMap (Nominatim policy: at most 1 request a second for the whole app, credit, answers kept). Do not loosen. Map button = a Google Maps link.
- Wikipedia in Khmer can be old (it said Sen Sok has 4 sangkats; it has 6): for places the gazetteer comes first.
- Ask exams have FOUR files now (+ `tools/ask_places.json`). They use the SAME free questions as Mak: at most about 100 test questions a day, best just before 15:00
  Cambodia time (Google counts again at 15:00). On 26 Dec tests used up the light model before noon.

- Free models in order: 3.6 Flash, 3.8 Flash (good Khmer, few questions a day), then 3.5 Flash-Lite, then 3.1 Flash-Lite (Google will retire it one day). Each has its own daily count.
- `tools/ask_quick.json` = 12 questions for a small change; the four big files for a change of the logic.
- Mak's note under «✍️» beats "not confirmed" (governors, phone numbers); it must name the same place.

### 26 Dec 2026, 12:57 — No new spending; income first (Mak)
- Paid AI with live search for Ask: NOT YET (money goes out, no profit yet). Ask stays on the free key. Do not offer it again until there is income or free credits.
- Mak wants income ideas other than Google AdSense (Khmer is not on Google's language list; pop-up/betting ad networks do not fit our rules). Advice given in chat;
  nothing agreed yet.
- To check with Mak before 31 Dec: radar cost. 15–25 Dec: $0.50–0.75 a day. Flex answered only 17 of 93 calls on 25 Dec and 3 of 28 on the morning of 26 Dec,
  so January may cost much more than planned. Options: lower `daily_budget_usd`, fewer stories.
- Found: `brief: fallback_models: [gemini-2.5-flash]` in config.yaml is retired by Google (404) → choose a new one together with the January cost decision.

### 26 Dec 2026, 13:01 — Radar limit and income documents (Mak: "go ahead")
- From 1 January 2027 the radar may spend at most $0.65 a day (config `brief: budget_from`; until then $1). Shares: 06:47 run up to 45 %, before 18:00 up to 75 %,
  evening the rest. Test: tests/test_budget.py. If Flex keeps failing, expect about 9 stories a day instead of about 18: look at it with Mak in the first week.
- Two private Claude Docs for Mak: "MESRI service offer (Khmer and English)" and "Google startup credits: draft answers for Taprom". Prices in [brackets] are only
  suggestions. Google's page excludes consultancies, nonprofits and personal content sites, asks for a plan to seek investment, and gives credits for one year.

### 26 Dec 2026, 13:53 — Ask compared with Google (Mak's test: lost ID card, Sen Sok, police post of Kouk Khleang)
- Google startup credits: dropped by Mak ("forget it"). Focus on Ask.
- Google button «សួរដដែលលើ Google» under every real answer: opens the same question in Google, only when the reader taps. We never copy or scrape Google or Google Maps.
  Google's search connection for websites (Custom Search JSON API) takes no new customers and ends 1 Jan 2027; Gemini with live Google Search is paid only.
- Police posts: `data/police_posts_2020.json` (Open Development Cambodia, CC BY-SA 4.0, credit in COPYRIGHT). Always say "2020 number, it may have changed" and give the
  map button. Never add the personal numbers or names of single officers. 23 posts (mostly Prey Veng) could not be matched and are left out.
- Phones of halls: `ask_contacts.yaml`, one by one, with where and when they were seen. Ask Mak to call a number once before trusting it.
- Lost ID card is its own service ("id-lost"). A thank-you, a correction or a statement is conversation, never answered with a fact card; the same card is never given twice.
- Mak's conversation is now an exam: `tools/ask_talk.json` (12 questions). Use it with `ask_quick.json` after every change of the logic.
- Free web search for Ask (Exa, Tavily: free monthly allowance, no card needed): NOT built. First a test with `ask-search-probe.yml` once Mak has put a key in GitHub secrets
  (EXA_API_KEY / TAVILY_API_KEY). Build it in only if the Khmer results are good; official matters stay with checked sources.

### 26 Dec 2026, 14:31 — Tavily tested (Mak saved the key `TAVILY_API_KEY`); NOT built into Ask yet
- 18 credits of 1,000 used. Search 0.5–1.2 s, with the answer 1.2–2.7 s. Nothing was invented about names or numbers, but the light AI once gave today's date as the date of a page.
- Good: petrol price (only with "last week"; "last month" was worse), Calmette hours, governor of Siem Reap (news of Oct 2026), weather. Half: holidays 2027, governor of Tuol Kouk.
  Nothing: phone of Sen Sok hall, police post of Kouk Khleang, today's exchange rate. So our own data stays first for places and phones.
- If Mak says yes: use it only when our own data and checked answers have nothing; never for official fees/documents; no Facebook/YouTube/TikTok pages (Meta terms);
  fresh questions search the last week; show date and link, short answer only, never copy an article; keep each answer some hours; at most about 30 searches a day; tell readers on
  the Ask page that the question is sent to a search service; label "from the web, not checked by us". Tests: `ask-search-probe.yml`.

### 26 Dec 2026, 14:36 — Tavily built into Ask (Mak: "yes keep private first")
- `server/src/askweb.js`. Order: our data and checked answers → the web → the AI's own knowledge. Never for official fees/documents, small talk, writing, or private persons.
- The web is asked (1) for things that change (prices, rates, hours, weather, holidays, timetables), (2) when an office holder is "not confirmed", (3) when the AI itself asks (MODE web).
- At most 30 searches a day (`bot_settings` ask_web_<day>), one per question, pages kept 3–12 hours and deleted after a day. E-mails, links and long numbers are removed from the search words.
- No Facebook, YouTube, TikTok… pages (`WEB_NO`). Label «ពីវេប · យើងខ្ញុំមិនបានពិនិត្យទេ», links under the answer. A date is shown only when a page gives it.
- Test: `tools/ask_web.json` (12 questions, about 9 searches from the same 1,000 a month). `/api/ask/health` shows how many searches were used today.
- BEFORE Ask opens to readers: add Gemini (questions) and Tavily to docs/privacy.html, and look again at the 30 a day.
- 26 Dec 15:20: search WORDS go to Tavily, not the sentence (`webQuery`); pages with a score under 0.25 are dropped (they were about other countries). Nothing found → say so; an old figure only as "in the past, about …".
- Never mix a fee or a number of days from another case (first ID card / lost ID card). The lost-card source gives no fee: Ask says so and points to 1271.

### 26 Dec 2026, 15:18 — Governors («ចៅហ្វាយខេត្តកោះកុងឈ្មោះអ្វី?»: Google knew, Ask did not) and using Google's own information
- All 25 provincial governors and 8 of 14 khan governors are in `ask_offices.yaml` (`governors:`), each read word for word in a page of 2026, with its date and link. The answer says
  the date of that news. Deputies are never given as governors. Read again every 3 months and after a reshuffle: workflow "Free web search for Ask", which = ask_governors (range: year, or khans).
- «ចៅហ្វាយ» = «អភិបាល». For an office the web step reads the words around the office in the page itself (same price).
- Google's answers and AI Mode text are never copied into Ask. Open and allowed: a link/button to Google; the free Google search box for up to 50 chosen sites (shows Google's ads);
  the free Google map frame (needs a key). Mak decides if he wants them.
- `/api/ask/health` also makes one fixed web search (kept 12 hours) to prove that the live server can look at the web.

### 26 Dec 2026, 15:57 — Guide pages (Mak: "go ahead pls")
- `guides.yaml` → `python3 tools/build_guides.py docs` → taprom.com/guide/<name>/. Khmer first, English second, sources with date, no AI pictures.
- status: draft = editors only, hidden from Google, not linked anywhere. Only Mak's yes turns a page to `ok`. `review:` lists what he should check.
- `google: false`: the WHOLE of taprom.com is still hidden from Google (noindex since 3 Dec). Only Mak decides when that ends (he planned it around the Ministry of Information
  registration). The guides may be opened to Google alone, by `google: true`.
- Governors on the page come from `ask_offices.yaml` (one list for Ask and the page). After build_places.py run build_guides.py too.
- Birth certificate: rules of the 2023 law and 2026 prakas (late: free; after 1 year an adult witness). The older answer (2 witnesses after 30 days) was replaced in Ask too.
- Test: `python3 tools/local/check_guides.py docs`.

### 26 Dec 2026, 16:24 + 16:27 — Sharing out someone's post: the original to its own network, ONE writer's card to other networks (Mak)
- Mak: a LinkedIn post "should not be a shared card presented by Taprom, as it was posted originally from an account on LinkedIn"; a post from Facebook goes back to Facebook
  as the original; the same for every network; one unique template for sharing from one network to another. REPLACES 16 Dec 15:01 (original link everywhere) and 9 Dec 14:48 (blue words card).
- SAME network: the button of the post's own network comes first and sends the ORIGINAL link, so that network shows its own post (Facebook, LinkedIn, Telegram, X, Threads, Bluesky,
  WhatsApp). TikTok and Instagram let no website post for a reader: their button opens the original, where the reader taps Share.
- ANOTHER network, «ផ្សេងទៀត…» and «ចម្លងតំណ»: our taprom.com link with the writer's card.
- The writer's card (tools/cards.py source_page): white, a line and badge in the network's colour, «ការផុសដើមរបស់», the writer's name, the writer's own words; Taprom only as the small line
  «ចែករំលែកតាម taprom.com». Preview title: "<writer> នៅលើ <network>៖ …". No photo, no profile picture of the writer is copied (MEDIA_POLICY). No network logo is drawn.
- A name is shown only when it is sure; else «ចែករំលែកពី <network>». The reader's own words never stand under the writer's name: they go in the preview's second line with his name.
- A post that cannot be read just now keeps the card it has. After a new design: "Share cards" with shared = true.
- YouTube: its own link and picture everywhere, as before. Our stories, photo and words posts: unchanged. New: a LinkedIn button on every post. Hashtags are taken out of preview titles.
- Facebook always writes the link's website (TAPROM.COM) above the title: that is Facebook's, it cannot be changed.
- Tests: tests/test_source_card.py, tools/local/check_share_nets.py. On 26 Dec 164 of 184 live Facebook posts gave their writer's name.

### 26 Dec 2026, 22:43 — The 262 services of the khan, city and district halls (One Window Service) in Ask (Mak: "review and make further summary all those services for the Ask Taprom")
- Source: annex of Inter-ministerial Prakas No. 343 (28 April 2026, Interior + Economy and Finance), 21 pages, services 1-262. Typed in `data/owso_services_2026.txt` (Khmer and English), checked twice.
- `ask_services.yaml` groups them in 64 cards → `python3 tools/build_services.py` → `docs/ask-services.json` → `server/src/askservices.js`. Every service is in exactly one card.
- Fee, working days and validity come from the table word for word, never from the AI. Fees are MAXIMUMS: always say so. A place (Phnom Penh / city / district) or a size in the question picks the right line.
- Documents and steps are NOT in the prakas: Ask uses our prepared answer or says it does not know. Never invent a document list.
- 13 September 2023: the government paused some permits for small informal businesses. No source found that it ended or still applies → those answers carry the note "ask the hall before paying" until a hall confirms.
- Civil papers (birth, marriage, ID card, passport, driving licence) are not in this list: their own answers stay.
- A customer's question («ម៉ាស្សាមួយម៉ោងថ្លៃប៉ុន្មាន?») never gets a permit fee.
- Test without any AI: `node tools/ask_services.mjs` (90 questions). When a new prakas comes: change the text file, `checked`, and the prakas link together.

### 26 Dec 2026, 23:33–23:37 — Guide pages opened, and governors of the whole country (Mak)
- Mak said "ok" to all five guide pages: provincial-governors (25 provinces, 8 khans), lost-id-card, passport, birth-certificate, driving-licence (23:39) → `status: ok`: open for everyone with the link, still hidden from Google.
- List of governors: the WHOLE country (cities, districts, khans), governors only. NO deputies ("harder to find").
- 27 Dec: 129 of 210 found, all 14 khans. Each name was read word for word next to its office in a page of 2026, with date and link (`ask_offices.yaml`, `district_governors:`). After a
  reshuffle the newest story counts. A name whose district is not certain is left out. 81 districts are still missing: Ask says "not confirmed", never a guess.
- How: `tools/ask_districts.mjs` (workflow "Free web search for Ask", which = ask_districts). range = papers2 reads the newspapers' own archives: free, exact dates, robots.txt obeyed.
  Provincial .gov.kh sites that answer with a robot check are left alone. Then `python3 tools/build_district_governors.py` and `python3 tools/build_guides.py docs`. Again every 3 months.
- Halls: 28 are pinned from OpenStreetMap (`ask_contacts.yaml`, `pins:`); the others open a map search. No checked phone numbers of district halls yet: never invent one.
- New page taprom.com/guide/district-governors/ = draft, editors only, until Mak says ok.

### 27 Dec 2026, 00:38 — Lessons of 26 Dec (Mak: "pack up and save all rules")
- Our own data first, AI second: fees, names, addresses and phone numbers come word for word from a table or a dated page, never from the AI.
- A name counts only when the page puts it next to its office AND the district is certain (one governor was nearly put in the wrong district: always read the story's title).
- After a reshuffle, read the story of the change; the newest dated story counts. An old name is worse than "not confirmed".
- When a source cannot be proved, say it in the answer (the 2023 pause of permits; 21 or 30 days for the ID card), in simple words, and tell the reader whom to ask.
- Label a source for what it is: a copy of a law on another site is not "the official website".
- robots.txt and robot checks are obeyed: a site that says no is left alone, no way around it.
- Mak's "ok" under a picture of a draft page = that page is approved. Say plainly what was opened, so he can take it back.
- Every new kind of answer in Ask gets questions that must NOT trigger it («ម៉ាស្សាមួយម៉ោងថ្លៃប៉ុន្មាន?» is a customer, not a permit).

### 27 Dec 2026, 13:59 — Flex is tried again after a refusal; backup model (Mak: "keep Flex and comparing real runs before 31 December")
- 25–27 Dec: Google accepted 35 Flex calls and refused 13 (HTTP 503), but our rule "2 failures in a row = normal price for the rest of the run" left only 5 of 42 calls at half price.
- REPLACES that part of 25 Dec 14:45: a refused call (503/429) is asked once more after 5 seconds, then that ONE call is normal; 2 failed calls in a row = Flex rests 2 minutes, then
  is tried again. At most 15 minutes of Flex in one run stays. Settings: config `brief: flex` (retry_seconds, pause_seconds).
- Compare each run until 31 Dec with Mak: half-price share, $ per story, minutes until the stories are live. In January: $0.65 a day; Mak cannot afford more.
- Backup model is gemini-3.8-flash (2.5 Flash is retired). It is free on Ask's free key; on the radar's paid key it costs the same as 3.6 Flash ($1.50/$7.50 from 1 January) and is
  used only when 3.6 does not answer. Ask stays on the free key only, until there is a sponsor.
- Tests: tests/test_flex.py.

### 27 Dec 2026, 13:59 — District governors: in Ask only; N/A shown; four names confirmed (Mak)
- The list of governors of cities, districts and khans lives in Ask Taprom ONLY. There is NO page of its own (the draft guide page is removed). Every name shows its own dated source in the answer.
- A missing name is shown and highlighted as «N/A (មិនទាន់រកឃើញ)». Questions: «បញ្ជីអភិបាលស្រុកក្នុងខេត្ត…» (one province), «ស្រុកណាខ្លះមិនទាន់មានឈ្មោះអភិបាល?» (whole country, 81 missing).
- Confirmed by Mak, never change to another spelling: ខណ្ឌចំការមន កៀង ល័ក្ស · ស្រុកវាលវែង ធាង ឡេង · ស្រុកស្អាង ជឺ សុងហៃ · ក្រុងរុនតាឯកតេជោសែន អ៊ឹង សោភ័ណ. Google's AI gave wrong names for two of them.
- Mak will look for the missing names himself: put them in `ask_offices.yaml` (with source and date if he has them), then `python3 tools/build_district_governors.py`.

### 27 Dec 2026, 13:59 — Bayon: tab «សេវាសាធារណៈ / Public service» next to Courses (Mak)
- YouTube videos about the One Window Service, for every reader. List: `public_service.yaml` (5 groups: documents, how to apply, how to pay, what it is, inside the offices), chosen by hand;
  `python -m khmerasian bayon --public` → docs/bayon-public.json, also at every Bayon and radar run. A removed or blocked video leaves by itself.
- Never add a whole channel: one provincial office's channel is mostly old pop songs. Left out: ceremonies, speeches, songs, AI-voice copies, the same video put up again.
- Fees and documents change (new fee list 28 April 2026): every card shows the date of the video, and the note on top says to ask the hall first.
- New videos: workflow "Public service videos (reads only)" lists what YouTube has (about 2,700 of the 10,000 free units, at most once a day). Checked by titles and descriptions, not watched by Claude.
- Khmer wording by Claude, Mak to check: «សេវាសាធារណៈ», the 5 group names, the note. Check: tools/local/check_public_service.py; tests/test_bayon.py.

### 27 Dec 2026, 14:50 — Bayon: «បំណិនជីវិត / Life skills» public; «🔒 Skills» = Mak's review folder; more courses; songs and Cambodia (Mak)
- Released: all skill videos and the suggestions he had seen (config `bayon: skills_released`), in the public tab «បំណិនជីវិត / Life skills», by subject. 3 left out: 1 joke video, 2 that YouTube no longer gives.
- Everything found AFTER that waits in «🔒 Skills» (editors only) with «បង្ហាញ» / «លាក់». New videos of trusted (A) channels (Khan Academy, BBC, freeCodeCamp) go live by themselves, as before.
- Every day by itself: 5 of 22 skill searches (they take turns: repairs, cooking, sewing, farming, money, CV, AI, Canva, Chinese, Korean…), YouTube's Cambodia music chart, 2 searches about Cambodia (travel, food, culture).
- Songs and Cambodia videos ALWAYS wait for Mak. The tabs «ចម្រៀងខ្មែរ» and «អំពីកម្ពុជា» appear for readers when he has shown at least one. Not shown in 30 days = leaves the folder.
  Left out: remixes, covers, AI songs, long mixes, titles in Thai/Chinese/Vietnamese…, border, politics, war, crime, nightlife (`trend_skip`). Songs are the exception to "Bayon = knowledge", Mak's wish.
- Courses: 10 more from BBC Learning English and Khan Academy are public; 23 from teachers (mostly Khmer) wait in «🔒 Skills» (`course_review`). A course is shown or hidden as a whole.
- Spelling: «បំណិន» (UNICEF Cambodia and ARDB write it so), Mak had typed «បំនិន»: told him.
- docs/bayon-skills.json is gone; docs/bayon-life.json = videos (r = 1 waits), docs/bayon-courses.json = courses. Check: tools/local/check_skills.py; tests: test_release_review_and_trending.
- LESSON (27 Dec 15:01): never delete or rewrite a file that a robot job saves (data/, docs/*.json) while that job is RUNNING: its save would clash and the stories would be lost.
  Before such a push: look at the running jobs (radar 06:47, 14:47, 18:47 take about 15 minutes), wait for the save, then push.

### 27 Dec 2026, 15:25 — ASEAN has 11 member countries, not 10 (Mak)
- Timor-Leste joined on 26 October 2025 as the 11th member (asean.org). The summaries had said 10 in 7 stories: all corrected the same day, Khmer and English.
- config.yaml `facts:` = facts the AI may remember in an old form; the writer and the checker both get them. Add a line whenever Mak corrects such a fact.
- `brief.fix_facts()` also corrects "ASEAN is … 10 countries" by program in every run, whatever the AI wrote. History stays ("ASEAN had 10 members until 2025"). Tests: tests/test_facts.py.
- Flex: Mak is satisfied with the 14:47 run; keep it and compare until 30 Dec, then decide.

### 27 Dec 2026, 15:54 — Songs tab: «ស្តាប់ច្រើនបំផុត / Most visited», Khmer AND English songs, by listeners in Cambodia only (Mak)
- The sub-title under the tab «ចម្រៀងខ្មែរ» is «ស្តាប់ច្រើនបំផុត» / "Most visited" (Mak's words).
- Order = places in YouTube's own Cambodia chart (region KH, music, about 30 songs, mostly under a month old) over the last 7 days (`bayon: song_days`; Claude's proposal, Mak decides: 30 = by month).
  The view numbers on the cards are the whole world's: never used for the order, never called "views in Cambodia".
- Songs with an English title are taken when they are in the Cambodia chart. World hits that are not in that chart are not added.
- New songs still wait in «🔒 Skills». A song without a place in the chart for 30 days leaves the tab.

### 27 Dec 2026, 17:57 — Ask knows what Taprom is and what it is itself (Mak)
- Mak: Taprom is "a new Khmer social media for compiling all sources that's scattered all around other social media". The assistant says so, WITHOUT "all": «បណ្តាញសង្គមខ្មែរថ្មី ដែលប្រមូលព័ត៌មាន
  ចំណេះដឹង និងការផុសមានប្រយោជន៍ ពីប្រភពជាច្រើន មកដាក់នៅកន្លែងតែមួយ». Never "everything", "best", "biggest"; Facebook is not read by itself. The assistant is one PART of Taprom, never "Taprom is an AI".
- The facts are in `server/src/askabout.js` (at most 1,900 letters). CHANGE THEM when the site changes (app stores, price, sign-in, new sections, Phsar Thmei when it opens). Shown as a checked source, used only for such questions.
- Other questions get exactly the same instructions as before (compared by program). Exam: `tools/ask_about.json` (15 questions, free = yes) + `tools/ask_quick.json`. READ the answers too: 15/15 had hidden a wrong king and Thai letters.
- Ta Prohm the temple is something else and has its own source (Jayavarman VII).

### 27 Dec 2026, 20:32 — Songs tab name, everything open, About page, e-mail (Mak)
- The tab is «ចម្រៀង» / "Songs" (was «ចម្រៀងខ្មែរ»). Songs still come only from YouTube's Cambodia chart.
- No «មើលបន្ថែម» in the Bayon tabs: every video of a tab is open at once (pictures load while scrolling).
- About page: Taprom = "a new Khmer social media site", same facts as `server/src/askabout.js`. Change BOTH together. Never "all sources", never "the" social network.
- hello@taprom.com is the contact (works since 27 Dec 21:37: Cloudflare Email Routing, Mak received the test). It is on About, Privacy, Policy and in Ask, instead of GitHub issues. It only receives; "Domain check" prints EMAIL mx (route1–3.mx.cloudflare.net). The "catch-all" rule stays off. Mak's private address never goes in the repository or a log.

### 27 Dec 2026, 23:20 — What Ask is for (Mak agreed)
- We do not compete with Google. Ask = the reliable guide to PUBLIC SERVICES in Cambodia in simple Khmer: «ដឹងថាត្រូវទៅណា យកអ្វីទៅ និងអស់ប៉ុន្មាន». Its strength is the editor's check. Ask stays private until the first 10 pages are checked by Mak.
- No forecasts of prices or the economy (`server/src/askfocus.js`): it says so, shows Taprom news whose TITLE is on the subject, and the Google button.
- Official short numbers (117, 118, 119, 1298…) come from the telecom regulator's list, never from the AI.
- Never boast; Google is better for general questions, say so. The editor's name only when asked, always "Mak".
- Khmer answers: no "as reported" in English, no "[1], [1]", no lines that only say "the source does not say"; labels (fee, documents…) only for how-to questions. Exam: `tools/ask_focus.json`.
- Contact numbers (Mak wants communes, authorities, hospitals, police, media, NGOs): OFFICE numbers only, each with source and date; no personal mobile of a chief, journalist or officer. Findings of 27 Dec: `tools/contacts_probe.py` and HANDOVER.

### 28 Dec 2026, 13:57 — Hospitals and health centres in Ask (Mak)
- 1,286 PUBLIC places (9 national hospitals, 108 other hospitals, 1,169 health centres) in `docs/ask-health.json`; built by `tools/build_health.py` from `data/health_2019.json` (NSSF list 2019) and `data/health_points_2010.json` (Ministry of Health), both Open Development Cambodia. `server/src/askhealth.js` answers without the AI.
- Numbers: only ambulance lines, with the year 2019 shown, and always 119. A number marked as a director's or a deputy's is dropped BEFORE saving. Private clinics are left out.
- Commune names are matched by sound; a weak match (under 77%) is not used: the list's own address is shown.
- Newer source: nssf.gov.kh «មូលដ្ឋានសុខាភិបាលដៃគូ» has 25 provincial lists but refuses our robots; we do not go around that. Mak can download them in his browser.
- Communes: Mak will confirm later whether to invite them (do not write to any hall before that).

### 28 Dec 2026, 14:50 — The first 10 pages checked by Mak
- `ok: 2026-12-28` on an answer in `ask_answers.yaml` = Mak checked it → green label for everybody. Never add `ok` without his word. 11 answers now (page 7 became two: `vehicle` and `vehicle-transfer`).
- Page 10 (criminal record): the text pasted from the web gave 250,000 / 500,000 riel for everybody; service.gov.kh (101127, 101128, 101129) says that is for FOREIGNERS. Cambodians 30,000 / 60,000; students 10,000 / 20,000.
- Left out because no office page confirms them: 014 511 111, cr.info@moj.gov.kh, and 011 853 733 / 023 724 015 (the department of road works, not of vehicles).
- mpwt.gov.kh, moj.gov.kh and service.gov.kh refuse our robots; read as shown by web search on 28 Dec. Not known: fee to transfer a motorbike (answer: 1275).

### 28 Dec 2026, 16:05 — NSSF partner places (Mak: "ok" to both)
- 5 public places and 17 private clinics of Phnom Penh from NSSF's own page (saved by Mak: `data/nssf/12.json`). Private ones are labelled «គ្លីនិកឯកជន ដៃគូ ប.ស.ស.» and shown ONLY when asked for private or partner clinics or by name; always "not complete, not a recommendation, ask 1286".
- The page itself is faulty (moves by 1 place at each scroll): do not ask Mak to save other provinces. The full list must come from NSSF (Mak has the Khmer message).

### 28 Dec 2026, 17:19 — Cambodia Publications: 72 more, 192 in all (Mak: "compile more publications")
- Added to balance the World Bank (72 of the first 120): CDRI working papers, IMF, ADB, ILO, WHO, OECD, IFPRI, WorldFish and journals. All 8 topics grew; government 5 → 12, history and culture 5 → 14.
- Tool: `tools/pub_harvest2.py` (workflow "Facebook box probe", video = pub-harvest2) reads only open catalogues; `pub-links` with words = a date checks only entries added since then.
- Left out: party politics, narrow laboratory work, and papers whose abstract says too little for an honest summary. All 72 are `from: "abstract"`; every number is the same in Khmer and English (checked by program).
- FAO's catalogue (403) and ministry sites refuse robots: not gone around.

### 28 Dec 2026, 21:52 — yellow search, song ranks, Courses before Life skills
- EVERY search paints the found words yellow: `docs/hl.js` (`HL.watch(box, words)`), used by the site, Members, Cambodia Publications and Phsar's manage list. A new page with a search must use it too. A Khmer syllable is never cut; other sites' players (Facebook, YouTube, Telegram) cannot be painted.
- Songs: order = YouTube's song chart for Cambodia (last 7 days, a new chart each day), shown as #1–#24. The views under a card are worldwide and all-time: never use them for the order. YouTube does not publish plays by country, so do not call it "plays by Cambodians". `song_days` = the days really collected (7 from 2 January).
- A video that is in a course readers can see is NOT in Life skills (field `c` in bayon-life.json). A course still waiting for «បង្ហាញ» or hidden does not count.
- Publications wait for Mak 10 at a time: page "Cambodia Publications: 10 to check" (https://claude.ai/artifact/AeK6satwYhcnKSkckM9pij). Copy his corrections to publications.json; never mark one as checked without his OK.

### 28 Dec 2026, 22:20 — first 10 publications checked by Mak
- "From 1 to 10 checked done": `ok: "2026-12-28"` on those 10 in publications.json (the card then says «ពិនិត្យដោយនិពន្ធនាយក»). His page held no changed word, so the Khmer stayed as it was. Never add `ok` to an entry without his word. 182 still wait, less those he marked on the cards.

### 28 Dec 2026, 22:43 — the app must never depend on a second script file to open (Mak: "the mobile app is broken")
- docs/hl.js was loaded as its own file; when a phone did not get it, the page stayed blank ("HL is not defined"). It is now INSIDE the pages (tests/test_hl.py). A new feature may be missing, but may never stop the app from opening.
- After a change to the app page: also run "Facebook box probe" with video = phone-live (iPhone and Android engines, live site).
- Likely way it stuck on a phone: the site answers a missing .js file with the home page (status 200) and lets browsers keep it 4 hours, so a reinstall does not help. Tested: with every own .js file blocked, the app still opens.

### 28 Dec 2026, 23:15 — a refused summary loses only the wrong detail (Mak: "ok good please do it and test it for tomorrow")
- After two refusals: the AI may only DELETE (a sentence, or one run of words in a sentence); the program refuses any added, changed or moved word, a different number of Khmer and English sentences, and a cut that takes out "not / may / about / suspected…". Then the WHOLE check again (code + AI), once. Still 3 to 5 sentences with the background sentence (config `brief: trim`). Switch off: `enabled: false`.
- Trial on 26 real refused stories (workflow "Flex test", what = trim): 10 were refused twice again, 5 of those were saved, all with 3+ sentences. Read by Claude: 4 clean; 1 (aviation) kept a phrase the headlines do not say ("to support growing flight activity") that the AI check let through.
- In the report: «✅ … (wrong detail cut out, checked again)». Cost: about 1 cent per refused story in the normal mode, half with Flex; inside the daily limit.

### Lessons of 28 Dec 2026
- "The live check passed" was not enough: the check ran on a good connection in one browser. After every change to the app page, test the live site in iPhone and Android engines, and with an extra file missing.
- A pass by the AI checker is not proof: read the published summaries (one of five cut summaries still had a phrase the headlines do not say; "1 million families" against "1 million people").
- Count a trial from its log before writing the table (28 Dec: 25 stories were tested, not 26).
- When Mak says "checked", read his page first; if nothing was changed or saved there, tell him so.

### 29 Dec 2026, 13:25 — About 10 stories a day from January; news from far away is not Cambodian (Mak)
- From 1 January 2027: 4 new stories in the morning run, 4 in the afternoon, 2 in the evening (config `brief: publish_from`), "10 stories a day in Jan, not 18, to save more". The run stops paying as soon as it has
  that many checked summaries; the regions take turns (40/40/20), urgent single-source news first. The $0.65 daily limit stays above it. Until 31 December nothing changes. Replaces "8 + 8 + 5" of 7 Dec from that date.
- A story in Khmer that names no country of ours was counted as Cambodian (TVK's story on Sudan took a Cambodian place). Now a headline that names a far-away place (config `regions: world_words`) counts as world news.
  China, Korea, Japan, the US are not in that list: Cambodian stories name their people and markets. Tests: tests/test_january.py.
- Story 20e0b99d09 (Sudan) corrected with Mak's yes: "1 million people", not "families".

### 29 Dec 2026, 15:30 — 9 more Ask answers checked by Mak; traffic fines from the official leaflet
- Checked (`ok: 2026-12-29`): labour, salary-tax, employer, business-duties, business-licence, patent-tax, tax, construction, visa. With his changes: full salary-tax steps, tax relief for a spouse and children, two years without patent
  tax for those who register by their own choice (2024–2026, press), and the fee of a 3-month E extension. NOT added, his decision: the new NSSF fines; "medium and large must file online" (it is not mandatory).
- Traffic fines: rewritten from the leaflet of the National Road Safety Committee that Mak sent (Sub-decree 39 of 17 March 2020). The press range "60,000 to 800,000 for motorbikes" was wrong and is gone. The link goes to the Embassy of
  Japan's translation of the same sub-decree. It stays a draft until Mak has read the new text. No official fee list seen for visa extensions: always say so.
- When the light AI copies a date wrongly («១ មីនា» for «១៧ មីនា»), write it as «ថ្ងៃទី១៧ ខែមីនា ឆ្នាំ២០២០» in the answer. READ the exam answers: the exam said "ok" with the wrong date in it.
- A government site that is down keeps its own saved page even when one of our answers has the same address (tests/test_asklib.py).
- Exam: `tools/ask_pages20.json` (17) and `tools/ask_fines.json` (6).

### 29 Dec 2026, 16:44 — the second 10 publications checked by Mak
- `ok: "2026-12-29"` on them: 20 of 192 are checked. His Khmer: a survey is «ការអង្កេតនេះ», a guide «អត្ថបទនេះ», never «វា»; «ប៉ាន់ប្រមាណថា»; resilient = «ធន់ម៉ាំ»; generative AI = «បញ្ញាសប្បនិម្មិត (AI)». Use these words in new summaries.

### 29 Dec 2026, 17:39 and 17:56 — traffic fines checked by Mak; 125 cc
- Mak approved the new text of `traffic-fine` → `ok: 2026-12-29`. 21 Ask answers are checked.
- 125 cc or less: no driving licence needed; over 125 cc: must have one (Mak confirmed at 17:56; Ministry of Public Works in cen.com.kh, 2020; traffic law, Article 8 new). In the answers `traffic-fine` and `licence`. Test: tools/ask_125.json.
- When Mak's answer and the sources disagree: do not publish it, show him the sources, let him decide.

### 29 Dec 2026, 20:21 — Publications: the editor can correct the Khmer title (Mak)
- «កែសម្រួល» on a card now has «ចំណងជើងខ្មែរ» above the two summaries (table `pub_titles`; Ask uses his title too). Emptied = our title again. The original title cannot be edited: citations and search need the real one.
- Two ideas of Mak, "Share me first" — NOTHING is built before he decides: (1) calls for projects, grants, seed funding; (2) job announcements for low and high skills. Claude's advice of 29 Dec is in the chat: one page «ឱកាស / Opportunities»,
  calls first, jobs only from named safe sources and with links; never automatic from Telegram or Facebook groups (scam recruiters use them).

## 29 Dec 2026, 20:46 — «ឱកាស / Opportunities» (Mak: "create 3 items in Opportunities … put in private mode first")
- One page `/opportunities/`, PRIVATE (editors only), three tabs: «មូលនិធិ និងគម្រោង», «អាហាររូបករណ៍», «ការងារ». Public only when Mak says so.
- List only calls with a real source: closing date (or a clear "open all year" / "not stated" / "not open yet"), who can apply, amount, official link.
  `closes` carries the time zone: a closed call disappears by itself. Never pad the list with closed or unconfirmed calls.
- `seen: page` = the official page was opened and compared; `seen: listing` = not opened yet, and the card says so. Never write `page` without opening it.
- A detail that cannot be traced to a source is cut, never written from memory.
- Jobs: links to trusted places and the fake-job guide only. No jobs abroad for now; nothing from Telegram or Facebook groups; no claim of "all jobs".
- Main page: a small box with the 3 calls closing first (editors only while private). Never in the news feed.
- Later, only if Mak asks: employers post jobs from their own approved Page.

### 29 Dec 2026, 21:29 — Opportunities is PUBLIC (Mak: "let's go the Opportunities public now. For new trending, please keep in private box until I check first prior public")
- The page, the menu link and the main-page box are for everyone. `noindex` stays: all of taprom.com is hidden from Google until Mak says so.
- A NEW call is added WITHOUT `public`: it waits in the private box at the top («🔒 ថ្មី · រង់ចាំអ្នកពិនិត្យ»), for editors only, until Mak taps «ផ្សាយជាសាធារណៈ».
  Never add `public: true` to a new entry (a test stops it). Editing a waiting call does not publish it. What he hides stays hidden for readers.
- `/opportunities.json` can be read by its address, so nothing secret goes in it. `/api/opps` gives readers only approved and hidden marks.
- 30 Dec (Mak, in chat, after checking the official pages): "publish now" for Riverpreneur and the JDS doctoral call. Only these two got `public`, and the test names them. Every other new call still waits.
- 31 Dec (Mak, in chat, with screenshots of the official pages): "move on live now" for MODRA cohort 3 and "ok to post" for e-ASIA Agriculture. Only these two got `public`. e-ASIA closes on the card on 1 March (first application to MISTI, required), not 31 March.
- 31 Dec (Mak: "ok"): the daily search sends him one phone notification when a good call is only missing its closing date on the official page, once per call; he opens the page and sends a screenshot. How: `OPPORTUNITIES-DAILY.md`, Finish.
- 30 Dec (Mak): whenever a call does not name Cambodia, its card says so and tells readers to ask the organisers before applying. The exact words are in `OPPORTUNITIES-DAILY.md`.
- 30 Dec (Mak: "move it to the main page as it is almost closed"): the main-page box shows the 4 calls closing first (it was 3), so The Earth Prize is seen next to Learning Planet.
- 30 Dec (Mak: "once the deadline past the post shall be hide too. No need to save on the database"; he agreed to the plan): a call hides itself at its closing time; the next daily run
  deletes its text and keeps one short line in `data/opportunities_seen.json`. Never reuse an old `id`: his «publish» mark stays on it. An old shared link says the call has closed.
- 29 Dec 21:47 (Mak): Reverse Innovation closed on 30 June 2026: removed. A call whose page does not clearly say «open now» with a date is not listed, not even with a warning.
- FID: projects in Cambodia can apply (low- and middle-income countries; organisations, not individuals).
- 29 Dec 21:47 (Mak: "please set daily to find more sources"): a daily scheduled search, instructions in `OPPORTUNITIES-DAILY.md`. Everything it finds waits in his private box.

### 29 Dec 2026, 22:01 — Menu (Mak)
- «ឱកាស / Opportunities» stands right under «បណ្ណាល័យបាយ័ន» in the computer menu; on a phone it is first under «ច្រើនទៀត» (Bayon is in the bottom bar).
- Repost needs sign-in (5 Dec). Found 29 Dec: after signing out, old reposts still looked green («reposted») on that device. Fixed: green only while signed in.
- Waiting for Mak's yes (his question, 22:01): which buttons need sign-in, and showing the names of people who liked or reposted. Nothing changed yet.
- Publish only when the checks passed: run them first, read the result, then push in a separate step (29 Dec: a push went out in the same command as a failing test).

### 29 Dec 2026, 22:30 — names of people who liked or reposted (Mak: "go ahead for public with your suggestions")
- Sign-in: Discuss and Repost need it. Like, Save and Share stay open to everyone.
- A line under the buttons: «សុខា, ដារ៉ា និង N នាក់ទៀត»; a tap opens the list (tabs Like / Repost). Names of Share are NEVER shown (sharing is often private; we cannot know it).
- A like has a name only when it came from the app with the notice (`named: true`, table `like_names`). Older likes and guests are only counted. Never give them names later.
- A signed-in reader is told once, at the first such like. Taking the like back removes the name; deleting the account removes all. Nothing for posts that are not public, nor banned people.
- The line stands BELOW the buttons, so they do not move; a background refresh never adds a line. Not on Bayon videos.
- Opportunities: `scrollbar-gutter: stable`, so the page does not move between tabs on Windows.

## 30 Dec 2026, 14:28 — links, websites, documents, a person's Facebook post (Mak)
- EVERY web address in a post, comment, profile, Page text or message can be tapped (`linksHTML`): https://…, www.…, taprom.com, moc.gov.kh/…, DOI numbers. Other sites open in a
  new tab, taprom.com in the same one. A new place that shows people's words must use `linkify` or `postText`, never only `esc`.
- A post may be ONLY a link. An address in the text becomes the post's link by itself; its card shows in the post window before posting (✕ = no card).
- Website or document link → a card with the page's OWN title, text, picture (`server/src/linkcard.js`, table `link_cards`, kept 30 days). Nothing is copied: the picture stays on the owner's
  server. PDF, Word, Excel…: kind and file name. A site that refuses robots (Phnom Penh Post, Khmer Times, ADB files) shows only its address or file name: normal, never go around it.
- Documents are shared by LINK, never uploaded: copyright, viruses, storage. (Mak asked how; an upload for our own papers can come later, only for checked Pages.)
- Website links of ordinary readers still wait for Mak's check (13 Dec rule unchanged): a nice card must not help scam sites.
- The server opens only public web addresses (no IP numbers, private names, ports, passwords), also after a redirect; strangers cannot use it.
- Facebook: to show a person's words with the video they shared, use the link of THAT PERSON'S post, not of the video. The tip in the post window says so (it used to advise the video's link).
  Public posts of persons show whole (seen 30 Dec on Mak's own post). A post that shares another person's video is not proven yet: check the first one.
- Checks: tools/local/check_links.py, server/test/link.test.mjs; live: "Facebook box probe", video = fb-person, words = addresses.

### 30 Dec 2026, 15:27 — uploading files (Mak: "personal account could not upload files, exceptional uploading as page account")
- PERSONAL accounts never upload documents (PDF, Word, Excel, ZIP…): they paste a link. Photos and videos as before.
- Only a PAGE that Mak has checked may upload documents (built 15:47, private: see below). The server looks inside every photo and video too (`looksLike`).
- Proposed safeguards for Pages, waiting for Mak's yes: PDF only; 10 MB; 5 a day per Page; "we own this or have permission" ticked each time; Mak allows each Page by hand; its first 3 files wait
  for his check; "Report" takes a file down until checked; PDFs with scripts or hidden files refused; opened in a new tab as a file, never as a page of taprom.com.

### 30 Dec 2026, 15:47 — PDF documents of Pages: BUILT, PRIVATE (Mak: "build as your recommendation in private mode first")
- Way of a file: post window as a Page → rights box ticked → stored CLOSED → job "Document check" (`tools/doc_check.py`: ClamAV virus scanner + PDF rules) → the editor for the first 3 files of a
  Page → public. Nobody can open or approve a file before the check says it is clean. If the scanner fails, files keep waiting (never approved).
- Refused: viruses, scripts, hidden files, program starts, media, active forms, passwords and locks, unreadable files, more than 500 pages. A refused file is deleted.
- 10 MB, 5 a day per Page. Mak allows each Page: Review desk → «សំណើទំព័រ» → «អនុញ្ញាតឯកសារ PDF». Personal accounts: never (403).
- One report by a signed-in reader closes a document until Mak has looked; after that the usual number of reports counts.
- PRIVATE now (meta `docs_live` = 0): only the editor has the button; «approve» publishes nothing. To open for all, ONLY when Mak says so: POST /api/mod/docs {"live": true} as editor, take 🔒 and
  `ME.editor&&` out of the button in docs/index.html, and add documents to the terms and privacy pages first.
- Checks: tools/local/check_docs.py, server test "30 Dec 15:47", `python3 tools/doc_check.py --rules`.
- 30 Dec 16:10 (Mak: "please do so"): Terms and Privacy pages now have the rules for documents, in Khmer and English, marked «កំពុងសាកល្បង / in testing». Take those words out when documents open.
  They promise: closed at the first report; refused files deleted at once; never posted = deleted after about 1 day; post deleted = file gone within about 1 hour; scanned on a GitHub server. Keep the code true to this.
- A paid job is not a funding call. Jobs abroad, or jobs open only to people living in another country, are never listed in Opportunities (Mak's example 30 Dec: a reporter's job in the U.S.).

### 30 Dec 2026, 16:34 — messages stay longer; PDF window explains itself (Mak: his 2 test PDFs "could not work", messages "too fast")
- Messages (toast) stay 4 to 14 seconds, by length; a tap closes, a finger or mouse keeps them. Never shorter. The same on Phsar, Opportunities and Publications.
- What stops a reader from posting (wrong file, missing tick, refused) stays WRITTEN in the window, not only in a passing message.
- Cause of his failed test: no Page was allowed, so the PDF button was hidden and nothing said why. A feature that needs a step first must show the button and ask for that step there.
  Now: a PDF chosen with either button asks «which Page?» and the editor allows the Page with one tap. Live states: workflow "Posts check" (DOCSTATE, DOCFILE, PAGEROLE).

### 30 Dec 2026, 17:00 — documents: Mak's live test worked; the review desk explains itself (Mak: "I could do nothing until it finish")
- Proven live: normal PDF passed, password PDF refused (30 Dec, 16:48 and 16:53).
- The desk says each state in Khmer / English, shows only buttons that work now (while checking: «ដកចេញ» only; private: «បើកអានឯកសារ», no «អនុម័ត»), and refreshes every 15 s while a check runs.
- A file under check is never opened, not even by Mak: that is the protection.
- Removing a document that was refused, or the editor's own test, is no warning for the Page. An editor's account cannot be banned from the review desk.
- The job's self-test on every run: all PDF rules + the virus scanner twice (clean file, test virus). The full one: `doc_check.py --selftest`.

### 30 Dec 2026, 23:27 — YouTube news channels in the afternoon run (Mak: "if it would not add any Gemini cost, please go ahead")
- At 14:48 YouTube's public feeds answered 503 for 6 to 9 of our 9 news channels (27, 28, 29, 30 Dec); morning and evening runs were fine.
- Now: a feed that fails is read from YouTube's official API at once (free, the key Bayon already uses). Only if that fails too: one more try after 3 minutes (config `radar: youtube_retry_seconds`, default 180), for all channels together. A normal run never waits.
- No Gemini call is made for this. More headlines can still mean other stories are chosen; the daily limit and the number of stories a run stay the same.
- Tests: tests/test_youtube_retry.py. Live comparison of both ways: workflow "Watch check (read only)" with news = true (30 Dec: same videos and titles for all 9).
- Flex comparison of 30 Dec, 15:30 (in Mak's old chat): 51 % of calls at half price since 27 Dec (15 % before), $0.032 a story, runs 20 minutes instead of 12. January: about $0.063 a story, 10 a day = $0.63; without Flex $0.089. Claude's advice: keep Flex and the cut step. Both stay on.

### 31 Dec 2026, 14:48 — New Year 2027 scene on Home (Mak: "live this evening around 7PM… or if possible live now it is even better")
- `docs/newyear.js`: compass, countdown to midnight in Phnom Penh, then «សួស្តីឆ្នាំសកល ២០២៧»; three icons: fireworks, wish lantern, lotus. On top of «សម្រាប់អ្នក» until the end of 3 January 2027, then it goes away by itself. ✕ closes it for good on that device.
- Drawn in code, no pictures, no sound, nothing sent. Only this scene: the gold 2027 on the logo and the burst on Like were offered, not asked for. Khmer New Year (April) gets its own design.
- Test: `tools/local/check_newyear.py`. After 3 January the code (`nyHTML`, `nyMount`, `nyClose`, `newyear.js`) can be removed.
- Lesson: a block kept through redraws (`KEEPSEL`) must sit INSIDE another element; a direct child of the column is thrown away with the old page.
- The install message waits up to 20 s while the scene is on screen of a small phone (it covered the three icons); it still comes at every visit (`docs/install.js`, NYW). `tools/phone_live.py` taps the icons on the live site.

### 31 Dec 2026, 16:40 — the Desk: the site kept by people, without code (Mak: "build up Backend… friendlier for non-tech people")
- Page `docs/desk/` (taprom.com/desk/, PRIVATE 🔒, menu «ការិយាល័យ / Desk» for editors). Server `server/src/desk.js`; tables desk_items, desk_drafts, desk_log, desk_people. First content: Opportunities.
- **Owner** = editors (EDITOR_TG_IDS): publish, hide, undo, name helpers. **Helper** (added by @username in «អ្នកជួយ», at most 10): writes drafts and sends; can never publish, hide or enter Moderation. Mak's
  rule "nothing public without his word" stays: only his tap publishes. Never add a helper without Mak.
- What a person wrote wins over the robots' file, field by field (only changed fields are kept, so the daily search still corrects the rest). Robots never write to the Desk.
- Every change is in the history with the state before it; undo goes step by step, the newest first. Changes made on the Opportunities page itself are in the same history.
- Plain words on the page: no "database", "API", "JSON". Every error says what to do.
- New content = one entry in KINDS (server) + one form (page). Proposed order, waits for Mak: 2. phone numbers, offices and the five guide pages; 3. answers of Ask Taprom (exams first, rule of 25 Dec 22:59); 4. Watch tonight and Bayon.
- Chosen over a ready-made CMS (WordPress, Directus…): stays on the free plan, one sign-in, the robots and the site keep working as they are.
- Tests: server test "31 Dec: the Desk…", `tools/local/check_desk.py`. Run check_opportunities.py on a clean database (the server tests leave entries in it).

### 31 Dec 2026, 17:44 — Security first (Mak: "I could not log in Desk… make sure data and system security… for hacker")
- **Division of work (Mak):** people update ALL content by hand through the Desk, never through code; Claude is the engineer for the system, the technology and its security.
- He could not sign in: the Desk only said "sign in on the main page". Now it leads to Telegram itself and comes back, says which account is signed in and offers another one. It works at taprom.com only (other addresses are sent there).
- **Second lock of the Desk:** a 6-digit code to the person's own Telegram (10 minutes, 5 tries, 45 s between codes, 6 an hour); open 12 hours in that browser. Cookie HttpOnly + Secure + SameSite=Strict, path /api/desk;
  writing only from https://taprom.com. Never weaken it without Mak's word. No script of another company in docs/desk/ (own file desk.js, CSP in docs/_headers).
- Sign-ins are kept in the database only as fingerprints (SHA-256); a Telegram answer is good for 15 minutes (was a day).
- docs/_headers: only Telegram may show our pages in a frame (its web version needs it for Phsar's order form); https always; no camera, microphone, payment.
- tests/test_security.py keeps these rules and looks for keys in the files. Checked 31 Dec: no key was ever in the repository's history.
- Known and told to Mak: Moderation still opens with the ordinary editor sign-in (no code); the accounts of Telegram, GitHub, Cloudflare and Namecheap need two-step verification, which only he can turn on.
- Lesson: never run a check that mixes several databases' leftovers: fresh database → server tests → browser checks. Compare with the version before the change from the SAME state.

### 1 Jan 2027, 16:06 — "why no update recent news stories today": the prepaid Gemini credit was used up
- From 31 Dec 15:24 Google answered HTTP 402 to every AI call. The radar ran on time, but without a checked summary no story is published (rule). The runs were "success" and the message only said "nothing new passed the rules": Mak had to find it himself.
- Now: 401/402/403 from Google = 🔴 in the first line of his Telegram message with the link to pay, the run stops asking, `blocked` in docs/ai-usage.json, and a red note on the Desk. The Desk shows the age of the newest STORY, not of the last run.
- Only Mak can pay (AI Studio → Billing; auto-reload is his choice). After he pays the next run publishes by itself; a run can be started by hand with the workflow "Talking points radar".
- Lesson: "the job succeeded" is not "readers got something". Check what came out.

### 1 Jan 2027, 16:15 — the paid Gemini is PAUSED (Mak: "I want to pause it because there many things to cover spending… can any ways be for free")
- The radar uses only the free key (`secrets.GEMINI_FREE_KEY` in radar.yml, `brief: free` in config.yaml). Never give it the paid key again without Mak's word. Cost $0.
- A light model writes, the other light one checks, a good model must approve; without that yes nothing is published (quality stays a must). Up to about 10 stories a day; some days fewer, because free Google is often busy.
- Ask shares the same free key and its good models; it falls back to the light ones.
- Lessons of this day: stopping a run loses what it had finished and used; measure the free number first; "PerDay" of several models runs out together.

### 1 Jan 2027, 17:45 — paid Gemini paused until Mak says "yes, we go paid again"; Claude writes the summaries once a day
- His words: "pause the plan for paid plan for gemini until I say yes, we go paid again… summery once a day from today onward."
- Every day at 07:46 (Cambodia) a scheduled task of Claude writes 4 to 8 stories: NEWS-DAILY.md. Same bar as always (outlets, no repeats, no sport/politics…), same code check; Claude reads the articles themselves, not only headlines.
- Written summaries wait in data/hand_briefs.json; `radar.yml` with `hand=true` publishes them (photo, share card, site) without a new search. The normal radar runs and the free Google stories go on as extras.
- No AI bill. It uses part of Mak's Claude plan.
- Lesson: the waiting list had a Maybank story that was already on the site twice under other words. Read the "ALREADY ON THE SITE" list for every choice.

### 1 Jan 2027, 18:21 — summaries by Claude TWICE a day: 07:46 and 16:46 (replaces "once a day" above)
- Mak: "Ok 2 times as recommendations, however, the schedule shall be 07:46 and 4:46PM." About 5 stories each time, about 10 a day.
- One scheduled task runs at both times. If his Claude plan's limit runs out too fast, go back to one on his word.

### 1 Jan 2027, 18:40 — the most listened songs: a news-style summary and a player in the left bar (Mak)
- Mak ordered a summary of the song chart with VannDa's new song. It has no news outlets behind it and is about a singer: an exception on HIS word only (`own` in data/hand_briefs.json). The rules "2+ outlets" and "no celebrities" stay for all other stories; Claude never uses `own` by itself.
- Say "YouTube's popular music chart for Cambodia" and give the time of the numbers; views are worldwide. Never "most listened by Cambodians: N times". No lyrics, ever.
- #28 on the Songs tab was the place over 6 days; the day's own chart had the song at #10, then #9. Fresh numbers: workflow "Song chart now (read only)".
- **Player in the left bar** (`#mus` in docs/index.html, data docs/songs.json, written with Bayon's files at each radar run; a new chart once a day): same songs, order and numbers as Bayon › «ចម្រៀង»; what Mak hides there leaves the player too.
  Nothing plays before ▶. «ចាក់បន្ត / Non-stop» is on at first, each reader can switch it off; after the last song it starts again. It goes on while the reader moves inside the app; another video pauses it.
  It is YouTube's own player, always visible and at least 200×200 px (YouTube's terms; never hide the picture or play only the sound). So: computers from 980 px wide, not on phones. Test: tools/local/check_songs.py.
- (Answered 21:40, see below.)

### 1 Jan 2027, 21:40 — songs: the summary and the page say the same number (Mak)
- He saw #9 in the summary and #28 on the page for the same song: the page counted places over 7 days, and only among the songs it shows. **Now the number on the page, in the player and in a story = the song's real place on YouTube's Cambodia chart of today.** `song_days` is used only for songs that left the chart («ពេញនិយមនៅថ្ងៃមុនៗ», without a number).
- The chart is read again at every radar run (1 unit); the page says the time it was read. Numbers can be missing: covers and foreign songs are not shown; the note says so.
- A story's number belongs to its hour and grows old. So every song story names the time and has the button «🎵 ស្តាប់ចម្រៀងពេញនិយមថ្ងៃនេះ» (field `song`), which opens the song page (taprom.com/#songs) and shows the place NOW.
- «▶ ចាក់ទាំងអស់ / Play all» on the song page: on phones and tablets a small player above the bottom buttons (picture always in sight, 200 px, YouTube's terms), on computers the left bar.
- One song summary a week, Friday 17:36: SONGS-WEEKLY.md. (The three open questions of 18:40 are answered.)

### 1 Jan 2027, 22:25 — the song page names the songs that are missing (Mak)
- Not "covers and foreign songs" in general: the note lists them, «ដូចជា បទចម្រៀង #១ …, #៦ …», and changes by itself with each chart (`chart_out`). A song that Mak hid or has not checked yet is listed too. A title with a border/war/gambling word: number only.

### 1 Jan 2027, 22:35 — covers belong to the top 30 (Mak)
- Approved by name and shown: #1 កម្មខ្ញុំមែនទេ, #6 រាត្រីនៅឡុងប៊ិច, #26 បេះដូងគ្មានអ្វីជំនួសអូន, #30 យប់អើយយប់ (config `chart_show`; his «លាក់» still hides them). Other covers, Khmer songs with a foreign melody and songs new on the chart go to his review list at every run. Foreign songs, remixes, AI songs: not in (#17 stays out until he says otherwise).
- An open page reads a new chart by itself (`sgFresh`). Lesson: a page that needs new data is published AFTER or together with the data, never before it.

### 1 Jan 2027, 22:42 — an open page never refreshes itself (Mak); replaces the automatic switches of 16 and 18 Dec
- His computer stopped the song when a new version came. Cause: every device checks by itself and switched after 15 s without touch, on focus and on changing page; the song did not count as "in use". Not the phone's press.
- **Now a new version is taken in only on the device where someone presses «🔄 មានកំណែថ្មី…»** (or pulls down / taps Home again there, and not while music or a video plays). ✕ hides the message until the next visit. A page that is just being OPENED still takes the newest at once (first 8 s, nothing playing).
- New stories, counts and the song chart still come in without a refresh. Test: tools/local/check_update.py.
- Publish code in few steps: every change of index.html shows the message to all open readers.

### 2 Jan 2027, 01:11 — the Share kit: opportunities are shared BY HAND (Mak)
- He wants posts by hand, not automatic. docs/kit/ (taprom.com/kit/, editors only, PRIVATE): for each public opportunity a picture (post and Story size), Khmer words for Facebook Page, groups, Telegram, TikTok and other page owners, the first comment with the link, «posted» marks, and clicks by channel. It never posts anything. Opened from the editor's buttons on Opportunities.
- Link of one opportunity: taprom.com/s/opp-…?f=fb|gr|tg|tt|pt (server/src/kit.js): its own preview; only numbers are counted (day, channel), robots not; waiting, hidden and closed calls tell nothing.
- Dates in pictures, words and previews = day AND hour in Cambodia, both from `closes` (not `deadline`: Global UGRAD closes 11 Jan in the US = 12 Jan 11:59 here).
- Words: no "tag a friend / share to win" (Facebook shows such posts less); link in the first comment; no links in the comments of big pages; 2–3 groups a day.
- Mak creates the Facebook Page himself (cover, name, texts are in the kit). Review after 4 weeks (about 30 Jan): keep the channels that bring people. Tests: server/test/kit.test.mjs, tools/local/check_kit.py.
