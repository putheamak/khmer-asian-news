// 26 Dec 14:31: Tavily finds pages, the free Gemini writes: what would Ask answer? Test questions only (the log is public).
const NO = ["facebook.com", "youtube.com", "tiktok.com", "instagram.com", "x.com", "telegram.me", "t.me"];
const Q = [["អភិបាលខណ្ឌទួលគោក ឈ្មោះអ្វី", "year"], ["តម្លៃប្រេងសាំងថ្ងៃនេះនៅកម្ពុជា", "week"], ["តម្លៃប្រេងសាំងថ្ងៃនេះនៅកម្ពុជា", "month"], ["ម៉ោងបើកមន្ទីរពេទ្យកាល់ម៉ែត", ""], ["លេខទូរស័ព្ទសាលាខណ្ឌសែនសុខ", ""],
  ["ប៉ុស្តិ៍នគរបាលរដ្ឋបាលគោកឃ្លាង ខណ្ឌសែនសុខ លេខទូរស័ព្ទ", ""], ["អភិបាលខេត្តសៀមរាបបច្ចុប្បន្ន ជានរណា", "year"], ["អត្រាប្តូរប្រាក់ដុល្លារមករៀលថ្ងៃនេះ", "week"], ["What is the weather in Siem Reap in January?", ""], ["ថ្ងៃឈប់សម្រាកបុណ្យជាតិ ២០២៧ កម្ពុជា", ""]];
const today = new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10);
for (const [q, range] of Q) {
  const t0 = Date.now();
  const r = await fetch("https://api.tavily.com/search", { method: "POST", headers: { "Content-Type": "application/json", Authorization: "Bearer " + process.env.TAVILY_API_KEY }, body: JSON.stringify({ query: q, max_results: 5, country: "cambodia", exclude_domains: NO, include_usage: true, ...(range ? { time_range: range } : {}) }) });
  if (!r.ok) { console.log("WEB error", r.status, (await r.text()).slice(0, 200)); continue; }
  const d = await r.json(), L = d.results || [], t1 = Date.now();
  const p = `Today is ${today}. Answer in the language of the question, in at most 3 short lines, ONLY from these web pages, with [n] after each fact. Say the date of the information when the page shows it. If the pages do not answer it, or the date is unclear for something that changes, say so honestly.\n\n${L.map((x, i) => `[${i + 1}] ${x.title} (${x.url}) ${x.published_date || ""}\n${(x.content || "").slice(0, 1800)}`).join("\n\n")}\n\nQuestion: ${q}`;
  let a = "";
  for (const m of ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]) {
    const g = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${m}:generateContent`, { method: "POST", headers: { "Content-Type": "application/json", "x-goog-api-key": process.env.K }, body: JSON.stringify({ contents: [{ parts: [{ text: p }] }] }) });
    if (g.ok) { a = (await g.json()).candidates?.[0]?.content?.parts?.map((x) => x.text || "").join("") || ""; if (a) { a = m.slice(7, 10) + " " + a; break; } } else a = "AI " + g.status;
  }
  console.log(`WEB Q ${q} (${range || "any time"}) search ${t1 - t0}ms, all ${Date.now() - t0}ms, credits ${JSON.stringify(d.usage || "")}`);
  console.log("WEB A " + a.replace(/\n+/g, " / ")); L.forEach((x, i) => console.log(`WEB   [${i + 1}] ${x.url.slice(0, 110)} ${x.published_date || ""}`));
}
