// 26 Dec: does Ask pick the right hall service and the right fee? No AI, no cost.  node tools/ask_services.mjs   (exit 1 on any miss)
import fs from "node:fs";
import { askServices } from "../server/src/askservices.js"; import { askPlace } from "../server/src/askplaces.js";
const read = (f) => JSON.parse(fs.readFileSync(new URL(f, import.meta.url))), D = read("../docs/ask-services.json"), P = read("../docs/ask-places.json"), Q = read("ask_services_q.json");
let bad = 0;
for (const [q, id, want] of Q) {
  const s = askServices(D, q, q, /[\u1780-\u17ff]/.test(q), askPlace(P, q)), got = !s || !s.strong ? null : s.cards[0]?.id ?? 0;
  if (got !== id || (want && !s.fact.text.includes(want))) { bad++; console.log("MISS", JSON.stringify(q), "want", id, want, "got", got, s ? s.cards.map((c) => c.id) + "\n" + s.fact.text.split("\n").slice(0, 4).join("\n") : ""); }
}
console.log(`${Q.length - bad} of ${Q.length} right`); process.exit(bad ? 1 : 0);
