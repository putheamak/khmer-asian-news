// 26 Dec: does the page text itself (include_raw_content, same price) hold the figure that the short extract misses? Test questions only.
import { webQuery, WEB_NO } from "../server/src/askweb.js";
const Q = [["តម្លៃប្រេងសាំងថ្ងៃនេះនៅកម្ពុជា ប៉ុន្មាន?", "week", /[៣3][\s,.]?[៩9][០0]{2}|រៀល/g], ["តើមន្ទីរពេទ្យកាល់ម៉ែតបើកម៉ោងប៉ុន្មាន?", "", /24 ?h|២៤ ?ម៉ោង|ម៉ោងដំណើរការ/gi], ["អត្រាប្តូរប្រាក់ដុល្លារមករៀលថ្ងៃនេះ ប៉ុន្មាន?", "week", /[4៤][,.]?[0០][\d០-៩]{2}/g]];
for (const [q, range, rx] of Q) {
  const w = webQuery(q), t = Date.now(), r = await fetch("https://api.tavily.com/search", { method: "POST", headers: { "Content-Type": "application/json", Authorization: "Bearer " + process.env.TAVILY_API_KEY }, body: JSON.stringify({ query: w, max_results: 6, country: "cambodia", exclude_domains: WEB_NO, include_raw_content: "text", include_usage: true, ...(range ? { time_range: range } : {}) }) });
  const d = await r.json(); console.log("RAW Q", w, "|", Date.now() - t, "ms", JSON.stringify(d.usage || d));
  for (const x of d.results || []) console.log("RAW  ", x.url.slice(0, 80), "score", (x.score || 0).toFixed(2), "| extract", (x.content || "").length, JSON.stringify((x.content || "").match(rx)?.slice(0, 4) || []), "| page", (x.raw_content || "").length, JSON.stringify((x.raw_content || "").match(rx)?.slice(0, 4) || []));
}
