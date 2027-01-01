"""Read only: the song player on the LIVE site with YouTube's real player (workflow "Facebook box probe", video = songs-live)."""
import os
from playwright.sync_api import sync_playwright
os.makedirs("shots", exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"]); pg = b.new_page(viewport={"width": 1366, "height": 768}); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.goto("https://taprom.com/"); pg.wait_for_timeout(7000)
    now = lambda: pg.evaluate("(document.querySelector('#mus')||{}).innerText||'NO PLAYER'")[:150].replace("\n", " | ")
    cmd = lambda f, a: pg.evaluate("([f,a])=>document.querySelector('#mus iframe').contentWindow.postMessage(JSON.stringify({event:'command',func:f,args:a,id:'mus',channel:'widget'}),'*')", [f, a])
    print("SONGS start", now()); pg.screenshot(path="shots/songs-idle.png")
    pg.evaluate("window.LOG=[];addEventListener('message',e=>{if(/nocookie/.test(e.origin)){const s=String(e.data);if(/onState|onError/.test(s))LOG.push(s.slice(0,90))}})")
    pg.click("#mus .musn"); pg.wait_for_timeout(12000); print("SONGS after play", now(), pg.evaluate("LOG")); pg.screenshot(path="shots/songs-play.png")
    cmd("seekTo", [100000, True]); pg.wait_for_timeout(9000); print("SONGS after the end of a song", now(), pg.evaluate("LOG"))
    pg.click("#mus [data-song=list]"); n = pg.evaluate("[...document.querySelectorAll('#mus .musl button')].findIndex(b=>/VANNDA/.test(b.innerText))")
    pg.evaluate("n=>document.querySelectorAll('#mus .musl button')[n].click()", n); pg.wait_for_timeout(9000); print("SONGS VannDa is", n + 1, now()); pg.screenshot(path="shots/songs-vannda.png")
    print("SONGS log", pg.evaluate("LOG")); print("SONGS errors", errs)
    pg.click("#mus [data-song=close]"); k = "song-vannda-round1-20270101"
    print("SONGS story in the feed file", pg.evaluate("k=>fetch('/radar-new.json?x='+Date.now()).then(r=>r.json()).then(j=>{const s=j.stories.find(s=>s.key===k);return s?[s.title_km,s.published,s.media]:null})", k))
    pg.goto("https://taprom.com/?x=1#r" + k); pg.wait_for_timeout(9000); pg.screenshot(path="shots/song-story.png"); print("SONGS story page", pg.url, pg.inner_text("#col")[:900].replace("\n", " | "))
    b.close()
