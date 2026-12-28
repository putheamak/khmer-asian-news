// 27 Dec 2026, 23:20 (Mak: "agree"): what Ask is FOR: public services in Cambodia, checked. No forecasts; official short phone numbers; tidy Khmer answers.
// ---- forecasts: prices and the economy. Nobody can know, so no AI answer: say so, and show Taprom's own news on the subject if there is any.
const MONEY = /តម្លៃ(?!សេវា)|ថ្លៃ(?!សេវា)|ទីផ្សារ|សេដ្ឋកិច្ច|អចលនទ្រព្យ|អត្រាប្តូរប្រាក់|ភាគហ៊ុន|គ្រីបតូ|\b(prices?|economy|economic|market|property|real estate|exchange rate|stocks?|shares|gold|bitcoin|crypto|inflation)\b/i,
  FUTURE = /ព្យាករ|នឹង.{0,24}(ឡើង|ធ្លាក់|ចុះថោក|កើន|ប្រឈម|ងើប|ប្រសើរ|អាក្រក់|វិបត្តិ|យ៉ាងណា|យ៉ាងម៉េច)|(ឡើង|ធ្លាក់|កើន)ថ្លៃ.{0,16}(ខាងមុខ|អនាគត)|\b(forecast|predict\w*|outlook)\b|\bwill\b.{0,60}\b(rise|fall|drop|go (up|down)|increase|decrease|crash|recover|grow|improve|collapse|face|be (higher|lower|better|worse))\b/i,
  NOT_FC = /ពន្ធ|ប្រាក់ឈ្នួល|ប្រាក់ខែ|អប្បបរមា|អាកាសធាតុ|ភ្លៀង|\b(tax(es)?|wages?|salary|weather|rain)\b/i;
export const isForecast = (q) => MONEY.test(q) && FUTURE.test(q) && !NOT_FC.test(q);
const SUBJECT = [[/ដី|ផ្ទះ|ខុនដូ|អចលនទ្រព្យ|\b(land|houses?|property|real estate|condos?)\b/i, /អចលនទ្រព្យ|តម្លៃដី|តម្លៃផ្ទះ|real estate|property (market|price)|land price|housing market/i],
  [/មាស|\bgold\b/i, /តម្លៃមាស|gold price/i], [/សាំង|ប្រេង|\b(fuel|oil|petrol)\b/i, /ប្រេងឥន្ធនៈ|តម្លៃសាំង|fuel price|oil price/i], [/អង្ករ|ស្រូវ|\brice\b/i, /តម្លៃស្រូវ|អង្ករ|rice (price|export)/i],
  [/សេដ្ឋកិច្ច|\beconom/i, /(កម្ពុជា|Cambodia).{0,120}(កំណើនសេដ្ឋកិច្ច|economic growth|economy|GDP)|(កំណើនសេដ្ឋកិច្ច|economic growth|economy|GDP).{0,120}(កម្ពុជា|Cambodia)/i]];
