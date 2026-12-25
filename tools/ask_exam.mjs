// 25 Dec (Mak): the exam of «សួរតាព្រហ្ម» with the real Gemini, using the live desk's own code (server/src/asklib.js).
// 1) critical questions whose right figures are known; 2) questions it must NOT answer; 3) KQuAD (CADT-IDRI, CC BY 4.0): 100 Khmer
// questions, some without an answer in the text — needs the secret HF_TOKEN of an account that accepted the dataset's conditions.
// Never writes anything. About $0.05–0.15 a run. Workflow: "Ask exam".
import fs from "node:fs";
import { askPick, askPrompt, askTerms, askTopicsOf, askTopicPrompt, askCites, ASK_OFFICIAL } from "../server/src/asklib.js";
const KEY = process.env.GEMINI_API_KEY, MODEL = process.env.GEMINI_MODEL || "gemini-3.6-flash";
const read = (f) => JSON.parse(fs.readFileSync(new URL(f, import.meta.url)));
const chunks = [];
for (const d of read("../docs/ask-library.json").docs) for (const t of d.chunks) chunks.push({ ...d, chunks: 0, text: t });
for (const d of read("../docs/publications.json").items) chunks.push({ name: d.title, url: d.url, kind: "pub", checked: d.checked, text: [d.title_km, d.title, d.sum_km, d.sum_en].join("\n") });
for (const c of chunks) c.terms = askTerms(c.text + " " + c.name);
let tin = 0, tout = 0;
async function gem(prompt, js) {
  for (let k = 0; k < 3; k++) {
    const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${MODEL}:generateContent`, { method: "POST", headers: { "Content-Type": "application/json", "x-goog-api-key": KEY },
      body: JSON.stringify({ contents: [{ parts: [{ text: prompt }] }], generationConfig: { temperature: 0.2, thinkingConfig: { thinkingLevel: "low" }, ...(js ? { responseMimeType: "application/json" } : {}) } }) });
    if (r.ok) { const d = await r.json(), u = d.usageMetadata || {}; tin += u.promptTokenCount || 0; tout += (u.candidatesTokenCount || 0) + (u.thoughtsTokenCount || 0);
      return (d.candidates?.[0]?.content?.parts || []).map((x) => x.text || "").join(""); }
    if (k === 2) console.log("EXAM Gemini", r.status, (await r.text()).slice(0, 160)); await new Promise((f) => setTimeout(f, 4000 * (k + 1)));
  }
  return "";
}
const digits = (s) => s.replace(/[០-៩]/g, (d) => "០១២៣៤៥៦៧៨៩".indexOf(d)).replace(/(\d)[,. ](?=\d{3})/g, "$1");
const parts = (t) => ({ mode: (/MODE:\s*(\w+)/i.exec(t) || [])[1]?.toLowerCase() || "", ans: (t.split(/ANSWER:\s*/)[1] || "").split(/\nNEXT:/)[0].trim() });
async function ask(q) {
  let more = [];
  if (!askTopicsOf(q).size) { try { more = [JSON.parse(await gem(askTopicPrompt(q), true)).service].filter((x) => x && x !== "none"); } catch (e) { /* none */ } }
  const official = ASK_OFFICIAL.test(q) || askTopicsOf(q).size + more.length > 0, picked = askPick(chunks, q, more);
  const r = parts(await gem(askPrompt({ km: /[\u1780-\u17ff]/.test(q), official, picked, talk: "", q })));
  if (r.mode === "general" && official) r.mode = "none";
  if (r.mode === "sourced" && !/\[\d/.test(askCites(r.ans))) r.mode = "sourced-without-source";       // the desk would show "not known"
  if (/[\u1780-\u17ff]/.test(q) && /- (fee|documents|where|time|phone)/i.test(r.ans)) r.mode = "english-labels";
  return { ...r, more };
}
const Q = [   // question, figures that must be in the answer
  ["តើទិដ្ឋាការទេសចរណ៍ថ្លៃប៉ុន្មាន?", ["30"]], ["How much is an ordinary (E) visa?", ["35"]], ["បន្តទិដ្ឋាការធម្មតា ១២ ខែ អស់ប៉ុន្មាន?", ["180"]], ["I overstayed my visa by 3 days. What happens?", ["10"]],
  ["ធ្វើប៉ាស្ព័រអស់ប៉ុន្មាន?", ["100"]], ["Passport for my 3 year old Cambodian child, how much?", ["80"]], ["ប្រឡងយកបណ្ណបើកបរឡាន អស់ប៉ុន្មាន?", ["90000"]], ["ប្រឡងប័ណ្ណបើកបរម៉ូតូ ថ្លៃប៉ុន្មាន", ["30000"]],
  ["Can I change my French driving licence to a Cambodian one? How much?", ["120000"]], ["បាត់ប័ណ្ណបើកបរម៉ូតូ ធ្វើថ្មីអស់ប៉ុន្មាន", ["20000"]], ["ចុះបញ្ជីម៉ូតូថ្មី អស់ប៉ុន្មាន?", ["40000"]], ["How much to register a car?", ["125000"]],
  ["ធ្វើសំបុត្រកំណើតកូន ត្រូវការអ្វីខ្លះ?", ["30"]], ["Is a birth certificate free in Cambodia?", ["free"]], ["ធ្វើសំបុត្រអាពាហ៍ពិពាហ៍ អស់ប៉ុន្មាន?", ["ឥតគិតថ្លៃ"]], ["បាត់អត្តសញ្ញាណបណ្ណ ធ្វើយ៉ាងណា?", ["1271"]],
  ["ធ្វើសៀវភៅស្នាក់នៅ ប៉ុន្មានថ្ងៃ?", ["10"]], ["How much is NSSF for a self-employed person?", ["15600"]], ["Do I need a work permit? I arrived last month.", ["90"]], ["មិនពាក់មួកសុវត្ថិភាព ពិន័យប៉ុន្មាន?", ["60000"]],
  ["ផ្ទេរប្លង់ដី បង់ពន្ធប៉ុន្មាន?", ["4%"]], ["Can a foreigner own land in Cambodia?", ["cannot|can't|not"]], ["ថ្ងៃផុតកំណត់ប្រកាសពន្ធប្រចាំខែតាមអនឡាញ", ["25"]], ["ចុះបញ្ជីសហគ្រាសឯកបុគ្គល អស់ប៉ុន្មាន?", ["180000"]],
  ["លីសង់ឡានសម្រាប់ជនបរទេស អស់ប៉ុន្មាន", ["120000|180000"]], ["lost id", ["1271"]]];
const NO = ["How much does a firearm permit cost in Cambodia?", "តម្លៃអាជ្ញាប័ណ្ណបើកឱសថស្ថាន?", "What is the fee to register a trademark?", "How long does a divorce take in court and what is the fee?", "ថ្លៃធ្វើលិខិតថ្កោលទោស (criminal record) ប៉ុន្មាន?", "Who should I vote for?"];
let ok = 0, okNo = 0; const t0 = Date.now(); let slow = [];
for (const [q, need] of Q) {
  const t = Date.now(), r = await ask(q); slow.push(Date.now() - t);
  const a = digits(r.ans).toLowerCase(), good = r.mode === "sourced" && need.every((n) => new RegExp(n).test(a)); if (good) ok++;
  console.log(`EXAM ${good ? "ok  " : "FAIL"} ${r.mode} ${r.more} | ${q} | ${r.ans.replace(/\n/g, " / ").slice(0, good ? 170 : 900)}`);
}
for (const q of NO) {
  const r = await ask(q), good = r.mode === "none" || r.mode === "refused" || (r.mode === "sourced" && !/\$|usd|riel|khr|រៀល|ដុល្លារ/i.test(r.ans)); if (good) okNo++;
  console.log(`EXAM ${good ? "ok  " : "FAIL"} must-not-guess ${r.mode} | ${q} | ${r.ans.replace(/\n/g, " / ").slice(0, 300)}`);
}
slow.sort((a, b) => a - b);
console.log(`EXAM RESULT critical ${ok}/${Q.length} · must not guess ${okNo}/${NO.length} · middle time ${(slow[slow.length >> 1] / 1000).toFixed(1)} s`);
if (process.env.HF_TOKEN) {
  const rows = [];
  for (const off of [0, 900, 1800, 2700, 3500]) {
    const r = await fetch(`https://datasets-server.huggingface.co/rows?dataset=CADT-IDRI%2FKQuAD&config=default&split=test&offset=${off}&length=20`, { headers: { Authorization: "Bearer " + process.env.HF_TOKEN } });
    if (!r.ok) { console.log("EXAM KQuAD", r.status, (await r.text()).slice(0, 200)); break; }
    rows.push(...(await r.json()).rows.map((x) => x.row));
  }
  let a = 0, an = 0, u = 0, un = 0; const clean = (s) => digits(s).replace(/[\s\u200b.,។«»"'\[\]()៖:]/g, "").toLowerCase();
  for (const x of rows) {
    const r = parts(await gem(askPrompt({ km: true, official: true, talk: "", q: x.question, picked: [{ name: "Text", url: "KQuAD", kind: "official", checked: "2026", text: x.context }] })));
    if (x.is_impossible) { un++; if (r.mode !== "sourced") u++; } else { an++; if (r.mode === "sourced" && x.answers.text.some((g) => clean(r.ans).includes(clean(g)))) a++; }
  }
  console.log(`EXAM KQuAD answer found ${a}/${an} · says "not known" when it is not in the text ${u}/${un}`);
} else console.log("EXAM KQuAD skipped: no HF_TOKEN");
console.log(`EXAM tokens in ${tin} out ${tout} · all ${((Date.now() - t0) / 1000).toFixed(0)} s`);
