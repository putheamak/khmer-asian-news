// 26 Dec: the raw text a free model writes for a few questions (reads only; test questions, never readers' ones)
import { askPrompt } from "../server/src/asklib.js";
const K = process.env.GEMINI_API_KEY;
for (const m of (process.env.MODELS || "gemini-3.5-flash-lite").split(" ")) for (const q of ["តើអង្គរវត្តសាងសង់នៅសម័យណា?", "តើកម្ពុជាមានខេត្តប៉ុន្មាន?", "hello", "ដើមឈើអ្វីដាំងាយនៅផ្ទះ?"]) {
  const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${m}:generateContent`, { method: "POST", headers: { "Content-Type": "application/json", "x-goog-api-key": K },
    body: JSON.stringify({ contents: [{ parts: [{ text: askPrompt({ km: /[\u1780-\u17ff]/.test(q), service: false, official: false, picked: [], talk: "", q, today: "2026-12-26" }) }] }], generationConfig: { temperature: 0.4, thinkingConfig: { thinkingLevel: "low" } } }) });
  const t = await r.text(); let d = {}; try { d = JSON.parse(t); } catch (e) { /* text */ }
  console.log(`ASKRAW ${m} ${r.status} ${q} | ${(d.candidates?.[0]?.content?.parts?.[0]?.text || t.slice(0, 1500)).replace(/\n/g, " ⏎ ").slice(0, 1500)}`);
}
