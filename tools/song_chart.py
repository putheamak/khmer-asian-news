"""Read only: YouTube's music chart in Cambodia right now (1 API unit), with each song's numbers and whether YouTube lets other sites play it."""
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khmerasian.bayon import yt_api  # noqa: E402

print("CHART at", datetime.now(timezone.utc).isoformat(timespec="seconds"))
for i, it in enumerate(yt_api("videos", part="snippet,statistics,contentDetails,status", chart="mostPopular", regionCode="KH", videoCategoryId="10", maxResults=50).get("items") or [], 1):
    s, n = it["snippet"], it.get("statistics") or {}
    blocked = (it["contentDetails"].get("regionRestriction") or {})
    print("CHART", i, it["id"], s["title"], "|", s["channelTitle"], "|", s["publishedAt"], "| views", n.get("viewCount"), "| likes", n.get("likeCount"),
          "| embed", it["status"].get("embeddable"), "|", it["contentDetails"]["duration"], blocked or "")
for vid in sys.argv[1:]:
    for it in yt_api("videos", part="snippet,statistics", id=vid).get("items") or []:
        print("VIDEO", vid, it["snippet"]["publishedAt"], it["statistics"], "\nDESC", it["snippet"]["description"][:1500])
