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

test("editor alerts: message when something new waits; nothing when quiet; evening summary", async () => {
  const { editorAlerts } = await import("../src/index.js");
  const rows = { alert_last: null };
  const counts = { posts: 2, comments: 0, reports: 1, sreports: 2, badges: 0, waiting: 3 };
  const stmt = (sql) => ({ first: async () => sql.includes("FROM meta") ? (rows.alert_last ? { v: rows.alert_last } : null)
      : sql.includes("COUNT(*) FROM users WHERE created") ? { members: 4, posts: 9, removed: 1, comments: 5, reports: 1, waiting: 3 } : counts,
    run: async () => { if (sql.includes("INSERT INTO meta")) rows.alert_last = "x"; } });
  const db = { prepare: (sql) => ({ ...stmt(sql), bind: () => stmt(sql) }) };
  const sent = [];
  const send = async (env, chat, text) => { sent.push([chat, text]); return true; };
  const env = { DB: db, EDITOR_TG_IDS: "1001", SITE_URL: "https://site/" };
  let r = await editorAlerts(env, Date.UTC(2026, 11, 7, 3, 47), send);
  assert.equal(r.sent, 1); assert.match(sent[0][1], /2 new post\(s\) waiting/); assert.match(sent[0][1], /1 new report/);
  assert.match(sent[0][1], /2 "report a mistake" on AI summaries/);                // 16 Dec: summary reports reach Mak
  Object.assign(counts, { posts: 0, reports: 0, sreports: 0 });
  r = await editorAlerts(env, Date.UTC(2026, 11, 7, 4, 47), send);
  assert.equal(r.sent, 0);                                                   // quiet hour: no message
  r = await editorAlerts(env, Date.UTC(2026, 11, 7, 14, 47), send);
  assert.equal(r.sent, 1); assert.match(sent[1][1], /today/); assert.match(sent[1][1], /4 new member/);
});

test("chat retention: bell reminder 2 weeks before, deleted after 6 months", async () => {
  const { chatRetention } = await import("../src/index.js");
  const DAY = 86400, t = Math.floor(Date.now() / 1000);
  const msgs = [{ id: 1, chat_id: 7, created: t - 170 * DAY }, { id: 2, chat_id: 7, created: t - 181 * DAY }, { id: 3, chat_id: 7, created: t - 10 * DAY }];
  const notes = [], chats = [{ id: 7, a: 1, b: 2, warned: 0 }];
  const env = { DB: { prepare(sql) { const q = { args: [], bind(...x) { q.args = x; return q; },
    async all() { if (/GROUP BY c.id/.test(sql)) { const lim = q.args[0]; const due = msgs.filter((m) => m.created <= lim && m.created > chats[0].warned);
        return { results: due.length ? [{ id: 7, a: 1, b: 2, oldest: Math.min(...due.map((m) => m.created)), newest_due: Math.max(...due.map((m) => m.created)) }] : [] }; } return { results: [] }; },
    async first() { return null; },
    async run() { if (sql.startsWith("INSERT INTO notes")) notes.push(q.args); if (sql.startsWith("UPDATE chats SET warned")) chats[0].warned = q.args[0];
      if (sql.startsWith("DELETE FROM messages")) { const n = msgs.length; for (let i = msgs.length - 1; i >= 0; i--) if (msgs[i].created <= q.args[0]) msgs.splice(i, 1); return { meta: { changes: n - msgs.length } }; }
      return { meta: { changes: 0 } }; } }; return q; } } };
  const r = await chatRetention(env, Date.now());
  assert.equal(r.warned, 1); assert.equal(notes.length, 2); assert.equal(notes[0][1], "chat_expiring");
  assert.equal(r.deleted, 1); assert.equal(msgs.length, 2);
  assert.equal((await chatRetention(env, Date.now())).warned, 0);   // told once, not every day
});

