// «សួរតាព្រហ្ម / Ask Taprom» — finding the right source and the words sent to Gemini (moved out of index.js on 25 Dec 2026 so the
// exam, tools/ask_exam.mjs, uses exactly the same code as the live desk).
const ASK_STOP = new Set("the a an and or of to in on for is are was be do does i you my me we it this that what how when where which who can should with from at by as about if not".split(" "));
// One spelling for the pairs Khmer writers mix (ផ្ដល់/ផ្តល់, ឲ្យ/ឱ្យ, ប័ណ្ណ/បណ្ណ), no invisible spaces
export const askNorm = (t) => String(t || "").toLowerCase().replace(/[\u200b-\u200d\ufeff]/g, "").replace(/្ដ/g, "្ត").replace(/ឲ្យ/g, "ឱ្យ").replace(/ប័ណ្ណ|ប័ណ|បណ្ឌបើកបរ/g, (x) => (x === "បណ្ឌបើកបរ" ? "បណ្ណបើកបរ" : "បណ្ណ"));
// 25 Dec (Mak: "answer critical questions"): SEARCH BY MEANING. People use many words for one service («បន្តវីសា», "renew my visa",
// «ធ្វើបង់រត់ម៉ូតូ»…). Each service has its own words in Khmer and English; a source about that service comes first.
export const ASK_TOPICS = {
  "visa-extend": /(visa|ទិដ្ឋាការ|វីសា|ស្នាក់នៅ).*(exten|renew|overstay|expir|longer|retire|បន្ត|ពន្យារ|ហួស|ផុត|អស់សុពលភាព)|(exten|renew|overstay|expir|stay longer|retire\w*|បន្ត|ពន្យារ|ហួស|ផុត).*(visa|ទិដ្ឋាការ|វីសា)|overstay|\be[bgrs] visa/,
  visa: /\bvisas?\b|e-?visa|ទិដ្ឋាការ|វីសា/,
  passport: /passport|លិខិតឆ្លងដែន|ប៉ាស្ព័រ|ប៉ាស្ប៉័រ|ប៉ាស្ព័|ប៉ាស្ប័រ|ផាសស្ព័រ|ផាសស្ប័រ|ប៉ាស់ស្ព័រ/,
  "licence-foreigner": /(foreign|expat|tourist|international|convert|exchange|chang(e|ing) my|my country|french|american|british|australian|chinese|korean|japanese|thai|vietnamese|german|បរទេស).*(driv|licen[cs]e|បើកបរ|លីសង់)|(driv|licen[cs]e|បើកបរ|លីសង់).*(foreign|expat|tourist|international|convert|my country|បរទេស)/,
  licence: /traffic licen[cs]e?|driv\w* ?(licen[cs]e|test|exam)|licen[cs]e to drive|(motorbike|motorcycle|moto|car) licen[cs]e|បណ្ណបើកបរ|ប្រឡងបើកបរ|លីសង់|លីសាំង|បង់បើកបរ|រៀនបើកបរ/,
  "vehicle-transfer": /(transfer|put).{0,20}(car|vehicle|motorbike|motorcycle|moto)\b|(រថយន្ត|ឡាន|ម៉ូតូ).*ម្ចាស់ដើម|(transfer|chang\w*|new).{0,30}(owner|name).{0,30}(car|vehicle|moto|bike)|(car|vehicle|moto|bike).{0,40}(transfer|owner|(chang\w*|new) name)|(lost|lose|stolen|missing).{0,30}(plate|registration card|vehicle card)|plate.{0,20}(lost|stolen|missing)|(ផ្ទេរ|កាត់ឈ្មោះ|កាត់ឈ្មោះ|ប្តូរឈ្មោះ|ប្តូរម្ចាស់).*(រថយន្ត|ឡាន|ម៉ូតូ|យានយន្ត|កាតគ្រី)|(រថយន្ត|ឡាន|ម៉ូតូ|យានយន្ត|កាតគ្រី).*(ផ្ទេរ|កាត់ឈ្មោះ|ប្តូរឈ្មោះ|ប្តូរម្ចាស់)|(បាត់|ធ្លាក់|ជ្រុះ).*(ស្លាកលេខ|ផ្លាកលេខ|កាតគ្រី|បណ្ណសម្គាល់)|(ស្លាកលេខ|ផ្លាកលេខ|កាតគ្រី|បណ្ណសម្គាល់).*(បាត់|ធ្លាក់|ជ្រុះ)/,   // 28 Dec (Mak, page 7)
  vehicle: /(car|vehicle|motorbike|motorcycle|moto|tuk).*(regist|plate|owner|tax)|number plate|(regist|plate).*(car|vehicle|moto)|ស្លាកលេខ|ផ្លាកលេខ|បណ្ណសម្គាល់|កាតគ្រី|(ចុះបញ្ជី|ផ្ទេរ).*(រថយន្ត|ឡាន|ម៉ូតូ)/,
  "traffic-fine": /ផាក.*(ម៉ូតូ|ឡាន|រថយន្ត|មួក|ភ្លើង|ល្បឿន|ស្រវឹង)|ភ្លើងក្រហម|បើក.*ស្រវឹង|\bfine[ds]?\b (for|on|if|when).*(car|motorbike|motorcycle|moto|vehicle|plate|phone|seat ?belt|drunk)|(plate|seat ?belt|drunk driv\w*|motorbike|motorcycle).*\bfine[ds]?\b|traffic|helmet|red light|speeding|(police|driv|road).*\bfine|\bfine.*(police|driv|road|licen)|ពិន័យ.*(ម៉ូតូ|ឡាន|រថយន្ត|មួក|ចរាចរ|បើកបរ|ទូរស័ព្ទ)|ចរាចរណ៍|មួកសុវត្ថិភាព|មួកការពារ|(ម៉ូតូ|ឡាន|មួក|បើកបរ).*(ពិន័យ|ផាក)/,
  birth: /birth|newborn|born|សំបុត្រកំណើត|កំណើត.*(កូន|ទារក|ចុះ)|កូន.*(ទើបកើត|កើត)|បញ្ជាក់កំណើត/,
  marriage: /marr(y|ied|iage)|wedding|death cert|died|being single|អាពាហ៍ពិពាហ៍|រៀបការ|មរណភាព|នៅលីវ|មេម៉ាយ|សំបុត្រការ/,
  "id-lost": /(បាត់|ខូច|របក|រហែក|lost|lose|stolen|damaged).{0,30}(អត្តសញ្ញាណ|កាត ?អត្ត|\bid\b|identity card)|(អត្តសញ្ញាណបណ្ណ|អត្តសញ្ញាណ|\bid card|identity card).{0,30}(បាត់|ខូច|របក|lost|stolen|damaged)/,
  "id-card": /\bid ?-?card|identity card|national id|khmer id|អត្តសញ្ញាណបណ្ណ|អត្តសញ្ញាណ|កាត ?អត្ត/,
  residence: /residen(ce|cy|t) ?book|family book|សៀវភៅ ?(ស្នាក់នៅ|គ្រួសារ)|សៀវភៅស្នាក់|ប្តូរលំនៅ/,
  nssf: /nssf|social security|health insurance|ប\.? ?ស\.? ?ស\.?(?![\u1780-\u17ff])|បេឡាជាតិ|សន្តិសុខសង្គម|ធានារ៉ាប់រងសុខភាព/,
  "work-permit": /work ?permit|working without|permit.*(foreigner|work)|work(ing)? (in cambodia|legally|visa)|employment card|foreign (worker|staff|employee)|បណ្ណការងារ|អនុញ្ញាត.*ធ្វើការ|បរទេស.*ធ្វើការ/,
  land: /\bland\b|title deed|hard title|soft title|property|stamp duty|ប្លង់|ដីធ្លី|ទិញដី|(ទិញ|លក់) ?ផ្ទះ|លក់ដី|ផ្ទេរ.*ដី|កម្មសិទ្ធិ|ប្រថាប់ត្រា|សុរិយោដី/,
  tax: /\btax(es)?\b|patent|vat\b|(?<!ប្រ|និ|សម្|ចំ)ពន្ធ|ប៉ាតង់/,
  "business-duties": /(after|once|already).*(open|regist|start).*(business|company|shop)|(obligation|dut(y|ies)|requirement|required|legally|law).*(business|company|shop|compan)|(business|company|shop).*(obligation|dut(y|ies)|required|legally)|(ក្រោយ|រួចហើយ).*(អាជីវកម្ម|ក្រុមហ៊ុន)|កាតព្វកិច្ច.*(អាជីវកម្ម|ក្រុមហ៊ុន|ហាង)|(អាជីវកម្ម|ក្រុមហ៊ុន|ហាង).*កាតព្វកិច្ច/,
  "business-licence": /(restaurant|caf[eé]|coffee shop|hotel|guesthouse|pharmacy|clinic|factory|handicraft|bakery|online (shop|store|selling)|e-?commerce|tourism).*(licen[cs]e|permit|open|start|regist)|(licen[cs]e|permit|open|start|regist)\w*.*(restaurant|caf[eé]|coffee shop|hotel|guesthouse|pharmacy|clinic|factory|handicraft|bakery|online|e-?commerce|tourism)|(បើក|អាជ្ញាបណ្ណ|ច្បាប់).*(ភោជនីយដ្ឋាន|កាហ្វេ|សណ្ឋាគារ|ផ្ទះសំណាក់|ឱសថស្ថាន|គ្លីនិក|រោងចក្រ|សិប្បកម្ម|អនឡាញ|ហាងបាយ)/,
  "patent-tax": /patent tax|ប៉ាតង់/,
  "salary-tax": /(salary|income|payroll|wage).*tax|tax.*(salary|income|wage)|ពន្ធ.*(បៀវត្ស|ប្រាក់ខែ|ចំណូល)|(បៀវត្ស|ប្រាក់ខែ).*ពន្ធ/,
  employer: /regist\w*.{0,20}(new )?(employees?|workers?|staff)|(ចុះបញ្ជី|ចុះឈ្មោះ).{0,12}(បុគ្គលិក|កម្មករ)|បុគ្គលិកថ្មី|(hir(e|ing)|employ|recruit).*(staff|worker|people|maid|someone|employee)|employer|domestic worker|ជួល(បុគ្គលិក|កម្មករ|អ្នកបម្រើ)|និយោជក/,
  labour: /minimum wage|working hours|overtime|annual leave|sick leave|maternity leave|severance|labou?r law|fired|dismiss|ប្រាក់ឈ្នួល|ប្រាក់ខែអប្បបរមា|ម៉ោងធ្វើការ|ច្បាប់ការងារ|ឈប់សម្រាកប្រចាំឆ្នាំ|បណ្តេញចេញពីការងារ|បញ្ឈប់ពីការងារ/,
  "property-foreigner": /condo|strata|(foreign|expat).*(buy|own|rent|lease|house|land|property)|(buy|own|lease).*(foreign|expat)|ខុនដូ|បរទេស.*(ទិញ|ជួល).*(ផ្ទះ|ដី|ខុនដូ|អចលនទ្រព្យ)|(ទិញ|ជួល).*(ផ្ទះ|ដី).*បរទេស/,
  trademark: /trade ?mark|brand name|(regist|protect).*(logo|brand)|ពាណិជ្ជសញ្ញា|ចុះ(បញ្ជី)?.*(ម៉ាក|ឡូហ្គោ|យីហោ)|(ម៉ាក|ឡូហ្គោ).*(ចុះបញ្ជី|ការពារ)/,
  "criminal-record": /criminal record|police (clearance|certificate|check)|background check|ថ្កោលទោស|ថ្កុំទោស/,
  fpcs: /fpcs|foreigners? presen|(landlord|hotel|guesthouse).*regist.*(foreign|tenant|guest)|ចុះឈ្មោះ.*(ជនបរទេស|ភ្ញៀវបរទេស)|(ម្ចាស់ផ្ទះ|ផ្ទះជួល).*បរទេស/,
  construction: /(construction|building) permit|permi(t|ssion).*(build|construct)|build.*(house|home).*(permit|permission|allowed)|(ច្បាប់|អនុញ្ញាត|លិខិត).*(សាងសង់|សង់ផ្ទះ|សំណង់)|សង់ផ្ទះ.*(ច្បាប់|អនុញ្ញាត)/,
  business: /(regist|start|open|set ?up).*(business|company|shop|enterprise)|business (regist|licen)|ចុះបញ្ជី.*(អាជីវកម្ម|ក្រុមហ៊ុន|ពាណិជ្ជកម្ម|សហគ្រាស|ហាង)|(បើក|បង្កើត).*(ក្រុមហ៊ុន|អាជីវកម្ម|ហាង|សហគ្រាស)/,
};
// 25 Dec: the exam showed the AI sometimes writes its source as [១]: the same source as [1]
export const askCites = (t) => t.replace(/\[[\d០-៩\s,،]+\]/g, (x) => x.replace(/[០-៩]/g, (d) => "០១២៣៤៥៦៧៨៩".indexOf(d)));
export function askTopicsOf(text) {
  const t = askNorm(text).replace(/\s+/g, " "), out = new Set();
  for (const [k, rx] of Object.entries(ASK_TOPICS)) if (rx.test(t)) out.add(k);
  if (out.has("visa-extend")) out.delete("visa");                          // the narrow service wins
  if (out.has("licence-foreigner")) out.delete("licence");
  if (/traffic licen/.test(t)) out.delete("traffic-fine");
  if (out.has("id-lost")) out.delete("id-card");
  if (out.has("patent-tax") || out.has("salary-tax")) out.delete("tax");
  if (out.has("property-foreigner") && /condo|strata|ខុនដូ/.test(t)) out.delete("land");
  if (out.has("business-duties")) out.delete("business");
  if (out.has("vehicle-transfer")) { out.delete("vehicle"); if (!/ដីធ្លី|ប្លង់|ផ្ទះ|\bland\b/.test(t)) out.delete("land"); }
  if (out.has("vehicle") || out.has("vehicle-transfer") || out.has("land")) out.delete("tax");
  return out;
}
// 25 Dec 23:30 (Mak: "roll back… an AI assistant for whatever question"): TWO SEPARATE PATHS, never mixed.
//  1) the general assistant (as on 22–24 Dec): AI knowledge + Wikipedia + Taprom news + Cambodia Publications, only when they really fit;
//  2) official services (visa, licence, birth certificate…): only the checked answers, the prepared answers and the offices' pages.
export const ASK_OFFICIAL = /visa|passport|permit|licen[cs]e|\bfees?\b|\btax|\blaws?\b|\blegal|\bcourt\b|\bfine[sd]\b|deadline|registration|immigration|embassy|\bnssf\b|trademark|notary|ទិដ្ឋាការ|លិខិតឆ្លងដែន|ប៉ាស្ព័រ|ប៉ាស្ប៉័រ|(?<!ប្រ|និ|សម្|ចំ)ពន្ធ|ច្បាប់ស្តីពី|ថ្លៃសេវា|ចុះបញ្ជី|អាជ្ញាប័ណ្ណ|អាជ្ញាបណ្ណ|បណ្ណការងារ|អន្តោប្រវេសន៍|ស្ថានទូត|ពិន័យ|តុលាការ|ថ្កោលទោស|បេឡាជាតិ/i;
// "write / translate / name ideas…": work for the assistant, whatever words are inside
export const ASK_MAKE = /^\s*(please |can you |could you |help me )*(write|draft|translate|rewrite|correct|summari[sz]e|name ideas|give me ideas)\b|\b(translate|write (me |a |an )|good names?)\b|^\s*(សូម|ជួយ)?\s*(សរសេរ|បកប្រែ|កែ(ពាក្យ|ប្រយោគ|អត្ថបទ)|សង្ខេប|តែង)|បកប្រែ(ជា|ទៅ)/i;
export const ASK_SMALL = /^\s*(hi|hey|hello|good (morning|evening|afternoon)|thanks?( you)?|ok(ay)?|bye|who are you|what can you do|សួស្តី|សួស្ដី|ជំរាបសួរ|ជម្រាបសួរ|អរគុណ|បាទ|ចាស|អ្នកជាអ្នកណា|តើអ្នកជាអ្នកណា)[\s!?.។]*$/i;
// thanks or a remark with nothing asked: answered shortly, without the "general answer" warning
export const askIsSmall = (q) => ASK_SMALL.test(q) || (/^\s*(សូម)?(អរគុណ|អគុណ)|^\s*(many )?thank|យល់ខុស|^\s*(បាទ|ចាស|យល់ហើយ|អូខេ|ok(ay)?)[\s,។]/i.test(q) && [...q].length < 140 && !/[?？]|តើ|ប៉ុន្មាន|អ្វី|នៅឯណា|\b(what|where|how|who|when)\b/i.test(q));
export const ASK_NEWS = /\bnews\b|what('s| is) happening|headlines|ព័ត៌មាន(ថ្មី|ថ្ងៃនេះ|សំខាន់)|មានអ្វីថ្មី/i;
const ASK_STUDY = /research|stud(y|ies)|report|survey|statistic|publication|census|\bdata\b|ស្រាវជ្រាវ|របាយការណ៍|អង្កេត|ស្ថិតិ|ជំរឿន|ឯកសារកម្ពុជា|ទិន្នន័យ/i;
const KM_STOP = /ប្រាប់ខ្ញុំ(អំពី|ពី)?|តើ|យ៉ាងណាខ្លះ|យ៉ាងណា|យ៉ាងម៉េច|ដូចម្តេច|នៅពេលណា|ពេលណា|នៅឯណា|អ្នកណា|អ្វីខ្លះ|អ្វី|ប៉ុន្មាន|ហេតុអ្វី|សូម|ខ្ញុំ|ចង់ដឹង|ត្រូវការ|ត្រូវ|ដើម្បី|អំពី|ដែរឬទេ|ឬទេ|នៅក្នុង|នៅ|និង|ជា|ធ្វើ|កម្ពុជា|ប្រទេស/g;
export const askCore = (q) => askNorm(q).replace(KM_STOP, " ").replace(/[?!។៕៖,.«»"'()]/g, " ").replace(/\s+/g, " ").trim();
export const askLow = (t) => " " + askNorm(t).replace(/[^a-z0-9\u1780-\u17ff]+/g, " ") + " ";
export function askTerms(q) {
  const t = askCore(q), out = new Set();
  for (const w of t.match(/[a-z0-9]{3,}/g) || []) if (!ASK_STOP.has(w) && !/^cambodian?$/.test(w)) out.add(" " + (/^exten[ds]/.test(w) ? "exten" : w.length >= 7 ? w.slice(0, 6) : w));   // extend ≈ extension
  for (const run of t.match(/[\u1780-\u17ff]+/g) || []) {            // Khmer has no spaces: 4-letter pieces
    const ch = [...run]; if (ch.length < 4 && ch.length > 1) out.add(run);
    for (let i = 0; i + 4 <= ch.length; i++) out.add(ch.slice(i, i + 4).join(""));
  }
  return [...out];
}
// Each source gets the share of the question it covers (rare words count more), 0…1. A source that covers less than half says nothing
// about the question and is left out: that is what mixed business papers into a question about Jayavarman VII.
export function askPick(chunks, q, topics = askTopicsOf(q)) {
  const terms = askTerms(q), km = /[\u1780-\u17ff]/.test(q), study = ASK_STUDY.test(q), top = topics.size > 0;
  const near = new Set([...topics].flatMap((t) => ASK_NEAR[t] || []).filter((t) => !topics.has(t)));
  const noted = new Set(chunks.filter((c) => c.kind === "note").map((c) => c.name));
  // 28 Dec: "how is prohok made?" wants the way to make it, not a card about a study of it
  const howto = !study && /ធ្វើ(យ៉ាង|ដូច|ម៉េច|ម្តេច)|របៀប(ធ្វើ|ចម្អិន|ដាំ)|\bhow (do|can|to|is|are)\b.{0,40}\b(make|made|cook|cooked|prepare[d]?)\b|\brecipe\b/i.test(q);
  const pool = chunks.filter((c) => !(howto && c.kind === "pub") && !(c.kind === "draft" && noted.has(c.name)) && (top ? !["news", "pub"].includes(c.kind) : c.kind !== "draft" || ASK_OFFICIAL.test(q)));
  for (const c of pool) if (!c.low) c.low = askLow(c.name + "\n" + c.text);
  const hit = terms.map((t) => pool.map((c) => c.low.includes(t)));
  const w = hit.map((h) => Math.log((pool.length + 1) / (h.filter(Boolean).length + 0.5))), all = w.reduce((a, b) => a + b, 0) || 1;
  return pool.map((c, i) => {
    let n = 0; hit.forEach((h, k) => { if (h[i]) n += w[k]; });
    n = terms.length ? n / all : 0;
    if (c.kind === "note") n *= 1.25;
    let keep = n >= (c.kind === "pub" && study ? 0.3 : 0.5);
    if (top && ["note", "draft"].includes(c.kind)) {
      const ct = c.topic ? [c.topic] : [...(c.tp ||= askTopicsOf(c.name))];
      if (ct.some((t) => topics.has(t))) { n += (/[\u1780-\u17ff]/.test(c.name) === km ? 3 : 1) + (c.kind === "note" ? 0.5 : 0); keep = true; }
      else if (ct.some((t) => near.has(t)) && /[\u1780-\u17ff]/.test(c.name) === km) { n += 0.8; keep = true; } else keep = false;
    }
    return { c, n, keep };
  }).filter((x) => x.keep).sort((a, b) => b.n - a.n).slice(0, top ? 5 : 3).map((x) => x.c);
}
// neighbours: a source that often holds the missing half of the answer (used after the exact ones)
const ASK_NEAR = { "vehicle-transfer": ["vehicle"], "id-card": ["id-lost"], licence: ["licence-foreigner"], "licence-foreigner": ["licence"], visa: ["visa-extend"], "visa-extend": ["visa", "fpcs"], "work-permit": ["visa-extend"],
  business: ["business-duties"], "business-duties": ["business", "patent-tax"], "business-licence": ["business", "business-duties"], tax: ["patent-tax", "business-duties"], "patent-tax": ["tax"],
  "salary-tax": ["employer"], employer: ["labour", "salary-tax"], labour: ["employer"], "property-foreigner": ["land"], land: ["property-foreigner"], fpcs: ["visa-extend"] };
export const FORMAT = (modes) => `
Reply in EXACTLY this format, nothing before it:
MODE: ${modes}
ANSWER:
<the answer>
NEXT:
- <a next question the person may want to ask>
- <next question>
- <next question>`;
export const srcText = (picked) => (picked.length ? picked.map((c, i) => `[${i + 1}] ${c.kind === "web" ? "WEB PAGE: " : c.kind === "pub" ? "PUBLICATION: " : c.kind === "draft" ? (c.level === "official" ? "OFFICE PAGE: " : "REPORTED: ") : ""}${c.name} (${c.url}, checked ${c.checked || "?"})\n${c.text.slice(0, 1900)}`).join("\n\n") : "(none)");
// 27 Dec 23:20: "am I allowed", "how do I know", "where do I check": sentences, not the list of fee, documents, time (changing the wording for all questions lost deadlines in the exam)
export const ASK_PLAIN = /^(?!.*(ថ្លៃ|តម្លៃ|ប៉ុន្មាន|ឯកសារ|ក្រដាស|how much|documents?|papers|\bfees?\b|cost)).*(ដឹងថា|ពិនិត្យ(ប្លង់|មើល)|ពិតឬ|ក្លែងក្លាយ|អាចទិញ|មានសិទ្ធិ|ត្រូវបានអនុញ្ញាត|how (do|can) i (know|check|tell)|am i allowed|\b(can|may) (a |an )?(foreigner|american|i|we) (buy|own)\b)/i;
export function askPrompt({ km, service, official, picked, talk, q, today, noService, web, webNote, about = "" }) {
  const lang = km ? "plain, polite, everyday Khmer (Khmer letters only, never Thai, Lao or Burmese letters; no invented words)" : "the language of the question, NOT in Khmer (Khmer words only when the person asks for them)";
  if (service) return `You are «សួរតាព្រហ្ម / Ask Taprom», the assistant of taprom.com for people living in Cambodia. Today is ${today}.
This is a question about an official service. Answer it clearly, like an experienced, kind information officer. Do not greet or introduce yourself.
- MODE sourced: the sources answer it, fully or partly. Use only the sources for every fee, document, deadline, place and phone number, and put
  the source number after each fact, like [1] (digits 0-9 in the brackets). If a part is missing, give the part you have and say what to ask the office.
- MODE none: no source fits. Do not invent any fee, document list or deadline. Still help: explain in general what the service is, which office
  handles it and what to ask there.
- One case, one source: never take a fee or a number of days from a source about another case. For a step, say what to do there, not only where.
- Copy the names of papers, offices and places letter by letter from the source.
- Fit the person's case (Cambodian or foreigner, car or motorbike, first time or renewal). If the case is unclear and it changes the answer, give
  the most likely case, then ask ONE short question at the end.
- REPORTED sources are a law firm, news or open data, not the office: say ${km ? "«តាមការរាយការណ៍»" : '"as reported"'} once. If sources disagree, use the office's page or the
  editor's checked answer and mention it.
- Write in ${lang}. The answer first, no introduction. ${ASK_PLAIN.test(q) ? "Answer in 1 to 5 plain sentences, without labels or a list." : `For a procedure use short lines starting with "- " and a label:
  ${km ? "ថ្លៃសេវា៖, ឯកសារ៖, កន្លែងធ្វើ៖, រយៈពេល៖, សាកសួរ៖" : "Fee:, Documents:, Where:, Time:, Contact:"}.`} No headings, no bold. End with one short line: rules can change, confirm with the office.

Sources:
${srcText(picked)}

${talk}Question: ${q}
${FORMAT("sourced|none")}`;
  return `You are «សួរតាព្រហ្ម / Ask Taprom», the friendly, capable AI assistant of taprom.com, for people in Cambodia. Today is ${today}.
Help with whatever the person asks: explain, teach, compare, plan, write, translate, calculate, give ideas, talk. Answer the question itself,
fully and usefully, like a knowledgeable friend. Never answer only "ask someone else".
This page can show a map button and phone numbers of police posts and khan or sangkat halls when the person names the sangkat or khan: never say that you cannot
give a map or a link; ask which sangkat they live in, but only when they look for a place. Read the conversation: do not repeat what was already given. If you misunderstood, say sorry in a few
words once, then go on with what they need. To thanks, answer in one short sentence.

First line = one MODE:
- chat: greetings, thanks, ${about ? "" : "questions about you, "}and work on words or numbers (writing, translating, correcting, calculating, ideas).
- sourced: one of the sources below really answers the question. Put its number after each fact taken from it, like [1] (digits 0-9). You may add
  what you know yourself without a number. A PUBLICATION is only a summary: give what it found and its year, add no figures.
- general: everything else — answer from your own knowledge. A real person who is not world-famous: say you have no reliable information; never guess who they are. Sources that do not fit are ignored, never mentioned. Say so when you are not sure,
  or when it may have changed since your training (prices, office holders, events).
${noService ? "" : `- service:<name>: rare. ONLY when the person wants the procedure, fee, documents or rule of one of these services in Cambodia: ${Object.keys(ASK_TOPICS).join(", ")}
  ("licence" = driving licence for Cambodians). History, farming, health, home, school, travel, work advice are general. Then write nothing after this line.
`}${web ? `- web:<search words>: the answer needs a look at today's web: something that changes or is local (a price, an exchange rate, opening hours, the weather,
  a timetable, an event or holiday date, recent news, a shop, school, hospital, company or product in Cambodia, who holds a post now) and no source below has it. Give 3 to 10
  search words in the language of the question that stand alone, with the place. Then write nothing after this line. Not for things you know well.
` : ""}- refused: party politics or elections, a real person's crime case or private life, betting or lottery tips, medicine doses. Say kindly that you do
  not cover it.
Rules: you cannot remember or save anything: never promise to. ${official ? "This touches official matters and no checked source exists: explain it in general and say which office to ask, but give no fee, fine, deadline or document list.\n" : "never invent an official fee, deadline or document list.\n"}Health: general information, warning signs and when to see a doctor are welcome. Law and money: general information, not personal advice.
Write in ${lang}. Start with the answer, no introduction. "When" («ពេលណា», «សម័យណា», «ឆ្នាំណា») = give the year or the century, and the king if known; "how many" = give the number. Length as the question needs: one line for a simple question, up to about 12 lines or a
short list ("- ") for a rich one; a text the person asked you to write is written in full. No headings, no bold, no tables.
${about}${webNote || ""}
Sources:
${srcText(picked)}

${talk}Question: ${q}
${about ? "(About Taprom or the assistant itself: MODE: sourced, facts only from source [1], with [1] after the first sentence.)\n" : ""}${FORMAT(["chat", "sourced", "general", noService ? "" : "service:<name>", web ? "web:<search words>" : "", webNote ? "none" : "", "refused"].filter(Boolean).join("|"))}`;
}
