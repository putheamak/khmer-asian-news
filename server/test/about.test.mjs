import test from "node:test"; import assert from "node:assert"; import { isAbout, aboutChunk, isTemple, khmerLetters } from "../src/askabout.js"; import { askPrompt, srcText } from "../src/asklib.js";
test("27 Dec 17:57: questions about Taprom or the assistant are seen, the temple and everyday questions are not", () => {
  for (const q of ["តើអ្នកមានឈ្មោះដែរឬទេ?", "ចឹងគេហទំព័រ តាព្រហ្មគឺជាអ្វី?", "តើគេហទំព័រ taprom.com គិតថ្លៃសេវាដែរឬទេ?", "Who are you?", "What can you do?", "ហេតុអ្វីហ្គូហ្គលមិនស្គាល់គេហទំព័រតាព្រហ្ម?"]) assert.ok(isAbout(q), q);
  for (const q of ["តើប្រាសាទតាព្រហ្មសាងសង់ដោយស្តេចណា?", "Who built Ta Prohm temple?", "តើថ្ងៃនេះជាថ្ងៃអ្វី?", "How do I make bread?", "តើអ្នកណាជាអភិបាលខេត្តកំពត?", "តើអង្គរវត្តសាងសង់នៅសម័យណា?", "Who are your favourite kings?", "អ្នកឈឺក្បាលត្រូវធ្វើអ្វី?"]) assert.ok(!isAbout(q), q);
  assert.ok(isAbout("ចុះគិតថ្លៃទេ?", "តាព្រហ្មជាអ្វី?")); assert.ok(!isAbout("ចុះគិតថ្លៃទេ?", "ផ្សារថ្មីនៅឯណា?"));
});
test("the whole About text reaches the assistant, and other questions get the prompt as before", () => {
  assert.ok(srcText([aboutChunk(true, "who")]).includes("NOT the Ta Prohm temple"), "text longer than 1,900 letters is cut");
  const p = { km: true, service: false, official: false, picked: [], talk: "", q: "x", today: "2026-12-27", noService: false, web: false, webNote: "" };
  assert.equal(askPrompt(p), askPrompt({ ...p, about: "" })); assert.ok(!askPrompt(p).includes("source [1] says"));
});
test("the temple keeps its own source; Thai vowel signs in a Khmer word become Khmer", () => {
  assert.ok(isTemple("តើប្រាសាទតាព្រហ្មសាងសង់ដោយស្តេចណា?")); assert.ok(isTemple("Who built Ta Prohm temple?")); assert.ok(!isTemple("តាព្រហ្មជាអ្វី?")); assert.ok(!isTemple("អង្គរវត្ត"));
  assert.equal(khmerLetters("សម្រាប់វิดีโอចំណេះដឹង បណ្តาញ"), "សម្រាប់វីដេអូចំណេះដឹង បណ្តាញ"); assert.equal(khmerLetters("ภาษาไทย"), "ภาษาไทย");
});