// the subject must be in the TITLE (a crime story in a condo is not land news)
const titles = (c) => { const L = c.text.split("\n").filter(Boolean), k = L.find((x) => /[\u1780-\u17ff]/.test(x)), e = L.find((x) => !/[\u1780-\u17ff]/.test(x)); return [k, e].filter(Boolean).map((x) => x.slice(0, 220)); };
export function askForecast(q, lib, km) {
  if (!isForecast(q)) return null;
  const s = SUBJECT.find(([a]) => a.test(q)), news = s ? lib.filter((c) => c.kind === "news" && titles(c).some((x) => s[1].test(x))).sort((x, y) => (x.at < y.at ? 1 : -1)).slice(0, 3) : [];
  const head = (c) => { const L = c.text.split("\n"), k = L.find((x) => /[\u1780-\u17ff]/.test(x)), e = L.find((x) => x && !/[\u1780-\u17ff]/.test(x)); return (km ? k || e : e || k || "").slice(0, 150); };
  const lines = km ? ["យើងខ្ញុំមិនព្យាករណ៍តម្លៃ ឬសេដ្ឋកិច្ចទេ ព្រោះគ្មាននរណាអាចដឹងច្បាស់អំពីអនាគតបានទេ។"] : ["We do not forecast prices or the economy: nobody can know for certain."];
  if (news.length) lines.push(km ? "ព័ត៌មានពាក់ព័ន្ធនៅលើតាព្រហ្ម៖" : "Related news on Taprom:", ...news.map((c, i) => `- ${head(c)} (${c.checked}) [${i + 1}]`));
  lines.push(km ? "បើចង់អានការព្យាករណ៍របស់អ្នកដទៃ សូមចុច «សួរដដែលលើ Google» ហើយមើលថាអ្នកណាជាអ្នកនិយាយ៖ ក្រុមហ៊ុនលក់ដី ឬផ្ទះ ចង់ឱ្យអ្នកទិញ។" : "To read other people's forecasts, press the Google button, and look at who is speaking: a company that sells land or houses wants you to buy.");
  return { text: lines.join("\n"), sources: news, chat: !news.length };
}
// ---- official short numbers: Telecommunication Regulator of Cambodia, page read 27 Dec 2026 (no date on the page). Khmer names are ours. COVID lines and test lines left out.
export const HOT_CHECKED = "2026-12-27";
const HOT = [
  ["117", "នគរបាល (បន្ទាន់)", "Police (emergency)", /ប៉ូលី?ស|ប៉ូលិស|នគរបាល|ចោរ|\bpolice\b/i], ["118", "ពន្លត់អគ្គិភ័យ", "Fire fighters", /អគ្គី?ិ?ភ័យ|ពន្លត់|ឆេះ|\bfire\b/i], ["119", "រថយន្តសង្គ្រោះ", "Ambulance", /រថយន្តសង្គ្រោះ|ឡានពេទ្យ|សង្គ្រោះ|\bambulance\b/i],
  ["115", "រាយការណ៍ជំងឺឆ្លង (ក្រសួងសុខាភិបាល)", "Report infectious diseases (Ministry of Health)", /ជំងឺឆ្លង|infectious|outbreak/i], ["1271", "សេវាអត្តសញ្ញាណកម្ម (ក្រសួងមហាផ្ទៃ)", "Identification: ID card and similar (Ministry of Interior)", /អត្តសញ្ញាណ|\bid card\b|identification/i],
  ["1284", "អន្តោប្រវេសន៍", "Immigration", /អន្តោប្រវេសន៍|immigration/i], ["1288", "ប្រឆាំងការជួញដូរមនុស្ស", "Human trafficking", /ជួញដូរមនុស្ស|trafficking/i], ["1280", "ខ្សែទូរស័ព្ទជំនួយកុមារ (Child Helpline Cambodia)", "Child Helpline Cambodia", /កុមារ|ក្មេង|\bchild(ren)?\b/i],
  ["1281", "សេវាច្បាប់សម្រាប់ជនក្រីក្រ (គណៈមេធាវី)", "Legal services for the poor (Bar Association)", /មេធាវី|lawyer|legal aid/i], ["1286", "គ្រោះថ្នាក់ការងារ និង ប.ស.ស. (ក្រសួងការងារ)", "Occupational accidents and NSSF (Ministry of Labour)", /ប\.? ?ស\.? ?ស|គ្រោះថ្នាក់ការងារ|\bnssf\b|work accident/i],
  ["1297", "ច្បាប់ការងារ (ក្រសួងការងារ)", "Labour law (Ministry of Labour)", /ច្បាប់ការងារ|ក្រសួងការងារ|labou?r/i], ["1274", "កម្មវិធីជំនួយសង្គម (ក្រសួងសង្គមកិច្ច)", "Social assistance programme (Ministry of Social Affairs)", /ជំនួយសង្គម|សង្គមកិច្ច|social (assistance|affairs)/i],
  ["1270", "ពិគ្រោះយោបល់សម្រាប់ជនមានពិការភាព", "Advice for people with disabilities", /ពិការ|disabilit/i], ["1275", "ក្រសួងសាធារណការ និងដឹកជញ្ជូន", "Ministry of Public Works and Transport", /សាធារណការ|ដឹកជញ្ជូន|បណ្ណបើកបរ|ប័ណ្ណបើកបរ|public works|transport ministry|driving licen/i], ["1399", "សេវាផ្លូវល្បឿនលឿន", "Expressway service", /ផ្លូវល្បឿនលឿន|expressway/i],
  ["1277", "អគ្គនាយកដ្ឋានពន្ធដារ", "General Department of Taxation", /ពន្ធដារ|\btax/i], ["1223", "អគ្គនាយកដ្ឋានគយ និងរដ្ឋាករ", "Customs and Excise", /គយ|customs/i], ["1266", "ក្រសួងពាណិជ្ជកម្ម", "Ministry of Commerce", /ក្រសួងពាណិជ្ជកម្ម|ministry of commerce/i], ["1298", "អគ្គិសនីកម្ពុជា (EDC)", "Electricité du Cambodge (EDC)", /អគ្គិសនី|ដាច់ភ្លើង|\bedc\b|electricity|power cut/i],
  ["1299", "សាលារាជធានីភ្នំពេញ (បណ្តឹង និងព័ត៌មាន)", "Phnom Penh Capital Hall (complaints and information)", /សាលារាជធានី|phnom penh (capital|city) hall/i], ["1246 / 1247", "គណៈកម្មាធិការប្រឆាំងការបោកប្រាស់តាមបច្ចេកវិទ្យា", "Committee for combating tech scams", /បោកប្រាស់|ឆបោក|\bscam/i],
  ["1282", "អង្គភាពប្រឆាំងអំពើពុករលួយ", "Anti-Corruption Unit", /ពុករលួយ|corruption/i], ["1233", "អាជ្ញាធរជាតិប្រយុទ្ធប្រឆាំងគ្រឿងញៀន", "National Authority for Combating Drugs", /គ្រឿងញៀន|\bdrugs\b/i], ["1294", "គណៈកម្មាធិការជាតិគ្រប់គ្រងគ្រោះមហន្តរាយ", "National Committee for Disaster Management", /គ្រោះមហន្តរាយ|ទឹកជំនន់|disaster|flood/i],
  ["1221", "ក្រសួងទេសចរណ៍", "Ministry of Tourism", /ក្រសួងទេសចរណ៍|ministry of tourism/i], ["2888", "ប្រៃសណីយ៍កម្ពុជា", "Cambodia Post", /ប្រៃសណីយ៍|cambodia post|post office/i], ["1287 / 1289", "ជំងឺផ្តាសាយបក្សី (ក្រសួងកសិកម្ម)", "Avian influenza (Ministry of Agriculture)", /ផ្តាសាយបក្សី|avian|bird flu/i]];
