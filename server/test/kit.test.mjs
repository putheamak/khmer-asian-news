// 2 Jan 2027 (Mak): the Share kit. Needs tools/local/start_server.sh (KIT_SITE = the stand-in site with three calls: open, waiting, closed)
import test from "node:test"; import assert from "node:assert/strict"; import { createHash, createHmac } from "node:crypto";
const B = "http://localhost:8787", FB = "facebookexternalhit/1.1", PHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 [FBAN/FBIOS]";
const sign = async (tg) => { const d = { id: String(tg), first_name: "K" + tg, auth_date: String(Math.floor(Date.now() / 1000)) }; d.hash = createHmac("sha256", createHash("sha256").update("123456:TESTTOKEN").digest()).update(Object.keys(d).sort().map((k) => `${k}=${d[k]}`).join("\n")).digest("hex");
  return (await (await fetch(B + "/api/auth/telegram", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(d) })).json()).token; };
const call = (p, t, body) => fetch(B + p, { method: body !== undefined ? "POST" : "GET", headers: { ...(t ? { Authorization: "Bearer " + t } : {}), ...(body && !(body instanceof Uint8Array) ? { "Content-Type": "application/json" } : {}) }, body: body instanceof Uint8Array ? body : body ? JSON.stringify(body) : undefined });
const open = (p, ua) => fetch(B + p, { redirect: "manual", headers: { "User-Agent": ua } });
const ed = await sign(1001), reader = await sign(885000 + Math.floor(Math.random() * 9999)), jpg = new Uint8Array(3000); jpg.set([0xff, 0xd8, 0xff, 0xe0]);
const hits = async (id, ch) => ((await (await call("/api/kit", ed)).json()).hits.find((x) => x.id === id && x.ch === ch) || { n: 0 }).n;

test("only editors open the kit, mark and send pictures", async () => {
  for (const t of [null, reader, "bad"]) { assert.equal((await call("/api/kit", t)).status, 403); assert.equal((await call("/api/kit/opp-kit-open/posted", t, { ch: "fb", on: true })).status, 403); assert.equal((await call("/api/kit/opp-kit-open/card", t, jpg)).status, 403); }
  assert.equal((await call("/api/kit", ed)).status, 200);
});
test("a person goes to the opportunity and is counted by channel; robots are not", async () => {
  const a = await hits("opp-kit-open", "fb"), r = await open("/s/opp-kit-open?f=fb", PHONE);
  assert.equal(r.status, 302); assert.equal(r.headers.get("location"), "https://taprom.com/opportunities/#opp-kit-open");
  await open("/s/opp-kit-open?f=fb", FB); await new Promise((x) => setTimeout(x, 300)); assert.equal(await hits("opp-kit-open", "fb"), a + 1);
  const o = await hits("opp-kit-open", "other"); await open("/s/opp-kit-open?f=%3Cscript%3E", PHONE); await new Promise((x) => setTimeout(x, 300)); assert.equal(await hits("opp-kit-open", "other"), o + 1);
  assert.equal((await open("/s/opps?f=tg", PHONE)).headers.get("location"), "https://taprom.com/opportunities/");
});
test("the preview has the facts and the picture; a waiting, closed or unknown call tells nothing and is not counted", async () => {
  assert.equal((await call("/api/kit/opp-kit-open/card?sig=x1", ed, jpg)).status, 200);
  const h = await (await open("/s/opp-kit-open?f=fb", FB)).text();
  assert.match(h, /ឱកាសសាកល្បង · Test Org/); assert.match(h, /ថ្ងៃទី៨ ខែមីនា ឆ្នាំ២០៩៩/); const u = h.match(/og:image" content="([^"]+)"/)[1]; assert.match(u, /\/s\/opp-kit-open\.jpg\?v=\d+$/);
  const p = await fetch(B + new URL(u).pathname); assert.equal(p.status, 200); assert.equal(p.headers.get("content-type"), "image/jpeg");
  for (const id of ["opp-kit-waits", "opp-kit-closed", "opp-nothing-here"]) {
    const x = await (await open("/s/" + id, FB)).text(); assert.doesNotMatch(x, /រង់ចាំ|ចប់ ·|Waiting/); await open(`/s/${id}?f=fb`, PHONE); await new Promise((y) => setTimeout(y, 200)); assert.equal(await hits(id, "fb"), 0);
    assert.equal((await call(`/api/kit/${id}/card`, ed, jpg)).status, 409);
  }
  assert.equal((await call("/api/kit/opp-kit-open/card", ed, new Uint8Array(3000))).status, 400);
});
test("«posted» can be set and taken back", async () => {
  const has = async () => (await (await call("/api/kit", ed)).json()).posts.some((x) => x.id === "opp-kit-open" && x.ch === "tg");
  await call("/api/kit/opp-kit-open/posted", ed, { ch: "tg", on: true }); assert.equal(await has(), true);
  await call("/api/kit/opp-kit-open/posted", ed, { ch: "tg", on: false }); assert.equal(await has(), false);
  assert.equal((await call("/api/kit/opp-kit-open/posted", ed, { ch: "xx", on: true })).status, 400);
});
