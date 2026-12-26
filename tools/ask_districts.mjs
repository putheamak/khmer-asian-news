// 26 Dec 23:33 (Mak: "we need all nationwide list", no deputies): the governor of every city, district and khan, read in this year's news.
// No AI here: every page (the province's own site + the big Khmer papers) is read for «<name> អភិបាល(នៃគណៈអភិបាល)ស្រុក<X>», for ALL districts at once; the exact
// words, the date and the link are printed and a person decides. 1 Tavily credit for each search. Workflow "Free web search for Ask": which = ask_districts.
// RANGE = year (default), provinces (2 searches a province), contact, dry   ONLY = district codes (empty = all still missing in ask_offices.yaml)
import fs from "node:fs"; import { WEB_NO } from "../server/src/askweb.js";
const A = JSON.parse(fs.readFileSync("docs/ask-places.json")), Y = fs.readFileSync("ask_offices.yaml", "utf8"), KEY = process.env.TAVILY_API_KEY, mode = process.env.RANGE || "year", only = (process.env.ONLY || "").split(/[ ,]+/).filter(Boolean);
export const KRONG = "0106 0110 0203 0305 0403 0502 0509 0603 0708 0709 0811 0812 0813 0904 1002 1105 1308 1410 1505 1602 1710 1715 1801 1805 1806 1904 2006 2008 2108 2204 2302 2401 2506".split(" ");
const pad = (x) => String(x).padStart(4, "0"), H = { Authorization: "Bearer " + KEY, "Content-Type": "application/json" };
console.log("DIS credits " + JSON.stringify((await (await fetch("https://api.tavily.com/usage", { headers: H })).json()).account || {}).slice(0, 90)); if (mode === "dry") process.exit(0);
const SITE = { "01": "banteaymeanchey", "02": "battambang", "03": "kampongcham", "04": "kampongchhnang", "05": "kampongspeu", "06": "kampongthom", "07": "kampot", "08": "kandal", "09": "kohkong", 10: "kratie", 11: "mondulkiri", 12: "phnompenh", 13: "preahvihear", 14: "preyveng", 15: "pursat", 16: "ratanakiri", 17: "siemreap", 18: "preahsihanouk", 19: "stungtreng", 20: "svayrieng", 21: "takeo", 22: "oddarmeanchey", 23: "kep", 24: "pailin", 25: "tboungkhmum" };
const PRESS = "kampucheathmey.com kohsantepheapdaily.com.kh nokorwatnews.com freshnews.com.kh freshnewsasia.com akp.gov.kh dap-news.com sppthmey.com.kh interior.gov.kh rasmeinews.com thmeythmey.com btv.com.kh tvk.gov.kh information.gov.kh jianhuadaily.com nokorthomdaily.com.kh postkhmer.com khmerload.com cen.com.kh swift-news.com ncdd.gov.kh information.gov.kh".split(" ");
const sq = (s) => s.replace(/[\u200b\u200c\u200d\ufeff]/g, "").replace(/្ដ/g, "្ត").replace(/ណ្ឌ|ន្ឌ/g, "ណ្ឌ").replace(/\s+/g, " ");
const D = A.D.map((x) => { const c = pad(x.c), pp = c.startsWith("12"), km = sq(x.km.replace(/\s/g, "")); return { c, en: x.en, km, raw: x.km, kind: pp ? "ខណ្ឌ" : KRONG.includes(c) ? "ក្រុង" : "ស្រុក", P: A.P.find((p) => p.c.padStart(2, "0") === c.slice(0, 2)) }; });
for (const d of D) d.rx = new RegExp(`អភិបាល ?(ស្តីទី ?)?(នៃ ?គណៈ ?អភិបាល ?|គណៈ ?អភិបាល ?)?${d.kind} ?${[...d.km].map((ch) => ch.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join(" ?")}(?![្ា-៓])`, "g");
const hits = {}, seenUrl = new Set(), dayOf = (t) => t.match(/ទី ?[០-៩\d]{1,2} ?ខែ ?[ក-៝]+ ?(ឆ្នាំ ?[០-៩\d]{4})?/)?.[0] || "";
async function search(query, domains, o = {}) {
  const r = await fetch("https://api.tavily.com/search", { method: "POST", headers: H, body: JSON.stringify({ query, max_results: 20, time_range: "year", include_domains: domains, include_raw_content: "text", ...o }) });
  if (!r.ok) { console.log(`DIS HTTP ${r.status} ${query} ${(await r.text()).slice(0, 120)}`); return []; }
  return ((await r.json()).results || []).filter((x) => !seenUrl.has(x.url) && seenUrl.add(x.url));
}
function read(x) {
  const t = sq(`${x.title} . ${x.raw_content || x.content || ""}`), day = x.day || dayOf(t), url = (x.day ? x.url : decodeURI(x.url)).slice(0, 120);
  for (const d of D) for (const m of t.matchAll(d.rx)) {
    const b = t.slice(Math.max(0, m.index - 55), m.index); if (/រង ?$|អតីត ?$|តំណាង(ឱ្យ|ឲ្យ|ដ៏ខ្ពង់ខ្ពស់)? ?(លោក|ឯកឧត្តម)? ?$/.test(b)) continue;
    const cut = b.split(/លោកជំទាវ|លោកស្រី|ឯកឧត្តម|ឧកញ៉ា|លោក|ឯ\.ឧ/).pop().replace(/(ជា|និងជា|,|៖) ?$/, "").trim(), after = t.slice(m.index + m[0].length, m.index + m[0].length + 34), key = cut.replace(/ /g, "") || "-";
    ((hits[d.c] ||= {})[key] ||= []).push({ b: b.slice(-42), o: m[0], after, day, url, act: !!m[1] });
  }
}
const weak = {}; // papers3: «លោក <name> អភិបាលស្រុក» without the district's name, in a story found by the district's name
function readWeak(x, d) {
  const t = sq(`${x.title} . ${x.raw_content || x.content || ""}`); const at = t.replace(/ /g, "").includes(d.kind + d.km); if (!at) return;
  for (const m of t.matchAll(new RegExp(`(លោកស្រី|លោកជំទាវ|លោក) ?([ក-៝]+(?: [ក-៝]+){0,2}) ?(អភិបាល ?(?:នៃ ?គណៈ ?អភិបាល ?)?(?:${d.kind}|រដ្ឋបាល${d.kind}))(?=[ ។,]|បាន|នេះ|និង|ក៏|ខេត្ត)`, "g"))) {
    if (/រង|តំណាង/.test(m[2])) continue; (weak[d.c] ||= {})[m[2]] ||= `${t.slice(Math.max(0, m.index - 20), m.index + m[0].length + 45)} | ${x.day || dayOf(t)} | ${x.url.slice(0, 90)} | others: ${D.filter((o) => o.P === d.P && o !== d && t.replace(/ /g, "").includes(o.kind + o.km)).map((o) => o.en).slice(0, 4).join(",")}`; }
}
const need = D.filter((d) => only.length ? only.includes(d.c) || only.includes(String(+d.c)) : !Y.includes(`"${d.c}|`)), jobs = [];
const dom = (d) => { const s = SITE[d.P.c.padStart(2, "0")]; return [`${s}.gov.kh`, `${s}.info.gov.kh`]; };
if (mode === "provinces") for (const p of A.P) { const d = { P: p }, n = (p.c === "12" ? "រាជធានី" : "ខេត្ត") + p.km, sub = p.c === "12" ? "ខណ្ឌ" : "ស្រុក ក្រុង"; jobs.push([`អភិបាល${sub} ${n} កិច្ចប្រជុំ`, dom(d)], [`ប្រកាសចូលកាន់មុខតំណែង តែងតាំង ផ្លាស់ប្តូរ អភិបាល${sub} ${n}`, PRESS.concat(dom(d))]); }
else if (mode.startsWith("papers")) {      // the newspapers' own archive search (WordPress), only where robots.txt allows it: free, with the exact day of each story
  const UA = { "User-Agent": "TapromBot/1.0 (+https://taprom.com/)" }, strip = (h) => h.replace(/<[^>]+>/g, " ").replace(/&#8203;|&nbsp;/g, " ").replace(/&[a-z#0-9]+;/g, " "), wide = mode !== "papers";
  const get = (u) => fetch(u, { headers: UA, signal: AbortSignal.timeout(20000) });
  const may = async (h) => { try { const r = await get(h + "/robots.txt"); if (r.status === 404) return true; if (!r.ok) return false; let on = false, ok = true; for (const l of (await r.text()).split(/\r?\n/)) { const m = l.match(/^\s*(user-agent|disallow)\s*:\s*(\S*)/i); if (!m) continue; if (/user/i.test(m[1])) on = m[2] === "*"; else if (on && m[2] && "/wp-json/wp/v2/posts?search=".startsWith(m[2].replace(/\*.*$/, "")) && m[2] !== "") ok = m[2].startsWith("/*") ? ok : false; } return ok; } catch { return false; } };
  const names = (d) => { const a = new Set(); for (const b of [d.raw, d.km, d.raw.replace(/្ត/g, "្ដ"), d.raw.replace(/សំរោង/g, "សំរ៉ោង"), d.raw.replace(/បូរី/g, "បុរី"), d.raw.replace(/បុរី/g, "បូរី"), d.raw.replace(/ឮ/g, "ឭ"), d.raw.replace(/ឯម/g, "ឯម")]) { a.add("អភិបាល" + d.kind + b); if (wide) a.add(d.kind + b); } return [...a]; };
  const HOSTS = wide ? ["https://www.kampucheathmey.com", "https://kohsantepheapdaily.com.kh", "https://sppthmey.com.kh", "https://nokorthomdaily.com.kh", "https://swift-news.com", "https://www.rasmeinews.com", "https://www.jianhuadaily.com", "https://flashnewsdaily.com.kh", "https://kampongcham.gov.kh", "https://www.khmertimeskh.com", "https://khmer.cambojanews.com", "https://oknha.news", "https://www.tnaot.com"] : ["https://www.kampucheathmey.com", "https://kohsantepheapdaily.com.kh", "https://sppthmey.com.kh"];
  if (mode === "papers2") for (const u of ["https://kampongcham.gov.kh/city-district/"]) { const t = sq(strip((await (await get(u)).text()).replace(/<(script|style)[\s\S]*?<\/\1>/g, " "))); console.log("DIS KPC " + t.slice(0, 3500)); }
  if (mode === "papers3") { HOSTS.splice(0, 99, "https://www.kampucheathmey.com", "https://kohsantepheapdaily.com.kh", "https://sppthmey.com.kh", "https://oknha.news", "https://flashnewsdaily.com.kh");
    for (let i = 0; i < need.length; i += 5) { await Promise.all(need.slice(i, i + 5).map(async (d) => { const r = await fetch("https://api.tavily.com/search", { method: "POST", headers: H, body: JSON.stringify({ query: `អភិបាល${d.kind}${d.raw} ខេត្ត${d.P.km}`, max_results: 20, time_range: "year", exclude_domains: WEB_NO, include_raw_content: "text" }) }); if (r.ok) for (const x of (await r.json()).results || []) { read(x); readWeak(x, d); } else console.log("DIS HTTP", r.status); }).map((p) => p.catch(() => 0))); await new Promise((f) => setTimeout(f, 900)); } }
  await Promise.all(HOSTS.map(async (h) => {
    if (!(await may(h))) return console.log(`DIS paper ${h}: robots say no, or it does not answer`);
    let n = 0, bad = 0; const t0 = Date.now(); for (const d of need) for (const q of names(d)) { if (bad > 6 || Date.now() - t0 > 11 * 60e3) break;
      try { const r = await get(`${h}/wp-json/wp/v2/posts?per_page=${wide ? 40 : 15}&after=2025-12-26T00:00:00&_fields=title,content,date,link&search=${encodeURIComponent(q)}`); if (!r.ok) { bad++; continue; }
        for (const x of await r.json()) if (!seenUrl.has(x.link)) { seenUrl.add(x.link); n++; const y = { title: strip(x.title.rendered), raw_content: strip(x.content.rendered), url: x.link, day: x.date.slice(0, 10) }; read(y); if (wide) readWeak(y, d); } bad = 0; } catch { bad++; }
      await new Promise((f) => setTimeout(f, 500)); }
    console.log(`DIS paper ${h} ${n} stories${bad > 6 ? " (stopped answering)" : ""}`); }));
} else for (const d of need) jobs.push([`លោក អភិបាល នៃគណៈអភិបាល${d.kind}${d.raw}`, dom(d).concat(PRESS)]);
console.log(`DIS searches: ${jobs.length}`);
let pages = 0;
for (let i = 0; i < jobs.length; i += 5) { for (const L of await Promise.all(jobs.slice(i, i + 5).map(([q, s]) => search(q, s).catch(() => [])))) for (const x of L) { pages++; read(x); } await new Promise((f) => setTimeout(f, 900)); }
for (const [c, o] of Object.entries(weak)) for (const [n, w] of Object.entries(o).slice(0, 6)) console.log(`DIS WEAK ${c} ${n} :: ${w}`);
console.log(`DIS pages read: ${pages}, districts with a hit: ${Object.keys(hits).length}`);
for (const d of D) { const h = hits[d.c]; if (!h) { if (need.includes(d)) console.log(`DIS == ${d.c} ${d.en} ${d.kind}${d.km} | none`); continue; }
  console.log(`DIS == ${d.c} ${d.en} ${d.kind}${d.km} | ${d.P.km}`);
  for (const [k, l] of Object.entries(h).sort((a, b) => b[1].length - a[1].length).slice(0, 6)) { const u = [...new Map(l.map((x) => [x.url, x])).values()]; console.log(`DIS   ${u.length}x ${k}${l[0].act ? " (ACTING)" : ""} :: ${u.slice(0, 2).map((x) => `${x.b}[${x.o}]${x.after} | ${x.day} | ${x.url}`).join("  ##  ")}`); } }
