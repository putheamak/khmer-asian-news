// 30 Dec 2026 (Mak): a link to any website or document shows a card, as on other social networks: the page's OWN title,
// short text and picture (its Open Graph tags). Nothing is copied: the picture stays on the owner's server.
const UA = "Mozilla/5.0 (compatible; TapromLinkCard/1.0; +https://taprom.com/)";
const MAX = 400 * 1024;
const DOCS = { pdf: "PDF", doc: "Word", docx: "Word", xls: "Excel", xlsx: "Excel", ppt: "PowerPoint", pptx: "PowerPoint", csv: "CSV", epub: "EPUB", zip: "ZIP" };
const MIME = [[/application\/pdf/, "PDF"], [/msword|wordprocessingml/, "Word"], [/ms-excel|spreadsheetml/, "Excel"], [/ms-powerpoint|presentationml/, "PowerPoint"], [/text\/csv/, "CSV"], [/epub/, "EPUB"], [/application\/zip/, "ZIP"]];
const WALL = /^(just a moment|attention required|access denied|403 forbidden|404|not found|page not found|error|robot check|are you a robot|security check|sign in|log ?in|redirecting|untitled)\b/i;
// only ordinary public web addresses: no numbers as host, no private names, no passwords, no odd ports
export function safeUrl(l, local = false) {
  let u; try { u = new URL(String(l || "")); } catch { return null; }
  if (local && u.hostname === "localhost") return u;
  const h = u.hostname.toLowerCase();
  if (!/^https?:$/.test(u.protocol) || u.username || u.password || u.port || u.href.length > 1500) return null;
  if (!/\.[a-z][a-z0-9-]+$/.test(h) || h.includes("[") || /\.(local|internal|localhost|lan|home|corp|test|invalid|arpa)$/.test(h)) return null;
  return u;
}
const ENT = { amp: "&", quot: '"', apos: "'", lt: "<", gt: ">", nbsp: " ", ndash: "–", mdash: "—", lsquo: "‘", rsquo: "’", ldquo: "“", rdquo: "”", hellip: "…", middot: "·" };
const cp = (n) => (n > 0 && n < 0x110000 ? String.fromCodePoint(n) : "");
export const plain = (x, n) => { const s = String(x || "").replace(/&#x([0-9a-f]+);/gi, (_, h) => cp(parseInt(h, 16))).replace(/&#(\d+);/g, (_, d) => cp(+d)).replace(/&([a-z]+);/gi, (m, k) => ENT[k.toLowerCase()] ?? m)
  .replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim(), a = [...s]; return a.length > n ? a.slice(0, n - 1).join("").trim() + "…" : s; };
export function metaOf(html) {
  const o = {};
  for (const m of String(html).matchAll(/<meta\s(?:[^>"']|"[^"]*"|'[^']*')*>/gi)) {
    const at = (k) => { const x = m[0].match(new RegExp(`\\s${k}\\s*=\\s*(?:"([^"]*)"|'([^']*)'|([^\\s>]+))`, "i")); return x ? x[1] ?? x[2] ?? x[3] : null; };
    const k = at("property") || at("name"), v = at("content");
    if (k && v && !(k.toLowerCase() in o)) o[k.toLowerCase()] = v;
  }
  return o;
}
function fileName(u, cd) {
  const m = String(cd || "").match(/filename\*?=(?:UTF-8'')?"?([^";]+)/i);
  let f = m ? m[1] : u.pathname.split("/").pop() || ""; try { f = decodeURIComponent(f); } catch { /* as it is */ }
  return plain(f.replace(/\.(pdf|docx?|xlsx?|pptx?|csv|epub|zip)$/i, "").replace(/[_+]+/g, " "), 160);
}
async function head(r) {
  const rd = r.body && r.body.getReader(); if (!rd) return new Uint8Array();
  const parts = []; let n = 0;
  while (n < MAX) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; }
  rd.cancel().catch(() => {});
  const b = new Uint8Array(n); let i = 0; for (const p of parts) { b.set(p, i); i += p.length; } return b;
}
// { t: title, d: text, i: picture, s: site, k: file kind, z: size in bytes } or null (nothing useful, refused, not a page)
export async function linkCard(link, fetcher = fetch, local = false) {
  const u = safeUrl(link, local); if (!u) return null;
  const ext = DOCS[(u.pathname.match(/\.([a-z]{3,4})$/i) || [])[1]?.toLowerCase()];
  const file = (at, r) => ({ t: fileName(at, r && r.headers.get("Content-Disposition")) || at.hostname, d: "", i: null, s: "", k: ext || "PDF", z: r ? +r.headers.get("Content-Length") || null : null });
  try {
    const r = await fetcher(u.href, { headers: { "User-Agent": UA, Accept: "text/html,application/xhtml+xml,*/*;q=0.8", "Accept-Language": "km,en;q=0.8" }, redirect: "follow", signal: AbortSignal.timeout(8000) });
    const end = safeUrl(r.url || u.href, local); if (!end) return null;
    const ct = (r.headers.get("Content-Type") || "").toLowerCase();
    if (r.status !== 200) { if (r.body) r.body.cancel().catch(() => {}); return ext && r.status !== 404 && r.status !== 410 ? file(u, null) : null; }
    const kind = (MIME.find(([x]) => x.test(ct)) || [])[1] || (/octet-stream/.test(ct) ? ext : null);
    if (kind) { if (r.body) r.body.cancel().catch(() => {}); return { ...file(end, r), k: kind }; }
    if (!/html/.test(ct)) { if (r.body) r.body.cancel().catch(() => {}); return null; }
    const b = await head(r); let cs = (ct.match(/charset=["']?([\w-]+)/) || [])[1];
    if (!cs) cs = (new TextDecoder("latin1").decode(b.slice(0, 2048)).match(/charset=["']?([\w-]+)/i) || [])[1];
    let html; try { html = new TextDecoder(cs || "utf-8").decode(b); } catch { html = new TextDecoder().decode(b); }
    const o = metaOf(html), t = plain(o["og:title"] || o["twitter:title"] || o["citation_title"] || (html.match(/<title[^>]*>([\s\S]*?)<\/title>/i) || [])[1], 200);
    if (!t || WALL.test(t)) return ext ? file(u, null) : null;       // a document behind a check page: its name is still shown
    let i = null; try { const x = new URL(plain(o["og:image"] || o["og:image:url"] || o["twitter:image"] || o["twitter:image:src"] || "", 1200) || "x:", end.href); if (/^https?:$/.test(x.protocol) && safeUrl(x.href, local)) i = local ? x.href : x.href.replace(/^http:/, "https:"); } catch { /* no picture */ }
    return { t, d: plain(o["og:description"] || o["description"] || o["twitter:description"], 220), i, s: plain(o["og:site_name"], 60), k: null, z: null };
  } catch { return ext ? file(u, null) : null; }
}