// 13 Dec (Mak): TikTok / Instagram / t.co short links are followed to the real post, like Facebook's share links
test("short links of other apps are turned into the real post address", async () => {
  const { resolveLink, isShortLink, platformOf } = await import("../src/index.js");
  const hops = {
    "https://vt.tiktok.com/ZSabc12/": "https://www.tiktok.com/@nvidia/video/7451234567890123456?_r=1&u_code=x",
    "https://www.instagram.com/share/reel/BAxyz/": "https://www.instagram.com/reel/DCabc_12/?igsh=zz",
    "https://t.co/AbC123": "https://x.com/nvidia/status/1867000000000000000",
  };
  const fetcher = async (u) => { const loc = hops[u]; return { status: loc ? 301 : 404, headers: { get: (k) => (k === "location" ? loc : null) }, text: async () => "" }; };
  assert.ok(isShortLink("https://vt.tiktok.com/ZSabc12/") && isShortLink("https://t.co/AbC123") && !isShortLink("https://www.tiktok.com/@a/video/1"));
  assert.equal(await resolveLink("https://vt.tiktok.com/ZSabc12/", fetcher, 1), "https://www.tiktok.com/@nvidia/video/7451234567890123456");
  assert.equal(await resolveLink("https://www.instagram.com/share/reel/BAxyz/", fetcher, 1), "https://www.instagram.com/reel/DCabc_12/");
  const x = await resolveLink("https://t.co/AbC123", fetcher, 1);
  assert.equal(x, "https://x.com/nvidia/status/1867000000000000000");
  assert.equal(platformOf(x), "x");
  assert.equal(platformOf("https://www.threads.com/@zuck/post/DCx1y2"), "threads");
  assert.equal(platformOf("https://whatsapp.com/channel/0029VaAbc"), "whatsapp");
  assert.equal(await resolveLink("https://vt.tiktok.com/unknown/", fetcher, 1), "https://vt.tiktok.com/unknown/");   // not found: kept, tried again later
});

test("TikTok picture + title come from TikTok's oEmbed (Option B, 13 Dec)", async () => {
  const { tiktokInfo } = await import("../src/index.js");
  let asked = "";
  const fetcher = async (u) => { asked = u; return { ok: true, json: async () => ({ thumbnail_url: "https://p16-sign.tiktokcdn-us.com/a.jpeg", title: "Learn AI", author_name: "blockybeyond" }) }; };
  const r = await tiktokInfo("https://www.tiktok.com/@blockybeyond/video/7451234567890123456?_r=1", undefined, fetcher);
  const d = await r.json();
  assert.equal(d.thumb, "https://p16-sign.tiktokcdn-us.com/a.jpeg");
  assert.equal(d.author, "blockybeyond");
  assert.ok(asked.startsWith("https://www.tiktok.com/oembed?url=https%3A%2F%2Fwww.tiktok.com%2F%40blockybeyond%2Fvideo%2F7451234567890123456"));
  await assert.rejects(() => tiktokInfo("https://evil.example/x", undefined, fetcher));
});

test("TikTok without a picture: @author + caption from the embed code", async () => {
  const { tiktokInfo } = await import("../src/index.js");
  const html = '<blockquote class="tiktok-embed" cite="x" data-video-id="1"><section><a target="_blank" title="@blockybeyond" href="https://www.tiktok.com/@blockybeyond">@blockybeyond</a> Learn AI before it learns you <a title="ai" href="https://www.tiktok.com/tag/ai">#ai</a> <a target="_blank" title="♬ original sound" href="https://www.tiktok.com/music/x-1">♬ original sound</a></section></blockquote>';
  const fetcher = async () => ({ ok: true, status: 200, json: async () => ({ version: "1.0", type: "video", html }) });
  const d = await (await tiktokInfo("https://www.tiktok.com/@blockybeyond/video/7451234567890123456", undefined, fetcher)).json();
  assert.equal(d.thumb, null);
  assert.equal(d.author, "blockybeyond");
  assert.equal(d.title, "Learn AI before it learns you #ai");
});

test("a Facebook post that holds a video is recognised (og:type video)", async () => {
  const { fbIsVideo } = await import("../src/index.js");
  const page = (t) => async () => ({ text: async () => `<html><head><meta property="og:type" content="${t}"></head></html>` });
  assert.equal(await fbIsVideo("https://www.facebook.com/x/posts/pfbid0a/", page("video.other")), true);
  assert.equal(await fbIsVideo("https://www.facebook.com/x/posts/pfbid0a/", page("article")), false);
  assert.equal(await fbIsVideo("https://www.facebook.com/x/posts/pfbid0a/", async () => { throw new Error("x"); }), false);
});

