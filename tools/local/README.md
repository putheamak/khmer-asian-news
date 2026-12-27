Local checks (run in a session sandbox, no internet needed): `python3 tools/local/<name>.py docs`
- check_back.py — phone Back: previous page as it was, same place, Home Back no refresh, return to last place
- check_fullscreen.py — ⛶ keeps the SAME player when the phone turns; closing puts it back, no refresh
- check_old_stories.py — every radar story appears once when scrolling (radar-new + radar-old)
- check_page_embeds.py — a Facebook post in a Page's feed opens even when it is not among Home's loaded posts (20 Dec)
- boot_profile.py / cpu_profile.py — time to first post and where the phone's time goes (4x slower CPU)
- check_topic_counts.py — «ព័ត៌មានតាមប្រធានបទ» full numbers at once, letter follows the language (20 Dec)
- check_hash_links.py — #mod opens Moderation for the editor; #… links in an open tab; Back after them (20 Dec)
- check_deals.py — the separate deals test page: post, approve, buyer's Telegram order link (21 Dec)
- check_deals_home.py — the private deals strip on Home: editors see it, readers do not (21 Dec)
- check_smooth_open.py — opening and redrawing: nothing loads twice, no giant Facebook box, removed videos, Telegram photos (23 Dec)
- check_fb_warning.py — the post window warns about a Facebook video that cannot be shown (23 Dec)
- check_phsar_link.py — Phsar Thmei with only a linked post: form, card, player, agreeing, smallest order, Home strip (24 Dec)
- check_phsar_manage.py — Phsar Thmei posting management: edit, pause, sold, renew, take down, delete, lists (24 Dec)
- check_phsar_open.py — install message, smallest-order setting, shop name first, opening an offer without a jump (24 Dec)
- check_invoice.py — the buyer's order invoice (number 1–100), back/cancel, the waiting-order button, the desk (24 Dec)
- check_steady.py — the top picture, header and cards stay still, frame by frame (24 Dec)
- check_mod_deals.py — Moderation → Phsar requests: numbers, approve, decline, the seller's bell (24 Dec)
- check_linkedin.py — LinkedIn posts in one template; the tall picture opens large, Back closes it (25 Dec)
- check_public_service.py — Bayon «សេវាសាធារណៈ»: tab after Courses, groups, player, Back, shared link (27 Dec)

Helpers (25 Dec): `bash tools/local/start_server.sh` starts the local post server most checks need (`… stop` ends it and removes its settings file);
`bash tools/local/live_check.sh [open]` waits for the publish and checks the live site. Server tests: `cd server; FAKE_GEMINI=1 node --test test/*.mjs`.
The local server allows 10 orders an hour; before order checks: `npx wrangler d1 execute khmerasian --local --command "UPDATE orders SET created=created-7200"` (in server/).
