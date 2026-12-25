// «សួរតាព្រហ្ម / Ask Taprom» — finding the right source and the words sent to Gemini (moved out of index.js on 25 Dec 2026 so the
// exam, tools/ask_exam.mjs, uses exactly the same code as the live desk).
export const ASK_TOP = 6;
const ASK_STOP = new Set("the a an and or of to in on for is are was be do does i you my me we it this that what how when where which who can should with from at by as about if not".split(" "));
// One spelling for the pairs Khmer writers mix (ផ្ដល់/ផ្តល់, ឲ្យ/ឱ្យ, ប័ណ្ណ/បណ្ណ), no invisible spaces
export const askNorm = (t) => String(t || "").toLowerCase().replace(/[\u200b-\u200d\ufeff]/g, "").replace(/្ដ/g, "្ត").replace(/ឲ្យ/g, "ឱ្យ").replace(/ប័ណ្ណ|ប័ណ|បណ្ឌបើកបរ/g, (x) => (x === "បណ្ឌបើកបរ" ? "បណ្ណបើកបរ" : "បណ្ណ"));
// 25 Dec (Mak: "answer critical questions"): SEARCH BY MEANING. People use many words for one service («បន្តវីសា», "renew my visa",
// «ធ្វើបង់រត់ម៉ូតូ»…). Each service has its own words in Khmer and English; a source about that service comes first.
export const ASK_TOPICS = {
  "visa-extend": /(visa|ទិដ្ឋាការ|វីសា|ស្នាក់នៅ).*(exten|renew|overstay|expir|longer|retire|បន្ត|ពន្យារ|ហួស|ផុត|អស់សុពលភាព)|(exten|renew|overstay|expir|stay longer|retire\w*|បន្ត|ពន្យារ|ហួស|ផុត).*(visa|ទិដ្ឋាការ|វីសា)|overstay|\be[bgrs] visa/,
  visa: /\bvisas?\b|e-?visa|ទិដ្ឋាការ|វីសា/,
  passport: /passport|លិខិតឆ្លងដែន|ប៉ាស្ព័រ|ប៉ាស្ប៉័រ|ប៉ាស្ព័|ប៉ាស្ប័រ|ផាសស្ព័រ|ផាសស្ប័រ|ប៉ាស់ស្ព័រ/,
  "licence-foreigner": /(foreign|expat|tourist|international|convert|exchange|my country|បរទេស).*(driv|licen[cs]e|បើកបរ|លីសង់)|(driv|licen[cs]e|បើកបរ|លីសង់).*(foreign|expat|tourist|international|convert|my country|បរទេស)/,
  licence: /traffic licen[cs]e?|driv\w* ?(licen[cs]e|test|exam)|licen[cs]e to drive|(motorbike|motorcycle|moto|car) licen[cs]e|បណ្ណបើកបរ|ប្រឡងបើកបរ|លីសង់|លីសាំង|បង់បើកបរ|រៀនបើកបរ/,
  vehicle: /(car|vehicle|motorbike|motorcycle|moto|tuk).*(regist|plate|owner|tax)|number plate|(regist|plate).*(car|vehicle|moto)|ស្លាកលេខ|បណ្ណសម្គាល់|កាតគ្រី|(ចុះបញ្ជី|ផ្ទេរ).*(រថយន្ត|ឡាន|ម៉ូតូ)/,
  "traffic-fine": /traffic|helmet|red light|speeding|(police|driv|road).*\bfine|\bfine.*(police|driv|road|licen)|ពិន័យ.*(ម៉ូតូ|ឡាន|រថយន្ត|មួក|ចរាចរ|បើកបរ|ទូរស័ព្ទ)|ចរាចរណ៍|មួកសុវត្ថិភាព|មួកការពារ|(ម៉ូតូ|ឡាន|មួក|បើកបរ).*(ពិន័យ|ផាក)/,
  birth: /birth|newborn|born|សំបុត្រកំណើត|កំណើត.*(កូន|ទារក|ចុះ)|កូន.*(ទើបកើត|កើត)|បញ្ជាក់កំណើត/,
  marriage: /marr(y|ied|iage)|wedding|death cert|died|being single|អាពាហ៍ពិពាហ៍|រៀបការ|មរណភាព|នៅលីវ|មេម៉ាយ|សំបុត្រការ/,
  "id-card": /\bid ?-?card|identity card|national id|khmer id|អត្តសញ្ញាណបណ្ណ|អត្តសញ្ញាណ|កាត ?អត្ត/,
  residence: /residen(ce|cy|t) ?book|family book|សៀវភៅ ?(ស្នាក់នៅ|គ្រួសារ)|សៀវភៅស្នាក់|ប្តូរលំនៅ/,
  nssf: /nssf|social security|health insurance|ប\.? ?ស\.? ?ស\.?(?![\u1780-\u17ff])|បេឡាជាតិ|សន្តិសុខសង្គម|ធានារ៉ាប់រងសុខភាព/,
  "work-permit": /work ?permit|working without|permit.*(foreigner|work)|work(ing)? (in cambodia|legally|visa)|employment card|foreign (worker|staff|employee)|បណ្ណការងារ|អនុញ្ញាត.*ធ្វើការ|បរទេស.*ធ្វើការ/,
  land: /\bland\b|title deed|hard title|soft title|property|stamp duty|ប្លង់|ដីធ្លី|ទិញដី|(ទិញ|លក់) ?ផ្ទះ|លក់ដី|ផ្ទេរ.*ដី|កម្មសិទ្ធិ|ប្រថាប់ត្រា|សុរិយោដី/,
  tax: /\btax(es)?\b|patent|vat\b|(?<!ប្រ)ពន្ធ|ប៉ាតង់/,
  business: /(regist|start|open|set ?up).*(business|company|shop|enterprise)|business (regist|licen)|ចុះបញ្ជី.*(អាជីវកម្ម|ក្រុមហ៊ុន|ពាណិជ្ជកម្ម|សហគ្រាស|ហាង)|(បើក|បង្កើត).*(ក្រុមហ៊ុន|អាជីវកម្ម|ហាង|សហគ្រាស)/,
};
// No known word in the question («លីសង់», "red light")? One very small Gemini call names the service. Used only then.
export const askTopicPrompt = (q) => `Which ONE Cambodian public service is this question about?
visa = visa to enter; visa-extend = longer stay, overstay; passport = Cambodian passport; licence = driving licence for Cambodians;
licence-foreigner = driving licence for foreigners; vehicle = car or motorbike registration, plates, change of owner; traffic-fine = fines and
traffic police; birth = birth certificate; marriage = marriage, death or single-status certificate; id-card = Khmer national ID card;
residence = residence book, family book, change of address; nssf = social security fund, health cover; work-permit = foreigners working;
land = land or house: title, buying, transfer tax; tax = business tax; business = opening or registering a business;
none = anything else, or not a service (history, news, places, general knowledge, divorce, courts).
Question: ${JSON.stringify(String(q).slice(0, 300))}
Reply with JSON only: {"service":"<one word from the list>"}`;
// 25 Dec: the exam showed the AI sometimes writes its source as [១]: the same source as [1]
export const askCites = (t) => t.replace(/\[[\d០-៩\s,،]+\]/g, (x) => x.replace(/[០-៩]/g, (d) => "០១២៣៤៥៦៧៨៩".indexOf(d)));
export function askTopicsOf(text) {
  const t = askNorm(text).replace(/\s+/g, " "), out = new Set();
  for (const [k, rx] of Object.entries(ASK_TOPICS)) if (rx.test(t)) out.add(k);
  if (out.has("visa-extend")) out.delete("visa");                          // the narrow service wins
  if (out.has("licence-foreigner")) out.delete("licence");
  if (/traffic licen/.test(t)) out.delete("traffic-fine");
  if (out.has("vehicle") || out.has("land")) out.delete("tax");
  return out;
}
export function askTerms(text) {
  const t = askNorm(text), out = new Set();
  for (const w of t.match(/[a-z0-9]{3,}/g) || []) if (!ASK_STOP.has(w)) { out.add(w); if (w.length >= 6) out.add(w.slice(0, 5) + "~"); }   // extend ≈ extension
  for (const run of t.match(/[\u1780-\u17ff]+/g) || []) {            // Khmer has no spaces: 3-letter pieces
    const ch = [...run];
    for (let i = 0; i + 3 <= ch.length; i++) out.add(ch.slice(i, i + 3).join(""));
  }
  return out;
}
export const ASK_OFFICIAL = /visa|passport|permit|licen[cs]e|fee|fees|tax|law|legal|court|fine[sd]?\b|deadline|document|register|registration|immigration|embassy|ministry|police|insurance|nssf|ទិដ្ឋាការ|លិខិតឆ្លងដែន|ប៉ាស្ព័រ|ប៉ាស្ប៉័រ|ពន្ធ|ច្បាប់|ថ្លៃ|ឯកសារ|ចុះបញ្ជី|អាជ្ញាប័ណ្ណ|ប័ណ្ណ|អន្តោប្រវេសន៍|ស្ថានទូត|ពិន័យ|តុលាការ|ក្រសួង|ប៉ូលិស|ធានារ៉ាប់រង|បេឡាជាតិ/i;
// Which sources answer the question: shared words, plus the service it is about; the editor's checked answers first
export function askPick(chunks, q, more = []) {
  const qt = askTerms(q), topics = new Set([...askTopicsOf(q), ...more]), km = /[\u1780-\u17ff]/.test(q);
  const noted = new Set(chunks.filter((c) => c.kind === "note").map((c) => c.name));
  const scored = chunks.filter((c) => !(c.kind === "draft" && noted.has(c.name))).map((c) => {   // Mak's checked answer replaces our draft
    let n = 0;
    for (const w of qt) if (c.terms.has(w)) n++;
    n *= c.kind === "note" ? 1.5 : c.kind === "news" ? 0.7 : c.kind === "pub" ? 0.85 : 1;
    if (c.kind === "note" || c.kind === "draft") {
      if (!c.topics) c.topics = c.topic ? new Set([c.topic]) : askTopicsOf(c.name);
      let hit = false;
      for (const t of topics) if (c.topics.has(t)) hit = true;
      const same = /[\u1780-\u17ff]/.test(c.name) === km;
      if (hit) n = n + (same ? 60 : 25);                                      // the same service, in the reader's language
      else if (topics.size) n *= 0.5;                                         // another service that only shares words
    }
    return { c, n };
  }).filter((x) => x.n >= (qt.size <= 6 ? 2 : 3)).sort((a, b) => b.n - a.n);   // short questions: 2 shared words are enough
  return scored.slice(0, ASK_TOP).map((x) => x.c);
}
export function askPrompt({ km, official, picked, talk, q }) {
  const src = picked.length ? picked.map((c, i) => `[${i + 1}] ${c.kind === "pub" ? "PUBLICATION: " : c.kind === "draft" ? (c.level === "official" ? "OFFICE PAGE: " : "REPORTED: ") : ""}${c.name} (${c.url}, checked ${c.checked || "?"})\n${c.text.slice(0, 1900)}`).join("\n\n") : "(no sources)";
  return `You are «សួរតាព្រហ្ម / Ask Taprom», a careful, friendly information desk for people in Cambodia (Khmer readers and foreigners).
Official question (visa, passport, permits, fees, tax, law, documents, registration…): ${official ? "YES" : "no"}

How to answer:
- If the numbered sources answer the question: MODE sourced. Use only the sources and put the source number after each fact, like [1] (always 0-9, never Khmer digits, in the brackets).
  Wikipedia sources are only for places, history and general facts — never for fees, documents, deadlines or procedures.
  Sources marked PUBLICATION are only short summaries of a report: say what it found and its year, say that details are in the report
  itself, and never add figures that are not in the summary. Never use them for fees, documents, deadlines or procedures.
  Sources marked REPORTED come from a law firm, news or open data, not from the office itself: say "as reported" for their fees and rules.
  When sources disagree, use the editor's note or the office's own page, and mention the difference in one sentence.
- Use only the sources that fit the person's case (Cambodian or foreigner, car or motorbike, first time or renewal). If the case is
  unclear and it changes the answer, give the most likely case first, then ask ONE short question at the end.
- If the sources answer only a part: give that part (MODE sourced), and say clearly which part is not known yet and whom to ask.
- If the sources do not answer it and the question is official: MODE none. Say briefly that there is no checked information yet and
  which official office or website (from the sources, if any) to ask. Never guess fees, dates, documents or deadlines.
- If the sources do not answer it and the question is NOT official: MODE general. Answer from your own general knowledge, without [n],
  and say plainly when you are not sure. No fees, prices, official procedures, legal or medical advice, or doses.
- Party politics, elections, crime cases, celebrities' private lives, betting or lottery, medical treatment or doses: MODE refused,
  and say kindly that this desk does not cover that topic.
Write in ${km ? "plain, polite, everyday Khmer" : "the language of the question"}. Talk like a helpful person at a desk: the answer first, no introduction.
Short — at most 8 sentences. For a procedure use short lines, only those the sources can fill, each starting with "- " and a label:
${km ? "ថ្លៃសេវា៖, ឯកសារ៖, កន្លែងធ្វើ៖, រយៈពេល៖, សាកសួរ៖ (never English labels)" : "Fee:, Documents:, Where:, Time:, Contact:"}. No other formatting: no headings, no bold, no tables.
For official procedures, end with one short line: rules can change, confirm with the office.
Then suggest 3 short, useful next questions the person may want to ask, in the same language.

Sources:
${src}

${talk}Question: ${q}

Reply in EXACTLY this format, nothing before it:
MODE: sourced|general|none|refused
ANSWER:
<the answer>
NEXT:
- <next question>
- <next question>
- <next question>`;
}
