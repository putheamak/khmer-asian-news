// 26 Dec 01:41 (Mak: "It worst"): Ask invented that a professor was an actor. RULE: about a real person ONLY sources speak
// (the editor's notes, Cambodia Publications, Wikipedia, OpenAlex = the open index of research). No source → Ask says so; the AI is not asked.
export const ASK_PERSON = /ជានរណា|ជាអ្នកណា|ជាអ្នកឯណា|ជាមនុស្សបែប|ស្គាល់.{0,12}(លោក|អ្នកស្រី|បណ្ឌិត)|(?<!ពិភព)លោក(?!អ្នក|ិយ)|អ្នកស្រី|សាស្ត្រាចារ្យ|បណ្ឌិត|ឯកឧត្តម|លោកជំទាវ|ប្រវត្តិរូប|គាត់|\bwho('s| is| was| are)\b|\bprof(essor|\.)|\bdr\.? |\b(mr|mrs|ms)\.? |biograph|\b(his|her) (books?|work|papers?|research|job|university)\b/i;
export const askNameNorm = (s) => String(s).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/h/g, "").replace(/(.)\1+/g, "$1").replace(/[^a-z ]+/g, " ").trim().split(/\s+/).filter(Boolean).sort().join(" ");
// A Khmer name and its Latin spelling have the same consonants: ម៉ក់ សិទ្ធិរិទ្ធ = Mak Sithirith = "mk strt". No AI needed, always the same result.
const KH = { ក: "k", ខ: "k", គ: "k", ឃ: "k", ង: "n", ច: "c", ឆ: "c", ជ: "c", ឈ: "c", ញ: "n", ដ: "t", ឋ: "t", ឌ: "t", ឍ: "t", ណ: "n", ត: "t", ថ: "t", ទ: "t", ធ: "t", ន: "n", ប: "p", ផ: "p", ព: "p", ភ: "p", ម: "m", រ: "r", ល: "l", ឡ: "l", វ: "v", ស: "s" };
const one = (s) => s.replace(/(.)\1+/g, "$1");
export const askSkelKm = (t) => one([...String(t)].map((c) => KH[c] || "").join(""));
const LA = { b: "p", d: "t", g: "k", j: "c", w: "v", q: "k", z: "s", f: "p" };
export const askSkelLa = (w) => one(askNameNorm(w).replace(/ng/g, "n").replace(/[aeiouy ]/g, "").replace(/./g, (c) => LA[c] || c));
export function askKnownPeople(chunks, text) {                   // authors of our publications who are named in a Khmer text
  const k = askSkelKm(text), out = new Map();
  for (const a of chunks.flatMap((c) => c.authors || [])) {
    const w = a.replace(/[,.]/g, " ").trim().split(/\s+/).map(askSkelLa).filter(Boolean);
    if (w.length < 2 || w.length > 3 || w.join("").length < 6) continue;
    if ([w, [...w].reverse()].some((x) => k.includes(one(x.join(""))))) out.set(askNameNorm(a), a);
  }
  return [...out.values()].slice(0, 2);
}
// the AI spelled a name from the conversation in another way: the same given name = the person already found
export const askSamePerson = (known, names) => known.filter((a) => a.split(/\s+/).map(askSkelLa).some((w) => w.length >= 3 && names.some((n) => n.split(/\s+/).map(askSkelLa).includes(w))));
export const askNamePrompt = (talk, q) => `Which real person is the last question about? Use the conversation to understand "he", "she", «លោក», «គាត់».
Write ONE line only: the person's name in Latin letters, family name first for Cambodians. For a Khmer name give 4 likely spellings separated by " | ",
the way Cambodians write their names in passports and research papers (example: ហេង សុវណ្ណារិទ្ធ → Heng Sovannarith | Heng Sovanarith | Heng Sovannarit | Heng Sovanarit).
For a famous person or a king give the usual English name (example: Jayavarman VII).
Write NONE when no person is named: a question about who does, wrote or invented something, about a job in general, about yourself, or when the person asking speaks of
a family member or friend without a full name.

${talk}Last question: ${q}`;
export const askNames = (t) => (/^\W*none\b/i.test(t.trim()) ? [] : t.trim().split("\n")[0].split("|").map((x) => x.replace(/["*.]/g, "").trim()).filter((x) => /^[A-Za-z][\p{L}' -]{3,60}$/u.test(x)).slice(0, 5));

const J = async (u) => { const r = await fetch(u, { headers: { "User-Agent": "TapromAsk/1.0 (https://taprom.com)" }, signal: AbortSignal.timeout(5000), cf: { cacheTtl: 86400, cacheEverything: true } }); if (!r.ok) throw new Error("http " + r.status); return r.json(); };
async function openAlex(env, names) {
  const base = env.OPENALEX_BASE || "https://api.openalex.org/", want = new Set(names.map(askNameNorm)), seen = new Map();
  await Promise.all(names.map(async (n) => {
    try {
      for (const a of (await J(`${base}authors?search=${encodeURIComponent(n)}&per-page=8`)).results || [])
        if ([a.display_name, ...(a.display_name_alternatives || [])].some((x) => want.has(askNameNorm(x)))) seen.set(a.id, a);
    } catch (e) { console.log("ask openalex", String(e).slice(0, 80)); }
  }));
  const list = [...seen.values()].sort((a, b) => b.works_count - a.works_count), a = list[0];
  if (!a || a.works_count < 2) return null;
  const id = String(a.id).split("/").pop();
  let works = [];
  try { works = (await J(`${base}works?filter=author.id:${id}&sort=cited_by_count:desc&per-page=12&select=title,publication_year,type,primary_location`)).results || []; } catch (e) { /* the author line is still useful */ }
  const inst = (a.last_known_institutions || []).map((x) => x.display_name).slice(0, 3).join("; "), topics = (a.topics || []).map((x) => x.display_name).slice(0, 6).join("; ");
  const others = list.slice(1).filter((x) => x.works_count >= 5).length;
  return { name: `OpenAlex · ${a.display_name}`, url: `https://openalex.org/${id}`, checked: new Date().toISOString().slice(0, 10), kind: "scholar",
    text: [`OpenAlex, the open index of research, lists the researcher ${a.display_name}: ${a.works_count} works.`, inst && `Last known institution in the index: ${inst}.`, topics && `Research topics: ${topics}.`,
      works.length && "Most cited works:\n" + works.filter((x) => x.title).map((x) => `- ${x.title.replace(/<[^>]+>/g, "")} (${x.publication_year || "?"}${x.primary_location?.source?.display_name ? ", " + x.primary_location.source.display_name : ""})`).join("\n"),
      "The index does not give teaching posts, titles or biography.", others && `Careful: ${others} other researcher(s) have the same name.`].filter(Boolean).join("\n").slice(0, 1900) };
}
// 26 Dec: on the live site OpenAlex sometimes did not answer (one paper shown instead of 74 works): try twice, keep a good answer 30 days
async function openAlexKept(env, names) {
  const k = "oa:" + askNameNorm(names[0] || ""), t = Math.floor(Date.now() / 1000);
  try { const c = await env.DB.prepare("SELECT v FROM ask_cache WHERE k = ? AND at > ?").bind(k, t - 30 * 86400).first(); if (c) return JSON.parse(c.v); } catch (e) { /* no cache */ }
  const v = (await openAlex(env, names)) || (await openAlex(env, names.slice(0, 2)));
  if (v) await env.DB.prepare("INSERT INTO ask_cache (k, v, at) VALUES (?, ?, ?) ON CONFLICT(k) DO UPDATE SET v = excluded.v, at = excluded.at").bind(k, JSON.stringify(v), t).run().catch(() => {});
  return v;
}
// names → the sources that are really about this person
export async function askPeople(env, names, q, km, usable, notes, wikiOf) {
  const want = new Set(names.map(askNameNorm)), chunksPub = usable.filter((c) => c.kind === "pub" && (c.authors || []).some((a) => want.has(askNameNorm(a))));
  const known = chunksPub.flatMap((c) => c.authors).find((a) => want.has(askNameNorm(a)));                       // our own list has the right spelling
  const tries = [...new Set([known, ...names].filter(Boolean))].slice(0, 4);
  const [oa, ...wk] = await Promise.all([openAlexKept(env, tries), ...tries.slice(0, 2).flatMap((n) => [wikiOf(n, true).then((x) => x.map((c) => ({ ...c, exact: true }))), wikiOf(n, false)])]);
  const qn = q.replace(/\s+/g, "");
  const wiki = wk.flat().filter((c, i, all) => all.findIndex((x) => x.url === c.url) === i).filter((c) => {
    if (c.exact) return true;
    const title = c.name.split(" · ").slice(1).join(" · ").replace(/\(.*?\)/g, "").trim();
    const tt = askNameNorm(title).split(" ");
    return [...want].some((n) => n.split(" ").length > 1 && n.split(" ").every((x) => tt.includes(x))) || (/[\u1780-\u17ff]/.test(title) && title.length > 5 && qn.includes(title.replace(/\s+/g, "")));
  });
  return [...notes.slice(0, 2), ...(wiki.some((c) => c.exact) ? wiki.filter((c) => c.exact) : wiki).slice(0, 2), ...(oa ? [oa] : []), ...chunksPub.slice(0, 3)].slice(0, 6);
}
export function askPersonPrompt({ km, picked, talk, q, today, srcText, format }) {
  return `You are «សួរតាព្រហ្ម / Ask Taprom», the assistant of taprom.com. Today is ${today}. The question is about a real person.
- Use ONLY the sources below. Every fact about the person comes from a source and ends with its number, like [1] (digits 0-9).
- Never add or guess a job, title, university, age, family, award or character. What the sources do not say, say plainly: «${km ? "ប្រភពរបស់យើងមិនបានបញ្ជាក់" : "our sources do not say"}».
- What the person asking says about someone is not a source: do not confirm it unless a source does.
- If they ask whether you remember an earlier chat: say in a few words that you cannot see earlier chats, then who this is, with the research topics.
- If an earlier answer in the conversation was wrong, say sorry in one short sentence and give what the sources say.
- You cannot remember or save anything: never promise to.
- Books and papers: list up to 6 of the works in the sources that fit the question, with their year, titles in their original language.
- Party politics, crime cases and private life are not covered: MODE refused.
- Write in ${km ? "plain, polite Khmer; Khmer letters only, except names and titles of works" : "the language of the question"}. The answer first: no greeting, do not introduce yourself. No headings, no bold.
MODE sourced = the sources say something useful about this person or question. MODE none = they do not.

Sources:
${srcText(picked)}

${talk}Question: ${q}
${format("sourced|none|refused")}`;
}
