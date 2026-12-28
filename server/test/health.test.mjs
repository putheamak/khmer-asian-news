import test from "node:test"; import assert from "node:assert"; import fs from "node:fs"; import { askCare } from "../src/askhealth.js";
const J = (f) => JSON.parse(fs.readFileSync(new URL("../../docs/" + f, import.meta.url))), H = J("ask-health.json"), P = J("ask-places.json"), ask = (q, before = "") => askCare(H, P, q, before, /[\u1780-\u17ff]/.test(q));
test("28 Dec: a hospital by name, in a province, ambulances, near me", () => {
  assert.match(ask("មន្ទីរពេទ្យកាល់ម៉ែតនៅឯណា?").text, /ព្រះមុន្នីវង្ស/); assert.match(ask("តើមន្ទីរពេទ្យនៅខេត្តកំពតមានអ្វីខ្លះ?").text, /អង្គរជ័យ[\s\S]*១១៩/); assert.match(ask("លេខរថយន្តសង្គ្រោះនៅខេត្តតាកែវ").text, /012 723 990/);
  assert.match(ask("ពេទ្យរុស្ស៊ីនៅឯណា?").text, /បឹងកេងកង/); assert.match(ask("មន្ទីរពេទ្យគន្ធបុប្ផានៅឯណា?").text, /ដូនពេញ/);
  assert.match(ask("Where is Kampot Referral Hospital?").text, /Kampong Bay/); assert.ok(ask("hospital near me").chat); assert.match(ask("ចុះមណ្ឌលសុខភាពវិញមានណាខ្លះ?", "មន្ទីរពេទ្យនៅខណ្ឌសែនសុខ").text, /ទឹកថ្លា/);
});
test("a private hospital, an illness, a licence or a price is not answered from this list", () => {
  for (const q of ["Where is Royal Phnom Penh Hospital?", "មន្ទីរពេទ្យរ៉ូយ៉ាល់ភ្នំពេញនៅឯណា?", "ឈឺពោះត្រូវទៅពេទ្យទេ?", "លេខទូរស័ព្ទរថយន្តសង្គ្រោះប៉ុន្មាន?", "ថ្លៃអាជ្ញាប័ណ្ណបើកមន្ទីរពេទ្យប៉ុន្មាន?", "តើពេទ្យឆ្មានៅភ្នំពេញមានណាខ្លះ?", "Dental hospital in Phnom Penh, where?", "តើមន្ទីរពេទ្យកាល់ម៉ែតបើកម៉ោងប៉ុន្មាន?", "តើសាលារៀនពេទ្យនៅភ្នំពេញមានណាខ្លះ?", "Best private hospital in Phnom Penh?", "តើប៉ុស្តិ៍នគរបាលគោកឃ្លាងនៅឯណា?"]) assert.equal(ask(q), null, q);
});
test("no personal number: every number is 119 or an ambulance line, and nobody's role is in the file", () => {
  assert.ok(H.F.length > 1200); assert.ok(!/director|deputy|នាយក/i.test(JSON.stringify(H))); for (const f of H.F) assert.ok(!("tel" in f) && (!f.amb || /^[\d /]+$/.test(f.amb)), f.en);
});
