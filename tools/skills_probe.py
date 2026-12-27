"""27 Dec 2026 (Mak: "keep suggesting more related video… trending about Cambodia, trending Khmer songs"): what YouTube gives for new courses, songs and Cambodia. Prints; changes nothing."""
import json, sys, datetime as dt
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khmerasian.bayon import yt_api
lib = json.loads(Path("data/bayon.json").read_text(encoding="utf-8"))["videos"]
cids = {v["cid"]: v["channel"] for v in lib.values() if v.get("found") == "search" and v.get("cid")}
for h in ("@gcflearnfree", "@bbclearningenglish", "@khanacademy", "@kevinstratvert", "@freecodecamp", "@GCFLearnFree1", "@LearnFree"):
    it = (yt_api("channels", part="snippet,contentDetails", forHandle=h).get("items") or [None])[0]
    print("@@H", h, it and (it["id"], it["snippet"]["title"]))
    if it and h != "@freecodecamp": cids[it["id"]] = it["snippet"]["title"]
for c, n in cids.items():
    d = yt_api("playlists", part="snippet,contentDetails", channelId=c, maxResults=50)
    for p in d.get("items", []):
        k = p["contentDetails"]["itemCount"]
        if k >= 5: print("@@P", n[:26], "|", c, "|", p["id"], "|", k, "|", p["snippet"]["title"][:90])
now = dt.datetime.now(dt.timezone.utc)
def show(tag, ids):
    for i in range(0, len(ids), 50):
        for v in yt_api("videos", part="snippet,statistics,contentDetails,status", id=",".join(ids[i:i + 50])).get("items", []):
            s = v["snippet"]; print(tag, v["id"], s["categoryId"], v["statistics"].get("viewCount"), s["publishedAt"][:10], v["contentDetails"]["duration"][2:], "E" if v["status"].get("embeddable") else "x", "|", s["channelTitle"][:28], "|", s["title"][:100])
for cat in ("", "10", "27", "26", "19"):
    try:
        d = yt_api("videos", part="snippet,statistics,contentDetails,status", chart="mostPopular", regionCode="KH", maxResults=50, **({"videoCategoryId": cat} if cat else {}))
        print("@@CHART", cat, len(d.get("items", []))); show("@@T" + cat, [v["id"] for v in d.get("items", [])])
    except Exception as e: print("@@CHART", cat, "ERROR", e)
for q, days, cat in (("ចម្រៀងខ្មែរ ថ្មី", 30, "10"), ("Khmer song official MV", 30, "10"), ("Cambodia", 21, ""), ("កម្ពុជា ទេសចរណ៍ វប្បធម៌", 45, ""), ("Cambodia travel food culture", 45, "")):
    d = yt_api("search", part="snippet", q=q, type="video", order="viewCount", maxResults=30, regionCode="KH", safeSearch="strict", videoEmbeddable="true", publishedAfter=(now - dt.timedelta(days=days)).strftime("%Y-%m-%dT00:00:00Z"), **({"videoCategoryId": cat} if cat else {}))
    print("@@Q", q); show("@@S", [x["id"]["videoId"] for x in d.get("items", [])])
