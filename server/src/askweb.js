// 26 Dec 2026 14:36 (Mak: "yes, keep private first"): Ask may look at today's web through Tavily (free plan: 1,000 searches a month, no bank card).
// Only a helper: our own data and checked answers come first; never for official fees and documents; short answer + link + "not checked by us".
// At most 30 searches a day, so the month never runs out; after that Ask works as before.
export const WEB_DAY = 30;
// no social media (Meta terms; the pages cannot be checked), no betting or coin sites, no machine-translated foreign news (Vietnamese petrol prices)
export const WEB_NO = ["facebook.com", "instagram.com", "tiktok.com", "youtube.com", "x.com", "twitter.com", "t.me", "telegram.me", "threads.net", "reddit.com", "pinterest.com",
  "vietnam.vn", "findglocal.com", "gate.com", "binance.com", "studocu.com", "scribd.com"];
// things that change: the web is asked before the AI. Everything else: the AI itself may ask for the web (MODE web).
export const WEB_FRESH = /\bprices?\b|how much (is|are|does|do)\b|exchange rate|opening hours|(open|close)s? (at|on|today|now)|what time (is|does|do)\b.*\b(open|close|start)|\bweather\b|forecast|timetable|schedule|public holidays?|\b(latest|currently|nowadays|right now)\b|តម្លៃ|អស់ប៉ុន្មាន|អត្រា(ប្តូរ|ប្ដូរ)|ម៉ោង(បើក|បិទ|ធ្វើការ|ចេញដំណើរ)|(បើក|បិទ)(ទ្វារ)?(នៅ)?ម៉ោង|អាកាសធាតុ|កាលវិភាគ|ថ្ងៃឈប់សម្រាក|ចុងក្រោយ(បង្អស់|គេ)?នេះ|បច្ចុប្បន្ននេះ/i;
const WEEK = /ប្រេង|សាំង|ម៉ាស៊ូត|មាស|អត្រា(ប្តូរ|ប្ដូរ)|petrol|gasoline|diesel|\bfuel\b|\bgold\b|exchange rate|(weather|forecast|អាកាសធាតុ).*(today|tomorrow|ថ្ងៃនេះ|ថ្ងៃស្អែក)|(ថ្ងៃនេះ|ស្អែក).*អាកាសធាតុ/i;
export const webRange = (q, office) => (office ? "year" : WEEK.test(q) ? "week" : "");
// nothing personal leaves our server: e-mail addresses, links and long numbers (phone, ID card, account) are taken out
export const webQuery = (q) => String(q).replace(/\S+@\S+/g, " ").replace(/https?:\/\/\S+/g, " ").replace(/[+]?[\d០-៩](?:[\s.-]?[\d០-៩]){6,}/g, " ")
  // search words, not a sentence: with «តើ … ប៉ុន្មាន?» the pages came back without the figure (26 Dec 15:01)
  .replace(/^\s*how much (is|are|does|do)\b/i, "price ").replace(/^\s*(what('s| is| are)( the)?|who('s| is)( the)?|when (is|are|does|do)|can you tell me)\b/i, " ")
  .replace(/(បើក|បិទ)(ទ្វារ)?(នៅ)?ម៉ោង/g, "ម៉ោង$1").replace(/តើ(មាន)?|អស់?ប៉ុន្មាន|ប៉ុន្មាន|ជានរណា|ជាអ្នកណា|ថ្ងៃណាខ្លះ|នៅពេលណា|អ្វីខ្លះ|អ្វី|យ៉ាងណា|យ៉ាងម៉េច|ដែរឬទេ|ដែរទេ|ដែរ(?=\s|$|\?)|[?៖។!]/g, " ")
  .replace(/ចៅហ្វាយ(?=ខេត្ត|ខណ្ឌ|ស្រុក|ក្រុង|រាជធានី)/g, "អភិបាល").replace(/ឈ្មោះ/g, " ")
  .replace(/\s+/g, " ").trim().slice(0, 300);
