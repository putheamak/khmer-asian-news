// 26 Dec 12:08 (Mak's test): khan governors, sangkats, ministers, addresses. Facts come from data, NOT from the AI: instant, free, always the same.
// docs/ask-places.json = NCDD gazetteer (MIT package) + area/population (Wikipedia/census) + ask_offices.yaml. Built by tools/build_places.py.
// Addresses: OpenStreetMap search (Nominatim). Its rules (operations.osmfoundation.org/policies/nominatim): at most 1 request a second for the whole
// app, our own User-Agent, credit to OpenStreetMap, answers kept (ask_cache), no autocomplete, no bulk. Do not loosen this.
import { askSkelLa } from "./askpeople.js";
const kd = (n) => String(n).replace(/\d/g, (d) => "០១២៣៤៥៦៧៨៩"[d]), th = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
const norm = (s) => String(s).replace(/[\u200b-\u200d\s]/g, "").replace(/ចម្ការ/g, "ចំការ").replace(/ឬស្សី|ឬស្សី/g, "ឫស្សី").replace(/ទួលគោគ/g, "ទួលគោក").replace(/ប្រាំពីរមករា|7មករា/g, "៧មករា").replace(/្ដ/g, "្ត");
const NAME = /ឈ្មោះ|ជានរណា|ជាអ្នកណា|អ្នកណា|នរណា|បច្ចុប្បន្ន|សព្វថ្ងៃ|\bwho\b|\bname\b|current/i, PAST = /អតីត|ដំបូង|មុនគេ|ធ្លាប់|ពីមុន|ក្លាយ|former|first|previous|become|history/i;
export const ASK_OFFICE = /រដ្ឋមន្ត្រី|អភិបាល|ចៅហ្វាយ(ខណ្ឌ|ខេត្ត|ស្រុក|ក្រុង|រាជធានី)|ចៅសង្កាត់|មេឃុំ|\bministers?\b|governor|\bmayor\b|commune chief/i;
const LIST = /អ្វីខ្លះ|អីខ្លះ|ណាខ្លះ|ប៉ុន្មាន|how many|which|what|list/i, SUB = /សង្កាត់|ឃុំ|ខណ្ឌ|ស្រុក|ក្រុង|ខេត្ត|sangkat|commune|khan|district|province/i;
const AREA = /ផ្ទៃដី|ផ្ទៃក្រឡា|ទំហំ|គីឡូម៉ែត្រការ៉េ|គីឡូម៉ែតការ៉េ|\barea\b|km2|km²|square k|how (big|large)/i, POP = /ប្រជាជន|ប្រជាពលរដ្ឋ|population|how many people|inhabitants/i;
const HALL = /សាលា(សង្កាត់|ខណ្ឌ|ឃុំ|ស្រុក|ក្រុង|ខេត្ត|រាជធានី)|(commune|sangkat|khan|district|city|provincial) (hall|office)/i, PHONE = /លេខ(ទំនាក់ទំនង|ទូរស័ព្ទ|ទូរសព្ទ|ណា)|ទូរស័ព្ទទៅ|ទាក់ទង.{0,40}លេខ|phone|contact/i;
const POLICE = /ប៉ុស្តិ៍|ប៉ុស្ដិ៍|ប៉ុស្តិ|ប៉ូលិស|ប៉ូលីស|អធិការដ្ឋាន|នគរបាល|\bpolice\b/i, MAP = /ផែនទី|ចង្អុលផ្លូវ|\bmap\b|directions/i;
// a sentence that asks or requests something (a thank-you or a remark that only NAMES a hall must not get the same card again, 26 Dec)
export const ASK_ASKS = /[?？]|តើ|ណា|អ្វី|(^|\s|មាន|ឈ្មោះ)អី|ប៉ុន្មាន|យ៉ាងម៉េច|ធ្វើម៉េច|សុំ|សូមប្រាប់|សូមជួយ|ជួយ|ខ្ញុំសួរ|ចង់ដឹង|ចង់បាន|ត្រូវការ|ទេ\s*$|\b(what|where|who|which|how|when|can|could|please|need|want|is|are|do|does)\b/i;
export const ASK_WHERE = /នៅឯណា|នៅទីណា|នៅត្រង់ណា|កន្លែងណា|ទីតាំង|អាសយដ្ឋាន|ខណ្ឌណា|ខេត្តណា|ស្រុកណា|\bwhere (is|are|can i find)\b|\baddress\b|located|which (khan|province|district)/i;
const mapUrl = (q) => "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(q);