const CALL = /ទូរស័?ព្ទ|លេខ ?(ទំនាក់|ទាក់|ហៅ|ប្រញាប់|បន្ទាន់|សង្គ្រោះ|ប៉ុន្មាន|អ្វី|ណា|ប៉ូ|នគរ|អគ្គ|រថ|ក្រសួង)|ហៅ ?(លេខ|ទៅណា)|\b(hot ?line|phone|telephone|numbers? (for|of|to)|numbers?|call)\b/i, ALL3 = /បន្ទាន់|អាសន្ន|\bemergenc/i;
export function askHotline(q, km, placed) {
  if (!CALL.test(q) || [...q].length > 160) return null;
  let hit = HOT.filter((h) => h[3].test(q));
  if (placed) hit = hit.filter((h) => !["117", "1271", "118", "119"].includes(h[0]));                      // "phone of the police post of sangkat X" → the post itself
  if (!placed && ALL3.test(q) && !hit.length) hit = HOT.slice(0, 3);
  if (!hit.length) return null;
  const src = { name: km ? "លេខទូរស័ព្ទសាធារណៈ (និយ័តករទូរគមនាគមន៍កម្ពុជា)" : "Public short numbers (Telecommunication Regulator of Cambodia)", url: "https://www.trc.gov.kh/en/resources/emergency-numbers/", checked: HOT_CHECKED, kind: "contact", text: "" };
  return { text: [...hit.slice(0, 5).map((h) => `- ${km ? h[1] : h[2]}${km ? "៖" : ":"} ${h[0]} [1]`), km ? "លេខទាំងនេះយកពីបញ្ជីផ្លូវការ។ យើងខ្ញុំមិនទាន់បានសាកហៅទេ។" : "These numbers come from the official list. We have not called them ourselves."].join("\n"), sources: [src] };
}
// ---- tidy: "[1], [1]" → "[1]"; English "as reported" inside Khmer → Khmer; a line that only says "the source does not say" goes
export const oneCite = (t) => t.replace(/(\[[\d, ]+\])(?:[ ,،]*\1)+/g, "$1");
const TENS = { ដប់: "១០", ម្ភៃ: "២០", សាមសិប: "៣០", សែសិប: "៤០", ហាសិប: "៥០", ហុកសិប: "៦០", ចិតសិប: "៧០", ប៉ែតសិប: "៨០", កៅសិប: "៩០" };
export function tidyKhmer(t) {
  let x = oneCite(t).replace(/(ដប់|ម្ភៃ|សាមសិប|សែសិប|ហាសិប|ហុកសិប|ចិតសិប|ប៉ែតសិប|កៅសិប)ពាន់ ?(?=រៀល)/g, (m, w) => TENS[w] + ",០០០ ")      // "twenty thousand riel" → figures
    .replace(/^\W*rules? can change[^\n]*$/gim, "ច្បាប់អាចផ្លាស់ប្តូរ សូមបញ្ជាក់ជាមួយការិយាល័យ។").replace(/^\s*as reported[,:]?\s*/gim, "តាមការរាយការណ៍ ").replace(/\s*\(?\bas reported\b[,:]?\)?\s*/gi, " តាមការរាយការណ៍ ");
  const L = x.split("\n"), keep = L.filter((l) => !/^\s*- ?(ថ្លៃសេវា|ឯកសារ|រយៈពេល|កន្លែងធ្វើ|សាកសួរ)៖?\s*(ប្រភព(នេះ)?(មិន|ពុំ)(បាន|មាន)|មិនមាន(សេវា|ការកំណត់|កំណត់)|សូម(ទាក់ទង|សាក)?សួរ(ទៅ)?(កាន់)?ការិយាល័យ[^\[\d០-៩]*$)[^\n]*$/.test(l));
  return (keep.join("\n").trim().length > 40 ? keep.join("\n") : x).trim();
}
// 28 Dec 14:50 (Mak checked the first 10 pages): the light model dropped the 30-day birth deadline one time in five, and said "reportedly" of pages Mak
// checked himself. A line «ថ្ងៃកំណត់៖ …» of the checked page used is always in the answer; "as reported" goes when every source used is checked.
export function keepChecked(ans, order, km) {
  if (!order.length || !order.every((c) => ["note", "official", "contact", "law"].includes(c.kind)) || !order.some((c) => c.kind === "note")) return ans;
  let x = ans.replace(/^\s*as reported[,:.]? ?(\[[\d, ]+\])? *\n/gim, "").replace(/^\s*តាមការរាយការណ៍ ?(\[[\d, ]+\])?[។:៖,]? *\n?/gm, "").replace(/ ?\(?តាមការរាយការណ៍\)? ?/g, " ").trim();
  const digits = (t) => t.replace(/[០-៩]/g, (d) => "០១២៣៤៥៦៧៨៩".indexOf(d));
  order.forEach((c, i) => {
    const line = c.kind === "note" && c.text.match(km ? /^ថ្ងៃកំណត់៖ .+$/m : /^Deadline: .+$/m)?.[0], n = line && digits(line).match(/\d+/)?.[0];
    if (!n || new RegExp(`(^|\\D)${n}[ -]?(ថ្ងៃ|days?)`).test(digits(x))) return;
    const L = x.split("\n"), at = L.findIndex((l) => /^\s*- /.test(l)), add = `${at < 0 ? "" : "- "}${line.replace(/[។.]$/, "")} [${i + 1}]${km ? "។" : "."}`;
    if (at < 0) L.push(add); else L.splice(at + 1, 0, add);
    x = L.join("\n");
  });
  return x || ans;
}
