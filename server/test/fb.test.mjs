import { test } from "node:test";
import assert from "node:assert/strict";
import { facebookAddress, isFbShare } from "../src/index.js";

const res = (status, headers = {}, body = "") => ({ status, headers: new Headers(headers), text: async () => body });

test("share link: a browser-style redirect to the real post is followed and cleaned", async () => {
  const f = async (u) => u.includes("/share/r/") ? res(302, { location: "https://m.facebook.com/reel/123456789/?mibextid=abc&rdid=x" }) : res(404);
  assert.equal(await facebookAddress("https://www.facebook.com/share/r/AbCdE/", f), "https://www.facebook.com/reel/123456789/");
});

test("share link: login page for the browser, then Facebook's preview reader gets og:url", async () => {
  const f = async (u, o) => o.headers["User-Agent"].startsWith("facebookexternalhit")
    ? res(200, {}, '<meta property="og:url" content="https://www.facebook.com/KhmerTimes/posts/pfbid0xyz?rdid=1" />')
    : res(302, { location: "https://www.facebook.com/login/?next=x" });
  assert.equal(await facebookAddress("https://www.facebook.com/share/p/Qq1/", f), "https://www.facebook.com/KhmerTimes/posts/pfbid0xyz");
});

test("share link that cannot be resolved stays as it was (the card then offers 'Open on Facebook')", async () => {
  const f = async () => res(302, { location: "https://www.facebook.com/login/" });
  assert.equal(await facebookAddress("https://www.facebook.com/share/v/Zz9/", f), "https://www.facebook.com/share/v/Zz9/");
  assert.ok(isFbShare("https://www.facebook.com/share/v/Zz9/") && !isFbShare("https://www.facebook.com/reel/1/"));
});

test("posting: Facebook refuses the first try and answers the next — the real address is still saved", async () => {
  const { resolveFb } = await import("../src/index.js");
  let round = 0;
  const f = async (u, o) => {
    if (o.headers["User-Agent"].startsWith("Mozilla")) round++;
    return round < 2 ? res(302, { location: "https://www.facebook.com/login/" })
      : res(302, { location: "https://www.facebook.com/KhmerTimes/posts/pfbid0abc/?mibextid=x" });
  };
  assert.equal(await resolveFb("https://www.facebook.com/share/p/Qq1/", f, 3, 1), "https://www.facebook.com/KhmerTimes/posts/pfbid0abc/");
});
