// 26 Dec 2026, 22:43 (Mak: "summary all those services for the Ask Taprom"): the 262 services of the city, district and khan halls (One Window).
// Facts come from docs/ask-services.json (prakas no. 343, typed from its annex), NEVER from the AI: free, instant, always the same fee.
// Built by tools/build_services.py from ask_services.yaml (the words people use) + data/owso_services_2026.txt (the table).
import { askNorm } from "./asklib.js";
const kd = (n) => String(n).replace(/\d/g, (d) => "០១២៣៤៥៦៧៨៩"[d]), th = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ","), en0 = (s) => s.replace(/[០-៩]/g, (d) => "០១២៣៤៥៦៧៨៩".indexOf(d));
// a word that shows the question is about a permit, not about the business itself ("how much is a massage?" gets no permit fee)
const PERMIT = /ច្បាប់|អនុញ្ញាត|អាជ្ញាបណ្ណ|អាជ្ញាប័ណ្ណ|ចុះបញ្ជី|វិញ្ញាបនបត្រ|ថ្លៃសេវា|សុពលភាព|បិទអាជីវកម្ម|ប្តូរម្ចាស់|សាលា(ខណ្ឌ|ស្រុក|ក្រុង)|ច្រកចេញចូល|\bpermi(t|ssion)|licen[cs]|regist|certificate|one.?window|(khan|district|city) (hall|office)|authori[sz]/i;
const START = /បើក|បង្កើត|ធ្វើអាជីវកម្ម|រកស៊ី|ចង់លក់|\b(open|start|set ?up|run)(ing)?\b/i;
const MONEY = /ថ្លៃ|តម្លៃ|ប៉ុន្មាន|អស់លុយ|បង់|ឥតគិត|រយៈពេល|យូរ|ប៉ុន្មានថ្ងៃ|សុពលភាព|\b(fees?|cost|price|pay|how (much|long|many days)|valid|expire|free|charge)/i;
const DOCS = /ឯកសារ|ត្រូវយកអ្វី|ក្រដាសស្នាម|លក្ខខណ្ឌ|\b(documents?|papers?|requirements?|bring|conditions?)\b/i;
// opening hours, "near me", tips, history… : not a question about the permit
const OTHER = /ម៉ោងប៉ុន្មាន|ម៉ោងបើក|បើកម៉ោង|នៅជិត|ល្អជាងគេ|ឆ្ងាញ់|មុខម្ហូប|រូបមន្ត|\b(opening hours|what time|near me|nearby|best|recipe|menu|recommend)\b/i;
const HALLS = /ច្រកចេញ.{0,2}ចូល.{0,2}តែ.{0,2}មួយ|one.?window|(សេវា|ថ្លៃ).{0,30}(សាលា|រដ្ឋបាល)(ខណ្ឌ|ស្រុក|ក្រុង)|(សាលា|រដ្ឋបាល)(ខណ្ឌ|ស្រុក|ក្រុង).{0,40}(សេវា|ថ្លៃ|ធ្វើអ្វីបាន)|(khan|district|city) (hall|office|administration)s?.{0,40}(services?|fees?)|services?.{0,30}(khan|district|city) (hall|office|administration)/i;
const RULES = /លើស(តម្លៃ|ពីតារាង|ពីការកំណត់|កំណត់|ថ្លៃ)|យកថ្លៃ(លើស|ថ្លៃជាង)|យកលុយលើស|បណ្ណសមធម៌|អ្នកក្រីក្រ|បញ្ចុះថ្លៃ|overcharg|more than (the )?(official|maximum|legal|list)|equity ?card|idpoor|id poor|discount|poor (people|famil)/i;
const PLACE_ASK = /នៅឯណា|នៅទីណា|អាសយដ្ឋាន|លេខទូរស័ព្ទ|ទំនាក់ទំនង|ផែនទី|\b(where is|address|phone|contact|map)\b/i;
const has = (rx, t) => rx && (new RegExp(rx, "i").test(t) || new RegExp(rx, "i").test(t.replace(/([\u1780-\u17ff])\s+(?=[\u1780-\u17ff])/g, "$1")));
// where the person lives changes some fees: "pp", "city" (ក្រុង in a province), "srok" or "" (unknown)
export function servicePlace(q, p) {
  if (/ភ្នំពេញ|ខណ្ឌ|phnom ?penh|\bkhan\b/i.test(q) || (p && String(p.lv === "C" ? p.x[0] : p.x.c).startsWith("12"))) return "pp";
  if (/ស្រុក(?!ខ្មែរ|ស្រែ)|\b(district|srok)\b/i.test(q)) return "srok";
  if (/ក្រុង|\b(krong|provincial city|provincial town)\b/i.test(q)) return "city";
  return "";
}
const AT = { pp: ["ភ្នំពេញ", "Phnom Penh"], city: ["ក្រុង", "city"], srok: ["ស្រុក", "district"] }, KEYS = ["pp", "city", "srok"];
const PER = { sheet: ["ក្នុងមួយសន្លឹក", "a sheet"], m2: ["ក្នុងមួយម៉ែត្រការ៉េ", "a square metre"], head: ["ក្នុងមួយក្បាល", "an animal"], boat: ["ក្នុងមួយជលយាន", "a boat"], room: ["ក្នុងមួយបន្ទប់", "a room"], day: ["ក្នុងមួយថ្ងៃ", "a day"], metre: ["ក្នុងមួយម៉ែត្រ", "a metre"] };
const riel = (n, km) => (km ? `${kd(th(n))} រៀល` : `KHR ${th(n)}`);
function fee(r, km, at) {
  if (r.fee === "0") return km ? "ឥតគិតថ្លៃ" : "free";
  const per = PER[r.per] ? " " + PER[r.per][km ? 0 : 1] : "";
  if (r.fee.includes("%")) {
    const [a, b] = r.fee.split("+").map((x) => x.replace("%", ""));
    return b ? (km ? `${kd(a)}% នៃថ្លៃលិខិតអនុញ្ញាតសាងសង់ សម្រាប់ផ្នែកចាស់ បូក ${kd(b)}% សម្រាប់ផ្ទៃដែលបន្ថែម` : `${a}% of the building permit fee for the old part, plus ${b}% for the area added`)
      : km ? `${kd(a)}% នៃថ្លៃលិខិតអនុញ្ញាតសាងសង់` : `${a}% of the building permit fee`;
  }
  const v = r.fee.split("/").map(Number);
  if (v.length === 1) return riel(v[0], km) + per;
  if (at) return riel(v[KEYS.indexOf(at)], km) + per;
  return KEYS.map((k, i) => (km ? `${AT[k][0]} ${kd(th(v[i]))}` : `${AT[k][1]} ${th(v[i])}`)).join(", ") + (km ? " រៀល" : " riel") + per;
}
const days = (r, km) => (r.d === "1h" ? (km ? "១ ម៉ោង" : "1 hour") : km ? `${kd(r.d)} ថ្ងៃធ្វើការ` : `${r.d} working days`);
const valid = (r, km) => {
  const w = { perm: ["អចិន្ត្រៃយ៍", "permanent"], orig: ["ដូចច្បាប់ដើម", "same as the original"], old: ["ដូចសុពលភាពចាស់", "same as the old permit"], asked: ["តាមការស្នើសុំ", "as requested"] }[r.v];
  if (w) return w[km ? 0 : 1];
  if (r.v === "?") return "";
  const n = r.v.slice(0, -1), u = { y: ["ឆ្នាំ", "year"], m: ["ខែ", "month"], d: ["ថ្ងៃ", "day"] }[r.v.slice(-1)];
  return km ? `${kd(n)} ${u[0]}` : `${n} ${u[1]}${n === "1" ? "" : "s"}`;
};
// a size in m² written in the question
function sizeOf(q) {
  const t = en0(q).replace(/(\d)[, ](?=\d{3}\b)/g, "$1"), m = /(\d+(?:\.\d+)?)\s*(ម៉ែត្រការ៉េ|ម៉ែតការ៉េ|ម៉ែត្រក្រឡា|ម[²២2]|m2|m²|sq(uare)?\.? ?m|square met)/i.exec(t);
  return m && !/[x×*]\s*$/.test(t.slice(0, m.index)) ? +m[1] : 0;
}
const fits = ([a, b, k], n) => (k[0] === "(" ? n > a : n >= a) && (k[1] === ")" ? n < b : n <= b);
const lab = (r, km) => (km ? r.km : r.en);
// one card → its lines. [1] = the prakas
function lines(c, km, at, n) {
  let rows = c.rows.filter((r) => !r.at || !at || r.at.includes(at)); const L = [];
  if (n) { const s = rows.filter((r) => !r.m2 || fits(r.m2, n)); if (s.length) rows = s; }
  const same = rows.every((r) => r.d === rows[0].d && r.v === rows[0].v), long = rows.length > 9 && rows.every((r) => r.sub && r.fee.includes("/"));
  let sub = null;
  if (long) {                                                             // building permit: three kinds of house × five sizes → one line for each kind
    for (const k of new Set(rows.map((r) => r.sub[0]))) {
      const g = rows.filter((r) => r.sub[0] === k), a = g[0], z = g[g.length - 1];
      L.push(`- ${a.sub[km ? 0 : 1]}`);
      for (const [r, w] of [[a, km ? "តូចបំផុត" : "smallest"], [z, km ? "ធំបំផុត" : "largest"]]) L.push(`  ${w} (${lab(r, km).replace(/ផ្ទៃក្រឡាសំណង់ |Floor area /, "")})៖ ${fee(r, km, at)} [1]`.replace("៖", km ? "៖" : ":"));
    }
  } else for (const r of rows) {
    if (r.sub && r.sub[0] !== sub) { sub = r.sub[0]; L.push((km ? r.sub[0] : r.sub[1]) + (km ? "៖" : ":")); }
    const more = same ? "" : (km ? ` · ${days(r, km)}${valid(r, km) ? ` · សុពលភាព ${valid(r, km)}` : ""}` : ` · ${days(r, km)}${valid(r, km) ? ` · valid: ${valid(r, km)}` : ""}`);
    L.push(rows.length === 1 && lab(r, km) === (km ? c.km : c.en) ? `- ${fee(r, km, at)}${more} [1]` : `- ${lab(r, km)}${km ? "៖" : ":"} ${fee(r, km, at)}${more} [1]`);
  }
  if (same) L.push(km ? `រយៈពេលធ្វើ៖ មិនលើស ${days(rows[0], km)}${valid(rows[0], km) ? ` · សុពលភាព៖ ${valid(rows[0], km)}` : ""} [1]` : `Time: at most ${days(rows[0], km)}${valid(rows[0], km) ? ` · Valid: ${valid(rows[0], km)}` : ""} [1]`);
  return { L, rows, long };
}
const range = (c, km) => {                                              // the cheapest and the dearest fee of a card, for lists
  const v = c.rows.filter((r) => !r.fee.includes("%")).flatMap((r) => r.fee.split("/").map(Number)), a = Math.min(...v), z = Math.max(...v);
  return !v.length ? (km ? "គិតជាភាគរយ" : "a share of the building permit fee") : z === 0 ? (km ? "ឥតគិតថ្លៃ" : "free") : a === z ? riel(z, km) : a === 0 ? (km ? `ឥតគិតថ្លៃ ដល់ ${riel(z, km)}` : `free to ${riel(z, km)}`) : km ? `${kd(th(a))} ដល់ ${riel(z, km)}` : `KHR ${th(a)} to ${th(z)}`;
};
const srcs = (data, pages, pause, km) => [{ name: (km ? `ប្រកាសអន្តរក្រសួងលេខ ៣៤៣ (២៨ មេសា ២០២៦) មហាផ្ទៃ និងសេដ្ឋកិច្ច-ហិរញ្ញវត្ថុ` : "Inter-ministerial Prakas No. 343 (28 April 2026), Interior and Economy-Finance") + (pages.length ? (km ? ` · ឧបសម្ព័ន្ធ ទំព័រ ${kd(pages.join(", "))}` : ` · annex p. ${pages.join(", ")}`) : ""), url: data.prakas, checked: data.checked, kind: "law", level: "official", text: "" },
  ...(pause ? [{ name: km ? "សេចក្តីសម្រេចរាជរដ្ឋាភិបាល ១៣ កញ្ញា ២០២៣ (ផ្អាកសេវាអាជីវកម្មតូចតាច)" : "Government decision of 13 September 2023 (pause for small informal businesses)", url: data.pause, checked: data.checked, kind: "official", level: "official", text: "" }] : [])];
