"""27 Dec 2026 (Mak: Khmer and English songs, most listened in Cambodia): YouTube's Cambodia music chart, every page, with rank, age and views. Prints; changes nothing."""
import datetime as dt, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khmerasian.bayon import FOREIGN, is_khmer, yt_api
now, tok, n = dt.datetime.now(dt.timezone.utc), None, 0
for page in range(6):
    d = yt_api("videos", part="snippet,statistics,contentDetails,status", chart="mostPopular", regionCode="KH", videoCategoryId="10", maxResults=50, **({"pageToken": tok} if tok else {}))
    if not page: print("@@TOTAL", d.get("pageInfo"))
    for v in d.get("items", []):
        n += 1; s = v["snippet"]; age = (now - dt.datetime.fromisoformat(s["publishedAt"].replace("Z", "+00:00"))).days; t = f"{s['title']} {s['channelTitle']} {s['description'][:500]}"
        print("@@R", n, "KM" if is_khmer(t) else "FOREIGN" if FOREIGN.search(t) else "LATIN", f"{age}d", v["statistics"].get("viewCount"), v["contentDetails"]["duration"][2:], "E" if v["status"].get("embeddable") else "x", s.get("defaultAudioLanguage"), "|", s["channelTitle"][:30], "|", s["title"][:90])
    tok = d.get("nextPageToken")
    if not tok: break
