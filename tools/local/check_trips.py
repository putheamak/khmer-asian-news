"""Trips page (14 Dec): two kinds of search, route list, route page (map, chips, places by km), editor ✓/hide, Back."""
import sys, threading, http.server, functools, json, shutil, tempfile, os
from playwright.sync_api import sync_playwright
SRC = sys.argv[1]; D = tempfile.mkdtemp(); shutil.copytree(SRC, D, dirs_exist_ok=True)
os.makedirs(D + "/trips", exist_ok=True)
pl = [{"id": "n1", "cat": "fuel", "name_km": "ស្ថានីយ Tela", "name_en": "Tela", "lat": 11.8, "lon": 104.9, "km": 30, "off": 100},
      {"id": "n2", "cat": "cafe", "name_km": "កាហ្វេ ភ្នំ", "name_en": "Phnom Cafe", "lat": 12.1, "lon": 104.86, "km": 64, "off": 200, "hours": "06:00-18:00"},
      {"id": "m-t-0", "cat": "homestay", "name_km": "ផ្ទះស្នាក់នៅសហគមន៍ ឈីផាត", "name_en": "Chi Phat Homestay", "lat": 12.3, "lon": 104.82, "km": 85, "off": 50, "mine": True}]
route = {"id": "t", "name_km": "ភ្នំពេញ → សៀមរាប", "name_en": "Phnom Penh → Siem Reap", "km": 314, "hours": 5.6,
         "points": [{"name_km": "ភ្នំពេញ", "name_en": "Phnom Penh", "lat": 11.55, "lon": 104.92}, {"name_km": "សៀមរាប", "name_en": "Siem Reap", "lat": 13.35, "lon": 103.85}],
         "line": [[11.55, 104.92], [12.4, 104.8], [13.35, 103.85]], "places": pl, "counts": {"fuel": 1, "cafe": 1, "homestay": 1}, "videos": []}
json.dump(route, open(D + "/trips/t.json", "w"), ensure_ascii=False)
json.dump({"updated": "x", "routes": [{k: route[k] for k in ("id", "name_km", "name_en", "km", "hours", "counts", "points")}]}, open(D + "/trips.json", "w"), ensure_ascii=False)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8772), functools.partial(Q, directory=D)); threading.Thread(target=srv.serve_forever, daemon=True).start()
FAKE_L = """window.L={map:(el)=>{el.dataset.map='1';const m={fitBounds(){return m}};return m},tileLayer:()=>({addTo(){}}),
 polyline:()=>({addTo(){return this},getBounds(){return null}}),circleMarker:()=>{const o={addTo(){return o},bindTooltip(){return o},on(){return o}};return o},layerGroup:()=>({addTo(){return this},clearLayers(){}})};"""
res = []
def check(n, ok, info=""): res.append(ok); print(("PASS " if ok else "FAIL ") + n, info)
def route_(r):
    u = r.request.url
    if "leaflet" in u and u.endswith(".js"): return r.fulfill(status=200, content_type="text/javascript", body=FAKE_L)
    if "leaflet" in u: return r.fulfill(status=200, content_type="text/css", body="")
    return r.continue_() if u.startswith("http://127.0.0.1") else r.abort()
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 412, "height": 915}, is_mobile=True, has_touch=True)
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.route("**/*", route_)
    pg.goto("http://127.0.0.1:8772/index.html", wait_until="load"); pg.wait_for_timeout(2500)
    check("phone bottom bar unchanged (no 7th button)", pg.evaluate("document.querySelectorAll('#bottom .ni').length") == 6)
    check("computer menu has Trips", pg.evaluate("!!document.querySelector('#navItems [data-view=trips]')"))
    pg.click(".top [data-a=srch]"); pg.wait_for_timeout(300)
    m = pg.evaluate("[...document.querySelectorAll('#msrch .smode button')].map(b=>b.textContent.trim())")
    check("🔍 offers two kinds of search", m == ["ស្វែងរកក្នុងគេហទំព័រ", "ផែនការដំណើរ"], m)
    pg.click("#msrch [data-a=smtrip]"); pg.wait_for_timeout(800)
    check("'Plan a trip' opens Trips with the route list", pg.evaluate("document.body.dataset.view") == "trips" and pg.locator(".trcard").count() == 1 and pg.evaluate("document.getElementById('msrch').hidden"))
    pg.click(".trcard"); pg.wait_for_timeout(800)
    m = pg.evaluate("({map:document.getElementById('trmap').dataset.map,places:[...document.querySelectorAll('.trp')].map(l=>l.querySelector('.trkm').firstChild.textContent+' '+l.querySelector('b').textContent),chips:document.querySelectorAll('.trchips button').length,labels:[...document.querySelectorAll('.trpm .trok,.trpm .trno')].map(x=>x.textContent)})")
    check("route page: map + places in km order + chips", m["map"] == "1" and m["places"][0].startswith("30 ") and len(m["places"]) == 3 and m["chips"] == 4, m)
    check("OSM places 'not yet checked', Mak's own place checked", m["labels"] == ["មិនទាន់ពិនិត្យ", "មិនទាន់ពិនិត្យ", "✓ បានពិនិត្យ"], m["labels"])
    check("each place: Maps + YouTube + TikTok links", pg.evaluate("document.querySelectorAll('.trp')[0].querySelectorAll('.trpa a').length") == 3)
    pg.click(".trchips [data-cat=cafe]"); pg.wait_for_timeout(300)
    check("chip filters to cafés", pg.evaluate("[...document.querySelectorAll('.trp b')].map(b=>b.textContent)") == ["កាហ្វេ ភ្នំ"])
    pg.go_back(); pg.wait_for_timeout(800)
    check("Back → route list", pg.evaluate("document.body.dataset.view") == "trips" and pg.locator(".trcard").count() == 1)
    pg.evaluate("()=>document.querySelector('[data-lang=en]').click()"); pg.wait_for_timeout(400)
    check("English", "Phnom Penh → Siem Reap" in pg.evaluate("document.querySelector('.trcard b').textContent"))
    check("no page errors", not errs, errs[:3])
    b.close()
srv.shutdown(); sys.exit(0 if all(res) else 1)
