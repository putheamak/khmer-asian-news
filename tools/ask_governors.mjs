// 26 Dec 15:18 (Mak: «ចៅហ្វាយខេត្តកោះកុងឈ្មោះអ្វី?»): the governors of all provinces, read once from this year's news, so Ask answers from our own list.
// Public offices only. 1 Tavily credit for each province. Prints the words around "governor of <province>"; a person decides.
import fs from "node:fs"; import { WEB_NO } from "../server/src/askweb.js";
const P = JSON.parse(fs.readFileSync("docs/ask-places.json")).P, skip = /ភ្នំពេញ/;
const only = (process.env.ONLY || "").split(",").filter(Boolean);
for (const p of P) {
  const km = p.km.replace(/^(រាជធានី|ខេត្ត)/, ""); if (skip.test(km) || (only.length && !only.includes(p.en))) continue;
  const r = await fetch("https://api.tavily.com/search", { method: "POST", headers: { "Content-Type": "application/json", Authorization: "Bearer " + process.env.TAVILY_API_KEY },
    body: JSON.stringify({ query: `អភិបាលនៃគណៈអភិបាលខេត្ត${km}`, max_results: 10, country: "cambodia", time_range: process.env.RANGE || "month", exclude_domains: WEB_NO, include_raw_content: "text" }) });
  const d = await r.json(); console.log(`GOV == ${p.en} | ${km} | ${(d.results || []).length} pages`);
  const n = {};
  for (const x of d.results || []) {
    const t = `${x.title} . ${x.raw_content || x.content || ""}`.replace(/[\u200b\s]+/g, " ");
    const day = t.match(/ថ្ងៃ\S{0,14} ?ទី ?[០-៩\d]{1,2} ?ខែ ?[ក-៝]+ ?(ឆ្នាំ ?[^ ]{0,20})?/)?.[0] || "";
    for (const m of t.matchAll(new RegExp(`(.{0,60})(?<!រង)(?<!រងនៃគណៈ)អភិបាល ?(នៃ ?គណៈ ?អភិបាល)? ?ខេត្ត ?${km}(.{0,25})`, "g"))) { if (/អភិបាលរង.{0,8}$/.test(m[1])) continue; const nm = m[1].match(/(ឯកឧត្តម|លោកជំទាវ|លោក|លោកស្រី)\S* ?([^។,]{3,40})$/); const k = (nm ? nm[0] : "…" + m[1].slice(-40)).trim(); (n[k] ||= { c: 0, u: x.url, day }).c++; }
  }
  for (const [k, v] of Object.entries(n).sort((a, b) => b[1].c - a[1].c).slice(0, 5)) console.log(`GOV   ${v.c}x ${k} | ${v.day} | ${v.u.slice(0, 110)}`);
}
