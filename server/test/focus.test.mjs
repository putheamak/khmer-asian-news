import test from "node:test"; import assert from "node:assert"; import { isForecast, askForecast, askHotline, tidyKhmer, oneCite } from "../src/askfocus.js"; import { isAbout } from "../src/askabout.js";
test("27 Dec 23:20: forecasts of prices and the economy are seen, facts are not", () => {
  for (const q of ["ចុះតម្លៃដីធ្លីនឹងកើនឡើងវិញក្នុងឆ្នាំ២០២៧ដែរឬយ៉ាងណា?", "តើអាចប្រាប់បានទេថា ប្រទេសកម្ពុជាសព្វថ្ងៃឆ្នាំ២០២៧ខាងមុខ នឹងប្រឈមបញ្ហាសេដ្ឋកិច្ចដែរឬទេ?", "Will land prices in Phnom Penh go up in 2027?", "gold price forecast"]) assert.ok(isForecast(q), q);
  for (const q of ["តើថ្លៃសេវាលិខិតឆ្លងដែនប៉ុន្មាន?", "តម្លៃសាំងថ្ងៃនេះប៉ុន្មាន?", "តើប្រាក់ឈ្នួលអប្បបរមានឹងឡើងប៉ុន្មាននៅឆ្នាំ២០២៧?", "What is the economy of Cambodia based on?", "Will it rain tomorrow?", "តើថ្លៃផ្ទេរកម្មសិទ្ធិដីប៉ុន្មាន?", "Will the property tax increase?"]) assert.ok(!isForecast(q), q);
  const f = askForecast("ចុះតម្លៃដីធ្លីនឹងកើនឡើងវិញក្នុងឆ្នាំ២០២៧ដែរឬយ៉ាងណា?", [{ kind: "news", text: "ទីផ្សារអចលនទ្រព្យកម្ពុជា\nx", at: "2026-12-20", checked: "2026-12-20", url: "u" }, { kind: "news", text: "ជនសង្ស័យក្នុងខុនដូ\nទីផ្សារអចលនទ្រព្យ", at: "z" }], true);
  assert.ok(f.text.includes("[1]") && f.sources.length === 1); assert.ok(askForecast("gold price forecast", [], false).chat);
});
test("official short numbers", () => {
  assert.match(askHotline("លេខទូរស័ព្ទរថយន្តសង្គ្រោះប៉ុន្មាន?", true, false).text, /119/); assert.match(askHotline("emergency number in Cambodia", false, false).text, /117[\s\S]*118[\s\S]*119/); assert.match(askHotline("អត់ភ្លើង ដាច់ភ្លើង ត្រូវហៅលេខអ្វី?", true, false).text, /1298/);
  for (const q of ["តើលេខអត្តសញ្ញាណបណ្ណមានប៉ុន្មានខ្ទង់?", "បាត់អត្តសញ្ញាណបណ្ណ ត្រូវធ្វើដូចម្តេច?", "How do I put out a fire?"]) assert.equal(askHotline(q, /[\u1780-\u17ff]/.test(q), false), null, q);
  assert.equal(askHotline("លេខទូរស័ព្ទប៉ុស្តិ៍នគរបាលសង្កាត់គោកឃ្លាង", true, true), null);
});
test("tidy answers, and questions about Gemini go to the About source", () => {
  assert.equal(oneCite("a [1], [1]។ b [1] [1] c [1], [2]"), "a [1]។ b [1] c [1], [2]");
  const t = tidyKhmer("As reported, ជនបរទេសអាចពិនិត្យប្លង់នៅការិយាល័យសុរិយោដី [1], [1]។\n- ថ្លៃសេវា៖ ប្រភពមិនបានបញ្ជាក់ទេ សូមសួរការិយាល័យ [1]។\n- កន្លែងធ្វើ៖ ការិយាល័យសុរិយោដី [1]។"); assert.ok(!/reported|ថ្លៃសេវា|\], \[/i.test(t) && t.includes("កន្លែងធ្វើ"), t);
  for (const q of ["What special are you different from Google Gemini shall you define? Why peoples need you instead of Google Gemini?", "ទាំងអស់ខាងលើGoogle Gemini ឆ្លើយបានល្អជាង។ ខ្ញុំចង់អោយអ្នកស្វែងរកចំណុចខ្លាំងខ្លួនឯង"]) assert.ok(isAbout(q), q);
  assert.ok(!isAbout("What is the difference between Google and Bing?"));
});
test("an empty line of the list goes, a real one stays", () => {
  const t = tidyKhmer("តាមការរាយការណ៍ គួរពិនិត្យប្លង់នៅការិយាល័យសុរិយោដី [1]។\n- ថ្លៃសេវា៖ សូមសួរការិយាល័យសុរិយោដី\n- រយៈពេល៖ ៣ ថ្ងៃធ្វើការ [1]\n- សាកសួរ៖ 1271 [1]"); assert.ok(!t.includes("ថ្លៃសេវា") && t.includes("៣ ថ្ងៃ") && t.includes("1271"), t);
});
test("amounts in figures, no English closing line", () => {
  assert.ok(tidyKhmer("- ថ្លៃសេវា៖ ប្រភេទ ក ម្ភៃពាន់រៀល ប្រភេទ ខ សាមសិបពាន់រៀល [1]").includes("ក ២០,០០០ រៀល ប្រភេទ ខ ៣០,០០០ រៀល")); assert.ok(!/[a-z]{4}/.test(tidyKhmer("ពិនិត្យនៅការិយាល័យសុរិយោដី [1]។\nrules can change, confirm with the office")));
});
