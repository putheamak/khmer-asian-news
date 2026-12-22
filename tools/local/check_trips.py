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
         "line": [[11.55, 104.92], [12.4, 104.8], [13.35, 103.85]], "places": pl, "roads": ["6"], "counts": {"fuel": 1, "cafe": 1, "homestay": 1}, "videos": []}
json.dump(route, open(D + "/trips/t.json", "w"), ensure_ascii=False)
json.dump({"updated": "x", "routes": [{k: route[k] for k in ("id", "name_km", "name_en", "km", "hours", "counts", "points")}]}, open(D + "/trips.json", "w"), ensure_ascii=False)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8772), functools.partial(Q, directory=D)); threading.Thread(target=srv.serve_forever, daemon=True).start()
FAKE_L = """window.__mk=[];window.L={map:(el)=>{el.dataset.map='1';const m={on(){return m},closePopup(){},fitBounds(){return m},addControl(c){el.appendChild(c.onAdd(m))},getCenter(){return {lat:12,lng:104.9}},getZoom(){return 10},setView(){return m},invalidateSize(){},scrollWheelZoom:{enable(){},disable(){}}};return m},tileLayer:()=>({addTo(){}}),
 Control:{extend:(o)=>function(){return {onAdd:o.onAdd}}},DomUtil:{create:(t,c)=>{const d=document.createElement(t);d.className=c;return d}},DomEvent:{disableClickPropagation(){},disableScrollPropagation(){},on:(d,ev,f)=>d.addEventListener(ev,f),preventDefault:(e)=>e.preventDefault()},
 circle:()=>{const o={addTo(){return o},setLatLng(){return o},setRadius(){return o}};return o},
 polyline:()=>({addTo(){return this},getBounds(){return null}}),circleMarker:()=>{let tip="";const o={addTo(){if(tip)__mk.push(tip);return o},bindTooltip(x){tip=x;return o},bindPopup(f){(window.__pop=window.__pop||{})[tip]=f;if(tip&&!__mk.includes(tip))__mk.push(tip);return o},on(){return o},setLatLng(){return o},getLatLng(){return [12,104.87]}};return o},layerGroup:()=>({addTo(){return this},clearLayers(){}})};"""
