import test from "node:test"; import assert from "node:assert"; import fs from "node:fs"; import { keepChecked } from "../src/askfocus.js"; import { askTopicsOf } from "../src/asklib.js";
const docs = JSON.parse(fs.readFileSync(new URL("../../docs/ask-library.json", import.meta.url))).docs, get = (t, l) => { const d = docs.find((x) => x.topic === t && x.lang === l); return { ...d, text: d.chunks[0] }; };
test("28 Dec: the birth deadline is never left out, 'reportedly' goes from checked pages", () => {
  const b = get("birth", "km"); assert.equal(b.kind, "note");
  const a = keepChecked("តាមការរាយការណ៍ [1]\n- កន្លែងធ្វើ៖ សាលាឃុំ [1]។\n- ថ្លៃសេវា៖ ឥតគិតថ្លៃ [1]", [b], true);
  assert.match(a, /^- កន្លែងធ្វើ.*\n- ថ្ងៃកំណត់៖ ក្នុងរយៈពេល ៣០ ថ្ងៃ.*\[1\]/); assert.doesNotMatch(a, /រាយការណ៍/); assert.equal(keepChecked(a, [b], true), a);
  assert.match(keepChecked("- Where: the commune office [1].\n- Time: 3 working days [1].", [get("birth", "en")], false), /Deadline: within 30 days/);
  assert.match(keepChecked("តាមការរាយការណ៍ ថ្លៃ ១០", [{ kind: "draft", text: "x" }], true), /រាយការណ៍/);
});
test("owner transfer and lost plates have their own answer; criminal record: Cambodians do not pay the foreigners' fee", () => {
  for (const q of ["កាត់ឈ្មោះម៉ូតូ ត្រូវការអ្វី?", "បាត់ស្លាកលេខឡាន", "I lost my number plate", "transfer a motorbike to my name"]) assert.deepEqual([...askTopicsOf(q)], ["vehicle-transfer"], q);
  assert.deepEqual([...askTopicsOf("ចុះបញ្ជីម៉ូតូថ្មី អស់ប៉ុន្មាន?")], ["vehicle"]); assert.ok(askTopicsOf("ផ្ទេរកម្មសិទ្ធិដីធ្លី").has("land"));
  assert.match(get("criminal-record", "km").text, /ពលរដ្ឋខ្មែរ៖ ធម្មតា ៣០,០០០[\s\S]*ជនបរទេស៖ ធម្មតា ២៥០,០០០/); for (const l of ["km", "en"]) assert.doesNotMatch(get("criminal-record", l).text, /014 511 111/);
});
