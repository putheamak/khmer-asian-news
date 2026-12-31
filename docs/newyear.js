/* 31 Dec 2026 (Mak): New Year 2027 scene on top of Home, from 31 Dec to the end of 3 Jan (Phnom Penh time).
   docs/index.html decides WHEN (nyOn) and keeps the box (#nybox) through redraws; this file only fills it. No sound, no pictures,
   nothing is sent anywhere. If this file is missing, the box goes away and the site works as usual. */
window.NY = (() => {
  "use strict";
  const END = Date.UTC(2026, 11, 31, 17, 0, 0), H = 236;
  const COL = ["#e7b730", "#f0997b", "#5dcaa5", "#fbe9b7", "#ed93b1"];
  const TX = {
    km: { wait: "រាប់ថយក្រោយ ឆ្នាំសកល ២០២៧", now: "សួស្តីឆ្នាំសកល ២០២៧", from: "ពី តាព្រហ្ម ខ្មែរ-អាស៊ី", fire: "កាំជ្រួច", wish: "ជូនពរ", lotus: "ផ្កាឈូក", close: "បិទ", spin: "បង្វិលត្រីវិស័យ", w: ["សុខភាពល្អ", "សំណាងល្អ", "សន្តិភាព", "ជោគជ័យ", "សុភមង្គល"] },
    en: { wait: "Countdown to 2027", now: "Happy New Year 2027", from: "From Taprom", fire: "Fireworks", wish: "Wish", lotus: "Lotus", close: "Close", spin: "Spin the compass", w: ["Good health", "Good luck", "Peace", "Success", "Happiness"] }
  };
  const ICO = d => `<svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
  const I = {
    fire: ICO('<path d="M12 3v5M12 16v5M3 12h5M16 12h5M5.6 5.6l3.2 3.2M15.2 15.2l3.2 3.2M18.4 5.6l-3.2 3.2M8.8 15.2l-3.2 3.2"/>'),
    wish: ICO('<path d="M6 6c3-3 9-3 12 0l-2 11H8L6 6ZM10 20h4M12 17v3"/>'),
    lotus: ICO('<path d="M12 18c-3-3-3-8 0-12 3 4 3 9 0 12ZM12 18c-4 1-8-1-9-6 3 0 6 1 9 6ZM12 18c4 1 8-1 9-6-3 0-6 1-9 6Z"/>')
  };
  const CSS = `.nybox .nys{position:relative;height:${H}px;background:#06251f;border-radius:14px 14px 0 0;overflow:hidden}
.nybox canvas{position:absolute;inset:0;width:100%;height:100%}
.nybox .nym{position:absolute;left:0;right:0;top:10px;text-align:center;color:#fbe9b7;pointer-events:none}
.nybox .nyc{pointer-events:auto;background:none;border:0;padding:0;width:72px;height:72px;border-radius:50%;cursor:pointer}
.nybox .nyc g{transform-origin:50px 50px;transition:transform 1.6s cubic-bezier(.2,.8,.2,1)}
.nybox .nyt{margin:2px 0 0;font-size:20px;font-weight:600;line-height:1.5}
.nybox .nyd{margin:0;font-size:16px;line-height:1.4;color:#e7c56a;font-variant-numeric:tabular-nums}
.nybox .nyx{position:absolute;right:4px;top:4px;width:44px;height:44px;background:none;border:0;color:#fbe9b7;font-size:18px;cursor:pointer}
.nybox .nyb{display:grid;grid-template-columns:repeat(3,1fr);background:#0b3b31;border-radius:0 0 14px 14px}
.nybox .nyb button{height:48px;display:flex;align-items:center;justify-content:center;gap:7px;background:none;border:0;color:#fbe9b7;font:500 15px "Kantumruy Pro",system-ui,sans-serif;cursor:pointer}
.nybox .nyb button+button{border-left:1px solid #14614f}
.nybox button:focus-visible{outline:2px solid #e7b730;outline-offset:-3px}
@media(prefers-reduced-motion:reduce){.nybox .nyc g{transition:none}}`;
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const past = () => Date.now() >= END;

  function mount(box, lang, onClose) {
    if (!box || box.firstElementChild) return;
    if (!document.getElementById("nycss")) { const s = document.createElement("style"); s.id = "nycss"; s.textContent = CSS; document.head.appendChild(s); }
    const T = TX[lang] || TX.km;
    box.innerHTML = `<div class="nys"><canvas aria-hidden="true"></canvas><div class="nym"><button class="nyc" aria-label="${T.spin}"><svg viewBox="0 0 100 100" width="72" height="72" aria-hidden="true"><circle cx="50" cy="50" r="46" fill="#0b3b31" stroke="#e7b730" stroke-width="3"/><circle cx="50" cy="50" r="37" fill="none" stroke="#e7b730" stroke-dasharray="2 5"/><g><path d="M50 6 56 44 50 50 44 44Z M50 94 56 56 50 50 44 56Z" fill="#e7b730"/><path d="M6 50 44 44 50 50 44 56Z M94 50 56 44 50 50 56 56Z" fill="#f4dc94"/></g><circle cx="50" cy="50" r="17" fill="#06251f" stroke="#e7b730" stroke-width="2"/><text x="50" y="56.5" text-anchor="middle" font-size="18" font-weight="600" fill="#fbe9b7"></text></svg></button><p class="nyt" aria-live="polite"></p><p class="nyd"></p></div><button class="nyx" aria-label="${T.close}">✕</button></div>
<div class="nyb"><button data-n="fire">${I.fire}<span>${T.fire}</span></button><button data-n="wish">${I.wish}<span>${T.wish}</span></button><button data-n="lotus">${I.lotus}<span>${T.lotus}</span></button></div>`;
    const q = s => box.querySelector(s), c = q("canvas"), x = c.getContext("2d");
    let W = 0, P = [], L = [], O = [{ x: .1, y: H - 14, t: 41 }, { x: .88, y: H - 20, t: 41 }], turn = 0, run = false, done = null, w = 0;
    const S = Array.from({ length: 50 }, () => [Math.random(), Math.random() * .7, Math.random() * 1.2 + .5]);
    function size() { const n = c.clientWidth; if (!n || n === W) return; const d = Math.min(devicePixelRatio || 1, 2); W = n; c.width = W * d; c.height = H * d; x.setTransform(d, 0, 0, d, 0, 0); draw(); }
    function tower(cx, b, h, r) { x.beginPath(); x.moveTo(cx - r, b); x.lineTo(cx - r * .9, b - h * .45); x.quadraticCurveTo(cx - r * .7, b - h * .85, cx, b - h); x.quadraticCurveTo(cx + r * .7, b - h * .85, cx + r * .9, b - h * .45); x.lineTo(cx + r, b); x.fill(); }
    function lotus(o) {
      const k = Math.min(1, o.t / 40);
      for (let j = 0; j < 5; j++) { x.save(); x.translate(o.x * W, o.y); x.rotate((j - 2) * .5 * k); x.fillStyle = j % 2 ? "#ed93b1" : "#f4c0d1"; x.beginPath(); x.moveTo(0, 0); x.quadraticCurveTo(-7, -10, 0, -20); x.quadraticCurveTo(7, -10, 0, 0); x.fill(); x.restore(); }
      x.fillStyle = "#1d9e75"; x.beginPath(); x.ellipse(o.x * W, o.y + 2, 15, 3, 0, 0, 7); x.fill();
    }
    function draw() {
      const b = H - 34, m = W / 2;
      x.globalAlpha = 1; x.fillStyle = "#06251f"; x.fillRect(0, 0, W, H);
      x.fillStyle = "#fbe9b7"; x.globalAlpha = .55; S.forEach(s => x.fillRect(s[0] * W, s[1] * H, s[2], s[2]));
      P.forEach(p => { x.globalAlpha = Math.max(0, p.l / 70); x.fillStyle = p.c; x.beginPath(); x.arc(p.x, p.y, 2.1, 0, 7); x.fill(); }); x.globalAlpha = 1;
      x.fillStyle = "#0f5243"; tower(m, b, 50, 12); tower(m - 38, b, 37, 10); tower(m + 38, b, 37, 10); tower(m - 73, b, 28, 8); tower(m + 73, b, 28, 8); x.fillRect(m - 100, b - 9, 200, 9);
      x.fillStyle = "#0b3b31"; x.fillRect(0, b, W, 34); x.fillStyle = "#14614f"; for (let i = 0; i < 8; i++) x.fillRect((i * 97 + 30) % W, b + 7 + (i * 13) % 22, 30, 1.5);
      O.forEach(lotus);
      L.forEach(l => { x.fillStyle = "#ef9f27"; x.beginPath(); x.moveTo(l.x - 11, l.y - 26); x.quadraticCurveTo(l.x, l.y - 33, l.x + 11, l.y - 26); x.lineTo(l.x + 8, l.y); x.lineTo(l.x - 8, l.y); x.fill(); x.fillStyle = "#fbe9b7"; x.fillRect(l.x - 3.5, l.y - 8, 7, 6); x.font = '14px "Kantumruy Pro",sans-serif'; x.textAlign = "center"; x.fillText(l.w, l.x, l.y + 17); });
    }
    function step() {
      P.forEach(p => { p.x += p.u; p.y += p.v; p.v += .035; p.u *= .985; p.l--; }); P = P.filter(p => p.l > 0);
      L.forEach(l => { l.t++; l.y -= .8; l.x += Math.sin(l.t / 28) * .4; }); L = L.filter(l => l.y > -25); O.forEach(o => o.t++);
    }
    function loop() { step(); draw(); if (c.isConnected && (P.length || L.length || O.some(o => o.t < 42))) requestAnimationFrame(loop); else run = false; }
    function go() { if (still) { for (let i = 0; i < 41; i++) step(); draw(); P = []; return; } if (!run) { run = true; requestAnimationFrame(loop); } }
    function burst() {
      const px = W * (Math.random() < .5 ? .08 + Math.random() * .27 : .65 + Math.random() * .27), py = 34 + Math.random() * 90, a = COL[Math.random() * 5 | 0], b = COL[Math.random() * 5 | 0];
      for (let i = 0; i < 40; i++) { const r = i / 40 * 6.283, s = 1.3 + Math.random() * 1.5; if (P.length < 400) P.push({ x: px, y: py, u: Math.cos(r) * s, v: Math.sin(r) * s, l: 70, c: i % 2 ? a : b }); }
    }
    const fire = n => { if (still) { for (let i = 0; i < n; i++) burst(); return go(); } for (let i = 0; i < n; i++) setTimeout(() => { if (c.isConnected && !document.hidden) { burst(); go(); } }, i * 280); };
    const spin = () => { turn += 720; q("g").style.transform = `rotate(${turn}deg)`; };
    const num = n => { const s = String(n).padStart(2, "0"); return lang === "km" ? s.replace(/\d/g, d => "០១២៣៤៥៦៧៨៩"[d]) : s; };
    function tick() {
      const p = past();
      if (p !== done) { const first = done === null; done = p; q("text").textContent = p ? "27" : "26"; q(".nyt").textContent = p ? T.now : T.wait; if (p) { q(".nyd").textContent = T.from; spin(); fire(first ? 3 : 10); } }
      if (!p) { const s = Math.ceil((END - Date.now()) / 1000); q(".nyd").textContent = num(s / 3600 | 0) + " : " + num((s / 60 | 0) % 60) + " : " + num(s % 60); }
    }
    q(".nyc").onclick = () => { spin(); fire(1); };
    q(".nyx").onclick = onClose;
    q(".nyb").onclick = e => {
      const b = e.target.closest("[data-n]"); if (!b) return; const n = b.dataset.n;
      if (n === "fire") return fire(3);
      if (n === "wish") { if (L.length > 7) L.shift(); L.push({ x: W * (w % 2 ? .82 : .18) + Math.random() * 20 - 10, y: H - 40, t: 0, w: T.w[w++ % 5] }); }
      else { if (O.length > 9) O.shift(); O.push({ x: .06 + Math.random() * .88, y: H - 22 + Math.random() * 16, t: 0 }); }
      go();
    };
    size(); tick();
    let away = 0;   // a box thrown away by a redraw stops its clock; one that waits in the tab store goes on
    const iv = setInterval(() => { if (!c.isConnected) { if (++away > 3600) clearInterval(iv); return; } away = 0; if (!document.hidden) { size(); tick(); } }, 1000);
    addEventListener("resize", size);
  }
  return { mount };
})();