const host = (u) => { try { return new URL(u).hostname.replace(/^www\./, ""); } catch (e) { return ""; } };
// "who is the governor of …?": the short extract often misses the name → the words around the office, from the page itself (same price)
const aroundOffice = (raw) => {
  const t = String(raw || "").replace(/[\u200b\s]+/g, " "), s = [];
  for (const m of t.matchAll(/អភិបាល|ចៅសង្កាត់|មេឃុំ|governor|minister/gi)) { if (s.length && m.index < s[s.length - 1][1]) continue; s.push([Math.max(0, m.index - 90), m.index + 120]); if (s.length === 6) break; }
  return s.length ? s.map(([a, b]) => t.slice(a, b)).join(" … ") : "";
};
const phnomDay = () => new Date(Date.now() + 7 * 3600e3).toISOString().slice(0, 10);
export async function webUsed(env) {
  const r = await env.DB.prepare("SELECT v FROM bot_settings WHERE k = ?").bind("ask_web_" + phnomDay()).first().catch(() => null);
  return +(r?.v || 0);
}
// → pages [{ name, url, checked, kind: "web", text }], [] when there is nothing, null when the web cannot be asked now
export async function askWeb(env, words, range) {
  const q = webQuery(words), t = Math.floor(Date.now() / 1000), day = phnomDay();
  if (!env.TAVILY_API_KEY || q.length < 4) return null;
  const k = `web|${range}|${q.toLowerCase()}`;
  try {
    const c = await env.DB.prepare("SELECT v FROM ask_cache WHERE k = ? AND at > ?").bind(k, t - (range === "week" ? 3 : 12) * 3600).first();
    if (c) return JSON.parse(c.v);
    await env.DB.prepare("DELETE FROM ask_cache WHERE k LIKE 'web|%' AND at < ?").bind(t - 86400).run();                      // pages are not kept longer than a day
    await env.DB.prepare("DELETE FROM bot_settings WHERE k LIKE 'ask_web_2%' AND k < ?").bind("ask_web_" + day).run();
    const n = await env.DB.prepare("INSERT INTO bot_settings (k, v) VALUES (?, '1') ON CONFLICT(k) DO UPDATE SET v = CAST(CAST(v AS INTEGER) + 1 AS TEXT) RETURNING v").bind("ask_web_" + day).first();
    if (+n.v > WEB_DAY) return null;
    const stop = new AbortController(), timer = setTimeout(() => stop.abort(), 5000);
    const r = await fetch((env.TAVILY_BASE || "https://api.tavily.com") + "/search", { method: "POST", signal: stop.signal, headers: { "Content-Type": "application/json", Authorization: "Bearer " + env.TAVILY_API_KEY },
      body: JSON.stringify({ query: q, max_results: 6, country: "cambodia", exclude_domains: WEB_NO, ...(range === "year" ? { include_raw_content: "text", max_results: 10 } : {}), ...(range ? { time_range: range } : {}) }) }).finally(() => clearTimeout(timer));
    if (!r.ok) {
      console.log("ask web", r.status);
      if ([401, 402, 429, 432, 433].includes(r.status)) await env.DB.prepare("UPDATE bot_settings SET v = ? WHERE k = ?").bind(String(WEB_DAY + 100), "ask_web_" + day).run();      // key refused or the month is used up: rest until tomorrow
      return null;
    }
    const seen = new Set(), out = [];
    for (const x of (await r.json()).results || []) {
      const h = host(x.url), text = (range === "year" && aroundOffice(x.raw_content) || String(x.content || "")).replace(/[ \t]+/g, " ").trim();
      if (!/^https?:/.test(x.url) || !h || text.length < 60 || (x.score ?? 1) < 0.25 || seen.has(x.url) || WEB_NO.some((d) => h === d || h.endsWith("." + d))) continue;
      seen.add(x.url);
      out.push({ name: `${h} · ${String(x.title || h).replace(/\s+/g, " ").trim().slice(0, 100)}`, url: x.url, checked: day, kind: "web", text: (x.published_date ? `(published ${x.published_date}) ` : "") + text.slice(0, 1800) });
      if (out.length === 5) break;
    }
    await env.DB.prepare("INSERT INTO ask_cache (k, v, at) VALUES (?, ?, ?) ON CONFLICT(k) DO UPDATE SET v = excluded.v, at = excluded.at").bind(k, JSON.stringify(out), t).run();
    return out;
  } catch (e) { console.log("ask web", String(e).slice(0, 80)); return null; }
}
// what the AI is told when web pages are among its sources
export const webRules = (today, office) => `
WEB PAGE sources were found on the web a moment ago and nobody has checked them:
- Use MODE sourced only when a page really answers the question; keep to at most 5 short lines and put [n] after each fact. In your own words, never copy sentences.
- Give the figure or name that was asked for (the price itself, not only that it went up or down; the hours themselves). A page that has it answers the question, even when it is
  not the official page.
- A page that gives only a part is useful too: give that part and say what is missing.
- Say from when the information is, only when the page itself gives a date. Today is ${today}: never write today's date as the date of a page.
- For a thing that changes (price, rate, hours${office ? ", who holds a post" : ""}) use the newest page. Pages about another country or another place do not count. No page fits: ${office ? "MODE none and one short sentence" : "MODE general, say honestly that you did not find today's figure, and where to look; never give an old figure as today's"}.${office ? "\n- Give the name only when a page says that this person holds exactly this post (a deputy, អភិបាលរង, is not the holder; ចៅហ្វាយ = អភិបាល = អភិបាល នៃគណៈអភិបាល)." : ""}
`;
export const webNothing = `
We looked on the web a moment ago and found no page that fits. If the question is about something that changes (price, rate, hours, dates), use MODE general, say honestly that you do not
have today's figure and where to look; a usual figure from the past may be given only as "in the past, about …".
`;
// the light AI sometimes writes today's date as the date of the information: that line goes when no page has it
export function webTidy(ans, picked, today) {
  const la = (s) => String(s).replace(/[០-៩]/g, (d) => "០១២៣៤៥៦៧៨៩".indexOf(d)), [y, , d] = today.split("-"), day = String(+d);
  const KMM = ["មករា", "កុម្ភៈ", "មីនា", "មេសា", "ឧសភា", "មិថុនា", "កក្កដា", "សីហា", "កញ្ញា", "តុលា", "វិច្ឆិកា", "ធ្នូ"][+today.slice(5, 7) - 1], ENM = new Date(today).toLocaleDateString("en-US", { month: "long", timeZone: "UTC" });
  const rx = new RegExp(`${today}|(?<!\\d)0?${day}\\s*(ខែ\\s*)?${KMM}|(?<!\\d)0?${day} ${ENM}|${ENM} 0?${day}(?!\\d)`, "i");
  if (!rx.test(la(ans)) || picked.some((c) => rx.test(la(c.text)))) return ans;
  const keep = ans.split("\n").map((l) => l.replace(/\s*\([^()]*\)/g, (m) => (rx.test(la(m)) ? "" : m))).filter((l) => !(rx.test(la(l)) && /ព័ត៌មាន|ទិន្នន័យ|គិតត្រឹម|as of|information|updated/i.test(l) && l.length < 160));
  return keep.join("\n").trim() || ans;
}
