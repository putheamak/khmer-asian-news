// 30 Dec 2026 (Mak): cards of websites and documents. Run: node --test test/link.test.mjs (no server needed)
import test from "node:test";
import assert from "node:assert/strict";
import { linkCard, safeUrl, plain } from "../src/linkcard.js";
const page = (html, h = {}, status = 200, url) => async () => { const r = new Response(html, { status, headers: { "Content-Type": "text/html; charset=utf-8", ...h } }); if (url) Object.defineProperty(r, "url", { value: url }); return r; };
test("a news page: its own title, text, picture and name", async () => {
  const c = await linkCard("https://bangsportdaily.com/en/a.html", page(`<head><title>x</title><meta property="og:title" content="Panha's story &amp; more"><meta content='A "quoted" text' name=description><meta property="og:image" content="/img/a.jpg"><meta property="og:site_name" content="Bang Sport Daily">`));
  assert.deepEqual(c, { t: "Panha's story & more", d: 'A "quoted" text', i: "https://bangsportdaily.com/img/a.jpg", s: "Bang Sport Daily", k: null, z: null });
});
test("a PDF: name of the file and its size; Khmer names too", async () => {
  const c = await linkCard("https://x.gov.kh/files/%E1%9E%85%E1%9F%92%E1%9E%94%E1%9E%B6%E1%9E%94%E1%9F%8B_2026.pdf", page("%PDF", { "Content-Type": "application/pdf", "Content-Length": "2097152" }));
  assert.equal(c.k, "PDF"); assert.equal(c.t, "ច្បាប់ 2026"); assert.equal(c.z, 2097152);
  assert.equal((await linkCard("https://x.org/report.pdf", async () => { throw new Error("slow"); })).t, "report");      // the site does not answer: the name is still shown
});
test("a document behind a check page or a refusal keeps its name", async () => {
  for (const f of [page("<title>Just a moment...</title>"), page("no", {}, 403)]) { const c = await linkCard("https://www.adb.org/files/economics-wp265.pdf", f); assert.equal(c.k, "PDF"); assert.equal(c.t, "economics-wp265"); }
});
test("no card: walls, errors, empty pages", async () => {
  for (const h of ["<title>Just a moment...</title>", "<title></title>", "<title>403 Forbidden</title>"]) assert.equal(await linkCard("https://a.com/", page(h)), null);
  assert.equal(await linkCard("https://a.com/", page("<title>Fine</title>", {}, 500)), null);
  assert.equal(await linkCard("https://a.com/gone.pdf", page("", {}, 404)), null);
});
test("only public web addresses are opened, also after a redirect", async () => {
  for (const u of ["http://127.0.0.1/", "http://localhost/", "http://[::1]/", "http://10.0.0.1/", "http://2130706433/", "http://0x7f.1/", "ftp://a.com/", "javascript:alert(1)", "https://u:p@a.com/", "https://a.com:8080/", "http://db.internal/", "http://printer.local/", "https://intranet/"]) assert.equal(safeUrl(u), null, u);
  assert.ok(safeUrl("https://doi.org/10.64202/wp.153.202512"));
  assert.equal(await linkCard("https://a.com/", page("<title>Secret</title>", {}, 200, "http://127.0.0.1/admin")), null);
  const c = await linkCard("https://a.com/", page(`<title>T</title><meta property="og:image" content="http://192.168.1.1/a.png">`)); assert.equal(c.i, null);
});
test("page text is only text", () => { assert.equal(plain("a &lt;script&gt;alert(1)&lt;/script&gt; b", 50), "a alert(1) b"); assert.equal(plain("ក".repeat(30), 10).length, 10); });
