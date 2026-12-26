// 26 Dec 15:18 (Mak: «ចៅហ្វាយខេត្តកោះកុងឈ្មោះអ្វី?»): the governors of all provinces, read once from this year's news, so Ask answers from our own list.
// Public offices only. 1 Tavily credit for each province. The free AI reads the pages; every name is printed with the exact words of the page, and a person decides.
import fs from "node:fs"; import { WEB_NO } from "../server/src/askweb.js";
const A = JSON.parse(fs.readFileSync("docs/ask-places.json")), khan = process.env.RANGE === "khans", P = khan ? A.D.filter((x) => x.c.startsWith("12")) : A.P, only = (process.env.ONLY || "").split(",").filter(Boolean), sq = (s) => s.replace(/[\u200b\s]+/g, "").replace(/្ដ/g, "្ត");
for (const p of P) {
  if (only.length && !only.includes(p.en)) continue;
  const cap = /ភ្នំពេញ/.test(p.km), km = p.km.replace(/^(រាជធានី|ខេត្ត|ខណ្ឌ)/, ""), place = (khan ? "ខណ្ឌ" : cap ? "រាជធានី" : "ខេត្ត") + km;
  const r = await fetch("https://api.tavily.com/search", { method: "POST", headers: { "Content-Type": "application/json", Authorization: "Bearer " + process.env.TAVILY_API_KEY },
    body: JSON.stringify({ query: `អភិបាល${place} អញ្ជើញ`, max_results: 12, country: "cambodia", time_range: khan ? "year" : process.env.RANGE || "year", exclude_domains: WEB_NO, include_raw_content: "text" }) });
  const L = ((await r.json()).results || []).map((x) => ({ u: x.url, t: `${x.title} . ${x.raw_content || x.content || ""}`.replace(/[\u200b\s]+/g, " ") }));
  const cut = L.map((x, i) => { const s = []; for (const m of x.t.matchAll(/អភិបាល/g)) { if (s.length && m.index < s[s.length - 1][1]) continue; s.push([Math.max(0, m.index - 90), m.index + 110]); if (s.length === 5) break; } const day = x.t.match(/ទី ?[០-៩\d]{1,2} ?ខែ ?[ក-៝]+ ?(ឆ្នាំ ?[០-៩\d]{4})?/)?.[0] || ""; return s.length ? `[${i + 1}] (${day}) ${s.map(([a, b]) => x.t.slice(a, b)).join(" … ")}` : ""; }).filter(Boolean).join("\n");
  const prompt = `From these pieces of Cambodian news, who is named as the governor (អភិបាល, អភិបាលនៃគណៈអភិបាល) of ${place} (${p.en})? NOT a deputy (អភិបាលរង), NOT a former governor, NOT another province.\nReply as JSON only: {"names":[{"name":"<name in Khmer without title>","title":"<title used>","page":<number>,"quote":"<the exact words of the page, max 25 words, with the name and the office>","date":"<date>"}]}. One entry for each page that says it.\n\n${cut.slice(0, 14000)}`;
  let o = null, why = "";
  for (const m of ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]) { const g = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${m}:generateContent`, { method: "POST", headers: { "Content-Type": "application/json", "x-goog-api-key": process.env.K }, body: JSON.stringify({ contents: [{ parts: [{ text: prompt }] }], generationConfig: { responseMimeType: "application/json", temperature: 0 } }) }); if (g.ok) { try { o = JSON.parse((await g.json()).candidates[0].content.parts.map((x) => x.text || "").join("")); break; } catch (e) { why = String(e); } } else why = g.status; }
  console.log(`GOV == ${p.en} | ${km} | ${L.length} pages ${o ? "" : "AI " + why}`);
  const n = {}; for (const x of o?.names || []) { const pg = L[x.page - 1], real = pg && sq(pg.t).includes(sq(x.quote)) && sq(x.quote).includes(sq(x.name)); (n[sq(x.name)] ||= []).push({ ...x, real, u: pg?.u }); }
  for (const l of Object.values(n)) { const ok = l.filter((x) => x.real); console.log(`GOV   ${l.length} pages, ${ok.length} exact: ${l[0].title} ${l[0].name}`); for (const x of (ok.length ? ok : l).slice(0, 2)) console.log(`GOV      ${x.real ? "=" : "?"} ${x.date} | ${x.quote.slice(0, 170)} | ${decodeURI(x.u || "").slice(0, 100)}`); }
  await new Promise((f) => setTimeout(f, 5000));
}
