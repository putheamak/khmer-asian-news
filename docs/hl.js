/* 28 Dec 2026 21:52 (Mak): "every time people search, the found words are highlighted in yellow, everywhere".
   HL.watch(box, () => [words]) paints the words inside `box`, also after every redraw. HL.norm() = how all our searches compare text:
   small letters, without the invisible spaces of Khmer typing. A Khmer syllable is never cut in two.
   New browsers paint without touching the page (CSS highlights); older ones get <mark>. Players of other sites (iframes) cannot be painted. */
(() => {
  "use strict";
  const ZW = /[\u200b-\u200d\u2060\ufeff]/, SKIP = "input,textarea,select,script,style,iframe,svg,button.tchip,.top,.tabs2,.chips,.nohl";
  const norm = s => String(s ?? "").toLowerCase().replace(/[\u200b-\u200d\u2060\ufeff]/g, "");
  const API = typeof Highlight === "function" && window.CSS && CSS.highlights, boxes = [];
  const css = document.createElement("style");
  css.textContent = (API ? "::highlight(found){background-color:#ffe14d;color:#1a1a1a}" : "") + "mark.found{background:#ffe14d;color:#1a1a1a;border-radius:2px}";
  document.head.append(css);
  // [start, end] places of the words in one text
  function find(text, words) {
    let low = "", at = [];
    for (let i = 0; i < text.length; i++) { if (ZW.test(text[i])) continue; const c = text[i].toLowerCase(); for (let k = 0; k < c.length; k++) { low += c[k]; at.push(i); } }
    const out = [];
    for (const w of words) for (let p = low.indexOf(w); p >= 0; p = low.indexOf(w, p + w.length)) {
      let a = at[p], b = at[p + w.length - 1] + 1;
      while (a > 0 && (/[\u17b6-\u17d3\u17dd]/.test(text[a]) || text[a - 1] === "\u17d2")) a--;                       // back to the first letter of the syllable
      while (b < text.length && (/[\u17b6-\u17d3\u17dd]/.test(text[b]) || text[b - 1] === "\u17d2")) b++;             // its vowels and signs too
      out.push([a, b]);
    }
    out.sort((x, y) => x[0] - y[0]);
    return out.reduce((m, r) => { const l = m[m.length - 1]; if (l && r[0] <= l[1]) l[1] = Math.max(l[1], r[1]); else m.push(r); return m; }, []);
  }
  function hits(box, words) {
    const out = [], tw = document.createTreeWalker(box, NodeFilter.SHOW_TEXT, { acceptNode: n => n.data.trim() && !n.parentElement.closest(SKIP) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT });
    for (let n; (n = tw.nextNode());) { const r = find(n.data, words); if (r.length) out.push([n, r]); }
    return out;
  }
  function paint() {
    const all = [];
    for (const b of boxes) {
      const box = b.box(); if (!box) continue;
      const words = [...new Set((b.words() || []).map(w => norm(w).trim()).filter(Boolean))];
      if (!API) { box.querySelectorAll("mark.found").forEach(m => { const p = m.parentNode; m.replaceWith(...m.childNodes); p.normalize(); }); }
      if (!words.length) continue;
      for (const [n, rs] of hits(box, words)) {
        if (API) for (const [x, y] of rs) { const r = new Range(); r.setStart(n, x); r.setEnd(n, y); all.push(r); }
        else for (const [x, y] of rs.reverse()) { const e = n.splitText(x); e.splitText(y - x); const m = document.createElement("mark"); m.className = "found"; e.replaceWith(m); m.append(e); }
      }
    }
    if (API) { if (all.length) CSS.highlights.set("found", new Highlight(...all)); else CSS.highlights.delete("found"); }
    else boxes.forEach(b => b.mo && b.mo.takeRecords());
  }
  let timer = 0;
  const soon = () => { clearTimeout(timer); timer = setTimeout(paint, 60); };
  window.HL = { norm, find, now: paint, soon, watch(box, words) {
    const b = { box: typeof box === "function" ? box : () => box, words }; boxes.push(b);
    const root = b.box() || document.body; let had = false;
    b.mo = new MutationObserver(() => { const w = (words() || []).some(Boolean); if (w || had) soon(); had = w; });
    b.mo.observe(root, { childList: true, subtree: true, characterData: true }); soon();
  } };
})();