test("Facebook video card (14 Dec): the video's own picture + title from the preview tags, nothing else", async () => {
  const { facebookVideoInfo, FB_VIDEO } = await import("../src/index.js");
  const page = `<meta property="og:title" content="313K views · 3.9K reactions | Jensen Huang on AI chips &amp; Asia | Facebook" /><meta property="og:image" content="https://scontent.fpnh1-1.fna.fbcdn.net/v/t15/1.jpg?a=1&amp;oe=ABC" />
    <meta property="og:image:width" content="1280"><meta property="og:image:height" content="720"><meta property="og:description" content="Nvidia boss speaks">`;
  const f = async (u, o) => o.headers["User-Agent"].startsWith("facebookexternalhit") ? res(200, {}, page) : res(302, { location: "https://www.facebook.com/login/" });
  const r = await (await facebookVideoInfo("https://www.facebook.com/nvidia/videos/123456789/", undefined, f)).json();
  assert.equal(r.thumb, "https://scontent.fpnh1-1.fna.fbcdn.net/v/t15/1.jpg?a=1&oe=ABC");
  assert.equal(r.title, "Jensen Huang on AI chips & Asia");
  assert.equal(r.w, 1280); assert.equal(r.h, 720);
  assert.ok(FB_VIDEO.test("https://www.facebook.com/reel/987654321") && FB_VIDEO.test("https://www.facebook.com/watch/?v=123"));
  assert.ok(!FB_VIDEO.test("https://www.facebook.com/KhmerTimes/posts/pfbid0xyz"));
});

test("Facebook video card: login page / a picture from elsewhere gives no picture (the page then loads the player)", async () => {
  const { facebookVideoInfo } = await import("../src/index.js");
  const f = async () => res(200, {}, '<meta property="og:title" content="Log into Facebook"><meta property="og:image" content="https://evil.example/x.jpg">');
  const r = await (await facebookVideoInfo("https://www.facebook.com/reel/1", undefined, f)).json();
  assert.equal(r.thumb, null); assert.equal(r.title, "");
});

test("Post window's warning (23 Dec): a refused video is told; a phone link is opened first; an unopenable one is unknown, not refused", async () => {
  const { facebookVideoInfo } = await import("../src/index.js");
  const no = await (await facebookVideoInfo("https://www.facebook.com/reel/1", undefined, async () => res(400), true)).json();
  assert.equal(no.code, 400); assert.equal(no.thumb, null);
  const via = async (u) => u.includes("/share/r/") ? res(302, { location: "https://www.facebook.com/reel/987654321/" }) : res(400);
  assert.equal((await (await facebookVideoInfo("https://www.facebook.com/share/r/abc123/", undefined, via, true)).json()).code, 400);
  const unk = await (await facebookVideoInfo("https://www.facebook.com/share/r/abc123/", undefined, async () => res(400), true, 1)).json();
  assert.equal(unk.code, 0);
  let n = 0;   // Facebook opens the phone link only on the third try (each try asks as two readers)
  const late = async (u) => u.includes("/share/") ? (++n > 4 ? res(302, { location: "https://www.facebook.com/reel/987654321/" }) : res(400)) : res(400);
  assert.equal((await (await facebookVideoInfo("https://www.facebook.com/share/v/abc123/", undefined, late, true, 1)).json()).code, 400);
});

test("LinkedIn (23 Dec): post links known, phone link opened without tracking, profile is not a post, parts and 'gone' read", async () => {
  const { linkedinId, linkedinInfo, resolveLink, isShortLink } = await import("../src/index.js");
  const P = "https://www.linkedin.com/posts/mak-sithirith-26882140_30-years-water-share-7531974757882155008-D50D";
  assert.deepEqual(linkedinId(P + "/?utm_source=x&rcm=AB"), ["share", "7531974757882155008"]);
  assert.deepEqual(linkedinId("https://www.linkedin.com/feed/update/urn:li:activity:6991428791713632258/"), ["activity", "6991428791713632258"]);
  assert.equal(linkedinId("https://www.linkedin.com/in/mak-sithirith-26882140/"), null);
  assert.ok(isShortLink("https://lnkd.in/p/gQJ2p46b") && !isShortLink("https://lnkd.in/gTimeJHh"));
  assert.equal(await resolveLink("https://lnkd.in/p/gQJ2p46b", async () => res(301, { location: P + "/?utm_source=x&rcm=AB" }), 1), P);
  const page = '<article><p class="a" data-test-id="main-feed-activity-embed-card__commentary">30 years &amp; a <a href="x">book</a></p><ul data-test-id="feed-images-content"><li data-test-id="feed-images-content__list-item"><img data-delayed-url="https://media.licdn.com/a?e=1&amp;t=2"></li></ul></article>';
  const d = await (await linkedinInfo(P, undefined, async () => res(200, {}, page))).json();
  assert.equal(d.kind, "image"); assert.equal(d.imgs, 1); assert.equal(d.img, "https://media.licdn.com/a?e=1&t=2"); assert.deepEqual(d.words, ["30 years & a \u0001book\u0002"]);
  assert.equal((await (await linkedinInfo(P, undefined, async () => res(404))).json()).gone, true);
  assert.equal((await (await linkedinInfo(P, undefined, async () => res(999))).json()).gone, false);
});

