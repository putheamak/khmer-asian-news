// 25 Dec: does Ask find the right source? tools/ask_questions.json = everyday questions with the service each is about. No Gemini, no cost.
// Run: node tools/ask_find.mjs   (exit 1 when fewer than 95 of 100 questions have the right source first)
import fs from "node:fs";
const m = await import(process.argv[2] || "../server/src/asklib.js"), { askTopicsOf } = await import("../server/src/asklib.js");
const read = (f) => JSON.parse(fs.readFileSync(new URL(f, import.meta.url)));
const chunks = [];
for (const d of read("../docs/ask-library.json").docs) for (const t of d.chunks) chunks.push({ name: d.name, url: d.url, kind: d.kind, topic: d.topic, text: t });
for (const r of read("../docs/radar-new.json").stories || []) chunks.push({ name: "radar", kind: "news", text: [r.title_km, r.brief_km, r.title_en || r.title, r.brief_en].filter(Boolean).join("\n") });
for (const d of read("../docs/publications.json").items) chunks.push({ name: d.title, kind: "pub", text: [d.title_km, d.title, d.sum_km, d.sum_en].join("\n") });
for (const c of chunks) c.terms = m.askTerms(c.text + " " + c.name);
const about = (c, t) => (c.topic ? c.topic === t : c.kind === "note" && askTopicsOf(c.name).has(t));
let one = 0, any = 0; const Q = process.argv[3] ? JSON.parse(fs.readFileSync(process.argv[3])) : read("ask_questions.json");
for (const [t, q] of Q) {
  const got = m.askPick(chunks, q), i = got.findIndex((c) => about(c, t));
  if (i === 0) one++; if (i >= 0) any++;
  if (i !== 0) console.log("  ", i < 0 ? "MISSING" : "place " + (i + 1), t, "|", q, "| first:", got[0]?.name?.slice(0, 60) || "-");
}
console.log(`right source FIRST ${one}/${Q.length} · among the 6 ${any}/${Q.length}`);
process.exit(one >= Q.length * 0.95 ? 0 : 1);
