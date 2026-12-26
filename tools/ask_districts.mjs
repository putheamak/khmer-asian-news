// 26 Dec 23:33 (Mak: "we need all nationwide list", no deputies): the governor of every city, district and khan, read in this year's news.
// No AI here: the page's own words around the office are printed with the date and link, and a person decides. 1 Tavily credit for each district.
// WHAT=governor | contact   ONLY=codes, comma separated (empty = all still missing)   DRY=1 = only show the credits left
import fs from "node:fs"; import { WEB_NO } from "../server/src/askweb.js";
const A = JSON.parse(fs.readFileSync("docs/ask-places.json")), Y = fs.readFileSync("ask_offices.yaml", "utf8"), KEY = process.env.TAVILY_API_KEY, what = process.env.WHAT || process.env.RANGE || "governor";
const KRONG = "106 110 203 305 403 502 509 603 708 709 811 812 813 904 1002 1105 1308 1410 1505 1602 1710 1715 1801 1805 1806 1904 2006 2008 2108 2204 2302 2401 2506".split(" ");
const code = (x) => String(+x.c), only = (process.env.ONLY || "").split(/[ ,]+/).filter(Boolean);
const u = await (await fetch("https://api.tavily.com/usage", { headers: { Authorization: "Bearer " + KEY } })).json(); console.log("DIS credits " + JSON.stringify(u.account || u.key || u).slice(0, 300));
if (process.env.ONLY === "dry") process.exit(0);
const list = A.D.filter((x) => only.length ? only.includes(code(x)) : what !== "governor" || !Y.includes(`"${x.c}|`)).slice(0, 210);
const sq = (s) => s.replace(/[\u200b\u200c\u200d]/g, "").replace(/្ដ/g, "្ត").replace(/\s+/g, " ");
const one = async (d) => {
  const c = code(d), pp = c.startsWith("12") && c.length === 4, kind = pp ? "ខណ្ឌ" : KRONG.includes(c) ? "ក្រុង" : "ស្រុក", P = A.P.find((p) => +p.c === Math.floor(+c / 100)), km = d.km.replace(/\s/g, ""), pv = (pp ? "រាជធានី" : "ខេត្ត") + P.km;
  const query = what === "contact" ? `រដ្ឋបាល${kind}${km} ${pv} អាសយដ្ឋាន លេខទូរស័ព្ទ ទំនាក់ទំនង` : `អភិបាល${kind}${km} ${pv}`;
  const r = await fetch("https://api.tavily.com/search", { method: "POST", headers: { "Content-Type": "application/json", Authorization: "Bearer " + KEY },
    body: JSON.stringify({ query, max_results: 15, country: "cambodia", ...(what === "contact" ? {} : { time_range: "year" }), exclude_domains: WEB_NO, include_raw_content: "text" }) });
  if (!r.ok) return `DIS == ${c} ${d.en} | ${kind}${km} | ${P.km} | HTTP ${r.status}`;
  const out = [], L = (await r.json()).results || [], sp = [...sq(km)].join(" ?"), office = what === "contact" ? new RegExp(`(សាលា|រដ្ឋបាល) ?${kind} ?${sp}`, "g") : new RegExp(`អភិបាល ?(នៃ ?គណៈ ?អភិបាល ?)?(${kind}|ស្រុក|ក្រុង|ខណ្ឌ) ?${sp}`, "g");
  for (const x of L) {
    const t = sq(`${x.title} . ${x.raw_content || x.content || ""}`), day = t.match(/ទី ?[០-៩\d]{1,2} ?ខែ ?[ក-៝]+ ?(ឆ្នាំ ?[០-៩\d]{4})?/)?.[0] || "", seen = new Set(); let n = 0;
    for (const m of t.matchAll(office)) {
      if (what === "contact") {
        const near = t.slice(Math.max(0, m.index - 150), m.index + 350); if (!/(\+?855|0)[ .-]?\d{2}[ .-]?\d{3}|០[០-៩]{2} ?[០-៩]{3}|អាសយដ្ឋាន/.test(near)) continue;
        out.push(`DIS   @ ${near.slice(0, 480)} | ${decodeURI(x.url).slice(0, 130)}`); if (++n === 1) break; continue;
      }
      const before = t.slice(Math.max(0, m.index - 48), m.index); if (/រង ?(នៃ ?គណៈ ?)?$|អតីត ?$/.test(before)) continue;
      const k = before.slice(-24); if (seen.has(k)) continue; seen.add(k);
      out.push(`DIS   = ${before}[${m[0]}]${t.slice(m.index + m[0].length, m.index + m[0].length + 42)} | ${day} ${(x.published_date || "").slice(0, 16)} | ${decodeURI(x.url).slice(0, 110)}`); if (++n === 2) break;
    }
  }
  return [`DIS == ${c} ${d.en} | ${kind}${km} | ${P.km} | ${L.length} pages, ${out.length} hits`, ...out.slice(0, what === "contact" ? 4 : 7)].join("\n");
};
for (let i = 0; i < list.length; i += 5) { console.log((await Promise.all(list.slice(i, i + 5).map((d) => one(d).catch((e) => `DIS == ${code(d)} ${d.en} | error ${String(e).slice(0, 80)}`)))).join("\n")); await new Promise((f) => setTimeout(f, 1200)); }
