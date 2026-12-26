import { WEB_NO } from "../server/src/askweb.js";
const T = [["អភិបាលស្រុកឈូក អញ្ជើញ",{}],["លោក អភិបាលស្រុកឈូក ខេត្តកំពត",{topic:"news"}],["Chhuk district governor Kampot",{}],["ស្រុកឈូក អភិបាលស្រុក",{time_range:"month"}],["អភិបាលក្រុងសិរីសោភ័ណ អញ្ជើញ",{}],["អភិបាលខណ្ឌដូនពេញ លោក ជា ខេមា",{}]];
for (const [query, o] of T) {
  const r = await fetch("https://api.tavily.com/search", { method: "POST", headers: { "Content-Type": "application/json", Authorization: "Bearer " + process.env.TAVILY_API_KEY }, body: JSON.stringify({ query, max_results: 15, ...(o.topic ? {} : { country: "cambodia" }), time_range: "year", exclude_domains: WEB_NO, include_raw_content: "text", ...o }) });
  const L = (await r.json()).results || []; console.log(`DBG == ${query} ${JSON.stringify(o)} ${L.length}`);
  for (const x of L) { const t = `${x.title} . ${x.raw_content || x.content || ""}`.replace(/[\u200b\s]+/g, " "), i = [...t.matchAll(/អភិបាល ?(នៃ ?គណៈ ?អភិបាល ?)?(ស្រុក|ក្រុង|ខណ្ឌ)|district governor/gi)].slice(0, 2).map((m) => t.slice(Math.max(0, m.index - 35), m.index + 50)); console.log(`DBG  ${decodeURI(x.url).slice(0, 80)} | ${x.title.slice(0, 60)} | raw ${(x.raw_content || "").length} | ${i.join(" … ")}`); }
}
