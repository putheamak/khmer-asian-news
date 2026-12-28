// 28 Dec 2026, 13:57 (Mak: "compile and add hospitals and health centres"): 1,286 PUBLIC places (docs/ask-health.json, tools/build_health.py). No AI: the lists answer.
// Numbers: only a hospital's own ambulance line. A number marked as a director's or a deputy's never entered our data.
import { askPlace, label } from "./askplaces.js";
const kd = (n) => String(n).replace(/\d/g, (d) => "០១២៣៤៥៦៧៨៩"[d]);
const norm = (s) => String(s).replace(/[\u200b-\u200d\s]/g, "").replace(/្ដ/g, "្ត").replace(/ឌួង/g, "ដួង").toLowerCase();
const HOSP = /មន្ទីរ ?ពេទ្យ|ពេទ្យ(?!ធ្មេញ)|\bhospitals?\b/i, CENT = /មណ្ឌល ?សុខភាព|មណ្ឌលសុខ|ប៉ុស្ត?ដ?ិ៍សុខភាព|\bhealth ?(cent(er|re)s?|posts?)\b/i, AMB = /រថយន្តសង្គ្រោះ|ឡានពេទ្យ|ឡានសង្គ្រោះ|\bambulances?\b/i;
const ASK = /ឯណា|ទីណា|ណាខ្លះ|អ្វីខ្លះ|កន្លែង|ទីតាំង|អាសយដ្ឋាន|ផែនទី|បញ្ជី|ប៉ុន្មាន|លេខ|ទូរស័?ព្ទ|ជិត|មាន.*(ទេ|អត់)|\b(where|which|list|address|phone|number|map|near(est|by)?|how many|contact|is there|are there|hospitals|centers|centres|find)\b/i;
const NOT = /ឯកជន|ម៉ោង|ឆ្មា|ឆ្កែ|សត្វ|ធ្មេញ|ភ្នែក|សាលា|រៀន|ធានារ៉ាប់រង|វិញ្ញាបនបត្រ|ល្អជាង|ល្អបំផុត|ថ្លៃ|តម្លៃ|អាជ្ញាប័?ណ្ណ|ច្បាប់អនុញ្ញាត|សំបុត្រកំណើត|ប\.? ?ស\.? ?ស|\b(hours?|open|close[sd]?|vet|veterinary|animal|pet|cat|dog|dent(al|ist)|eyes?|school|universit|insurance|certificate|private|best|cost|price|fee|licen[cs]e|nssf|job|vacanc)/i, NEAR = /ជិត(ខ្ញុំ|ផ្ទះ|នេះ|បំផុត|ជាងគេ)|\bnear(est| me| by|by)?\b/i;
const nameOf = (f, km) => (!km ? f.en : f.t === "N" ? f.km : (f.t === "C" ? "មណ្ឌលសុខភាព" : "មន្ទីរពេទ្យបង្អែក") + (f.km || " " + f.en.replace(/ ?(Provincial|Referral|Hospital|Health|Center|Centre)\b/g, "")));
export function askCare(H, data, q, before, km) {
  if (!H?.F || !data) return null;
  const hosp = HOSP.test(q), cent = CENT.test(q), amb = AMB.test(q);
  if (!(hosp || cent || amb) || !ASK.test(q) || NOT.test(q) || [...q].length > 160) return null;
  const Q = norm(q), low = q.toLowerCase(), src = [{ name: km ? "បញ្ជីមូលដ្ឋានសុខាភិបាល (ប.ស.ស. ២០១៩ តាម Open Development Cambodia)" : "Health facilities list (NSSF 2019, Open Development Cambodia)", url: "https://data.opendevelopmentcambodia.net/en/dataset/7512a926-4c00-41f3-bb8a-4a928f45aeed", checked: H.checked, kind: "contact", text: "" }];
  const national = { name: km ? "មន្ទីរពេទ្យជាតិ (ក្រសួងសុខាភិបាល ២០២០ តាម Open Development Cambodia)" : "National hospitals (Ministry of Health 2020, Open Development Cambodia)", url: "https://data.opendevelopmentcambodia.net/en/dataset/801eed84-77a8-43de-b4a6-8aafd02ebd1f", checked: H.checked, kind: "contact", text: "" };
  const at = (f) => { const p = f.c ? { lv: "C", x: data.C.find((c) => c[0] === f.c) } : f.d ? { lv: "D", x: data.D.find((d) => d.c === f.d) } : { lv: "P", x: data.P.find((x) => x.c === f.p) }; return p.x ? label(data, p, km).replace(" ស្ថិតក្នុង", " ").replace(" is in ", ", ") : ""; };
  const mapOf = (f) => "https://www.google.com/maps/search/?api=1&query=" + (f.pos ? f.pos.join(",") : encodeURIComponent([f.en, data.D.find((d) => d.c === f.d)?.en, data.P.find((x) => x.c === f.p)?.en, "Cambodia"].filter(Boolean).join(", ")));
  const urgent = km ? "ករណីបន្ទាន់ សូមហៅ ១១៩។" : "In an emergency call 119.", old = km ? "បញ្ជីនេះចេញផ្សាយឆ្នាំ ២០១៩ លេខ និងទីតាំងអាចផ្លាស់ប្តូរ។" : "The list is from 2019: numbers and places may have changed.";
  const card = (f) => { const s = f.t === "N" ? national : src[0], L = [nameOf(f, km)], ad = f.t === "N" ? (km ? `${f.a}, ${at(f)}` : at(f)) : [f.v && (km ? `ភូមិ ${f.v}` : `${f.v} village`), at(f)].filter(Boolean).join(km ? " " : ", ") + (f.a ? ` (${f.a})` : "");
    L.push(`- ${km ? "ទីតាំង៖" : "Place:"} ${ad} [1]`); const own = (f.amb || "").split(" / ").filter((x) => x && x !== "119");
    if (own.length) L.push(`- ${km ? "រថយន្តសង្គ្រោះ (លេខឆ្នាំ ២០១៩)៖" : "Ambulance (2019 numbers):"} ${own.join(" / ")} ${f.t === "N" ? "[2]" : "[1]"}`);
    if (f.web) L.push(`- ${km ? "គេហទំព័រ៖" : "Website:"} ${f.web} [1]`);
    if (!own.length && /លេខ|ទូរស័?ព្ទ|phone|number|contact/i.test(q)) L.push(km ? "- ទូរស័ព្ទ៖ យើងខ្ញុំមិនទាន់មានលេខការិយាល័យទេ។ សូមមើលលើផែនទី។" : "- Phone: we have no office number yet. Please look on the map.");
    L.push(urgent + " " + (f.t === "N" ? "" : old)); return { text: L.join("\n").trim(), sources: own.length && f.t === "N" ? [s, src[0]] : [s], map: mapOf(f) }; };
  const pq = askPlace(data, q);
  // 1. a place of care called by its name
  const kinds = cent && !hosp ? ["C"] : ["N", "H"], after = (n) => ["មណ្ឌលសុខភាព", "មន្ទីរពេទ្យបង្អែក", "មន្ទីរពេទ្យខេត្ត", "មន្ទីរពេទ្យ", "ពេទ្យ"].some((w) => Q.includes(norm(w) + n));
  const nick = [[/រុស្ស៊ី|សូវៀត|\brussian hospital|khmer.?soviet/i, "Khmer-Soviet"], [/គន្ធបុប្|kant?ha bopha/i, "Kantha Bopha"], [/ជ័យវរ្ម័នទី៧|ជ័យវរ្ម័នទី ៧|jayavarman/i, "Jayavarman"], [/ព្រះកុសុមៈ|ព្រះកុសមៈ|kossamak/i, "Preah Kossamak"], [/កុមារជាតិ|national p(a)?ediatric/i, "National Pediatric"]].find(([re]) => hosp && re.test(q));
  if (nick) { const f = H.F.find((x) => x.t === "N" && x.en.startsWith(nick[1])); if (f) return card(f); }
  let hit = H.F.filter((f) => kinds.includes(f.t) || (f.t === "N" && hosp)).map((f) => {
    const k = norm(f.km || "").replace(/^មន្ទីរពេទ្យ/, "").replace(/\(.*/, ""), e = f.en.toLowerCase().replace(/ ?(provincial|referral|hospital|health|center|centre|children's|friendship)\b/g, "").replace(/ \(.*/, "").trim();
    return { f, n: k.length > 2 && after(k) ? k.length + (f.t === "N" ? 5 : 0) : e.length > 3 && new RegExp(`(?:^|\\b(?:is|are|the|of|for|at|to|in|near|find)) *${e.replace(/[^a-z0-9 ]/g, ".")}\\b.{0,24}(hospital|health)`).test(low) ? e.length : 0 };
  }).filter((x) => x.n);
  if (hit.length) {
    const top = Math.max(...hit.map((x) => x.n)); hit = hit.filter((x) => x.n === top).map((x) => x.f);
    if (pq && hit.length > 1) { const code = pq.lv === "C" ? pq.x[0] : pq.x.c, in1 = hit.filter((f) => (pq.lv === "C" ? f.c : pq.lv === "D" ? f.d : f.p) === code); if (in1.length) hit = in1; }
    if (hit.length === 1) return card(hit[0]);
    if (!pq) return { text: [km ? `មាន ${kd(hit.length)} កន្លែងឈ្មោះនេះ៖` : `${hit.length} places have this name:`, ...hit.slice(0, 8).map((f) => `- ${nameOf(f, km)}, ${at(f)} [1]`), km ? "តើអ្នកចង់បានកន្លែងណា? សូមប្រាប់ស្រុក ឬខេត្ត។" : "Which one? Please tell the district or province."].join("\n"), sources: src };
  }
  // a hospital called by a name that is not in our list (a private one): the map search answers, not the list of the city
  if (hosp && !hit.length && (/\b(?!Where|Which|What|The|Is|In|Near|Address|Phone|Provincial|Referral|Public|National)[A-Z][A-Za-z]+(?: [A-Z][A-Za-z]+)* Hospital\b/.test(q) || /ពេទ្យ(?!បង្អែក|ខេត្ត|ក្រុង|ស្រុក|ខណ្ឌ|រដ្ឋ|សាធារណៈ|ជាតិ|នៅ|ណា|ជិត|មាន|ឯណា)[\u1780-\u17d3 ]{3,40}(នៅឯណា|នៅទីណា|នៅកន្លែងណា|ស្ថិតនៅ)/.test(q))) return null;
  // 2. the ones in a commune, a district or a province
  const p = pq || (before && !/[A-Za-z]{5,} (hospital|clinic)/i.test(q) ? askPlace(data, before) : null);
  if (!p) return NEAR.test(q) ? { text: km ? `តើអ្នកនៅខណ្ឌ ស្រុក ឬក្រុងណា? សូមប្រាប់ឈ្មោះ ខ្ញុំនឹងបង្ហាញមន្ទីរពេទ្យ និងមណ្ឌលសុខភាពនៅទីនោះ។ ${urgent}` : `Which khan, district or city are you in? Tell me its name and I will list the hospitals and health centres there. ${urgent}`, sources: [], chat: true } : null;
  const inP = (x) => H.F.filter((f) => (x.lv === "C" ? f.c === x.x[0] : x.lv === "D" ? f.d === x.x.c : f.p === x.x.c)), want = (f) => (amb ? f.t !== "C" && f.amb : cent && !hosp ? f.t === "C" : hosp && !cent ? f.t !== "C" : true);
  let area = p, L = inP(p).filter(want), lead = "";
  if (!L.length && p.lv === "C") { const D = data.D.find((d) => d.c === p.x[0].slice(0, -2)); area = { lv: "D", x: D }; lead = km ? `យើងខ្ញុំមិនមានឈ្មោះណាមួយនៅ${label(data, p, km)}ក្នុងបញ្ជីទេ។ នៅ${label(data, area, km)}៖` : `Our list has none in ${label(data, p, km)}. In ${label(data, area, km)}:`; L = inP(area).filter(want); }
  if (!L.length && area.lv === "D") { const P = data.P.find((x) => x.c === (area.x.c.length === 4 ? area.x.c.slice(0, 2) : "0" + area.x.c[0])); lead = km ? `យើងខ្ញុំមិនមានឈ្មោះណាមួយនៅ${label(data, area, km)}ក្នុងបញ្ជីទេ។ នៅជិតនោះ៖` : `Our list has none in ${label(data, area, km)}. In the same province:`; area = { lv: "P", x: P }; L = inP(area).filter(want); }
  if (!L.length) return null;
  if (L.length === 1 && !lead) return card(L[0]);
  const big = L.filter((f) => f.t !== "C"), small = L.filter((f) => f.t === "C"), nat = big.some((f) => f.t === "N"), S = nat ? [national, src[0]] : src, n1 = (f) => `[${nat && f.t !== "N" ? 2 : 1}]`, out = [lead || (km ? `${label(data, area, km)}៖` : `${label(data, area, km)}:`)];
  if (amb) out.push(...big.slice(0, 14).map((f) => `- ${nameOf(f, km)}${km ? "៖" : ":"} ${f.amb} [${nat ? 2 : 1}]`), urgent + " " + old);
  else {
    out.push(...big.slice(0, 16).map((f) => `- ${nameOf(f, km)}${area.lv === "P" && f.d ? ` (${label(data, { lv: "D", x: data.D.find((d) => d.c === f.d) }, km).split(km ? " " : ",")[0]})` : ""} ${n1(f)}`));
    if (small.length && area.lv !== "P") out.push(km ? `- មណ្ឌលសុខភាព ${kd(small.length)} កន្លែង៖ ${small.map((f) => nameOf(f, km).replace("មណ្ឌលសុខភាព", "").trim()).join(", ")} ${n1(small[0])}` : `- ${small.length} health centres: ${small.map((f) => f.en.replace(/ Health Cent(er|re)/, "")).join(", ")} ${n1(small[0])}`);
    if (small.length && area.lv === "P") out.push(km ? `- មណ្ឌលសុខភាព ${kd(small.length)} កន្លែង ${n1(small[0])}។ ប្រាប់ឈ្មោះស្រុក ដើម្បីមើលបញ្ជី។` : `- ${small.length} health centres ${n1(small[0])}. Tell me the district to see the list.`);
    out.push((km ? "សួរឈ្មោះណាមួយ ដើម្បីមើលទីតាំង និងផែនទី។ " : "Ask for one by name to see its place and the map. ") + old + " " + urgent);
  }
  return { text: out.join("\n"), sources: S };
}