res = []
def check(n, ok, info=""): res.append(ok); print(("PASS " if ok else "FAIL ") + n, info)
def route_(r):
    u = r.request.url
    if "leaflet" in u and u.endswith(".js"): return r.fulfill(status=200, content_type="text/javascript", body=FAKE_L)
    if "leaflet" in u: return r.fulfill(status=200, content_type="text/css", body="")
    return r.continue_() if u.startswith("http://127.0.0.1") else r.abort()
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 412, "height": 915}, is_mobile=True, has_touch=True, geolocation={"latitude": 12.0, "longitude": 104.87}, permissions=["geolocation"])
    pg = ctx.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.route("**/*", route_)
    pg.goto("http://127.0.0.1:8772/index.html", wait_until="load"); pg.wait_for_timeout(2500)
    check("phone: Trips under «ច្រើនទៀត» (23 Dec, Mak approved labelled buttons)", pg.evaluate("!!document.querySelector('#bmore [data-view=trips]')") and pg.evaluate("!!document.querySelector('#bottom [data-a=bmore]')"))
    check("computer menu has Trips", pg.evaluate("!!document.querySelector('#navItems [data-view=trips]')"))
    pg.click(".top [data-a=srch]"); pg.wait_for_timeout(300)
    m = pg.evaluate("[...document.querySelectorAll('#msrch .smode button')].map(b=>b.textContent.trim())")
    check("🔍 offers two kinds of search", m == ["ស្វែងរកក្នុងគេហទំព័រ", "ផែនការដំណើរ"], m)
    pg.click("#msrch [data-a=smtrip]"); pg.wait_for_timeout(800)
    check("'Plan a trip' opens Trips with the route list", pg.evaluate("document.body.dataset.view") == "trips" and pg.locator(".trcard").count() == 1 and pg.evaluate("document.getElementById('msrch').hidden"))
    pg.click(".trcard"); pg.wait_for_timeout(800)
    m = pg.evaluate("({map:document.getElementById('trmap').dataset.map,places:__mk.map(x=>x),list:document.querySelectorAll('.trp').length,filt:[...document.querySelectorAll('#trmap .trfilt [data-trf]')].map(b=>b.dataset.trf),road:(document.querySelector('.trroadb')||{}).textContent,gdir:(document.querySelector('.trgdir')||{}).href,find:document.querySelectorAll('.trg button').length,ctl:document.querySelectorAll('.trctl [data-trc]').length})")
    check("no list under the map; all 3 places drawn ON the map", m["list"] == 0 and len(m["places"]) == 3, m["places"])
    check("type filter inside the map (All + 3 types)", m["filt"] == ["", "fuel", "cafe", "homestay"], m["filt"])
    pg.evaluate("()=>{__mk.length=0}"); pg.click("#trmap .trfilt [data-trf=cafe]"); pg.wait_for_timeout(200)
    check("filter: only cafés on the map", pg.evaluate("__mk.length") == 1 and "ភ្នំ" in pg.evaluate("__mk[0]"))
    pg.click("#trmap .trfilt [data-trf='']"); pg.wait_for_timeout(200)
    pop = pg.evaluate("Object.entries(__pop).find(([k])=>k.includes('កាហ្វេ'))[1]()")
    check("pop-up: name, type, km, hours, Google Maps (latest details), YouTube, TikTok", all(x in pop for x in ("កាហ្វេ ភ្នំ", "06:00-18:00", "google.com/maps", "ព័ត៌មានថ្មីបំផុត", "youtube", "tiktok")), pop[:120])
    check("national road shown in Khmer", m["road"] == "🛣️ ផ្លូវជាតិលេខ ៦", m["road"])
    check("Open route in Google Maps + 7 'find on Google Maps' buttons", "google.com/maps/dir/" in (m["gdir"] or "") and m["find"] == 7, m)
    check("map buttons: my location, full screen, whole route, filter", m["ctl"] == 4, m["ctl"])
    pg.evaluate("()=>{window.__open=[];window.open=(u)=>__open.push(u)}"); pg.click(".trg [data-cat=cafe]")
    check("'Café' opens Google Maps search for the map area", "google.com/maps/search/cafe/@" in pg.evaluate("__open[0]||''"), pg.evaluate("__open[0]||''"))
    pg.click(".trctl [data-trc=full]"); pg.wait_for_timeout(300)
    full = pg.evaluate("document.getElementById('trmap').classList.contains('trfull')")
    pg.go_back(); pg.wait_for_timeout(500)
    check("map full screen opens; phone Back closes it and stays on the route", full and not pg.evaluate("document.getElementById('trmap').classList.contains('trfull')") and pg.locator(".trgdir").count() == 1)
    pg.click(".trctl [data-trc=me]"); pg.wait_for_timeout(800)
    check("my location: 'you are at km …' (stays on the phone)", "គីឡូម៉ែត្រទី" in pg.evaluate("document.getElementById('trme').textContent"), pg.evaluate("document.getElementById('trme').textContent"))

    pg.go_back(); pg.wait_for_timeout(800)
    check("Back → route list", pg.evaluate("document.body.dataset.view") == "trips" and pg.locator(".trcard").count() == 1)
    pg.evaluate("()=>document.querySelector('[data-lang=en]').click()"); pg.wait_for_timeout(400)
    check("English", "Phnom Penh → Siem Reap" in pg.evaluate("document.querySelector('.trcard b').textContent"))
    check("no page errors", not errs, errs[:3])
    b.close()
srv.shutdown(); sys.exit(0 if all(res) else 1)