const MAXI = (km) => (km ? "តម្លៃក្នុងតារាងជាកម្រិតអតិបរមា៖ សាលាអាចយកតិចជាងនេះ តែមិនអាចលើសទេ [1]។" : "Fees in this table are maximums: a hall may charge less, never more [1].");
// → { cards, strong, money, docs, fact, chunk } or null
export function askServices(data, q, findQ, km, place) {
  if (!data?.cards) return null;
  const t = askNorm(q), f = askNorm(findQ || q), money = MONEY.test(t), docs = DOCS.test(t), permit = PERMIT.test(t), start = START.test(t);
  if (OTHER.test(t)) return null;
  if (/(ម៉ូតូ|ឡាន|រថយន្ត|ផ្លាកលេខ|ស្លាកលេខ|បើកបរ).*(ពិន័យ|ផាក)|(ពិន័យ|ផាក).*(ម៉ូតូ|ឡាន|រថយន្ត|ផ្លាកលេខ|ស្លាកលេខ|បើកបរ)|\bfined?\b.*(plate|motorbike|car|driv)|(plate|motorbike|car|driv).*\bfined?\b/i.test(q)) return null;   // 29 Dec: a traffic fine is not a hall fee
  const papers = /កំណើត|អាពាហ៍ពិពាហ៍|មរណ|លិខិតឆ្លងដែន|ប៉ាស្ព័រ|passport|birth|marriage|death/i;
  const find = (x, p) => {
    let c = data.cards.filter((c) => has(c.rx, x) && (!c.need || p) && !(c.id === 1 && papers.test(x)));
    const ids = new Set(c.map((k) => k.id)), drop = (...n) => (c = c.filter((k) => !n.includes(k.id)));   // the narrower service wins
    if (ids.has(116)) drop(128, 124, 120); if (ids.has(120)) drop(103, 128); if (ids.has(124)) drop(103, 128); if (ids.has(210)) drop(198, 204);
    if (ids.has(196)) drop(116, 120, 124, 128); if (ids.has(168) && /ផលិត|ធ្វើ|mak/i.test(x)) drop(149); else drop(168); if (ids.has(94) && c.length > 1 && ids.has(97)) drop(94);
    if (ids.has(243) || ids.has(254) || ids.has(237)) drop(222); if (ids.has(64)) drop(57); if (ids.has(178) || ids.has(170) || ids.has(174) || ids.has(188)) drop(192); if (ids.has(82)) drop(76); if (ids.has(92)) drop(82, 76);
    if (ids.has(68) && /ចុះបញ្ជីម៉ូតូ|ស្លាកលេខ|plate/i.test(x)) drop(68); else if (ids.has(68) && !/ស្លាកលេខ|plate/i.test(x)) drop(76, 82); if (c.length > 1) drop(103); if (ids.has(1)) c = c.filter((k) => k.id === 1);
    return c.slice(0, 2);
  };
  let cards = find(t, permit); const strong = cards.length > 0 && (permit || !cards[0].need);
  if (!cards.length) cards = find(t, start || permit || (money && permit));
  if (!cards.length && f !== t) cards = find(f, PERMIT.test(f) || START.test(f));
  const at = servicePlace(findQ || q, place), n = sizeOf(q);
  if (!cards.length) {
    // the rules of the prakas, a whole sector, or "what can I do at the khan hall?"
    const hall = HALLS.test(t) && !PLACE_ASK.test(t);
    if (RULES.test(t) && (HALLS.test(t) || /សាលា(ខណ្ឌ|ស្រុក|ក្រុង)|ថ្លៃសេវារដ្ឋបាល|(khan|district|city) hall|public service|administrative/i.test(t))) return { cards: [], strong: true, money, docs, fact: { text: km
      ? `ថ្លៃសេវារដ្ឋបាលនៅសាលាខណ្ឌ ក្រុង ស្រុក៖\n- ក្រុមប្រឹក្សាអាចកំណត់ថ្លៃជាក់ស្តែងដោយដីកា តែមិនត្រូវលើសតម្លៃអតិបរមាក្នុងឧបសម្ព័ន្ធទេ [1]\n- ពេលកំណត់ថ្លៃ ត្រូវពិចារណាតម្លៃអនុគ្រោះ សម្រាប់អ្នកមានបណ្ណសមធម៌ និងជនងាយរងគ្រោះ [1]\n- បើគ្មានដីកាទេ ត្រូវអនុវត្តតាមតម្លៃអតិបរមាក្នុងតារាង [1]\nប្រាប់ឈ្មោះសេវាមក យើងខ្ញុំនឹងប្រាប់តម្លៃអតិបរមាក្នុងតារាង។`
      : `Fees at khan, city and district halls:\n- The council may set the real fee by its own decision (deika), but never above the maximum in the annex [1]\n- When it sets fees, it must consider a reduced fee for people with an Equity card and for vulnerable people [1]\n- If there is no such decision, the maximum in the table applies [1]\nTell us the service and we will give the maximum fee.`, sources: srcs(data, [], false, km),
      next: km ? ["សាលាខណ្ឌមានសេវាអ្វីខ្លះ?", "បញ្ជាក់ឯកសារថតចម្លង ថ្លៃប៉ុន្មាន?"] : ["What services does a khan hall have?", "How much is a certified copy?"] } };
    if (!hall) return null;
    const S = data.sectors.find((s) => s.rx && new RegExp(s.rx, "i").test(t.replace(/សេវារដ្ឋបាល/g, "")));
    if (S) {
      const cs = data.cards.filter((c) => c.s === S.n);
      return { cards: [], strong: true, money, docs, fact: { text: (km ? `${S.km}៖ មាន ${kd(S.count)} សេវានៅសាលាខណ្ឌ ក្រុង ស្រុក [1]\n` : `${S.en}: ${S.count} services at khan, city and district halls [1]\n`)
        + cs.map((c) => `- ${km ? c.km : c.en}${km ? "៖" : ":"} ${range(c, km)}`).join("\n") + "\n" + MAXI(km), sources: srcs(data, [], false, km), next: cs.slice(0, 3).map((c) => (km ? `${c.km.split(" (")[0]} ថ្លៃប៉ុន្មាន?` : `${c.en.split(" (")[0]}: how much is it?`)) } };
    }
    return { cards: [], strong: true, money, docs, fact: { text: km
      ? `ការិយាល័យច្រកចេញចូលតែមួយ នៅសាលាខណ្ឌ ក្រុង ស្រុក ជាកន្លែងសុំសេវារដ្ឋបាលច្រើនមុខនៅកន្លែងតែមួយ។ មាន ${kd(data.total)} សេវា ក្នុង ${kd(data.sectors.length)} វិស័យ ក្នុងនោះ ${kd(data.free)} ឥតគិតថ្លៃ [1]៖\n${data.sectors.map((s) => `- ${s.km} (${kd(s.count)})`).join("\n")}\n${MAXI(km)} សំបុត្រកំណើត និងអាពាហ៍ពិពាហ៍ មិននៅក្នុងតារាងនេះទេ [1]។\nប្រាប់សេវាដែលអ្នកត្រូវការ យើងខ្ញុំនឹងប្រាប់ថ្លៃ និងរយៈពេល។`
      : `The One Window Service Office at the khan, city or district hall is one place for many administrative services. There are ${data.total} services in ${data.sectors.length} sectors, ${data.free} of them free [1]:\n${data.sectors.map((s) => `- ${s.en} (${s.count})`).join("\n")}\n${MAXI(km)} Birth and marriage certificates are not in this list [1].\nTell us the service you need and we will give the fee and the time.`, sources: srcs(data, [], false, km),
      next: km ? ["បញ្ជាក់ឯកសារថតចម្លង ថ្លៃប៉ុន្មាន?", "សុំច្បាប់សាងសង់ផ្ទះល្វែង ថ្លៃប៉ុន្មាន?", "សុំច្បាប់បើកហាងកាហ្វេ ថ្លៃប៉ុន្មាន?"] : ["How much is a certified copy?", "How much is a building permit for a flat?", "How much is a coffee shop licence?"] } };
  }
  const parts = cards.map((c) => ({ c, ...lines(c, km, at, n) })), pause = cards.some((c) => c.pause), pages = [...new Set(parts.flatMap((p) => p.rows.map((r) => r.p)))].sort((a, b) => a - b), long = parts.some((p) => p.long);
  const varies = parts.some((p) => p.rows.some((r) => r.fee.includes("/")));
  const tail = [km ? "កន្លែងធ្វើ៖ ការិយាល័យច្រកចេញចូលតែមួយ នៅសាលាខណ្ឌ ក្រុង ឬស្រុករបស់អ្នក។" : "Where: the One Window Service Office at your khan, city or district hall.",
    docs ? (km ? "ឯកសារ៖ តារាងនេះមិនបានរាយឯកសារទេ។ សូមសួរសាលាជាមុន ថាត្រូវយកអ្វីទៅ។" : "Documents: this table does not list them. Ask the hall first what to bring.") : "", MAXI(km),
    pause ? (km ? "ចំណាំ៖ ថ្ងៃទី ១៣ កញ្ញា ២០២៣ រដ្ឋាភិបាលបានផ្អាកសេវាមួយចំនួនសម្រាប់អាជីវកម្មតូចតាចក្រៅប្រព័ន្ធ [2]។ យើងខ្ញុំមិនទាន់រកឃើញប្រភពបញ្ជាក់ថា ការផ្អាកនេះបានបញ្ចប់ ឬនៅបន្តទេ។ សូមសួរសាលាមុនបង់ប្រាក់។" : "Note: on 13 September 2023 the government paused some of these services for small informal businesses [2]. We found no notice that the pause ended or still applies. Ask the hall before paying.") : "",
    cards.some((c) => c.id === 182) ? (km ? "ចំណាំ៖ តារាងនេះមានតែឱសថស្ថានរង។ ឱសថស្ថានធំ សូមសួរក្រសួងសុខាភិបាល ឬមន្ទីរសុខាភិបាល។" : "Note: this table covers sub-pharmacies only. For a full pharmacy, ask the Ministry of Health or the provincial health department.") : "",
    long ? (km ? "ប្រាប់ប្រភេទផ្ទះ ទំហំ និងកន្លែង (ភ្នំពេញ ក្រុង ឬស្រុក) យើងខ្ញុំនឹងប្រាប់ថ្លៃច្បាស់។" : "Tell us the kind of house, its size and the place (Phnom Penh, city or district) for the exact fee.") : ""].filter(Boolean);
  // "a flat of 120 m²": only that kind of house
  for (const p of parts) if (p.c.id === 222) {
    const k = /ល្វែង|\b(flat|row ?house|shop ?house|townhouse)/i.test(f) ? "ផ្ទះល្វែង" : /ភូមិគ្រឹះ|វីឡា|villa/i.test(f) ? "ភូមិគ្រឹះ ពាក់កណ្តាលភូមិគ្រឹះ" : /ថ្មក្រោម|ឈើ|wood/i.test(f) ? "ផ្ទះថ្មក្រោមឈើលើ" : "";
    if (k) { Object.assign(p, lines({ ...p.c, rows: p.c.rows.filter((r) => r.sub[0] === k) }, km, at, n)); const i = tail.findIndex((x) => /ប្រភេទផ្ទះ|kind of house/.test(x)); if (i >= 0) tail.splice(i, 1); }
  }
  const text = parts.map((p) => `${km ? p.c.km : p.c.en}${at && varies ? ` · ${AT[at][km ? 0 : 1]}` : ""}\n${p.L.join("\n")}`).join("\n\n") + "\n" + tail.join("\n"), sources = srcs(data, pages, pause, km);
  const c0 = cards[0], next = [!docs && (km ? "ត្រូវយកឯកសារអ្វីខ្លះទៅ?" : "Which documents do I need to bring?"), km ? "សាលាខណ្ឌមានសេវាអ្វីខ្លះ?" : "What other services does the khan hall have?"].filter(Boolean);
  return { cards, strong, money, docs, at, fact: { text, sources, next }, chunk: { ...sources[0], text: `${km ? c0.km : c0.en}\n${text.replace(/ ?\[\d\]/g, "")}` } };
}
