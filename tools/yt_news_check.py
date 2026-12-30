"""30 Dec 2026: the news channels on YouTube, read from the public feed and from the official API. Both must give the same videos. Changes nothing."""
import sys, urllib.request
sys.path.insert(0, ".")
from khmerasian import collect as C
from khmerasian.common import load_config
for ch in load_config()["youtube_channels"]:
    if ch.get("enabled", True) is False: continue
    cid = C.youtube_channel_id(ch); raw = C.youtube_api_feed(cid)
    api = {i["link"].split("v=")[-1]: i for i in C.parse_youtube(ch, raw or "", 48)}
    try:
        r = urllib.request.urlopen(urllib.request.Request(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}", headers={"User-Agent": C.UA}), timeout=25).read()
        feed = {i["link"].split("v=")[-1].split("/")[-1]: i for i in C.parse_youtube(ch, r, 48)}
        same = sum(1 for k in api if k in feed and api[k]["title"] == feed[k]["title"])
        res = f"feed {len(feed)}, same video and title {same}, same link {sum(api[k]['link'] == feed[k]['link'] for k in api if k in feed)}"
    except Exception as e: res = f"feed failed: {e}"
    print(f"NEWS {ch['name']}: API {'failed' if raw is None else len(api)}, views {sum(i['views'] > 0 for i in api.values())} | {res}")
