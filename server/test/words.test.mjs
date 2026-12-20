// 20 Dec (audit #9): word filters match WHOLE English words; ordinary words are not held. Run: node --test test/words.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { pageLight, chatHoldReason } from "../src/index.js";

const light = (text) => pageLight({ text }, { site: "https://example.com" }).light;
test("Page traffic light: ordinary words are green, real alarms are not", () => {
  for (const s of ["We chose a selection of photos", "Job candidate interview tips", "Protestant church fair", "candlelight dinner at the river",
    "something new", "a new method", "work has begun", "drugstore opening hours"]) assert.equal(light(s), "green", s);
  for (const s of ["Election day news", "Candlelight Party rally", "meth seized", "buy a gun", "ការបោះឆ្នោតថ្ងៃនេះ"]) assert.equal(light(s), "yellow", s);
  assert.equal(light("casino tonight"), "red");
});
test("Chat: bank names and ordinary words pass, money requests are held", () => {
  for (const s of ["My ABA Bank branch", "abandoned building", "Kaba village", "a methodical plan"]) assert.equal(chatHoldReason(s), null, s);
  for (const s of ["send money via aba pay", "need a loan", "ផ្ទេរប្រាក់ឥឡូវ", "your OTP please"]) assert.equal(chatHoldReason(s), "money words", s);
});
