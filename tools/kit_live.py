"""Read only (adds 1 to the count «other»): the Share kit on the LIVE site (workflow "Facebook box probe", video = kit-live)."""
import json, re, urllib.error, urllib.request
class N(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a): return None
o = urllib.request.build_opener(N)
def g(u, ua):
    try: r = o.open(urllib.request.Request(u, headers={"User-Agent": ua}), timeout=30); return r.status, dict(r.headers), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e: return e.code, dict(e.headers), ""
FB, M = "facebookexternalhit/1.1", "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1"
for i in ("opp-riverpreneur-2027", "opp-us-ugrad-2027", "opp-learning-planet-2027", "opps"):
    s, h, t = g("https://taprom.com/s/" + i, FB); print("KIT preview", i, s, re.findall(r'og:(?:title|description|image)" content="([^"]*)', t))
s, h, _ = g("https://taprom.com/s/opp-riverpreneur-2027", M); print("KIT person", s, h.get("Location") or h.get("location"))
print("KIT api without sign-in", g("https://taprom.com/api/kit", M)[0], "| page", g("https://taprom.com/kit/", M)[0], "| script", g("https://taprom.com/kit/kit.js", M)[0])
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 390, "height": 844}); e = []; pg.on("pageerror", lambda x: e.append(str(x))); pg.goto("https://taprom.com/kit/"); pg.wait_for_timeout(4000)
    print("KIT page signed out:", pg.inner_text("main")[:120].replace("\n", " "), "errors", e)
    pg.goto("https://taprom.com/opportunities/#opp-riverpreneur-2027"); pg.wait_for_timeout(4000); print("KIT opportunities:", pg.inner_text("#cnt"), "| kit links for readers:", pg.locator("a[href^='/kit']").count(), "errors", e); b.close()
