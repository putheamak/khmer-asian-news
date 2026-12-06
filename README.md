# Khmer-Asian News — talking-points radar

Southeast Asia explained for Khmer readers. **Khmer first, English second.** Every story answers one question:
*what does this mean for Cambodians?*

This repository is **step 1: the radar** (no AI, no cost). Twice a day it reads Khmer and English news, finds
the stories several **independent** outlets are covering, and sends you a short list on Telegram. The newsroom
(writing, website, channels) is built on top of it later, copied from Bang Sport Daily.

## Topics (and what is never covered)

| Topic | Examples |
|---|---|
| Economy | prices, fuel, riel, exports, tariffs, rice and farm exports, garments, ports, roads, energy |
| Invest & trade | investment law, special economic zones, customs, SMEs (rules, never tips) |
| Travel SEA | visas, border crossings, flights, destinations, holiday travel |
| Working abroad & useful to know | Cambodian workers abroad, work permits, sending money, KHQR, scam warnings, scholarships |
| People & positive | entrepreneurs, farmers, culture, Mekong, climate |

Never covered: **sport (that is Bang Sport Daily)**, party politics, crime, celebrities, betting, financial tips.
All of this is in `config.yaml` (`topics`, `skip`).

## How the radar decides

1. Tags each headline with topics and countries (11 ASEAN countries + "ASEAN").
2. Drops what is not ours. Scam warnings stay even when they mention arrests.
3. Groups the same story (Khmer words are split with khmer-nltk, since Khmer has no spaces).
4. Counts independent outlets. Names and websites in one `owners` group count **once**.
5. Heat = 2 × outlets + 1.5 × new outlets since last scan + freshness + 3 if regional (3+ countries or ASEAN)
   + 2 per Facebook tip + 1 if Cambodia.
6. Daily mix: the best Economy, Travel, Useful and People story are listed first when they exist.
7. Stories marked ⚠️ (border, military, land disputes) are listed but need extra care.

## Photos and video

© 2026 Mak (putheamak). All rights reserved: the code is visible here for transparency, not licensed for reuse (see COPYRIGHT). No AdSense. Every talking point lists the newest **photo (📷) and video (🎬) posts**
from the Telegram channels that covered it, ready to embed with credit. Full rule: [MEDIA_POLICY.md](MEDIA_POLICY.md).

## Sources

- **Google News searches** in Khmer and English (`google_news` in `config.yaml`).
- **RSS feeds** of outlets (`feeds`): add when you find one.
- **Telegram channels** of outlets (`telegram_channels`): open the channel in Telegram, copy its handle from
  `t.me/<handle>`, add one line. Set `outlet:` to the outlet's name so its website and channel count as one.
- **Facebook tip line**: Facebook cannot be read automatically (Meta does not allow it). When you see a post
  going viral: **Actions › Add a Facebook tip › Run workflow**, paste the link and write the headline in one line.
  The radar lists it under *Facebook tips* until news outlets cover it too.

## Setup (once)

1. **Telegram bot**: in Telegram, talk to @BotFather → `/newbot` → copy the token.
2. Send any message to your new bot, then open
   `https://api.telegram.org/bot<TOKEN>/getUpdates` in your browser and copy the number after `"chat":{"id":`.
3. GitHub › this repository › **Settings › Secrets and variables › Actions › New repository secret**:
   - `TELEGRAM_BOT_TOKEN` = the token
   - `TELEGRAM_CHAT_ID` = the chat number
4. **Actions › Talking points radar › Run workflow** to test. The list is also saved in `data/radar.md`.

Without the secrets the radar still runs and saves `data/radar.md`; it just does not send Telegram messages.

## Schedule

06:47 and 14:47 Cambodia time (`.github/workflows/radar.yml`).

## Files

| Path | What it holds |
|---|---|
| `config.yaml` | all settings: topics, countries, skip list, sensitive words, owners, sources |
| `tips.yaml` | Facebook tips |
| `khmerasian/collect.py` | reads Google News, RSS, Telegram channels and tips |
| `khmerasian/radar.py` | tagging, grouping, independent outlets, heat, variety, digest |
| `khmerasian/text.py` | Khmer word splitting and keyword matching |
| `data/radar.md`, `data/radar.json` | latest talking points; `data/last_run.log` = last run log |
| `tests/` | `python -m pytest` |

## Website (test)

`docs/index.html` is the test website (Bluesky-style feed, Khmer first), served by GitHub Pages:
https://putheamak.github.io/khmer-asian-news/

- Hidden from search engines (`noindex`) until the official launch.
- Photos and video are the original Telegram posts, embedded with credit.
- Comments run in **test mode**: saved in each visitor's own browser only, until a comment server is added.
