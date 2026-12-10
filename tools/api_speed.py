"""Read-only timing of the post server's main reader requests (Mak, 10 Dec: "make it load like Facebook/Bluesky").
Each request 5 times; prints the median and slowest in milliseconds, and the Cloudflare place that answered."""
import json, statistics, sys, time, urllib.request

API = sys.argv[1] if len(sys.argv) > 1 else "https://khmerasian-api.putheamak.workers.dev"
PATHS = ["/api/health", "/api/feed", "/api/me", "/api/counts", "/api/pages", "/api/story-flags", "/api/users/1"]
out = {}
for p in PATHS:
    ms, colo = [], ""
    for _ in range(5):
        t = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(API + p, headers={"User-Agent": "speed-check"}), timeout=30) as r:
                r.read(); colo = r.headers.get("cf-ray", "")
        except urllib.error.HTTPError as e:
            e.read(); colo = e.headers.get("cf-ray", "")
        except Exception as e:  # noqa: BLE001
            colo = str(e)
        ms.append(round((time.time() - t) * 1000))
    out[p] = {"median_ms": statistics.median(ms), "max_ms": max(ms), "all": ms, "cf_ray": colo}
print(json.dumps(out, indent=1))

# Facebook "share" links still waiting to be turned into the post's real address (each one makes readers wait)
with urllib.request.urlopen(urllib.request.Request(API + "/api/feed", headers={"User-Agent": "speed-check"}), timeout=30) as r:
    posts = json.loads(r.read()).get("posts") or []
fb = [p for p in posts if "facebook.com" in (p.get("link") or "") or "fb." in (p.get("link") or "")]
share = [p for p in fb if "/share/" in (p.get("link") or "")]
print(json.dumps({"feed_posts": len(posts), "facebook_links": len(fb), "unresolved_share_links": [(p["id"], p["link"]) for p in share]}, indent=1))
