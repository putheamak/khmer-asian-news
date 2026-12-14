"""Local reproduction: ⛶ on a Facebook video, then the window resizes (phone turns sideways /
computer enters full screen). PASS = the same Facebook frame is still there, visible, with the ‹ button."""
import sys, threading, http.server, functools
from playwright.sync_api import sync_playwright

DOCS = sys.argv[1]
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8765), functools.partial(http.server.SimpleHTTPRequestHandler, directory=DOCS))
threading.Thread(target=srv.serve_forever, daemon=True).start()

FAKE_FB = """Element.prototype.requestFullscreen=undefined;Element.prototype.webkitRequestFullscreen=undefined;window.FB={XFBML:{parse:(el,cb)=>{el.querySelectorAll('.fb-video,.fb-post').forEach(d=>{
 const w=+d.dataset.width||380;const f=document.createElement('iframe');f.title='fbfake';f.style.cssText=`width:${w}px;height:${Math.round(w*9/16)}px;border:0;background:#c00`;
 f.src='about:blank';d.appendChild(f)});cb&&cb()}}};"""

def run(tag, w, h, mob, w2, h2):
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=mob, has_touch=mob)
        pg = ctx.new_page()
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
        pg.add_init_script(FAKE_FB)
        pg.goto("http://127.0.0.1:8765/index.html", wait_until="load"); pg.wait_for_timeout(1500)
        pg.evaluate("""()=>{const c=document.createElement('div');c.className='ecard';c.id='tcard';
          c.innerHTML='<div class="ehead"><button class="efs" data-a="vfull" data-l="https://www.facebook.com/x/videos/123" data-p="facebook">⛶</button></div><div class="fbx fv" id="tbox"></div>';
          (document.querySelector('main')||document.body).prepend(c);fbEmbed(document.getElementById('tbox'),'https://www.facebook.com/x/videos/123')}""")
        pg.wait_for_timeout(4000)
        pg.evaluate("()=>{document.querySelector('#tbox iframe').dataset.mark='orig'}")
        pg.click("#tcard .efs", force=True); pg.wait_for_timeout(800)
        pg.set_viewport_size({"width": w2, "height": h2}); pg.wait_for_timeout(1500)
        m = pg.evaluate("""()=>{const b=document.getElementById('tbox'),f=b.querySelector('iframe');const r=f&&f.getBoundingClientRect();
          return {in_fullscreen:b.classList.contains('vfs'),same_frame:!!(f&&f.dataset.mark==='orig'),visible:!!f&&getComputedStyle(b.querySelector('.fbs')).opacity==='1',
            back_button:!!b.querySelector('.vfsx'),w:r&&Math.round(r.width),h:r&&Math.round(r.height)}}""")
        pg.click("#tbox .vfsx"); pg.set_viewport_size({"width": w, "height": h}); pg.wait_for_timeout(1500)
        m["after_close"] = pg.evaluate("""()=>{const b=document.getElementById('tbox');if(!b)return {page_redrawn:false};const f=b.querySelector('iframe');
          return {back_in_post:!b.classList.contains('vfs'),same_frame:!!(f&&f.dataset.mark==='orig'),scroll_unlocked:!document.body.classList.contains('noscroll'),no_refresh:!!document.getElementById('tcard')}}""")
        ok = all([m["in_fullscreen"], m["same_frame"], m["visible"], m["back_button"]] + list(m["after_close"].values()))
        print(("PASS" if ok else "FAIL"), tag, m)
        b.close()
        return ok

r = [run("phone turns sideways", 412, 915, True, 915, 412), run("computer enters full screen", 1366, 768, False, 1366, 900)]
srv.shutdown()
sys.exit(0 if all(r) else 1)