// the place named in the text: {lv: "P"|"D"|"C", …}. A district or commune needs its word before it (ខណ្ឌសែនសុខ), so a name inside another word is never taken.
export function askPlace(data, text) {
  const t = norm(text), best = [];
  const near = (n, words) => { let i = -1; while ((i = t.indexOf(n, i + 1)) >= 0) if (words.some((w) => t.slice(0, i).endsWith(w))) return true; return false; };
  for (const [k, en] of data.C.map((c) => [norm(c[1]), c])) if (k.length > 2 && near(k, ["សង្កាត់", "ឃុំ", "ប៉ុស្តិ៍", "ប៉ូលិស", "ប៉ូលីស", "ប៉ុស្តិ៍នគរបាល", "រដ្ឋបាល"])) best.push({ lv: "C", x: en, n: k.length });
  for (const d of data.D) { const k = norm(d.km); if (near(k, ["ខណ្ឌ", "ស្រុក", "ក្រុង"])) best.push({ lv: "D", x: d, n: k.length + 100 }); }
  if (!best.length) for (const p of data.P) { const k = norm(p.km); if (t.includes(k)) best.push({ lv: "P", x: p, n: k.length }); }
  if (!best.length && /[a-z]/i.test(text)) {
    const w = text.toLowerCase().replace(/\bkork\b/g, "kouk").replace(/\b(1|i)\b(?=\W*$|\W+(police|sangkat|khan|phnom|in)\b)/g, "ti muoy").replace(/\b(2|ii)\b/g, "ti pir").replace(/\b(3|iii)\b/g, "ti bei").replace(/[^a-z' ]/g, " ").split(/\s+/).filter(Boolean), grams = [];
    for (let i = 0; i < w.length; i++) for (let k = 1; k <= 5; k++) if (w[i + k - 1]) grams.push({ s: askSkelLa(w.slice(i, i + k).join(" ").replace(/ /g, "")), pre: w[i - 1] || "", post: w[i + k] || "", raw: w.slice(i, i + k).join("") });
    const lvl = (g, a) => a.includes(g.pre) || a.includes(g.post), eq = (g, en) => g.s.length > 1 && Math.abs(g.raw.length - en.replace(/ /g, "").length) <= 2 && g.s === askSkelLa(en.replace(/ /g, "")) && g.raw[0] === en[0].toLowerCase();
    for (const d of data.D) if (grams.some((g) => lvl(g, ["khan", "district", "srok", "krong", "section"]) && eq(g, d.en))) best.push({ lv: "D", x: d, n: 100 + (d.c.startsWith("12") ? 1 : 0) });
    if (!best.length) for (const c of data.C) if (grams.some((g) => lvl(g, ["sangkat", "commune", "khum", "police"]) && eq(g, c[2]))) best.push({ lv: "C", x: c, n: c[2].length * 10 + (c[0].startsWith("12") ? 5 : 0) });
    if (!best.length) for (const p of data.P) if (grams.some((g) => g.raw.length > 2 && eq(g, p.en.normalize("NFD").replace(/[\u0300-\u036f]/g, "")))) best.push({ lv: "P", x: p, n: g0(p) });
  }
  best.sort((a, b) => b.n - a.n || (b.lv === "C") - (a.lv === "C") || (a.lv === "C" ? b.x[0].startsWith("12") - a.x[0].startsWith("12") : 0));
  // communes with the same name: Phnom Penh first, the others are mentioned
  return best[0] ? { ...best[0], same: best[0].lv === "C" ? best.slice(1).filter((x) => x.lv === "C" && x.n === best[0].n).slice(0, 3) : [] } : null;
}
const g0 = (p) => p.en.length;
// → { text, sources, map, none } or null (not a question that data can answer)
const officeSource = (o, data) => {
  const h = new URL(o.url).hostname.replace(/^(www|m)\./, ""), gov = h.endsWith(".gov.kh"), wiki = /wikipedia|wikiwand/.test(h);
  return { name: h === "akp.gov.kh" ? "AKP (ទីភ្នាក់ងារសារព័ត៌មានជាតិកម្ពុជា)" : wiki ? "Wikipedia · " + decodeURIComponent(o.url.split("/").pop()).replace(/_/g, " ") : `${h} · ${o.km}`,
    url: o.url, checked: data.checked, kind: gov ? "official" : wiki ? "wiki" : "press", text: "" };
};
export function askFacts(data, q, before, km) {
  if (!data) return null;
  const src = { name: km ? "បញ្ជីឈ្មោះភូមិ ឃុំ ស្រុក ខេត្ត (NCDD)" : "Cambodia gazetteer (NCDD): provinces, districts, communes", url: data.source, checked: data.checked, kind: "place", text: "" };
  const stat = (x) => ({ name: `Wikipedia · ${x.en}`, url: x.url, checked: data.checked, kind: "wiki", text: "" });
  // 1. who holds an office
  if (ASK_OFFICE.test(q) && (NAME.test(q) || /បញ្ជី|ទាំងអស់|\blist\b/i.test(q)) && !PAST.test(q)) {
    const low = q.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/ចៅហ្វាយ(?=ខេត្ត|រាជធានី)/g, "អភិបាល"), minister = /រដ្ឋមន្ត្រី|minister/i.test(q), pm = /នាយករដ្ឋមន្ត្រី|prime minister/i.test(q), local = /ខណ្ឌ|ស្រុក|សង្កាត់|ឃុំ|ក្រុង|khan|district|commune/i.test(q);
    const hit = (local && !/ខណ្ឌ|\bkhan\b/i.test(q)) || /អភិបាលរង|អនុប្រធាន|រដ្ឋលេខាធិការ|\b(deputy|vice)[ -]governor/i.test(q) ? null : data.offices.find((o) => !!o.khan === !!local && (minister ? (pm ? /prime minister$/i.test(o.en) : !/governor|prime minister$/i.test(o.en)) : /governor/i.test(o.en)) && new RegExp(o.rx, "i").test(low));
    if (!minister && /\b(city|town|municipality)\b/i.test(q) && !/phnom penh/i.test(q)) { const c = districtGovernor(data, q, before, km, true); if (c) return c; }     // "governor of Siem Reap city" is not the province's
    if (hit) {
      const since = /^\d{4}-\d\d-\d\d$/.test(hit.since) ? hit.since.split("-").reverse().join("/") : "";
      return { text: km ? `${hit.km} គឺ ${hit.f ? (hit.khan ? "លោកស្រី" : "លោកជំទាវ") : /Nimul|Sackona|Phavi/.test(hit.name_en) ? "លោកស្រី" : "លោក"} ${hit.name_km}${hit.name_en ? ` (${hit.name_en})` : ""} [1]។${since ? ` កាន់តំណែងនេះតាំងពីថ្ងៃទី ${kd(since)}។` : ""}\n${hit.seen ? `ឈ្មោះនេះមាននៅក្នុងព័ត៌មានថ្ងៃទី ${kd(hit.seen.split("-").reverse().join("/"))}។` : `ប្រភពនេះបានអានថ្ងៃទី ${kd(data.checked.split("-").reverse().join("/"))}។`} តំណែងអាចផ្លាស់ប្តូរ។`
        : `The ${hit.en} is ${hit.name_en || hit.name_km} [1]${since ? `, in this office since ${since}` : ""}.\n${hit.seen ? `Named in news of ${hit.seen}` : `Source read on ${data.checked}`}; offices can change.`,
        sources: [officeSource(hit, data)] };
    }
    if (!minister && !hit && !local && /ខេត្ត|provinc/i.test(q) && (LIST.test(q) || /ទាំងអស់|ទាំង ?(២៤|២៥|24|25)|បញ្ជី|\ball\b/i.test(q)) && !askPlace(data, q)) {      // the 25 provincial governors
      const L = data.offices.filter((o) => /governor/i.test(o.en) && !o.khan);
      return { text: (km ? `អភិបាលរាជធានី ខេត្ត ទាំង ${kd(L.length)} [1]៖\n` : `The governors of the capital and provinces (${L.length}) [1]:\n`) + L.map((o) => (km ? `- ${o.km.replace("អភិបាល", "")}៖ ${o.name_km}` : `- ${o.en.replace("Governor of ", "")}: ${o.name_en || o.name_km}`)).join("\n") + (km ? "\nតំណែងអាចផ្លាស់ប្តូរ។ ថ្ងៃ និងប្រភពនៃឈ្មោះនីមួយៗ មាននៅលើទំព័រ [1]។" : "\nOffices can change. The date and source of each name are on the page [1]."),
        sources: [{ name: km ? "តាព្រហ្ម · ឈ្មោះអភិបាលខេត្តទាំង ២៥" : "Taprom · governors of the 25 provinces", url: "https://taprom.com/guide/provincial-governors/", checked: data.checked, kind: "note", text: "" }] };
    }
    const dg = minister ? null : districtGovernor(data, q, before, km, local); if (dg) return dg;
    const p = askPlace(data, q) || askPlace(data, before), where = p ? label(data, p, km) : "";
    return { none: true, office: true, sources: [], map: p ? mapUrl(hallOf(data, p)) : "", text: km
      ? `សូមអភ័យទោស យើងខ្ញុំមិនទាន់មានឈ្មោះដែលបានផ្ទៀងផ្ទាត់សម្រាប់តំណែងនេះទេ${where ? ` (${where})` : ""}។ តំណែងនេះផ្លាស់ប្តូរញឹកញាប់ ដូច្នេះយើងខ្ញុំមិនទាយទេ។ សូមសួរសាលារដ្ឋបាលផ្ទាល់ ឬមើលទំព័រផ្លូវការរបស់រដ្ឋបាលនោះ។`
      : `Sorry, we do not have a confirmed name for this office${where ? ` (${where})` : ""}. It changes often, so we will not guess. Please ask the administration, or look at its official page.` };
  }
  const sub = SUB.test(q), list = LIST.test(q), area = AREA.test(q), pop = POP.test(q), hall = HALL.test(q), phone = PHONE.test(q), where = ASK_WHERE.test(q), police = POLICE.test(q), map = MAP.test(q);
  if (!ASK_ASKS.test(q) && [...q].length > 25 && !area && !pop && !(sub && list)) return null;
  const pol = askPolice(data, q, before, km, { police, where, phone, map, hall });
  if (pol) return pol;
  if (!(area || pop || hall || phone || where || (sub && list))) return null;
  // 2. the whole country
  if (/កម្ពុជា|ប្រទេសយើង|ទូទាំងប្រទេស|cambodia/i.test(q) && !hall && !where && !area && !pop && /ខេត្ត|ខណ្ឌ|ស្រុក|ឃុំ|សង្កាត់|province|khan|district|commune/i.test(q) && !askPlace(data, q.replace(/cambodia/gi, "")))
    return { sources: [src], text: km ? `កម្ពុជាមានរាជធានី-ខេត្តទាំងអស់ ២៥៖ រាជធានី ១ និងខេត្ត ២៤ [1]។ ក្រោមនោះមាន ស្រុក ក្រុង និងខណ្ឌ ចំនួន ${kd(data.D.length)} (ក្នុងនោះ ភ្នំពេញមាន ១៤ ខណ្ឌ) និងឃុំ សង្កាត់ ចំនួន ${kd(th(data.C.length))} [1]។`
      : `Cambodia has 25 provinces in all: 1 capital and 24 provinces [1]. Below them are ${data.D.length} districts, cities and khans (14 khans in Phnom Penh) and ${th(data.C.length)} communes and sangkats [1].` };
  const p = askPlace(data, q) || (before ? askPlace(data, before) : null);
  if (!p) return null;
  const name = label(data, p, km), kids = p.lv === "D" ? data.C.filter((c) => c[0].slice(0, -2) === p.x.c).map((c) => (km ? c[1] : c[2])) : p.lv === "P" ? data.D.filter((d) => d.c.length === 4 ? d.c.slice(0, 2) === p.x.c : "0" + d.c.slice(0, 1) === p.x.c).map((d) => (km ? d.km : d.en)) : [];
  const pp = p.lv === "D" && p.x.c.startsWith("12"), kid = p.lv === "D" ? (km ? (pp ? "សង្កាត់" : "ឃុំ/សង្កាត់") : pp ? "sangkats" : "communes") : km ? (p.x.c === "12" ? "ខណ្ឌ" : "ស្រុក/ក្រុង") : p.x.c === "12" ? "khans" : "districts and cities";
  const lines = [], sources = [];
  const cite = (s) => { let i = sources.findIndex((x) => x.url === s.url); if (i < 0) i = sources.push(s) - 1; return `[${i + 1}]`; };
  const wantList = kids.length && (hall || (sub && list && (p.lv === "D" ? /សង្កាត់|ឃុំ|sangkat|commune/i : /ខណ្ឌ|ស្រុក|ក្រុង|khan|district/i).test(q.replace(km ? new RegExp("(ខណ្ឌ|ស្រុក|ក្រុង)\\s*" + p.x.km) : /$^/, ""))));
  if (wantList && !(hall && !/សាលា(សង្កាត់|ឃុំ)|commune|sangkat/i.test(q))) lines.push(km ? `${name} មាន ${kd(kids.length)} ${kid}៖ ${kids.join(", ")} ${cite(src)}។` : `${name} has ${kids.length} ${kid}: ${kids.join(", ")} ${cite(src)}.`);
  if (area && p.x.area) lines.push(km ? `ផ្ទៃដី${name}៖ ប្រហែល ${kd(th(p.x.area))} គីឡូម៉ែត្រការ៉េ ${cite(stat(p.x))}។` : `Area of ${name}: about ${th(p.x.area)} km² ${cite(stat(p.x))}.`);
  if (pop && p.x.pop) lines.push(km ? `ប្រជាជន${name}៖ ${kd(th(p.x.pop))} នាក់ (ឆ្នាំ ${kd(p.x.year || "?")}) ${cite(stat(p.x))}។` : `Population of ${name}: ${th(p.x.pop)} (${p.x.year || "?"}) ${cite(stat(p.x))}.`);
  const H = (data.halls || {})[p.lv === "C" ? p.x[0] : p.x.c];
  if ((hall || phone) && H && !(p.lv === "D" && /សាលា(សង្កាត់|ឃុំ)/.test(q))) {                  // a hall we know (ask_contacts.yaml)
    const hs = { name: "Google Maps · " + hallOf(data, p), url: mapUrl(hallOf(data, p)), checked: (H.from.match(/\d{4}-\d\d-\d\d/) || [data.checked])[0], kind: "contact", text: "" }, ps = telOf(data, p);
    lines.push(km ? `${hallOf(data, p)}\n- ទូរស័ព្ទ៖ ${H.tel} ${cite(hs)}\n- អាសយដ្ឋាន៖ ${H.addr_km} ${cite(hs)}` : `${name}: hall\n- Phone: ${H.tel} ${cite(hs)}\n- Address: ${H.addr_en} ${cite(hs)}`);
    if (ps) lines.push(km ? `- អធិការដ្ឋាននគរបាល៖ ${ps.tel} ${cite(polSrc(data, km))}` : `- Police inspectorate: ${ps.tel} ${cite(polSrc(data, km))}`);
    lines.push(km ? "លេខអាចផ្លាស់ប្តូរ។ បើហៅមិនចូល សូមមើលលេខថ្មីលើផែនទី។" : "Numbers can change. If it does not answer, check the map.");
    return { text: lines.join("\n"), sources, map: mapUrl(hallOf(data, p)) };
  }
  const pin = p.lv === "D" && !/សាលា(សង្កាត់|ឃុំ)|commune|sangkat/i.test(q) ? (data.pins || {})[p.x.c] : null;
  if ((hall || where) && !phone && pin) {                                          // the hall is on OpenStreetMap: the button opens that exact point
    const os = { name: "OpenStreetMap · " + hallOf(data, p), url: `https://www.openstreetmap.org/?mlat=${pin[0]}&mlon=${pin[1]}#map=17/${pin[0]}/${pin[1]}`, checked: data.checked, kind: "osm", text: "" };
    lines.push(km ? `${hallOf(data, p)} មានទីតាំងនៅលើផែនទី OpenStreetMap ${cite(os)}។ ចុច «បើកផែនទី» ខាងក្រោម ដើម្បីមើលផ្លូវទៅ។ យើងខ្ញុំមិនទាន់មានលេខផ្ទះ ឬលេខទូរស័ព្ទដែលបានផ្ទៀងផ្ទាត់ទេ។` : `The hall of ${name} is on OpenStreetMap ${cite(os)}. Use “Open the map” below for the way there. We do not have a checked street number or phone number yet.`);
    return { text: lines.join("\n"), sources, map: mapUrl(pin.join(",")) };
  }
  if (hall || phone) {
    lines.push(km ? `យើងខ្ញុំមិនទាន់មាន${phone ? "លេខទូរស័ព្ទ" : "អាសយដ្ឋាន"}ដែលបានផ្ទៀងផ្ទាត់ទេ។ ចុច «បើកផែនទី» ខាងក្រោម ដើម្បីរកសាលា${phone ? " និងលេខទូរស័ព្ទ" : ""}ដែលនៅជិត។`
      : `We do not have a checked ${phone ? "phone number" : "address"} yet. Use “Open the map” below to find the hall${phone ? " and its phone number" : ""}.`);
    const near = telOf(data, p);
    if (near && phone) lines.push(km ? `${near.name}៖ ${near.tel} ${cite(polSrc(data, km))} (លេខឆ្នាំ ២០២០ អាចផ្លាស់ប្តូរ)។` : `${near.name_en}: ${near.tel} ${cite(polSrc(data, km))} (2020 number, it may have changed).`);
    return { text: lines.join("\n"), sources, map: mapUrl(hallOf(data, p, /សាលា(សង្កាត់|ឃុំ)|commune|sangkat/i.test(q))), none: !sources.length };
  }
  if (!lines.length && where && p.lv !== "P") {
    lines.push(km ? `${name} ${cite(src)}។` : `${name} ${cite(src)}.`);
    if (p.same?.length) lines.push((km ? "មានឈ្មោះដូចគ្នានៅកន្លែងផ្សេងទៀត៖ " : "The same name also exists elsewhere: ") + p.same.map((x) => label(data, x, km)).join("; ") + (km ? "។" : "."));
  }
  if (!lines.length) return null;
  // what people ask next about the same place
  const nm = km ? name.split(" ")[0] : p.lv === "D" && pp ? "Khan " + p.x.en : p.x.en, next = p.lv === "C" ? [] : [
    kids.length && !wantList && (km ? `${nm}មាន${kid.split("/")[0]}អ្វីខ្លះ?` : `Which ${kid} are in ${nm}?`),
    p.x.area && !area && (km ? `${nm}មានផ្ទៃដីប៉ុន្មាន?` : `What is the area of ${nm}?`),
    p.x.pop && !pop && (km ? `${nm}មានប្រជាជនប៉ុន្មាន?` : `What is the population of ${nm}?`)].filter(Boolean);
  return { text: lines.join("\n"), sources, next, map: where ? mapUrl(plain(data, p)) : "" };
}
// 26 Dec 23:33 (Mak: the whole country): governors of districts, cities and khans, each from a dated page (data.G). No deputies.
const kindOf = (data, c) => (String(c).length === 4 && String(c).startsWith("12") ? 2 : (data.K || []).includes(c) ? 1 : 0), KIND = [["ស្រុក", "district"], ["ក្រុង", "city"], ["ខណ្ឌ", "khan"]];
const dName = (data, d, km) => { const k = kindOf(data, d.c); return km ? KIND[k][0] + d.km : k === 2 ? "Khan " + d.en : d.en + (k ? " city" : " district"); };
const pName = (P, km) => (km ? (P.c === "12" ? "រាជធានី" : "ខេត្ត") + P.km : P.en + (P.c === "12" ? "" : " province"));
const NA_KM = "N/A (មិនទាន់រកឃើញ)", NA_EN = "N/A (not found yet)";     // 27 Dec (Mak): the missing names are shown and highlighted (docs/ask paints "N/A")
// 27 Dec: "which districts have no governor's name yet?" / "all district governors of the country": one line per province, the missing ones by name
function nationwide(data, km) {
  const L = data.P.map((P) => { const D = data.D.filter((d) => prov(data, d.c) === P); return { P, D, no: D.filter((d) => !data.G[d.c]) }; }), n = data.D.filter((d) => data.G[d.c]).length;
  return { text: (km ? `អភិបាលក្រុង ស្រុក ខណ្ឌ ទូទាំងប្រទេស៖ មានឈ្មោះ ${kd(n)} ក្នុងចំណោម ${kd(data.D.length)} [1]។ នៅខ្វះ ${kd(data.D.length - n)}៖\n` : `Governors of cities, districts and khans: ${n} of ${data.D.length} names found [1]. Still missing: ${data.D.length - n}\n`)
    + L.filter((x) => x.no.length).map((x) => `- ${pName(x.P, km)} (${km ? kd(x.D.length - x.no.length) + "/" + kd(x.D.length) : x.D.length - x.no.length + "/" + x.D.length}): N/A ${x.no.map((d) => dName(data, d, km)).join(", ")}`).join("\n")
    + (km ? "\nដើម្បីមើលឈ្មោះ សូមសួរតាមខេត្ត ឧទាហរណ៍៖ «បញ្ជីអភិបាលស្រុកក្នុងខេត្តតាកែវ»។" : "\nTo see the names, ask by province: “List of all district governors in Takeo”."),
    sources: [{ name: km ? "បញ្ជីឈ្មោះភូមិ ឃុំ ស្រុក ខេត្ត (NCDD)" : "Cambodia gazetteer (NCDD): provinces, districts, communes", url: data.source, checked: data.checked, kind: "place", text: "" }],
    next: km ? ["បញ្ជីអភិបាលខណ្ឌក្នុងរាជធានីភ្នំពេញ", "បញ្ជីអភិបាលស្រុកក្នុងខេត្តតាកែវ"] : ["List of all khan governors in Phnom Penh", "List of all district governors in Takeo"] };
}
function districtGovernor(data, q, before, km, local) {
  if (!data.G || /អភិបាលរង|អនុប្រធាន|\b(deputy|deputies|vice)\b/i.test(q)) return null;
  const low = q.toLowerCase().replace(/\b(city|town|municipality)\b/g, "krong").replace(/poi ?pet/g, "paoy paet").replace(/sisophon|serey sophorn/g, "serei saophoan").replace(/ta ?khmao/g, "ta khmau").replace(/sihanouk ?ville/g, "krong preah sihanouk").replace(/kampong som\b/g, "kampong soam"), day = (s) => (km ? kd(s.split("-").reverse().join("/")) : s), of = (P) => data.D.filter((d) => prov(data, d.c) === P);
  let p = askPlace(data, low) || (local ? askPlace(data, before) : null);
  // "Who is the governor of Poipet?": a district's name without the word district
  if (!local && p?.lv !== "D") { const t = norm(q), d = data.D.filter((d) => (d.km.length > 3 && t.includes(norm(d.km))) || (d.en.length > 4 && low.includes(d.en.toLowerCase()))).filter((d) => !data.P.some((P) => norm(P.km) === norm(d.km) || P.en.toLowerCase() === d.en.toLowerCase())).sort((a, b) => b.km.length - a.km.length)[0]; p = d ? { lv: "D", x: d } : null; }
  if (!p && local && (LIST.test(q) || /ទាំងអស់|ទូទាំង|បញ្ជី|\ball\b/i.test(q))) return nationwide(data, km);
  if (!p || p.lv === "C") return null;
  if (p.lv === "P") {                                                              // all governors of one province's districts
    if (!local || !(LIST.test(q) || /ទាំងអស់|ទាំង ?[០-៩\d]|បញ្ជី|\ball\b/i.test(q))) return null;
    const L = of(p.x), have = L.filter((d) => data.G[d.c]), no = L.filter((d) => !data.G[d.c]); if (!have.length) return null;
    const sources = have.map((d) => ({ ...officeSource({ url: data.G[d.c][3], km: "អភិបាល" + dName(data, d, 1) }, { checked: data.G[d.c][2] }) }));      // 27 Dec (Mak): no page of its own: every name carries its own source here
    return { text: (km ? `អភិបាល${p.x.c === "12" ? "ខណ្ឌ" : "ក្រុង ស្រុក"} ក្នុង${pName(p.x, 1)}៖ មានឈ្មោះ ${kd(have.length)} ក្នុងចំណោម ${kd(L.length)}\n` : `Governors in ${pName(p.x)}: ${have.length} of ${L.length} names found\n`)
      + L.map((d) => { const g = data.G[d.c], n = have.indexOf(d) + 1; return !g ? `- ${dName(data, d, km)}${km ? "៖" : ":"} ${km ? NA_KM : NA_EN}` : km ? `- ${dName(data, d, 1)}៖ ${g[1] === "F" ? "លោកស្រី" : "លោក"} ${g[0]} [${n}]` : `- ${dName(data, d)}: ${g[0]} [${n}]`; }).join("\n")
      + (km ? "\nថ្ងៃនៃព័ត៌មាននីមួយៗ មាននៅក្រោម។ តំណែងអាចផ្លាស់ប្តូរ។" : "\nThe date of each source is below. Offices can change."), sources };
  }
  // the same name twice (ស្រុកសំរោង in Takeo, ក្រុងសំរោង in Oddar Meanchey; Kampot, Svay Rieng…): the word ក្រុង/ស្រុក or the province decides, else both
  let S = data.D.filter((d) => norm(d.km) === norm(p.x.km)); const t = norm(q);
  if (S.length > 1) { const inP = S.filter((d) => t.includes("ខេត្ត" + norm(prov(data, d.c).km)) || (!km && low.includes(prov(data, d.c).en.toLowerCase()))), k = S.filter((d) => (km ? t.includes(KIND[kindOf(data, d.c)][0] + norm(d.km)) : new RegExp(KIND[kindOf(data, d.c)][1] === "city" ? "krong" : KIND[kindOf(data, d.c)][1] + "|srok").test(low))); S = inP.length ? inP : k.length ? k : S; }
  S = S.filter((d) => data.G[d.c]); if (!S.length) return null;
  const sources = [], lines = S.map((d) => { const g = data.G[d.c], P = prov(data, d.c); sources.push(officeSource({ url: g[3], km: "អភិបាល" + dName(data, d, 1) }, { checked: g[2] })); const n = `[${sources.length}]`;
    return km ? `អភិបាល${dName(data, d, 1)} (${pName(P, 1)}) គឺ ${g[1] === "F" ? "លោកស្រី" : "លោក"} ${g[0]} ${n}។\nឈ្មោះនេះមាននៅក្នុងព័ត៌មានថ្ងៃទី ${day(g[2])}។` : `The governor of ${dName(data, d)} (${pName(P)}) is ${g[0]} ${n}.\nNamed in news of ${g[2]}.`; });
  const d = S[0], P = prov(data, d.c);
  return { text: lines.join("\n") + (km ? " តំណែងអាចផ្លាស់ប្តូរ។" : " Offices can change."), sources, next: km ? [`សាលា${dName(data, d, 1)}នៅឯណា?`, `អភិបាល${P.c === "12" ? "ខណ្ឌ" : "ស្រុក ក្រុង"}ទាំងអស់ក្នុង${pName(P, 1)}`] : [`Where is the ${dName(data, d)} hall?`, `List of all district governors in ${pName(P)}`] };
}
const prov = (data, code) => data.P.find((p) => p.c === (code.length % 2 ? "0" + code[0] : code.slice(0, 2)));
export function label(data, p, km) {
  if (p.lv === "P") return km ? (p.x.c === "12" ? "រាជធានី" : "ខេត្ត") + p.x.km : p.x.en + (p.x.c === "12" ? "" : " province");
  if (p.lv === "D") { const P = prov(data, p.x.c), k = P.c === "12"; return km ? `${dName(data, p.x, 1)} ${k ? "រាជធានី" : "ខេត្ត"}${P.km}` : `${dName(data, p.x)}, ${P.en}`; }
  const P = prov(data, p.x[0]), D = data.D.find((d) => d.c === p.x[0].slice(0, -2)), k = P.c === "12";
  return km ? `${k ? "សង្កាត់" : "ឃុំ/សង្កាត់"}${p.x[1]} ស្ថិតក្នុង${k ? "ខណ្ឌ" : "ស្រុក/ក្រុង"}${D.km} ${k ? "រាជធានី" : "ខេត្ត"}${P.km}` : `${p.x[2]} is in ${k ? "Khan " : ""}${D.en}${k ? "" : " district"}, ${P.en}`;
}
const plain = (data, p) => (p.lv === "C" ? `${p.x[2]} ${data.D.find((d) => d.c === p.x[0].slice(0, -2)).en}` : p.x.en) + ", " + prov(data, p.lv === "C" ? p.x[0] : p.lv === "D" ? p.x.c : p.x.c).en + ", Cambodia";
const hallOf = (data, p, commune) => (p.lv === "C" || commune ? "សាលាសង្កាត់ " : p.lv === "D" ? "សាលា" + KIND[kindOf(data, p.x.c)][0] : p.x.c === "12" ? "សាលារាជធានី" : "សាលាខេត្ត") + (p.lv === "C" ? p.x[1] : p.x.km) + (p.lv === "P" ? "" : " " + prov(data, p.lv === "C" ? p.x[0] : p.x.c).km);

// ---- police posts (26 Dec, Mak's test: "where is the police post of Sangkat Kouk Khleang?")
const polSrc = (data, km) => ({ name: km ? "បញ្ជីលេខទំនាក់ទំនងនគរបាល (Open Development Cambodia, ២០២០)" : "Police contact list (Open Development Cambodia, 2020)", url: "https://data.opendevelopmentcambodia.net/dataset/contact-numbers-fourteen-inspection-de-la-police-khan", checked: data.checked, kind: "contact", text: "" });
function telOf(data, p) {
  const P = data.police || {}, code = p.lv === "C" ? p.x[0] : p.lv === "D" ? p.x.c : "", hit = P[code];
  if (hit?.tel) return { ...hit, name: p.lv === "C" ? `ប៉ុស្តិ៍នគរបាលរដ្ឋបាល${p.x[1]}` : `អធិការដ្ឋាននគរបាល${p.x.km}`, name_en: p.lv === "C" ? `${p.x[2]} police post` : `${p.x.en} police inspectorate` };
  return null;
}
function askPolice(data, q, before, km, w) {
  let p = askPlace(data, q);
  const was = before ? askPlace(data, before) : null;
  if (/ប៉ុស្ត|ប៉ុស្ដ|post/i.test(q) && was?.lv === "C" && (!p || p.lv !== "C")) p = was;            // "that post" = the sangkat said before
  if (!p) p = was;
  if (!w.police || !p || p.lv === "P" || !(w.where || w.phone || w.map || /ខ្ញុំសួរ|រកប៉ុស្ត|ទៅប៉ុស្ត|ទីណា|កន្លែង/.test(q))) return null;
  const t = telOf(data, p), D = p.lv === "C" ? data.D.find((d) => d.c === p.x[0].slice(0, -2)) : p.x, P = prov(data, p.lv === "C" ? p.x[0] : p.x.c), k = P.c === "12", src = polSrc(data, km);
  const nm = p.lv === "C" ? `ប៉ុស្តិ៍នគរបាលរដ្ឋបាល${p.x[1]}` : `អធិការដ្ឋាននគរបាល${k ? "ខណ្ឌ" : ""}${p.x.km}`, en = p.lv === "C" ? `${p.x[2]} police post` : `${p.x.en} police inspectorate`;
  const place = km ? `${p.lv === "C" ? (k ? "សង្កាត់" : "ឃុំ/សង្កាត់") + p.x[1] + " " : ""}${k ? "ខណ្ឌ" : "ស្រុក/ក្រុង"}${D.km} ${k ? "រាជធានី" : "ខេត្ត"}${P.km}` : `${p.lv === "C" ? p.x[2] + ", " : ""}${k ? "Khan " : ""}${D.en}, ${P.en}`;
  const L = [km ? nm : en, km ? `- ទីតាំង៖ ${place} [1]` : `- Where: ${place} [1]`];
  if (t) L.push(km ? `- ទូរស័ព្ទ៖ ${t.tel} [1] (លេខឆ្នាំ ២០២០ អាចផ្លាស់ប្តូរ)` : `- Phone: ${t.tel} [1] (2020 number, it may have changed)`);
  L.push(km ? "ចុច «បើកផែនទី» ដើម្បីមើលផ្លូវទៅ និងលេខថ្មី។" : "Use “Open the map” for directions and the newest number.");
  const gaz = { name: km ? "បញ្ជីឈ្មោះភូមិ ឃុំ ស្រុក ខេត្ត (NCDD)" : "Cambodia gazetteer (NCDD)", url: data.source, checked: data.checked, kind: "place", text: "" };
  return { text: L.join("\n"), sources: [t ? src : gaz], map: mapUrl(`${nm} ${p.lv === "C" ? D.km + " " : ""}${P.km}`), next: km ? ["បាត់អត្តសញ្ញាណបណ្ណ ធ្វើយ៉ាងណា?", ...(p.lv === "C" ? [`លេខទូរស័ព្ទ${k ? "ខណ្ឌ" : "ស្រុក"}${D.km}?`] : [])] : ["I lost my ID card. What should I do?"] };
}

// ---- where is a mall, a hospital, an embassy…: OpenStreetMap
export const askPlaceNamePrompt = (talk, q) => `Which place in Cambodia (building, market, mall, hospital, school, office, temple, street) does the last question ask the location of?
Write ONE line only: its usual English or Latin name as on a map, with the city, for example "AEON Mall 2 Sen Sok, Phnom Penh". Give a second usual name after " | " if there is one.
Write NONE when the question is not about where one named place is.

${talk}Last question: ${q}`;
export const askPlaceNames = (t) => (/^\W*none\b/i.test(t.trim()) ? [] : t.trim().split("\n")[0].split("|").map((x) => x.replace(/["*]/g, "").trim()).filter((x) => /^[A-Za-z0-9][\p{L}0-9'&.,() -]{3,90}$/u.test(x)).slice(0, 2));
const sleep = (ms) => new Promise((f) => setTimeout(f, ms));
export async function askOsm(env, names) {
  for (const n of names.slice(0, 2)) {
    const k = "osm:" + n.toLowerCase().slice(0, 120);
    let v = null;
    try { v = JSON.parse((await env.DB.prepare("SELECT v FROM ask_cache WHERE k = ? AND at > ?").bind(k, Math.floor(Date.now() / 1000) - 30 * 86400).first())?.v || "null"); } catch (e) { /* no cache yet */ }
    if (!v) {
      const last = Number((await env.DB.prepare("SELECT v FROM bot_settings WHERE k = 'osm_last'").first().catch(() => null))?.v || 0), wait = last + 1200 - Date.now();
      if (wait > 3000) return null;
      await env.DB.prepare("INSERT INTO bot_settings (k, v) VALUES ('osm_last', ?) ON CONFLICT(k) DO UPDATE SET v = excluded.v").bind(String(Date.now() + Math.max(0, wait))).run().catch(() => {});
      if (wait > 0) await sleep(wait);
      try {
        const r = await fetch(`${env.OSM_BASE || "https://nominatim.openstreetmap.org/"}search?q=${encodeURIComponent(n.replace(/,?\s*cambodia$/i, ""))}&format=jsonv2&limit=3&countrycodes=kh&extratags=1&accept-language=en`, { headers: { "User-Agent": "TapromAsk/1.0 (https://taprom.com)", Referer: "https://taprom.com/" }, signal: AbortSignal.timeout(6000) });
        if (!r.ok) { console.log("ask osm", r.status); return null; }
        v = (await r.json()).map((x) => ({ name: x.name, addr: x.display_name, lat: x.lat, lon: x.lon, id: `${x.osm_type}/${x.osm_id}`, web: x.extratags?.website || x.extratags?.["contact:website"] || "", tel: x.extratags?.phone || x.extratags?.["contact:phone"] || "" }));
        await env.DB.prepare("INSERT INTO ask_cache (k, v, at) VALUES (?, ?, ?) ON CONFLICT(k) DO UPDATE SET v = excluded.v, at = excluded.at").bind(k, JSON.stringify(v), Math.floor(Date.now() / 1000)).run().catch(() => {});
      } catch (e) { console.log("ask osm", String(e).slice(0, 80)); return null; }
    }
    const words = (s) => s.split(",")[0].toLowerCase().split(/[^a-z0-9]+/).filter((w) => w.length > 2 && !["the", "mall", "market", "hospital", "school", "wat", "phnom", "penh", "city", "embassy", "university", "phsar", "office"].includes(w)), want = words(n);
    const hit = (v || []).find((x) => x.name && (!want.length || want.some((w) => x.addr.toLowerCase().includes(w))));
    if (hit) return hit;
  }
  return null;
}
export function askOsmFact(hit, km) {
  const addr = hit.addr.replace(/, \d{5,6}(?=,|$)/, "").replace(/, Cambodia$/, ""), web = /^https?:\/\//.test(hit.web) ? hit.web : "";
  return { map: `https://www.google.com/maps/search/?api=1&query=${hit.lat},${hit.lon}`, sources: [{ name: "OpenStreetMap · " + hit.name, url: "https://www.openstreetmap.org/" + hit.id, checked: new Date().toISOString().slice(0, 10), kind: "osm", text: "" }],
    text: (km ? `${hit.name}\n- អាសយដ្ឋាន៖ ${addr} [1]` : `${hit.name}\n- Address: ${addr} [1]`) + (hit.tel ? `\n- ${km ? "ទូរស័ព្ទ៖" : "Phone:"} ${hit.tel} [1]` : "") + (web ? `\n- ${km ? "គេហទំព័រ៖" : "Website:"} ${web} [1]` : "") + (km ? "\nចុច «បើកផែនទី» ដើម្បីមើលផ្លូវទៅ។" : "\nUse “Open the map” for directions.") };
}