test("25 Dec: LinkedIn parts for one template: a video's shape and link line, a link's title, an organisation's name", async () => {
  const { linkedinInfo } = await import("../src/index.js"); const U = "https://www.linkedin.com/feed/update/urn:li:activity:";
  const get = async (n, h) => (await linkedinInfo(U + n, undefined, async () => res(200, {}, "<article>" + h + '<div data-test-id="main-feed-activity-embed-card__social-actions"></div></article>'))).json();
  const head = '<div><a>Canva</a><p>2,926,909 followers</p></div>', w = '<p data-test-id="main-feed-activity-embed-card__commentary">Hi</p>';
  const v = await get("7540355364647510016", head + w + '<div data-test-id="feed-native-video-content"><video data-aspect-ratio="0.5625"></video></div><a>Refresh your website</a>');
  assert.deepEqual([v.kind, v.ratio, v.strip, v.org, v.name], ["video", 0.5625, "Refresh your website", true, "Canva"]);
  const l = await get("6991428791713632258", "<a>Mak</a>" + w + '<a data-test-id="article-content"><img data-delayed-url="https://media.licdn.com/p?a=1&amp;b=2"><span data-test-id="article-content__title"> A &amp; B </span></a>');
  assert.deepEqual([l.kind, l.title, l.img, l.org, l.name, l.strip], ["article", "A & B", "https://media.licdn.com/p?a=1&b=2", false, null, null]);
});

test("24 Dec: a Google Maps link (short too) gives LAT, LON; other sites are refused; smallest delivery order", async () => {
  const { mapLink, mapLatLon, dealQty } = await import("../src/index.js");
  assert.deepEqual(mapLatLon("https://www.google.com/maps/place/X/@11.5,104.8,17z/data=!3m1!8m2!3d11.5563!4d104.9012"), [11.5563, 104.9012]);
  assert.equal(mapLatLon("https://www.google.com/maps/@48.85,2.35,12z"), null);
  const go = async () => res(302, { location: "https://www.google.com/maps/search/11.5563,+104.9012?entry=tts" });
  assert.deepEqual(await (await mapLink("https://maps.app.goo.gl/abc?g_st=ic", go)).json(), { lat: 11.5563, lon: 104.9012 });
  await assert.rejects(mapLink("https://evil.example/maps", go));
  assert.deepEqual(await (await mapLink("https://maps.app.goo.gl/abc", async () => res(302, { location: "http://127.0.0.1/" }))).json(), { lat: null, lon: null });
  const app = async () => res(302, { location: "https://maps.google.com?q=Bean+Dessert,+Street+138&ftid=0x31:0x2" });   // as the iPhone app shares it
  assert.equal((await (await mapLink("https://maps.app.goo.gl/abc?g_st=ic", app)).json()).name, "Bean Dessert, Street 138");
  assert.deepEqual(dealQty({ price_num: 2000, currency: "KHR", gmin: "15000" }), [8, 13]); assert.deepEqual(dealQty({ price_num: 2000, currency: "KHR" }), [1, 10]); assert.deepEqual(dealQty({ price_num: 2.5, currency: "USD", gmin: "15000" }), [2, 10]); assert.deepEqual(dealQty({ price_num: 2000, currency: "KHR", gmin: "15000", min_own: 3 }), [3, 10]);
});
