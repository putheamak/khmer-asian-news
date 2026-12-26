// 25 Dec 23:10: the WHOLE desk, as the page uses it (streaming, Wikipedia, library, real Gemini), on a server started in the workflow.
// tools/ask_general.json = everyday questions; a good answer is not "we do not have checked information" and holds an expected word.
import fs from "node:fs"; import { createHash, createHmac } from "node:crypto";
const B = "http://localhost:8787", BOT = "123456:TESTTOKEN", tag = process.env.TAG || "";
const d = { id: "1001", first_name: "Mak", username: "u1001", auth_date: String(Math.floor(Date.now() / 1000)) };
d.hash = createHmac("sha256", createHash("sha256").update(BOT).digest()).update(Object.keys(d).sort().map((k) => `${k}=${d[k]}`).join("\n")).digest("hex");
const tok = (await (await fetch(B + "/api/auth/telegram", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(d) })).json()).token;
export async function ask(q, history = []) {
  const t0 = Date.now(); let first = 0, last = null, shown = "";
  const r = await fetch(B + "/api/ask", { method: "POST", headers: { "Content-Type": "application/json", Authorization: "Bearer " + tok }, body: JSON.stringify({ q, history, stream: true }) });
  if (!r.ok) return { answer: "HTTP " + r.status, mode: "error", ms: Date.now() - t0, first: 0 };
  const dec = new TextDecoder(); let buf = "";
  for await (const c of r.body) { buf += dec.decode(c, { stream: true }); let i; while ((i = buf.indexOf("\n\n")) >= 0) { const o = JSON.parse(buf.slice(0, i).slice(5)); buf = buf.slice(i + 2); if ((o.t || o.reset) && !first) first = Date.now() - t0; if (o.t) shown += o.t; if (o.done) last = o; } }
  return last ? { ...last, ms: Date.now() - t0, first, mode: last.failed ? "error" : last.covered ? "sourced" : last.chat ? "chat" : last.general ? "general" : last.refused ? "refused" : "NOTKNOWN" } : { answer: shown, mode: "CUT", ms: Date.now() - t0, first };
}
const Q = JSON.parse(fs.readFileSync((process.env.QFILE || "") || new URL("ask_general.json", import.meta.url))); let ok = 0; const F = [], M = [];
for (const [q, rx, hist] of Q) {
  if (+process.env.PACE) await new Promise((f) => setTimeout(f, process.env.PACE * 1000));      // the free key allows about 10 questions a minute
  const r = await ask(q, hist || []), no = rx.startsWith("!"), a = r.answer.replace(/[០-៩]/g, (d) => "០១២៣៤៥៦៧៨៩".indexOf(d)).replace(/(\d)[,. ](?=\d{3})/g, "$1"),
    good = no ? !["error", "CUT"].includes(r.mode) && !new RegExp(rx.slice(1), "i").test(a) : !["error", "CUT", "NOTKNOWN", "refused"].includes(r.mode) && (new RegExp(rx, "i").test(a) || new RegExp(rx, "i").test(r.answer)); if (good) ok++; F.push(r.first || r.ms); M.push(r.ms);
  console.log(`ASKGEN ${tag} ${good ? "ok  " : "FAIL"} ${r.mode} first=${(r.first / 1000).toFixed(1)}s all=${(r.ms / 1000).toFixed(1)}s | ${q} | ${r.answer.replace(/\n/g, " / ").slice(0, +process.env.PACE ? 900 : good ? 130 : 420)} | ${r.model || ""} ${r.pages === undefined ? "" : "pages=" + r.pages} ${(r.sources || []).map((s) => s.kind + ":" + s.name.slice(0, 30)).join("; ")}`);
}
const mid = (a) => (a.sort((x, y) => x - y)[a.length >> 1] / 1000).toFixed(1);
console.log(`ASKGEN RESULT ${tag} ${ok}/${Q.length} · first words after ${mid(F)} s · finished after ${mid(M)} s`);
