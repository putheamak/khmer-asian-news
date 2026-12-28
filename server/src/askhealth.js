// 28 Dec 2026, 13:57 (Mak: "compile and add hospitals and health centres"): 1,286 PUBLIC places (docs/ask-health.json, tools/build_health.py). No AI: the lists answer.
// Numbers: only a hospital's own ambulance line. A number marked as a director's or a deputy's never entered our data.
import { askPlace, label } from "./askplaces.js";
const kd = (n) => String(n).replace(/\d/g, (d) => "០១២៣៤៥៦៧៨៩"[d]);
const norm = (s) => String(s).replace(/[\u200b-\u200d\s]/g, "").replace(/្ដ/g, "្ត").replace(/ឌួង/g, "ដួង").toLowerCase();
const HOSP = /មន្ទីរ ?ពេទ្យ|ពេទ្យ(?!ធ្មេញ)|\bhospitals?\b/i, CENT = /មណ្ឌល ?សុខភាព|មណ្ឌលសុខ|ប៉ុស្ត?ដ?ិ៍សុខភាព|\bhealth ?(cent(er|re)s?|posts?)\b/i, AMB = /រថយន្តសង្គ្រោះ|ឡានពេទ្យ|ឡានសង្គ្រោះ|\bambulances?\b/i;
const ASK = /ឯណា|ទីណា|ណាខ្លះ|អ្វីខ្លះ|កន្លែង|ទីតាំង|អាសយដ្ឋាន|ផែនទី|បញ្ជី|ប៉ុន្មាន|លេខ|ទូរស័?ព្ទ|ជិត|មាន.*(ទេ|អត់)|\b(where|which|list|address|phone|number|map|near(est|by)?|how many|contact|is there|are there|hospitals|centers|centres|find)\b/i;
const NOT = /ឯកជន|ម៉ោង|ឆ្មា|ឆ្កែ|សត្វ|ធ្មេញ|ភ្នែក|សាលា|រៀន|ធានារ៉ាប់រង|វិញ្ញាបនបត្រ|ល្អជាង|ល្អបំផុត|ថ្លៃ|តម្លៃ|អាជ្ញាប័?ណ្ណ|ច្បាប់អនុញ្ញាត|សំបុត្រកំណើត|ប\.? ?ស\.? ?ស|\b(hours?|open|close[sd]?|vet|veterinary|animal|pet|cat|dog|dent(al|ist)|eyes?|school|universit|insurance|certificate|private|best|cost|price|fee|licen[cs]e|nssf|job|vacanc)/i, NEAR = /ជិត(ខ្ញុំ|ផ្ទះ|នេះ|បំផុត|ជាងគេ)|\bnear(est| me| by|by)?\b/i;
const nameOf = (f, km) => (!km ? f.en : f.t === "N" ? f.km : (f.t === "C" ? "មណ្ឌលសុខភាព" : "មន្ទីរពេទ្យបង្អែក") + (f.km || " " + f.en.replace(/ ?(Provincial|Referral|Hospital|Health|Center|Centre)\b/g, "")));
const NSSF = /ប\.? ?ស\.? ?ស|\bnssf\b|បេឡាជាតិ/i, PRIV = /គ្លីនិក|ឯកជន|\bclinics?\b|\bprivate\b/i, INST = /វិទ្យាស្ថានជាតិ ?សុខភាពសាធារណៈ|institute of public health/i;
const NOT2 = /ថ្លៃ|តម្លៃ|ម៉ោង|ល្អ|បើក|អាជ្ញាប័?ណ្ណ|ចុះឈ្មោះ|សាខា|ឆ្មា|ឆ្កែ|សត្វ|ធ្មេញ|ភ្នែក|ស្បែក|សម្ផស្ស|\b(cost|price|fee|hours?|open|best|good|licen[cs]e|regist\w*|branch|office|vet|pet|dent\w*|eyes?|skin|beauty)\b/i;
export function askCare(H, data, q, before, km) {
  if (!H?.F || !data) return null;
  const who = partner(H, data, q, before, km); if (who) return who;
  const hosp = HOSP.test(q), cent = CENT.test(q), amb = AMB.test(q);
  if (!(hosp || cent || amb) || !ASK.test(q) || NOT.test(q) || [...q].length > 160) return null;
  const Q = norm(q), low = q.toLowerCase(), src = [{ name: km ? "បញ្ជីមូលដ្ឋានសុខាភិបាល (ប.ស.ស. ២០១៩ តាម Open Development Cambodia)" : "Health facilities list (NSSF 2019, Open Development Cambodia)", url: "https://data.opendevelopmentcambodia.net/en/dataset/7512a926-4c00-41f3-bb8a-4a928f45aeed", checked: H.checked, kind: "contact", text: "" }];
  const national = { name: km ? "មន្ទីរពេទ្យជាតិ (ក្រសួងសុខាភិបាល ២០២០ តាម Open Development Cambodia)" : "National hospitals (Ministry of Health 2020, Open Development Cambodia)", url: "https://data.opendevelopmentcambodia.net/en/dataset/801eed84-77a8-43de-b4a6-8aafd02ebd1f", checked: H.checked, kind: "contact", text: "" };
  const nssf = nssfSrc(H, km);
  const at = (f) => { const p = f.c ? { lv: "C", x: data.C.find((c) => c[0] === f.c) } : f.d ? { lv: "D", x: data.D.find((d) => d.c === f.d) } : { lv: "P", x: data.P.find((x) => x.c === f.p) }; return p.x ? label(data, p, km).replace(" ស្ថិតក្នុង", " ").replace(" is in ", ", ") : ""; };
  const mapOf = (f) => "https://www.google.com/maps/search/?api=1&query=" + (f.pos ? f.pos.join(",") : encodeURIComponent([f.en, data.D.find((d) => d.c === f.d)?.en, data.P.find((x) => x.c === f.p)?.en, "Cambodia"].filter(Boolean).join(", ")));
  const urgent = km ? "ករណីបន្ទាន់ សូមហៅ ១១៩។" : "In an emergency call 119.", old = km ? "បញ្ជីនេះចេញផ្សាយឆ្នាំ ២០១៩ លេខ និងទីតាំងអាចផ្លាស់ប្តូរ។" : "The list is from 2019: numbers and places may have changed.";
  const card = (f) => { const s = f.n ? nssf : f.t === "N" ? national : src[0], L = [nameOf(f, km)], ad = f.t === "N" && !f.n ? (km ? `${f.a}, ${at(f)}` : at(f)) : [f.v && (km ? `ភូមិ ${f.v}` : `${f.v} village`), at(f)].filter(Boolean).join(km ? " " : ", ") + (f.a ? ` (${f.a})` : "");
    L.push(`- ${km ? "ទីតាំង៖" : "Place:"} ${ad} [1]`); const own = (f.amb || "").split(" / ").filter((x) => x && x !== "119");
    if (own.length) L.push(`- ${km ? "រថយន្តសង្គ្រោះ (លេខឆ្នាំ ២០១៩)៖" : "Ambulance (2019 numbers):"} ${own.join(" / ")} ${s === src[0] ? "[1]" : "[2]"}`);
    if (f.web) L.push(`- ${km ? "គេហទំព័រ៖" : "Website:"} ${f.web} [1]`);
    if (!own.length && /លេខ|ទូរស័?ព្ទ|phone|number|contact/i.test(q)) L.push(km ? "- ទូរស័ព្ទ៖ យើងខ្ញុំមិនទាន់មានលេខការិយាល័យទេ។ សូមមើលលើផែនទី។" : "- Phone: we have no office number yet. Please look on the map.");
    L.push(urgent + " " + (f.n && !own.length || f.t === "N" ? "" : old)); return { text: L.join("\n").trim(), sources: own.length && s !== src[0] ? [s, src[0]] : [s], map: mapOf(f) }; };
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
  const inP = (x) => H.F.filter((f) => f.t !== "P" && (x.lv === "C" ? f.c === x.x[0] : x.lv === "D" ? f.d === x.x.c : f.p === x.x.c)), want = (f) => (amb ? f.t !== "C" && f.amb : cent && !hosp ? f.t === "C" : hosp && !cent ? f.t !== "C" : true);
  let area = p, L = inP(p).filter(want), lead = "";
  if (!L.length && p.lv === "C") { const D = data.D.find((d) => d.c === p.x[0].slice(0, -2)); area = { lv: "D", x: D }; lead = km ? `យើងខ្ញុំមិនមានឈ្មោះណាមួយនៅ${label(data, p, km)}ក្នុងបញ្ជីទេ។ នៅ${label(data, area, km)}៖` : `Our list has none in ${label(data, p, km)}. In ${label(data, area, km)}:`; L = inP(area).filter(want); }
  if (!L.length && area.lv === "D") { const P = data.P.find((x) => x.c === (area.x.c.length === 4 ? area.x.c.slice(0, 2) : "0" + area.x.c[0])); lead = km ? `យើងខ្ញុំមិនមានឈ្មោះណាមួយនៅ${label(data, area, km)}ក្នុងបញ្ជីទេ។ នៅជិតនោះ៖` : `Our list has none in ${label(data, area, km)}. In the same province:`; area = { lv: "P", x: P }; L = inP(area).filter(want); }
  if (!L.length) return null;
  if (L.length === 1 && !lead) return card(L[0]);
  const big = L.filter((f) => f.t !== "C").sort((a, b) => (b.t === "N") - (a.t === "N")), small = L.filter((f) => f.t === "C"), nat = false, srcOf = (f) => (f.n && !amb ? nssf : f.t === "N" && !amb ? national : src[0]), S = [...new Set([...big.slice(0, 20), ...small].map(srcOf))], n1 = (f) => `[${S.indexOf(srcOf(f)) + 1}]`, few = (l) => [...new Set(l.map(n1))].sort().join(""), out = [lead || (km ? `${label(data, area, km)}៖` : `${label(data, area, km)}:`)];
  if (amb) out.push(...big.slice(0, 14).map((f) => `- ${nameOf(f, km)}${km ? "៖" : ":"} ${f.amb} [${nat ? 2 : 1}]`), urgent + " " + old);
  else {
    out.push(...big.slice(0, 20).map((f) => `- ${nameOf(f, km)}${area.lv === "P" && f.d ? ` (${label(data, { lv: "D", x: data.D.find((d) => d.c === f.d) }, km).split(km ? " " : ",")[0]})` : ""} ${n1(f)}`));
    if (small.length && area.lv !== "P") out.push(km ? `- មណ្ឌលសុខភាព ${kd(small.length)} កន្លែង៖ ${small.map((f) => nameOf(f, km).replace("មណ្ឌលសុខភាព", "").trim()).join(", ")} ${few(small)}` : `- ${small.length} health centres: ${small.map((f) => f.en.replace(/ Health Cent(er|re)/, "")).join(", ")} ${few(small)}`);
    if (small.length && area.lv === "P") out.push(km ? `- មណ្ឌលសុខភាព ${kd(small.length)} កន្លែង ${few(small)}។ ប្រាប់ឈ្មោះស្រុក ដើម្បីមើលបញ្ជី។` : `- ${small.length} health centres ${few(small)}. Tell me the district to see the list.`);
    out.push((km ? "សួរឈ្មោះណាមួយ ដើម្បីមើលទីតាំង និងផែនទី។ " : "Ask for one by name to see its place and the map. ") + old + " " + urgent);
  }
  return { text: out.join("\n"), sources: S };
}
const nssfSrc = (H, km) => ({ name: km ? "មូលដ្ឋានសុខាភិបាលដៃគូ (គេហទំព័រ ប.ស.ស.)" : "Partner health facilities (NSSF website)", url: "https://www.nssf.gov.kh/health-facilities", checked: H.checked, kind: "contact", text: "" });
// 28 Dec 16:05 (Mak: ok): private partner clinics of NSSF, only when somebody asks for private or partner clinics, or for one by its name. The list is a part (Phnom Penh, 17).
function partner(H, data, q, before, km) {
  const Q = norm(q), all = H.F.filter((f) => f.t === "P"); if (!all.length || [...q].length > 160 || NOT2.test(q)) return null;
  const where = (f) => label(data, { lv: "C", x: data.C.find((c) => c[0] === f.c) }, km).replace(" ស្ថិតក្នុង", " ").replace(" is in ", ", "), S = [nssfSrc(H, km)], sos = km ? "ករណីបន្ទាន់ សូមហៅ ១១៩។" : "In an emergency call 119.";
  const map = (f) => "https://www.google.com/maps/search/?api=1&query=" + (f.pos ? f.pos.join(",") : encodeURIComponent(f.km + " ភ្នំពេញ"));
  const part = km ? "បញ្ជីរបស់យើងខ្ញុំមិនទាន់ពេញលេញទេ ហើយមិនមែនជាការណែនាំទេ។ មុនទៅ សូមសួរ ប.ស.ស. ១២៨៦ (ឥតគិតថ្លៃ)។" : "Our list is not complete and is not a recommendation. Before you go, ask NSSF: 1286 (free call).";
  if (INST.test(q) && ASK.test(q)) { const f = H.F.find((x) => INST.test(x.km)); if (f) return { text: `${km ? f.km : f.en}\n- ${km ? "ទីតាំង៖" : "Place:"} ${km ? f.a + " " : ""}${where(f)} [1]\n${sos}`, sources: S, map: map(f) }; }
  const one = ASK.test(q) && all.find((f) => { const full = norm(f.km), short = full.replace(/^មន្ទីរ(សម្រាកព្យាបាល|ពហុព្យាបាល|ពេទ្យ)/, ""); return Q.includes(full) || (short !== "ច្បារអំពៅ" && ["ព្យាបាល", "ពេទ្យ", "គ្លីនិក", "គ្លីនិកឯកជន"].some((w) => Q.includes(norm(w) + short))); });
  if (one) return { text: [one.km, `- ${km ? "ប្រភេទ៖ គ្លីនិកឯកជន ដៃគូ ប.ស.ស." : "Type: private clinic, NSSF partner"} [1]`, `- ${km ? "ទីតាំង៖" : "Place:"} ${one.a ? one.a + (km ? " " : ", ") : ""}${where(one)} [1]`, (km ? "មុនទៅ សូមសួរ ប.ស.ស. ១២៨៦ (ឥតគិតថ្លៃ) ថានៅជាដៃគូឬទេ។ " : "Before you go, ask NSSF (1286, free call) if it is still a partner. ") + sos].join("\n"), sources: S, map: map(one) };
  const nssf = NSSF.test(q), priv = PRIV.test(q);
  if (!(nssf && (priv || HOSP.test(q) || /មូលដ្ឋានសុខាភិបាល|ព្យាបាល|ដៃគូ|partner|treat|health (facilit|cent)/i.test(q)) || priv) || !(ASK.test(q) || /ណា(?!ម)|\b(where|which)\b/i.test(q) || nssf && /ដៃគូ|partner/i.test(q))) return null;
  const p = askPlace(data, q) || (before ? askPlace(data, before) : null), code = p && (p.lv === "C" ? p.x[0] : p.x.c), pp = p && (p.lv === "P" ? code === "12" : code.startsWith("12") && code.length > 3);
  if (!nssf && !pp) return null;                              // "private clinics in Takeo": not ours to answer
  if (p && !pp) return { text: km ? `យើងខ្ញុំមិនទាន់មានបញ្ជីគ្លីនិកដៃគូ ប.ស.ស. សម្រាប់${label(data, p, km)}ទេ។\n- សាកសួរ៖ ប.ស.ស. ១២៨៦ (ឥតគិតថ្លៃ) ឬមើលលើគេហទំព័រ ប.ស.ស. [1]` : `We do not have the NSSF partner clinics of ${label(data, p, km)} yet.\n- Ask: NSSF 1286 (free call), or see the NSSF website [1]`, sources: S };
  const d = p && p.lv !== "P" ? code.slice(0, 4) : "", L = d ? all.filter((f) => f.d === d) : all, dn = (c) => label(data, { lv: "D", x: data.D.find((x) => x.c === c) }, km).split(km ? " " : ",")[0], short = (f) => f.km.replace(/^មន្ទីរ(សម្រាកព្យាបាល|ពហុព្យាបាល) /, "");
  if (!L.length) return { text: km ? `យើងខ្ញុំមិនទាន់មានឈ្មោះគ្លីនិកឯកជនដៃគូ ប.ស.ស. នៅ${dn(d)}ទេ។ [1]\n${part}` : `We have no NSSF partner clinic in ${dn(d)} on our list yet [1].\n${part}`, sources: S };
  const by = d ? L.map((f) => `- ${short(f)}៖ ${f.a ? f.a + (km ? " " : ", ") : ""}${where(f).split(km ? " ខណ្ឌ" : ", Khan")[0]} [1]`) : [...new Set(L.map((f) => f.d))].map((c) => `- ${dn(c)}${km ? "៖" : ":"} ${L.filter((f) => f.d === c).map(short).join(", ")} [1]`);
  return { text: [km ? `គ្លីនិកឯកជន ដៃគូ ប.ស.ស. នៅ${d ? dn(d) : "ភ្នំពេញ"} (${kd(L.length)} កន្លែង ដែលយើងខ្ញុំមាន)៖` : `Private clinics that are NSSF partners in ${d ? dn(d) : "Phnom Penh"} (${L.length} on our list):`, ...by, ...(priv || d ? [] : [`- ${km ? "សាធារណៈ ដែលមានក្នុងបញ្ជីដៃគូ៖" : "Public places on the partner list:"} ${H.F.filter((f) => f.n && f.t !== "P").map((f) => nameOf(f, km)).join(", ")} [1]`]), part + " " + sos].join("\n"), sources: S };
}
