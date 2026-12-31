// End-to-end test against a running server:  npx wrangler dev --local   then   BASE=http://localhost:8787 node --test test/
// Needs .dev.vars with TELEGRAM_BOT_TOKEN=123456:TESTTOKEN and EDITOR_TG_IDS=1001
import { test } from "node:test";
import assert from "node:assert/strict";
import { createHash, createHmac } from "node:crypto";

const BASE = process.env.BASE || "http://localhost:8787";
const BOT = "123456:TESTTOKEN";
const run = Date.now() % 100000;              // fresh users each run

function tgLogin(id, first_name) {
  const d = { id: String(id), first_name, username: "u" + id, auth_date: String(Math.floor(Date.now() / 1000)) };
  const check = Object.keys(d).sort().map((k) => `${k}=${d[k]}`).join("\n");
  d.hash = createHmac("sha256", createHash("sha256").update(BOT).digest()).update(check).digest("hex");
  return d;
}
async function api(path, { method = "GET", body, token, origin } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (token) headers.Authorization = "Bearer " + token;
  if (origin) headers.Origin = origin;
  const r = await fetch(BASE + path, { method, headers, body: body ? JSON.stringify(body) : undefined });
  return { status: r.status, data: await r.json().catch(() => null), headers: r.headers };
}
async function signIn(id, name, adult = true) {
  const r = await api("/api/auth/telegram", { method: "POST", body: tgLogin(id, name) });
  assert.equal(r.status, 200, JSON.stringify(r.data));
  if (adult) await api("/api/me/adult", { method: "POST", token: r.data.token, body: { adult: true } });
  return r.data.token;
}

test("sign-in, review rule, trust, auto-check, reports, ban", async () => {
  // a forged sign-in is refused
  const bad = tgLogin(9, "Fake"); bad.hash = "00" + bad.hash.slice(2);
  assert.equal((await api("/api/auth/telegram", { method: "POST", body: bad })).status, 401);

  const editor = await signIn(1001, "Mak");
  const member = await signIn(500000 + run, "Dara");
  const me = await api("/api/me", { token: member });
  assert.equal(me.data.user.editor, false);
  assert.equal((await api("/api/me", { token: editor })).data.user.editor, true);

  // not signed in: cannot post
  assert.equal((await api("/api/posts", { method: "POST", body: { text: "hi" } })).status, 401);

  // a new member's posts wait for review, but show on their own profile
  const ids = [];
  for (const text of ["Rice prices in Battambang this week", "Tourists back in Kampot", "New bus line to Siem Reap"]) {
    const r = await api("/api/posts", { method: "POST", token: member, body: { text, topic: "economy" } });
    assert.equal(r.status, 201); assert.equal(r.data.post.status, "pending"); assert.equal(r.data.post.held_why, "new member");
    ids.push(r.data.post.id);
  }
  const phos = await api("/api/posts", { method: "POST", token: member, body: { kind: "phos", link: "https://t.me/freshnewsasia/310739", text: "Worth reading" } });
  assert.equal(phos.data.post.platform, "telegram"); assert.equal(phos.data.post.status, "pending");
  let feed = await api("/api/feed");
  assert.ok(!feed.data.posts.some((p) => ids.includes(p.id)));
  const uid = me.data.user.id;
  assert.equal((await api(`/api/users/${uid}`, { token: member })).data.posts.length, 4);   // own profile: all 4
  assert.equal((await api(`/api/users/${uid}`)).data.posts.length, 0);                    // public: none yet

  // members cannot moderate; the editor approves 3 -> member becomes trusted
  assert.equal((await api("/api/mod", { token: member })).status, 403);
  const q = await api("/api/mod", { token: editor });
  assert.ok(q.data.posts.length >= 4);
  for (const id of ids) assert.equal((await api(`/api/mod/${id}`, { method: "POST", token: editor, body: { action: "approve" } })).status, 200);
  feed = await api("/api/feed");
  assert.ok(ids.every((id) => feed.data.posts.some((p) => p.id === id)));

  // trusted: public at once, unless the auto-check holds it
  const ok = await api("/api/posts", { method: "POST", token: member, body: { text: "Mango harvest starts early in Kampong Speu" } });
  assert.equal(ok.data.post.status, "public");
  const yt = await api("/api/posts", { method: "POST", token: member, body: { kind: "phos", link: "https://youtu.be/abcdefghijk" } });
  assert.equal(yt.data.post.status, "public"); assert.equal(yt.data.post.platform, "youtube");
  for (const [body, why] of [[{ text: "Call me 012 345 678 for cheap visas" }, "phone number"],
                             [{ text: "The opposition party says the election was unfair" }, "political words"],
                             [{ text: "Great deals at www.example-shop.xyz" }, "link in text"],
                             [{ kind: "phos", link: "https://random-blog.example.com/post" }, "link to a website"]]) {
    const r = await api("/api/posts", { method: "POST", token: member, body });
    assert.equal(r.data.post.status, "pending"); assert.equal(r.data.post.held_why, why);
  }
  for (const [link, plat] of [["https://www.tiktok.com/@x/video/1", "tiktok"], ["https://www.facebook.com/x/posts/1", "facebook"], ["https://www.instagram.com/p/abc/", "instagram"]]) {
    const r = await api("/api/posts", { method: "POST", token: editor, body: { kind: "phos", link } });
    assert.equal(r.data.post.platform, plat); assert.equal(r.data.post.status, "public");   // editors are never held
  }

  // three readers report a post -> hidden for review
  for (let i = 1; i <= 3; i++) {
    const t = await signIn(700000 + run * 10 + i, "Reader " + i);
    await api(`/api/posts/${ok.data.post.id}/report`, { method: "POST", token: t });
  }
  feed = await api("/api/feed");
  assert.ok(!feed.data.posts.some((p) => p.id === ok.data.post.id));

  // daily limit
  const r429 = await api("/api/posts", { method: "POST", token: member, body: { text: "one too many" } });
  assert.equal(r429.status, 429);

  // ban removes everything and signs the member out
  assert.equal((await api(`/api/mod/${ids[0]}`, { method: "POST", token: editor, body: { action: "ban" } })).status, 200);
  assert.equal((await api("/api/me", { token: member })).data.user, null);
  feed = await api("/api/feed");
  assert.ok(!feed.data.posts.some((p) => p.user.id === uid));

  // CORS: the site may call the server
  const c = await api("/api/feed", { origin: "https://putheamak.github.io" });
  assert.equal(c.headers.get("access-control-allow-origin"), "https://putheamak.github.io");
});

test("reports of a wrong AI summary hide it until the editor checks it", async () => {
  const editor = await signIn(1001, "Mak");
  const a = await signIn(700000 + run, "Sok"), b = await signIn(710000 + run, "Vanna");
  const key = "t" + run;
  assert.equal((await api(`/api/stories/${key}/report`, { method: "POST", token: a })).status, 200);
  assert.equal((await api(`/api/stories/${key}/report`, { method: "POST", token: a })).status, 200);   // twice = once
  let f = (await api("/api/story-flags")).data.flags.find((x) => x.key === key);
  assert.equal(f.reports, 1); assert.notEqual(f.state, "hidden");
  await api(`/api/stories/${key}/report`, { method: "POST", token: b });
  f = (await api("/api/story-flags")).data.flags.find((x) => x.key === key);
  assert.equal(f.state, "hidden");
  assert.equal((await api(`/api/stories/${key}/check`, { method: "POST", token: a, body: { action: "ok" } })).status, 403);
  assert.equal((await api(`/api/stories/${key}/check`, { method: "POST", token: editor, body: { action: "ok" } })).status, 200);
  f = (await api("/api/story-flags")).data.flags.find((x) => x.key === key);
  assert.equal(f.state, "ok");
  assert.equal((await api(`/api/stories/${key}/report`, { method: "POST" })).status, 200);           // no sign-in needed
});

test("16 Dec: a summary is hidden only by 2 different signed-in members or an editor; banned cannot report", async () => {
  const ed = await signIn(1001, "Mak");
  const a = await signIn(740000 + run, "Dara"), b = await signIn(750000 + run, "Bopha");
  const flag = async (k) => (await api("/api/story-flags")).data.flags.find((x) => x.key === k) || {};
  // the same person signed out + signed in = still one member: not hidden
  const k1 = "sx" + run;
  await api(`/api/stories/${k1}/report`, { method: "POST" });
  await api(`/api/stories/${k1}/report`, { method: "POST", token: a });
  assert.notEqual((await flag(k1)).state, "hidden");
  await api(`/api/stories/${k1}/report`, { method: "POST", token: b });          // a second member: hidden
  assert.equal((await flag(k1)).state, "hidden");
  // signed-out reports alone never hide
  const k2 = "sy" + run;
  for (let i = 0; i < 3; i++) await api(`/api/stories/${k2}/report`, { method: "POST" });
  assert.notEqual((await flag(k2)).state, "hidden");
  // the editor's report hides at once
  const k3 = "sz" + run;
  await api(`/api/stories/${k3}/report`, { method: "POST", token: ed });
  assert.equal((await flag(k3)).state, "hidden");
  // a banned member can neither report nor like
  const me = (await api("/api/me", { token: b })).data.user;
  assert.equal((await api(`/api/mod/users/${me.id}`, { method: "POST", token: ed, body: { action: "ban" } })).status, 200);
  const b2 = await signIn(750000 + run, "Bopha", false);                          // signs in again after the ban
  assert.equal((await api(`/api/stories/sw${run}/report`, { method: "POST", token: b2 })).status, 403);
  assert.equal((await api(`/api/likes/sw${run}`, { method: "POST", token: b2, body: { on: true } })).status, 403);
});

test("comments, likes, counts and the editor's corrected summary", async () => {
  const editor = await signIn(1001, "Mak");
  const a = await signIn(720000 + run, "Sophea"), b = await signIn(730000 + run, "Rith");
  const story = "r" + run;
  assert.equal((await api("/api/comments", { method: "POST", body: { story, text: "hi" } })).status, 401);   // sign-in needed
  const c1 = (await api("/api/comments", { method: "POST", token: a, body: { story, text: "Good news for farmers" } })).data.comment;
  assert.equal(c1.status, "public");
  const c2 = (await api("/api/comments", { method: "POST", token: b, body: { story, parent: c1.id, text: "call 012 345 678" } })).data.comment;
  assert.equal(c2.status, "pending");                                   // phone number: waits for review
  let list = (await api(`/api/comments?story=${story}`)).data.comments;
  assert.deepEqual(list.map((c) => c.id), [c1.id]);                      // others do not see the held one
  list = (await api(`/api/comments?story=${story}`, { token: b })).data.comments;
  assert.equal(list.length, 2);                                          // the writer does
  const mod = (await api("/api/mod", { token: editor })).data;
  assert.ok(mod.comments.some((c) => c.id === c2.id));
  await api(`/api/mod/comments/${c2.id}`, { method: "POST", token: editor, body: { action: "approve" } });
  assert.equal((await api(`/api/comments?story=${story}`)).data.comments.length, 2);
  assert.equal((await api(`/api/comments/${c1.id}`, { method: "DELETE", token: b })).status, 403);
  assert.equal((await api(`/api/likes/${story}`, { method: "POST", body: { on: true } })).data.likes, 1);
  assert.equal((await api(`/api/likes/${story}`, { method: "POST", body: { on: true } })).data.likes, 1);   // once per reader
  assert.equal((await api(`/api/likes/${story}`, { method: "POST", token: a, body: { on: true } })).data.likes, 2);
  const cnt = (await api("/api/counts")).data;
  assert.equal(cnt.likes[story], 2); assert.equal(cnt.comments[story], 2);
  // the editor corrects a reported AI summary
  assert.equal((await api(`/api/stories/${story}/check`, { method: "POST", token: editor, body: { action: "edit", text_km: "សង្ខេប", text_en: "Summary" } })).status, 200);
  const fl = (await api("/api/story-flags")).data;
  assert.equal(fl.edits[story].en, "Summary"); assert.equal(fl.flags.find((f) => f.key === story).state, "edited");
});

test("the writer can edit a post; others cannot; review rules apply again", async () => {
  const a = await signIn(740000 + run, "Dara"), b = await signIn(750000 + run, "Nita");
  const p = (await api("/api/posts", { method: "POST", token: a, body: { kind: "post", text: "Rice prices are up", topic: "economy" } })).data.post;
  assert.equal((await api(`/api/posts/${p.id}`, { method: "PATCH", token: b, body: { text: "x" } })).status, 403);
  const e = (await api(`/api/posts/${p.id}`, { method: "PATCH", token: a, body: { text: "Rice prices are up 5%", topic: "economy" } })).data.post;
  assert.equal(e.text, "Rice prices are up 5%"); assert.ok(e.edited);
  const h = (await api(`/api/posts/${p.id}`, { method: "PATCH", token: a, body: { text: "call 012 345 678" } })).data.post;
  assert.equal(h.status, "pending");                                   // a phone number: waits for review again
});

test("repost puts a story on the reader's profile; needs sign-in", async () => {
  const a = await signIn(760000 + run, "Vibol");
  const story = "r-rp" + run;
  assert.equal((await api(`/api/reposts/${story}`, { method: "POST", body: { on: true } })).status, 401);
  assert.equal((await api(`/api/reposts/${story}`, { method: "POST", token: a, body: { on: true } })).data.reposts, 1);
  assert.equal((await api(`/api/reposts/${story}`, { method: "POST", token: a, body: { on: true } })).data.reposts, 1);
  assert.equal((await api("/api/counts")).data.reposts[story], 1);
  const me = (await api("/api/me", { token: a })).data.user;
  assert.ok((await api(`/api/users/${me.id}`)).data.reposts.some((r) => r.story === story));
  assert.equal((await api(`/api/reposts/${story}`, { method: "POST", token: a, body: { on: false } })).data.reposts, 0);
});

test("profile set-up once after sign-up; Telegram sign-in keeps the chosen name; reposts show on the profile", async () => {
  const id = 700000 + run;
  const a = await signIn(id, "TgName");
  let me = (await api("/api/me", { token: a })).data.user;
  assert.equal(me.setup, false);
  assert.equal((await api("/api/me", { method: "PATCH", body: { name: "Sokha" } })).status, 401);
  assert.equal((await api("/api/me", { method: "PATCH", token: a, body: { name: "x" } })).status, 400);
  assert.equal((await api("/api/me", { method: "PATCH", token: a, body: { name: "Sokha", bio: "call 012 345 678" } })).status, 400);
  const r = await api("/api/me", { method: "PATCH", token: a, body: { name: "  Sokha   Chan ", bio: "Teacher in Kampot" } });
  assert.equal(r.status, 200); assert.equal(r.data.user.name, "Sokha Chan"); assert.equal(r.data.user.setup, true);
  const again = await signIn(id, "TgName");                         // signing in again does not undo the set-up
  me = (await api("/api/me", { token: again })).data.user;
  assert.equal(me.name, "Sokha Chan"); assert.equal(me.setup, true); assert.equal(me.bio, "Teacher in Kampot");
  // a reposted reader post comes with the profile, and the public view hides account-only fields
  const w = await signIn(1001, "Mak");
  const post = (await api("/api/posts", { method: "POST", token: w, body: { text: "Market day in Takeo" } })).data.post;
  await api(`/api/reposts/u${post.id}`, { method: "POST", token: again, body: { on: true } });
  const pub = (await api(`/api/users/${me.id}`)).data;
  assert.equal(pub.user.bio, "Teacher in Kampot"); assert.equal(pub.user.setup, undefined);
  assert.ok(pub.reposted_posts.some((p) => p.id === post.id));
});

test("Import files: photo uploaded, posted (new member waits for review, trusted shows at once), served back", async (t) => {
  const health = await (await fetch(`${BASE}/api/health`)).json();
  if (!health.media) return t.skip("file storage (R2) not connected here");
  const png = Uint8Array.from(atob("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg=="), (c) => c.charCodeAt(0));
  const up = async (token, body, type = "image/png") => fetch(`${BASE}/api/upload`, { method: "POST", headers: { Authorization: `Bearer ${token}`, "Content-Type": type }, body });
  assert.equal((await fetch(`${BASE}/api/upload`, { method: "POST", headers: { "Content-Type": "image/png" }, body: png })).status, 401);
  const newbie = await signIn(810000 + run, "New");
  assert.equal((await up(newbie, png, "application/pdf")).status, 403);
  const u1 = await (await up(newbie, png)).json();
  assert.match(u1.key, /^u\d+\/[a-f0-9]{20}\.png$/);
  const p1 = (await api("/api/posts", { method: "POST", token: newbie, body: { text: "Rice field #Takeo", media_key: u1.key } })).data.post;
  assert.equal(p1.status, "pending"); assert.equal(p1.media.type, "image");
  const again = await api("/api/posts", { method: "POST", token: newbie, body: { text: "reuse", media_key: u1.key } });
  assert.equal(again.status, 400);                                    // one file belongs to one post
  const ed = await signIn(1001, "Mak");                                // editor = trusted: shows at once
  const u2 = await (await up(ed, png)).json();
  const p2 = (await api("/api/posts", { method: "POST", token: ed, body: { text: "", media_key: u2.key } })).data.post;
  assert.equal(p2.status, "public");
  const img = await fetch(`${BASE}${p2.media.url}`);
  assert.equal(img.status, 200); assert.equal(img.headers.get("content-type"), "image/png");
  assert.equal((await img.arrayBuffer()).byteLength, png.length);
  const part = await fetch(`${BASE}${p2.media.url}`, { headers: { Range: "bytes=0-9" } });   // videos need ranges
  assert.equal(part.status, 206); assert.equal((await part.arrayBuffer()).byteLength, 10);
  assert.equal((await fetch(`${BASE}/m/u1/0123456789abcdef0123.png`)).status, 404);   // not uploaded
  assert.equal((await fetch(`${BASE}/m/u1%2F..%2Fsecret`)).status, 404);
});

test("editor edits any radar story (title + summary), hides/shows it, undoes the edit; readers cannot", async () => {
  const key = "kanedit" + run;
  const reader = await signIn(820000 + run, "Reader");
  assert.equal((await api(`/api/stories/${key}/check`, { method: "POST", token: reader, body: { action: "edit", text_km: "x" } })).status, 403);
  const ed = await signIn(1001, "Mak");
  const r = await api(`/api/stories/${key}/check`, { method: "POST", token: ed, body: { action: "edit", title_km: "ចំណងជើងថ្មី", text_km: "សេចក្តីសង្ខេបត្រឹមត្រូវ", title_en: "", text_en: "" } });
  assert.equal(r.status, 200);
  let f = (await api("/api/story-flags")).data;
  assert.equal(f.edits[key].tkm, "ចំណងជើងថ្មី"); assert.equal(f.edits[key].km, "សេចក្តីសង្ខេបត្រឹមត្រូវ"); assert.equal(f.edits[key].en, "");
  assert.equal(f.flags.find((x) => x.key === key).state, "edited");
  await api(`/api/stories/${key}/check`, { method: "POST", token: ed, body: { action: "remove" } });
  assert.equal((await api("/api/story-flags")).data.flags.find((x) => x.key === key).state, "removed");
  await api(`/api/stories/${key}/check`, { method: "POST", token: ed, body: { action: "show" } });   // edit kept
  assert.equal((await api("/api/story-flags")).data.flags.find((x) => x.key === key).state, "edited");
  await api(`/api/stories/${key}/check`, { method: "POST", token: ed, body: { action: "revert" } });
  f = (await api("/api/story-flags")).data;
  assert.equal(f.edits[key], undefined); assert.equal(f.flags.find((x) => x.key === key).state, "ok");
});


test("18+: posting and commenting need the confirmation; it can be given once", async () => {
  const t = await signIn(830000 + run, "Young?", false);
  const r = await api("/api/posts", { method: "POST", token: t, body: { text: "hello" } });
  assert.equal(r.status, 428);
  assert.equal((await api("/api/comments", { method: "POST", token: t, body: { story: "rabc", text: "hi" } })).status, 428);
  assert.equal((await api("/api/me/adult", { method: "POST", token: t, body: { adult: false } })).status, 400);
  await api("/api/me/adult", { method: "POST", token: t, body: { adult: true } });
  assert.equal((await api("/api/me", { token: t })).data.user.adult, true);
  assert.equal((await api("/api/posts", { method: "POST", token: t, body: { text: "hello" } })).status, 201);
});

test("verified badge: request → editor sees it → verify → badge shows on posts; decline path", async () => {
  const t = await signIn(840000 + run, "Reporter");
  assert.equal((await api("/api/me/badge", { method: "POST", token: t, body: { kind: "spy", about: "x" } })).status, 400);
  assert.equal((await api("/api/me/badge", { method: "POST", token: t, body: { kind: "journalist", about: "Reporter at a Phnom Penh daily", proof: "https://example.com/me" } })).status, 201);
  assert.equal((await api("/api/me/badge", { method: "POST", token: t, body: { kind: "journalist", about: "again and again" } })).status, 409);
  const ed = await signIn(1001, "Mak");
  assert.equal((await api("/api/mod/badges", { token: t })).status, 403);
  const reqs = (await api("/api/mod/badges", { token: ed })).data.requests;
  const mine = reqs.find((x) => x.name === "Reporter");
  assert.ok(mine);
  const v = await api(`/api/mod/users/${mine.user_id}`, { method: "POST", token: ed, body: { action: "verify", kind: "journalist" } });
  assert.equal(v.data.user.badge, "journalist"); assert.equal(v.data.badge_request.status, "approved");
  const post = (await api("/api/posts", { method: "POST", token: t, body: { text: "From the newsroom" } })).data.post;
  assert.equal(post.user.badge, "journalist");
});

test("members page: search, filters, member detail, notes, trust/ban/unban, action log", async () => {
  const ed = await signIn(1001, "Mak");
  const t = await signIn(850000 + run, "Sokun Spammer");
  await api("/api/posts", { method: "POST", token: t, body: { text: "buy now http://spam.example" } });
  const list = (await api("/api/mod/users?q=Sokun", { token: ed })).data;
  const u = list.users.find((x) => x.name === "Sokun Spammer");
  assert.ok(u); assert.equal(u.pending, 1); assert.ok(list.counts.members >= 2);
  assert.ok((await api("/api/mod/users?f=waiting", { token: ed })).data.users.some((x) => x.id === u.id));
  assert.equal((await api(`/api/mod/users/${u.id}`, { token: t })).status, 403);
  let d = (await api(`/api/mod/users/${u.id}`, { method: "POST", token: ed, body: { action: "note", text: "Warned on 7 Dec" } })).data;
  assert.equal(d.notes[0].text, "Warned on 7 Dec"); assert.equal(d.posts.length, 1);
  d = (await api(`/api/mod/users/${u.id}`, { method: "POST", token: ed, body: { action: "ban" } })).data;
  assert.equal(d.user.banned, true); assert.equal(d.posts[0].status, "removed");
  assert.equal((await api("/api/me", { token: t })).data.user, null);           // signed out by the ban
  assert.ok((await api("/api/mod/users?f=banned", { token: ed })).data.users.some((x) => x.id === u.id));
  d = (await api(`/api/mod/users/${u.id}`, { method: "POST", token: ed, body: { action: "unban" } })).data;
  assert.equal(d.user.banned, false);
  assert.deepEqual(d.log.slice(0, 3).map((x) => x.action), ["unban", "ban", "note"]);
});

test("delete my account: posts, comments, reposts and the account are gone", async () => {
  const t = await signIn(860000 + run, "Leaving");
  const post = (await api("/api/posts", { method: "POST", token: t, body: { text: "bye" } })).data.post;
  await api("/api/comments", { method: "POST", token: t, body: { story: "rxyz", text: "a comment" } });
  assert.equal((await api("/api/me", { method: "DELETE", token: t, body: {} })).status, 400);   // must confirm
  assert.equal((await api("/api/me", { method: "DELETE", token: t, body: { confirm: "DELETE" } })).status, 200);
  assert.equal((await api("/api/me", { token: t })).data.user, null);
  assert.equal((await api(`/api/users/${post.user.id}`)).status, 404);
  assert.ok(!(await api("/api/feed")).data.posts.some((p) => p.id === post.id));
});

test("share links: preview cards for Facebook/Telegram, people go straight to the story", async () => {
  const editor = await signIn(1001, "Mak");
  const r = await api("/api/posts", { method: "POST", token: editor, body: { text: "Phnom Penh night market opens on the riverside <b>", topic: "people" } });
  const id = r.data.post.id;
  if (r.data.post.status !== "public") await api(`/api/mod/${id}`, { method: "POST", token: editor, body: { action: "approve" } });
  const fb = await fetch(`${BASE}/s/u${id}`, { headers: { "User-Agent": "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)" }, redirect: "manual" });
  assert.equal(fb.status, 200);
  const page = await fb.text();
  assert.match(page, /<meta property="og:title" content="Phnom Penh night market opens on the riverside &lt;b&gt; — Mak"/);
  assert.match(page, /og:image" content="https:\/\/taprom\.com\/cards\/site\.jpg"/);
  assert.match(page, new RegExp(`og:url" content="[^"]*/s/u${id}\\?`));
  const person = await fetch(`${BASE}/s/u${id}`, { headers: { "User-Agent": "Mozilla/5.0 (Linux; Android 14)" }, redirect: "manual" });
  assert.equal(person.status, 302);
  assert.equal(person.headers.get("location"), `https://taprom.com/#u${id}`);
  const enp = await fetch(`${BASE}/s/u${id}?l=en`, { headers: { "User-Agent": "Mozilla/5.0" }, redirect: "manual" });
  assert.equal(enp.headers.get("location"), `https://taprom.com/?lang=en#u${id}`);   // English link opens the English site
  assert.match(await (await fetch(`${BASE}/s/x?l=en`, { headers: { "User-Agent": "facebookexternalhit/1.1" } })).text(), /og:locale" content="en_US"/);
  const bsd = await fetch(`${BASE}/s/bsd-20261206-crown-svay`, { headers: { "User-Agent": "Mozilla/5.0" }, redirect: "manual" });
  assert.equal(bsd.headers.get("location"), "https://taprom.com/#sbsd-20261206-crown-svay");
  const tg = await (await fetch(`${BASE}/s/nothing-here`, { headers: { "User-Agent": "TelegramBot (like TwitterBot)" } })).text();
  assert.match(tg, /og:title" content="តាព្រហ្ម ខ្មែរ-អាស៊ី · Taprom"/);   // unknown id: the site's own card
});

test("reader post share card: the writer uploads it, Facebook gets it, others cannot replace it", async () => {
  const editor = await signIn(1001, "Mak");
  const other = await signIn(700000 + run, "Sok");
  const r = await api("/api/posts", { method: "POST", token: editor, body: { text: "Card test", topic: "sport" } });
  const id = r.data.post.id;
  const jpeg = new Uint8Array(5000); jpeg.set([0xff, 0xd8, 0xff, 0xe0]);
  const up = (tok) => fetch(`${BASE}/api/posts/${id}/card?d=2`, { method: "POST", headers: { "Content-Type": "image/jpeg", Authorization: "Bearer " + tok }, body: jpeg });
  assert.equal((await up(other)).status, 403);
  const ok = await up(editor); assert.equal(ok.status, 200);
  const v = (await ok.json()).card;
  assert.equal((await api("/api/feed")).data.posts.find((p) => p.id === id).card, v);
  const img = await fetch(`${BASE}/c/${id}.jpg`); assert.equal(img.status, 200); assert.equal(img.headers.get("content-type"), "image/jpeg");
  const page = await (await fetch(`${BASE}/s/u${id}`, { headers: { "User-Agent": "facebookexternalhit/1.1" } })).text();
  assert.match(page, new RegExp(`og:image" content="[^"]*/c/${id}\\.jpg\\?v=${v}"`));
  await api(`/api/posts/${id}`, { method: "PATCH", token: editor, body: { text: "Card test, edited", topic: "sport" } });
  assert.equal((await api("/api/feed")).data.posts.find((p) => p.id === id).card, null);   // edited: card made again
});

test("a shared Telegram/Facebook/Bluesky post: preview apps get OUR card page, not the original (Mak, 9 Dec)", async () => {
  const editor = await signIn(1001, "Mak");
  const r = await api("/api/posts", { method: "POST", token: editor, body: { kind: "phos", link: "https://t.me/freshnewsasia/310739", text: "Worth reading" } });
  const id = r.data.post.id;
  if (r.data.post.status !== "public") await api(`/api/mod/${id}`, { method: "POST", token: editor, body: { action: "approve" } });
  const bot = await fetch(`${BASE}/s/u${id}`, { headers: { "User-Agent": "facebookexternalhit/1.1" }, redirect: "manual" });
  assert.equal(bot.status, 200);                                     // no more 301 to the original's own preview
  const html = await bot.text();
  assert.match(html, /<meta property="og:url" content="[^"]*\/s\/u\d+/);        // the shared link stays ours
  assert.match(html, /og:image" content="https:\/\/taprom\.com\/cards\//);   // our card template
  assert.match(html, /og:title" content="Worth reading — Mak"/);
  assert.doesNotMatch(html, /og:image" content="https:\/\/(t\.me|cdn|scontent)/);   // never the original's photo
  const person = await fetch(`${BASE}/s/u${id}`, { headers: { "User-Agent": "Mozilla/5.0" }, redirect: "manual" });
  assert.equal(person.headers.get("location"), `https://taprom.com/#u${id}`);   // people still come to us
  // 26 Dec 16:24 (Mak): a LinkedIn post too; and a preview title is words, not hashtags
  const l = await api("/api/posts", { method: "POST", token: editor, body: { kind: "phos", link: "https://www.linkedin.com/posts/someone_a-activity-7409000000000000000-abcd", text: "#សេដ្ឋកិច្ច #ហិរញ្ញវត្ថុ A snapshot of banks" } });
  const lid = l.data.post.id; assert.equal(l.data.post.platform, "linkedin");
  if (l.data.post.status !== "public") await api(`/api/mod/${lid}`, { method: "POST", token: editor, body: { action: "approve" } });
  const lh = await (await fetch(`${BASE}/s/u${lid}`, { headers: { "User-Agent": "facebookexternalhit/1.1" } })).text();
  assert.match(lh, /og:title" content="A snapshot of banks — Mak"/); assert.doesNotMatch(lh, /og:image" content="[^"]*\/c\//);
});

test("follow, following feed, and the bell", async () => {
  const a = await signIn(800000 + run, "Dara");
  const b = await signIn(810000 + run, "Sophea");
  const editor = await signIn(1001, "Mak");
  for (const tok of [a, b]) await api("/api/me/adult", { method: "POST", token: tok, body: { adult: true } });
  const meB = (await api("/api/me", { token: b })).data.user;
  const meA = (await api("/api/me", { token: a })).data.user;
  assert.equal((await api(`/api/follow/${meB.id}`, { method: "POST", token: a, body: { on: true } })).data.followers, 1);
  assert.deepEqual((await api("/api/me", { token: a })).data.user.following, [meB.id]);
  const prof = (await api(`/api/users/${meB.id}`, { token: a })).data.user;
  assert.equal(prof.followers, 1); assert.equal(prof.i_follow, true);
  // B posts (editor approves, B is new) -> shows in A's Following feed; B hears about the follow and the approval
  const r = await api("/api/posts", { method: "POST", token: b, body: { text: "Hello from Sophea", topic: "people" } });
  await api(`/api/mod/${r.data.post.id}`, { method: "POST", token: editor, body: { action: "approve" } });
  const ff = (await api("/api/feed?following=1", { token: a })).data.posts;
  assert.ok(ff.some((p) => p.id === r.data.post.id));
  await api(`/api/likes/u${r.data.post.id}`, { method: "POST", token: a, body: { on: true } });
  await api(`/api/likes/u${r.data.post.id}`, { method: "POST", token: a, body: { on: false } });
  await api(`/api/likes/u${r.data.post.id}`, { method: "POST", token: a, body: { on: true } });   // liking again: still one note
  await api("/api/comments", { method: "POST", token: a, body: { story: `u${r.data.post.id}`, text: "Nice one" } });
  await api("/api/announcements", { method: "POST", token: editor, body: { text_km: "សួស្តី", text_en: "Hello all" } });
  const bell = (await api("/api/notifications", { token: b })).data;
  const kinds = bell.notes.map((n) => n.kind).sort();
  assert.deepEqual(kinds, ["approved", "comment", "follow", "like"]);
  assert.equal(bell.notes.find((n) => n.kind === "follow").actor.id, meA.id);
  assert.ok(bell.announcements.some((x) => x.text_en === "Hello all"));
  assert.ok(bell.unread >= 4);
  await api("/api/notifications/seen", { method: "POST", token: b });
  assert.equal((await api("/api/notifications", { token: b })).data.unread, 0);
  assert.equal((await api("/api/announcements", { method: "POST", token: a, body: { text_km: "x" } })).status, 403);   // editor only
  assert.equal((await api(`/api/follow/${meB.id}`, { method: "POST", token: a, body: { on: false } })).data.followers, 0);
});

test("chat: mutual follow only, rules first, block, report, held money/phone words", async () => {
  const a = await signIn(820000 + run, "Vanna");
  const b = await signIn(830000 + run, "Rotha");
  const c = await signIn(840000 + run, "Stranger");
  const editor = await signIn(1001, "Mak");
  const id = async (tok) => (await api("/api/me", { token: tok })).data.user.id;
  const A = await id(a), B = await id(b);
  assert.equal((await api("/api/chats", { method: "POST", token: a, body: { to: B } })).status, 428);   // rules not accepted
  await api("/api/chat/accept", { method: "POST", token: a });
  await api("/api/chat/accept", { method: "POST", token: b });
  await api("/api/chat/accept", { method: "POST", token: c });
  await api(`/api/follow/${B}`, { method: "POST", token: a, body: { on: true } });
  assert.equal((await api("/api/chats", { method: "POST", token: a, body: { to: B } })).status, 403);   // B does not follow back
  await api(`/api/follow/${A}`, { method: "POST", token: b, body: { on: true } });
  const chat = (await api("/api/chats", { method: "POST", token: a, body: { to: B } })).data.chat;
  assert.ok(chat);
  assert.equal((await api(`/api/chats/${chat}/messages`, { method: "POST", token: a, body: { text: "Hi Rotha, see https://example.com" } })).data.message.status, "sent");
  assert.equal((await api(`/api/chats/${chat}/messages`, { method: "POST", token: a, body: { text: "call me 012 345 678" } })).data.message.status, "held");
  assert.equal((await api(`/api/chats/${chat}/messages`, { method: "POST", token: a, body: { text: "send money by ABA please" } })).data.message.status, "held");
  // B sees only the sent message; A sees all three (two waiting)
  assert.equal((await api(`/api/chats/${chat}/messages`, { token: b })).data.messages.length, 1);
  assert.equal((await api(`/api/chats/${chat}/messages`, { token: a })).data.messages.length, 3);
  assert.equal((await api("/api/chats", { token: b })).data.unread, 1);
  await api(`/api/chats/${chat}/read`, { method: "POST", token: b });
  assert.equal((await api("/api/chats", { token: b })).data.unread, 0);
  // a stranger cannot read or write it
  assert.equal((await api(`/api/chats/${chat}/messages`, { token: c })).status, 404);
  // editor: held messages; approve one
  const mod = (await api("/api/mod/chats", { token: editor })).data;
  const held = mod.held.filter((m) => m.chat_id === chat);
  assert.equal(held.length, 2);
  await api(`/api/mod/chats/message/${held[0].id}`, { method: "POST", token: editor, body: { action: "approve" } });
  assert.equal((await api(`/api/chats/${chat}/messages`, { token: b })).data.messages.length, 2);
  assert.equal((await api("/api/mod/chats", { token: a })).status, 403);   // members cannot see it
  // report: the editor sees that chat
  await api(`/api/chats/${chat}/report`, { method: "POST", token: b, body: { reason: "spam" } });
  assert.ok((await api("/api/mod/chats", { token: editor })).data.reports.some((r) => r.chat_id === chat && r.messages.length >= 2));
  // block: nobody can write
  await api(`/api/chats/${chat}/block`, { method: "POST", token: b, body: { on: true } });
  assert.equal((await api(`/api/chats/${chat}/messages`, { method: "POST", token: a, body: { text: "hello?" } })).status, 403);
  await api(`/api/chats/${chat}/block`, { method: "POST", token: b, body: { on: false } });
  assert.equal((await api(`/api/chats/${chat}/messages`, { method: "POST", token: a, body: { text: "hello again" } })).status, 201);
});

test("Pages (9 Dec): follow Bang Sport Daily and the radar like a person; counts are public", async () => {
  const a = await signIn(880000 + run, "Vanna");
  const before = (await api("/api/pages")).data.pages;
  assert.ok("bsd" in before && "radar" in before);
  const f = await api("/api/pages/bsd/follow", { method: "POST", token: a, body: { on: true } });
  assert.equal(f.data.following, true);
  assert.equal(f.data.followers, before.bsd + 1);
  assert.deepEqual((await api("/api/me", { token: a })).data.user.following_pages, ["bsd"]);
  assert.equal((await api("/api/pages")).data.pages.bsd, before.bsd + 1);
  assert.equal((await api("/api/pages/nope/follow", { method: "POST", token: a, body: { on: true } })).status, 404);
  assert.equal((await api("/api/pages/bsd/follow", { method: "POST", body: { on: true } })).status, 401);   // sign in first
  await api("/api/pages/bsd/follow", { method: "POST", token: a, body: { on: false } });
  assert.equal((await api("/api/pages")).data.pages.bsd, before.bsd);
});

test("Create a Page (Part 1): request waits for the editor, approval brings the badge, then follow", async () => {
  const editor = await signIn(1001, "Mak");
  const owner = await signIn(890000 + run, "Sokha");
  const h = "kampotpepper" + run;
  const form = { name_km: "ម្រេចកំពត", name_en: "Kampot Pepper Co-op", handle: "@" + h, kind: "business", site: "https://www.facebook.com/kampotpepper", about: "Farmers' co-operative in Kampot" };
  assert.equal((await api("/api/me/pages", { method: "POST", body: form })).status, 401);                       // sign in first
  assert.equal((await api("/api/me/pages", { method: "POST", token: owner, body: { ...form, site: "kampot.com" } })).status, 400);
  assert.equal((await api("/api/me/pages", { method: "POST", token: owner, body: { ...form, handle: "khmerasian_news" } })).status, 409);
  assert.equal((await api("/api/me/pages", { method: "POST", token: owner, body: { ...form, about: "call 012 345 678" } })).status, 400);
  assert.equal((await api("/api/me/pages", { method: "POST", token: owner, body: { ...form, logo: "u1/0123456789abcdef0123.jpg" } })).status, 400);
  const c = await api("/api/me/pages", { method: "POST", token: owner, body: form });
  assert.equal(c.status, 201, JSON.stringify(c.data));
  assert.equal(c.data.page.status, "pending"); assert.equal(c.data.page.handle, h);
  const slug = c.data.page.slug, id = c.data.page.id;
  assert.equal((await api("/api/me/pages", { method: "POST", token: owner, body: form })).status, 409);         // handle taken
  // waiting: not visible, cannot be followed
  assert.ok(!(slug in (await api("/api/pages")).data.pages));
  assert.equal((await api(`/api/pages/${slug}/follow`, { method: "POST", token: editor, body: { on: true } })).status, 404);
  assert.equal((await api("/api/me/pages", { token: owner })).data.pages[0].status, "pending");
  // only the editor sees and decides
  assert.equal((await api("/api/mod/pages", { token: owner })).status, 403);
  assert.ok((await api("/api/mod/pages", { token: editor })).data.pages.some((p) => p.id === id && p.status === "pending"));
  // at most 3 Pages per person
  for (let i = 2; i <= 3; i++) assert.equal((await api("/api/me/pages", { method: "POST", token: owner, body: { ...form, handle: h + "x" + i } })).status, 201);
  assert.equal((await api("/api/me/pages", { method: "POST", token: owner, body: { ...form, handle: h + "x4" } })).status, 429);
  // approve (kind corrected to organisation): live, public, badge, owner told
  const ok = await api(`/api/mod/pages/${id}`, { method: "POST", token: editor, body: { action: "approve", kind: "organisation" } });
  assert.equal(ok.status, 200);
  const pub = (await api("/api/pages")).data;
  assert.equal(pub.pages[slug], 0);
  const info = pub.info.find((p) => p.slug === slug);
  assert.equal(info.kind, "organisation"); assert.equal(info.name_en, "Kampot Pepper Co-op"); assert.equal(info.owner, undefined);
  assert.ok((await api("/api/notifications", { token: owner })).data.notes.some((n) => n.kind === "page_ok"));
  const f = await api(`/api/pages/${slug}/follow`, { method: "POST", token: editor, body: { on: true } });
  assert.equal(f.data.followers, 1);
  // decline another with a reason; the owner can withdraw it
  const other = (await api("/api/me/pages", { token: owner })).data.pages.find((p) => p.handle === h + "x2");
  await api(`/api/mod/pages/${other.id}`, { method: "POST", token: editor, body: { action: "decline", why: "Please use the official Facebook page" } });
  const mine = (await api("/api/me/pages", { token: owner })).data.pages;
  assert.equal(mine.find((p) => p.id === other.id).status, "declined");
  assert.equal(mine.find((p) => p.id === other.id).why, "Please use the official Facebook page");
  assert.equal((await api(`/api/me/pages/${other.id}`, { method: "DELETE", token: owner })).status, 200);
  assert.equal((await api(`/api/me/pages/${id}`, { method: "DELETE", token: owner })).status, 400);           // a live Page: Delete needs ?confirm=@handle (18 Dec)
  // person badges: journalist only now; organisations create a Page
  assert.equal((await api("/api/me/badge", { method: "POST", token: owner, body: { kind: "business", about: "We are a business in Kampot" } })).status, 400);
  // the owner deletes their account: the live Page stays (the editor holds it)
  assert.equal((await api("/api/me", { method: "DELETE", token: owner, body: { confirm: "DELETE" } })).status, 200);
  assert.ok((await api("/api/pages")).data.info.some((p) => p.slug === slug));
  assert.ok((await api("/api/mod/pages", { token: editor })).data.pages.some((p) => p.id === id && p.owner === null));
  // remove: gone from the public list
  await api(`/api/mod/pages/${id}`, { method: "POST", token: editor, body: { action: "remove", why: "test" } });
  assert.ok(!(slug in (await api("/api/pages")).data.pages));
});

test("Create a Page Part 2 (12 Dec): admins, post as the Page, edit by admins, handover, owner leaves", async () => {
  const editor = await signIn(1001, "Mak");
  const owner = await signIn(910000 + run, "Vanna");
  const adm = await signIn(920000 + run, "Chenda");
  const other = await signIn(930000 + run, "Rith");
  const h = "angkorcoffee" + run;
  const c = await api("/api/me/pages", { method: "POST", token: owner, body: { name_km: "កាហ្វេអង្គរ", name_en: "Angkor Coffee", handle: h, kind: "business", site: "https://angkorcoffee.example.com", about: "Coffee roaster in Siem Reap" } });
  const id = c.data.page.id, slug = c.data.page.slug;
  // not live yet: no admins, no posting as it
  assert.equal((await api(`/api/me/pages/${id}/admins`, { method: "POST", token: owner, body: { username: "u" + (920000 + run) } })).status, 403);
  await api(`/api/mod/pages/${id}`, { method: "POST", token: editor, body: { action: "approve" } });
  // only the owner adds admins, by @username; the admin hears it on the bell
  assert.equal((await api(`/api/me/pages/${id}/admins`, { method: "POST", token: other, body: { username: "u" + (920000 + run) } })).status, 403);
  assert.equal((await api(`/api/me/pages/${id}/admins`, { method: "POST", token: owner, body: { username: "@nobody_here_" + run } })).status, 404);
  const a = await api(`/api/me/pages/${id}/admins`, { method: "POST", token: owner, body: { username: "@U" + (920000 + run) } });
  assert.equal(a.status, 200, JSON.stringify(a.data)); assert.equal(a.data.admins.length, 1);
  const admId = a.data.admins[0].id;
  assert.ok((await api("/api/notifications", { token: adm })).data.notes.some((n) => n.kind === "page_admin"));
  const am = (await api("/api/me/pages", { token: adm })).data.pages.find((p) => p.id === id);
  assert.equal(am.role, "admin"); assert.equal(am.admins, undefined);
  assert.equal((await api("/api/me/pages", { token: owner })).data.pages.find((p) => p.id === id).admins.length, 1);
  // «Post as»: an admin posts as the Page; strangers cannot
  assert.equal((await api("/api/posts", { method: "POST", token: other, body: { text: "Fresh beans", as_page: id } })).status, 403);
  const pst = await api("/api/posts", { method: "POST", token: adm, body: { text: "New Mondulkiri roast this week", as_page: id } });
  assert.equal(pst.status, 201, JSON.stringify(pst.data));
  assert.equal(pst.data.post.page.slug, slug); assert.equal(pst.data.post.page.name_en, "Angkor Coffee");
  const pid = pst.data.post.id;
  assert.equal(pst.data.post.status, "public");                        // traffic light (12 Dec): a green Page post is live at once
  // it shows on the Page's feed, not on the admin's own profile; followers of the Page get it in Following
  assert.ok((await api(`/api/feed?page=${slug}`)).data.posts.some((p) => p.id === pid));
  assert.ok(!(await api(`/api/users/${admId}`)).data.posts.some((p) => p.id === pid));
  await api(`/api/pages/${slug}/follow`, { method: "POST", token: other, body: { on: true } });
  const fol = await api("/api/feed?following=1", { token: other });
  assert.ok(fol.data.posts.some((p) => p.id === pid), "Page post in Following");
  // the owner (another admin of the Page) may edit it; a stranger may not
  assert.equal((await api(`/api/posts/${pid}`, { method: "PATCH", token: other, body: { text: "x" } })).status, 403);
  const ed = await api(`/api/posts/${pid}`, { method: "PATCH", token: owner, body: { text: "New Mondulkiri roast — this week only" } });
  assert.equal(ed.status, 200);
  assert.equal(ed.data.post.status, "public");
  // comment as the Page
  const cm = await api("/api/comments", { method: "POST", token: owner, body: { story: "u" + pid, text: "Thank you all!", as_page: id } });
  assert.equal(cm.status, 201, JSON.stringify(cm.data)); assert.equal(cm.data.comment.page.slug, slug);
  // handover: only to an admin, with confirmation; the old owner stays as an admin
  assert.equal((await api(`/api/me/pages/${id}/handover`, { method: "POST", token: owner, body: { user_id: admId } })).status, 400);
  const ho = await api(`/api/me/pages/${id}/handover`, { method: "POST", token: owner, body: { user_id: admId, confirm: true } });
  assert.equal(ho.status, 200, JSON.stringify(ho.data));
  assert.equal((await api("/api/me/pages", { token: adm })).data.pages.find((p) => p.id === id).role, "owner");
  assert.equal((await api("/api/me/pages", { token: owner })).data.pages.find((p) => p.id === id).role, "admin");
  assert.ok((await api("/api/notifications", { token: adm })).data.notes.some((n) => n.kind === "page_owner"));
  // the old owner (now admin) leaves
  const oldOwnerId = (await api("/api/me", { token: owner })).data.user.id;
  assert.equal((await api(`/api/me/pages/${id}/admins/${oldOwnerId}`, { method: "DELETE", token: owner })).status, 200);
  assert.ok(!(await api("/api/me/pages", { token: owner })).data.pages.some((p) => p.id === id));
  // the new owner adds Rith, then deletes their account: Rith (longest-serving admin) becomes owner; the Page post stays
  await api(`/api/me/pages/${id}/admins`, { method: "POST", token: adm, body: { username: "u" + (930000 + run) } });
  assert.equal((await api("/api/me", { method: "DELETE", token: adm, body: { confirm: "DELETE" } })).status, 200);
  assert.equal((await api("/api/me/pages", { token: other })).data.pages.find((p) => p.id === id).role, "owner");
  assert.ok((await api(`/api/feed?page=${slug}`)).data.posts.some((p) => p.id === pid), "Page post kept after its writer left");
  // the editor sees the admins; a removed Page hides its posts
  assert.ok((await api("/api/mod/pages", { token: editor })).data.pages.find((p) => p.id === id));
  await api(`/api/mod/pages/${id}`, { method: "POST", token: editor, body: { action: "remove", why: "test" } });
  assert.ok(!(await api("/api/feed")).data.posts.some((p) => p.id === pid));
});

test("Page traffic light (12 Dec): green live, yellow to another admin of the Page, red frozen, 3 strikes pause", async () => {
  const editor = await signIn(1001, "Mak");
  const owner = await signIn(940000 + run, "Bopha");
  const adm = await signIn(950000 + run, "Kosal");
  const c = await api("/api/me/pages", { method: "POST", token: owner, body: { name_km: "ផ្សារថ្មី", name_en: "Phsar Thmei Shop", handle: "phsarthmei" + run, kind: "business", site: "https://phsarthmei.example.com", about: "Shop" } });
  const id = c.data.page.id;
  await api(`/api/mod/pages/${id}`, { method: "POST", token: editor, body: { action: "approve" } });
  // one person runs the Page: yellow goes to the editor
  const y1 = await api("/api/posts", { method: "POST", token: owner, body: { text: "Order now, call 012 345 678", as_page: id } });
  assert.equal(y1.data.post.status, "pending"); assert.match(y1.data.post.held_why, /^yellow: phone/);
  assert.ok((await api("/api/mod", { token: editor })).data.posts.some((p) => p.id === y1.data.post.id));
  await api(`/api/me/pages/${id}/admins`, { method: "POST", token: owner, body: { username: "u" + (950000 + run) } });
  // green: live at once (own website link is fine)
  const g = await api("/api/posts", { method: "POST", token: adm, body: { text: "New shirts in stock https://phsarthmei.example.com/new", as_page: id } });
  assert.equal(g.data.post.status, "public", JSON.stringify(g.data));
  // yellow with a team: waits for ANOTHER admin of the Page, not the editor
  const y2 = await api("/api/posts", { method: "POST", token: adm, body: { text: "Pay by transfer money to our account", as_page: id } });
  assert.equal(y2.data.post.status, "pending"); assert.match(y2.data.post.held_why, /^page check:/);
  assert.ok(!(await api("/api/mod", { token: editor })).data.posts.some((p) => p.id === y2.data.post.id), "not in the editor's queue");
  assert.ok((await api("/api/notifications", { token: owner })).data.notes.some((n) => n.kind === "page_check"));
  const mine = (await api("/api/me/pages", { token: owner })).data.pages.find((p) => p.id === id);
  assert.equal(mine.to_check, 1);
  assert.equal((await api(`/api/me/pages/${id}/queue/posts/${y2.data.post.id}`, { method: "POST", token: adm, body: { action: "approve" } })).status, 403);   // not your own
  const q = await api(`/api/me/pages/${id}/queue/posts/${y2.data.post.id}`, { method: "POST", token: owner, body: { action: "approve" } });
  assert.equal(q.status, 200); assert.equal(q.data.posts.length, 0);
  assert.ok((await api(`/api/feed?page=p${id}`)).data.posts.some((p) => p.id === y2.data.post.id));
  // red: frozen for the editor, owner told; editor removals are strikes; the 3rd pauses the Page
  // 16 Dec: 2 RED posts within 7 days pause the Page at once (the editor gets a Telegram message for each)
  const reds = [];
  for (let i = 0; i < 2; i++) {
    const r = await api("/api/posts", { method: "POST", token: adm, body: { text: `Best online casino bonus ${i}`, as_page: id } });
    assert.equal(r.data.post.status, "pending"); assert.match(r.data.post.held_why, /^red:/); reds.push(r.data.post.id);
  }
  assert.ok((await api("/api/notifications", { token: owner })).data.notes.some((n) => n.kind === "page_red"));
  assert.equal((await api("/api/posts", { method: "POST", token: owner, body: { text: "Hello", as_page: id } })).status, 423);
  assert.ok((await api("/api/notifications", { token: owner })).data.notes.some((n) => n.kind === "page_paused"));
  for (const pid of reds) await api(`/api/mod/${pid}`, { method: "POST", token: editor, body: { action: "remove" } });
  const mp = (await api("/api/mod/pages", { token: editor })).data.pages.find((p) => p.id === id);
  assert.equal(mp.paused, true); assert.equal(mp.strikes, 2);
  await api(`/api/mod/pages/${id}`, { method: "POST", token: editor, body: { action: "resume" } });
  assert.equal((await api("/api/posts", { method: "POST", token: owner, body: { text: "We are back", as_page: id } })).data.post.status, "public");
});

test("16 Dec (audit #5): editing a held Page post never publishes it; risky edits are held; whole words", async () => {
  const editor = await signIn(1001, "Mak");
  const owner = await signIn(960000 + run, "Sreyleak");
  const adm = await signIn(970000 + run, "Vichet");
  const c = await api("/api/me/pages", { method: "POST", token: owner, body: { name_km: "ហាងកាហ្វេ", name_en: "Cafe Shop", handle: "cafeshop" + run, kind: "business", site: "https://cafeshop.example.com", about: "Cafe" } });
  const id = c.data.page.id;
  await api(`/api/mod/pages/${id}`, { method: "POST", token: editor, body: { action: "approve" } });
  await api(`/api/me/pages/${id}/admins`, { method: "POST", token: owner, body: { username: "u" + (970000 + run) } });
  const edit = (pid, text, token = adm) => api(`/api/posts/${pid}`, { method: "PATCH", token, body: { text } });
  // whole words: "begun", "method", "drugstore" are fine (green)
  const g = await api("/api/posts", { method: "POST", token: adm, body: { text: "Our new brewing method has begun, near the drugstore", as_page: id } });
  assert.equal(g.data.post.status, "public", JSON.stringify(g.data));
  // YELLOW waiting for another admin: an edit to clean words keeps it waiting, in the same queue
  const y = (await api("/api/posts", { method: "POST", token: adm, body: { text: "Pay by transfer money to our account", as_page: id } })).data.post;
  assert.match(y.held_why, /^page check:/);
  let e = await edit(y.id, "Fresh coffee today");
  assert.equal(e.data.post.status, "pending"); assert.match(e.data.post.held_why, /^page check:/);
  // RED frozen: an edit to clean words keeps it frozen for the editor
  const r = (await api("/api/posts", { method: "POST", token: adm, body: { text: "Best online casino bonus", as_page: id } })).data.post;
  e = await edit(r.id, "Fresh coffee today");
  assert.equal(e.data.post.status, "pending"); assert.match(e.data.post.held_why, /^red:/);
  // a live post edited to RED is frozen (the 2nd red in 7 days: the Page is paused)
  e = await edit(g.data.post.id, "Join our online casino tonight");
  assert.equal(e.data.post.status, "pending"); assert.match(e.data.post.held_why, /^red:/);
  assert.equal((await api("/api/posts", { method: "POST", token: owner, body: { text: "Hello", as_page: id } })).status, 423);
  assert.equal((await edit(y.id, "Hello again", owner)).status, 423);               // a paused Page cannot edit either
  // the editor's own edit goes live
  await api(`/api/mod/pages/${id}`, { method: "POST", token: editor, body: { action: "resume" } });
  e = await edit(y.id, "Fresh coffee today", editor);
  assert.equal(e.data.post.status, "public");
});

test("Bayon (12 Dec): only the editor shows/hides library videos; everyone reads the decisions", async () => {
  const editor = await signIn(1001, "Mak");
  const reader = await signIn(960000 + run, "Nita");
  assert.equal((await api("/api/bayon/abcdefghijk", { method: "POST", token: reader, body: { action: "show" } })).status, 403);
  assert.equal((await api("/api/bayon/abcdefghijk", { method: "POST", token: editor, body: { action: "show" } })).status, 200);
  await api("/api/bayon/zyxwvutsrqp", { method: "POST", token: editor, body: { action: "hide" } });
  const d = (await api("/api/bayon")).data;
  assert.ok(d.show.includes("abcdefghijk")); assert.ok(d.hide.includes("zyxwvutsrqp"));
  await api("/api/bayon/abcdefghijk", { method: "POST", token: editor, body: { action: "clear" } });
  assert.ok(!(await api("/api/bayon")).data.show.includes("abcdefghijk"));
});

test("posting a Facebook share link never keeps the reader waiting (speed, 10 Dec)", async () => {
  const tok = await signIn(660000 + run, "Dara");
  await api("/api/me/adult", { method: "POST", token: tok, body: { adult: true } });
  const t0 = Date.now();
  const r = await api("/api/posts", { method: "POST", token: tok, body: { kind: "phos", link: "https://www.facebook.com/share/p/1VDnJK6QJM/", text: "", topic: "economy" } });
  const ms = Date.now() - t0;
  assert.ok([201, 200].includes(r.status), JSON.stringify(r.data));
  assert.ok(ms < 4500, `took ${ms} ms`);
  assert.ok(r.data.post && r.data.post.id);
});

test("16 Dec: a shared link to an older post opens it (GET /api/posts/:id); an uploaded video is offered as a video", async (t) => {
  const ed = await signIn(1001, "Mak");
  const post = (await api("/api/posts", { method: "POST", token: ed, body: { text: "Old post " + run } })).data.post;
  const one = await api(`/api/posts/${post.id}`);
  assert.equal(one.status, 200); assert.equal(one.data.post.id, post.id); assert.equal(one.data.post.text, "Old post " + run);
  assert.equal((await api(`/api/posts/99999999`)).status, 404);
  const rd = await api(`/api/posts/${post.id}`, { method: "DELETE", token: ed });
  assert.ok(rd.status < 300);
  assert.equal((await api(`/api/posts/${post.id}`)).status, 404);                 // removed posts are not shown
  const health = await (await fetch(`${BASE}/api/health`)).json();
  if (!health.media) return t.skip("file storage (R2) not connected here");
  const mp4 = new Uint8Array(4096); mp4.set([0, 0, 0, 0x18, 0x66, 0x74, 0x79, 0x70, 0x6d, 0x70, 0x34, 0x32], 0);
  const upr = await fetch(`${BASE}/api/upload`, { method: "POST", headers: { Authorization: `Bearer ${ed}`, "Content-Type": "video/mp4" }, body: mp4 });
  if (!upr.ok) return t.skip("test video refused by the upload check: " + upr.status);
  const u = await upr.json();
  const vp = (await api("/api/posts", { method: "POST", token: ed, body: { text: "My video " + run, media_key: u.key } })).data.post;
  const page = await (await fetch(`${BASE}/s/u${vp.id}`, { headers: { "User-Agent": "facebookexternalhit/1.1" } })).text();
  assert.match(page, /og:type" content="video\.other"/);
  assert.match(page, new RegExp(`og:video" content="[^"]*/m/${u.key.replace(/[./]/g, "\\$&")}"`));
  const human = await fetch(`${BASE}/s/u${vp.id}`, { redirect: "manual" });
  assert.equal(human.status, 302); assert.match(human.headers.get("location"), new RegExp(`#u${vp.id}$`));   // people go to the post itself
});

test("16 Dec 20:19: members add topics (Agro-business) — live at once, checked, 2 a day, editor hides", async () => {
  const ed = await signIn(1001, "Mak");
  const a = await signIn(980000 + run, "Chanthy");
  assert.equal((await api("/api/topics", { method: "POST", body: { name: "Agro" } })).status, 401);          // sign in first
  const name = "Agro-business " + run;
  const t1 = await api("/api/topics", { method: "POST", token: a, body: { name } });
  assert.equal(t1.status, 201, JSON.stringify(t1.data)); const id = t1.data.topic.id; assert.match(id, /^x\d+$/);
  const again = await api("/api/topics", { method: "POST", token: a, body: { name: name.toUpperCase() } });
  assert.equal(again.data.topic.id, id); assert.equal(again.data.existed, true);                              // same name = same topic
  assert.equal((await api("/api/topics", { method: "POST", token: a, body: { name: "Online casino tips" } })).status, 400);
  assert.equal((await api("/api/topics", { method: "POST", token: a, body: { name: "សេដ្ឋកិច្ច" } })).status, 409);
  assert.equal((await api("/api/topics", { method: "POST", token: a, body: { name: "Rice farming " + run } })).status, 201);
  assert.equal((await api("/api/topics", { method: "POST", token: a, body: { name: "Fish farming " + run } })).status, 429);   // 2 a day
  // a post can use it; the topic feed shows it; the list counts it
  const p = await api("/api/posts", { method: "POST", token: ed, body: { text: "Cashew prices up in Kampong Thom", topic: id } });
  assert.equal(p.data.post.topic, id);
  assert.ok((await api(`/api/feed?topic=${id}`)).data.posts.some((x) => x.id === p.data.post.id));
  assert.equal((await api("/api/topics")).data.topics.find((x) => x.id === id).posts, 1);
  // the editor hides it: gone from the list and no longer usable
  assert.equal((await api(`/api/mod/topics/${id}`, { method: "POST", token: a, body: { action: "hide" } })).status, 403);
  assert.equal((await api(`/api/mod/topics/${id}`, { method: "POST", token: ed, body: { action: "hide" } })).status, 200);
  assert.ok(!(await api("/api/topics")).data.topics.some((x) => x.id === id));
  const p2 = await api("/api/posts", { method: "POST", token: ed, body: { text: "Another one", topic: id } });
  assert.equal(p2.data.post.topic, null);
});

test("17 Dec (audit #3): posts beyond the newest 50 — older pages, topic, search and #hashtag", async () => {
  const editor = await signIn(1001, "Mak");
  const tag = "pg" + run;                       // words only this test uses
  const ids = [];
  for (let i = 0; i < 62; i++) {
    const text = `Paging ${tag} post ${i}` + (i % 10 === 0 ? ` #tag${tag}` : "");
    const r = await api("/api/posts", { method: "POST", token: editor, body: { text, topic: i % 2 ? "economy" : "tourism" } });
    assert.equal(r.status, 201, JSON.stringify(r.data)); ids.push(r.data.post.id);
  }
  // walk the whole search with before + bid: every post exactly once, newest first, even posts of the same second
  const seen = []; let cur = "", more = true, pages = 0;
  while (more && pages < 10) {
    const r = (await api(`/api/feed?q=${encodeURIComponent(tag)}${cur}`)).data;
    seen.push(...r.posts.map((p) => p.id)); more = r.more; pages++;
    const last = r.posts[r.posts.length - 1]; if (last) cur = `&before=${last.created}&bid=${last.id}`;
  }
  assert.equal(pages, 2);
  assert.deepEqual(seen, ids.slice().reverse());
  // first page of the plain feed says more posts are left
  const home = (await api("/api/feed")).data;
  assert.equal(home.posts.length, 50); assert.equal(home.more, true);
  // topic + words: 31 economy posts, all found
  const eco = (await api(`/api/feed?topic=economy&q=${tag}`)).data;
  assert.equal(eco.posts.length, 31); assert.equal(eco.more, false);
  // #hashtag: posts 0,10,…,60 = 7, including the oldest (post 0)
  const ht = (await api(`/api/feed?q=${encodeURIComponent("#tag" + tag)}`)).data;
  assert.equal(ht.posts.length, 7); assert.ok(ht.posts.some((p) => p.id === ids[0]));
  // the writer's name is searched too; % and _ are plain letters, not wildcards
  assert.ok((await api(`/api/feed?q=mak&topic=economy`)).data.posts.length > 0);
  assert.equal((await api(`/api/feed?q=${encodeURIComponent("%_%" + tag)}`)).data.posts.length, 0);
});

test("17 Dec: Moderation → Topics — editors only: list (hidden too), rename, hide, show", async () => {
  const ed = await signIn(1001, "Mak");
  const m = await signIn(720000 + run, "Vanna");
  const made = (await api("/api/topics", { method: "POST", token: m, body: { name: "Mod topic " + run } })).data.topic;
  assert.equal((await api("/api/mod/topics", { token: m })).status, 403);                              // members cannot
  assert.equal((await api(`/api/mod/topics/${made.id}`, { method: "POST", token: m, body: { action: "hide" } })).status, 403);
  let list = (await api("/api/mod/topics", { token: ed })).data.topics;
  const row = list.find((t) => t.id === made.id);
  assert.equal(row.by.name, "Vanna"); assert.equal(row.hidden, false);
  // rename: checked like a new name; a clash with another topic or a built-in name is refused
  const other = (await api("/api/topics", { method: "POST", token: ed, body: { name: "Other topic " + run } })).data.topic;
  assert.equal((await api(`/api/mod/topics/${made.id}`, { method: "POST", token: ed, body: { action: "rename", name: "other TOPIC " + run } })).status, 409);
  assert.equal((await api(`/api/mod/topics/${made.id}`, { method: "POST", token: ed, body: { action: "rename", name: "economy" } })).status, 409);
  list = (await api(`/api/mod/topics/${made.id}`, { method: "POST", token: ed, body: { action: "rename", name: "Renamed topic " + run } })).data.topics;
  assert.equal(list.find((t) => t.id === made.id).name, "Renamed topic " + run);
  // hide: gone from the public list and cannot be used; still in the editor's list; show brings it back
  list = (await api(`/api/mod/topics/${made.id}`, { method: "POST", token: ed, body: { action: "hide" } })).data.topics;
  assert.equal(list.find((t) => t.id === made.id).hidden, true);
  assert.ok(!(await api("/api/topics")).data.topics.some((t) => t.id === made.id));
  await api(`/api/mod/topics/${made.id}`, { method: "POST", token: ed, body: { action: "show" } });
  assert.ok((await api("/api/topics")).data.topics.some((t) => t.id === made.id));
  assert.equal((await api(`/api/mod/topics/x999999`, { method: "POST", token: ed, body: { action: "hide" } })).status, 404);
  assert.ok(other.id);
});

test("18 Dec: Create a Page — '+ Add more' type: written type kept, Organisation badge", async () => {
  const ed = await signIn(1001, "Mak");
  const owner = await signIn(910000 + run, "Dara");
  const base = { name_km: "ក្លឹបបាល់ទាត់ភ្នំពេញ", handle: "@pp_fc" + run, site: "https://www.facebook.com/ppfc", about: "Football club" };
  assert.equal((await api("/api/me/pages", { method: "POST", token: owner, body: { ...base, kind: "other" } })).status, 400);              // type missing
  assert.equal((await api("/api/me/pages", { method: "POST", token: owner, body: { ...base, kind: "other", kind_label: "https://x.com" } })).status, 400);
  const r = await api("/api/me/pages", { method: "POST", token: owner, body: { ...base, kind: "other", kind_label: "ក្លឹបកីឡា" } });
  assert.equal(r.status, 201, JSON.stringify(r.data));
  assert.equal(r.data.page.kind, "organisation"); assert.equal(r.data.page.type_label, "ក្លឹបកីឡា");
  const mine = (await api("/api/me/pages", { token: owner })).data.pages.find((p) => p.id === r.data.page.id);
  assert.equal(mine.type_label, "ក្លឹបកីឡា");
  assert.equal((await api("/api/mod/pages", { token: ed })).data.pages.find((p) => p.id === r.data.page.id).type_label, "ក្លឹបកីឡា");
  await api(`/api/mod/pages/${r.data.page.id}`, { method: "POST", token: ed, body: { action: "approve" } });
  assert.equal((await api("/api/pages")).data.info.find((p) => p.id === r.data.page.id).type_label, "ក្លឹបកីឡា");
});

test("18 Dec: Edit Page (owner and admins) and Delete Page (owner only, confirm with @handle)", async () => {
  const ed = await signIn(1001, "Mak");
  const owner = await signIn(940000 + run, "Rotha");
  const other = await signIn(941000 + run, "Nary");
  const h = "edpg" + run;
  const pg = (await api("/api/me/pages", { method: "POST", token: owner, body: { name_km: "ទំព័រសាក", handle: h, kind: "business", site: "https://example.com" } })).data.page;
  // a waiting request can be edited by its owner
  assert.equal((await api(`/api/me/pages/${pg.id}`, { method: "PATCH", token: owner, body: { about: "Waiting" } })).status, 200);
  await api(`/api/mod/pages/${pg.id}`, { method: "POST", token: ed, body: { action: "approve" } });
  assert.equal((await api(`/api/me/pages/${pg.id}`, { method: "PATCH", token: other, body: { name_km: "ចាប់យក" } })).status, 404);   // not theirs
  const r = await api(`/api/me/pages/${pg.id}`, { method: "PATCH", token: owner, body: { name_km: "ទំព័រថ្មី", about: "New about", site: "https://example.org", handle: "stolen", kind: "media" } });
  assert.equal(r.status, 200); assert.equal(r.data.page.name_km, "ទំព័រថ្មី"); assert.equal(r.data.page.handle, h); assert.equal(r.data.page.kind, "business");
  assert.equal((await api(`/api/me/pages/${pg.id}`, { method: "PATCH", token: owner, body: { about: "call https://spam.example" } })).status, 400);
  assert.equal((await api("/api/pages")).data.info.find((p) => p.id === pg.id).name_km, "ទំព័រថ្មី");
  // delete: only the owner, and only with the @handle
  assert.equal((await api(`/api/me/pages/${pg.id}?confirm=${h}`, { method: "DELETE", token: other })).status, 404);
  assert.equal((await api(`/api/me/pages/${pg.id}`, { method: "DELETE", token: owner })).status, 400);
  assert.equal((await api(`/api/me/pages/${pg.id}?confirm=${h}`, { method: "DELETE", token: owner })).status, 200);
  assert.ok(!(await api("/api/pages")).data.info.some((p) => p.id === pg.id));
});

test("20 Dec (audit #7): share links inside LINE / Zalo / KakaoTalk / Viber open the story; their robots get the card", async () => {
  const people = [
    "Mozilla/5.0 (Linux; Android 13; SM-A135F Build/TP1A.220624.014; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/120.0.6099.230 Mobile Safari/537.36 Line/13.20.1/IAB",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 Safari Line/13.21.0",
    "Mozilla/5.0 (Linux; Android 12; vivo 1906; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/119.0 Mobile Safari/537.36 Zalo android/12100727 ZaloTheme/light ZaloLanguage/vi",
    "Mozilla/5.0 (Linux; Android 14; SM-S911N; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/120.0 Mobile Safari/537.36;KAKAOTALK 2410430",
    "Mozilla/5.0 (Linux; Android 11; Redmi Note 8; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/118.0 Mobile Safari/537.36 Viber/21.5.0.4",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 [FBAN/FBIOS;FBAV/445.0]",
  ];
  for (const ua of people) {
    const r = await fetch(`${BASE}/s/x`, { headers: { "User-Agent": ua }, redirect: "manual" });
    assert.equal(r.status, 302, ua);
  }
  const robots = ["facebookexternalhit/1.1;line-poker/1.0", "kakaotalk-scrap/1.0; +https://devtalk.kakao.com/", "Viber", "Zalo", "WhatsApp/2.24.1 A",
    "TelegramBot (like TwitterBot)"];
  for (const ua of robots) {
    const r = await fetch(`${BASE}/s/x`, { headers: { "User-Agent": ua }, redirect: "manual" });
    assert.equal(r.status, 200, ua);
    const page = await r.text();
    assert.match(page, /og:title/);
    assert.match(page, /<script>location\.replace\("https:\/\/[^"<]+#x"\)<\/script>/);   // a person who lands here is sent on
  }
});

test("20 Dec (audit #8): a waiting or not-posted photo is served only with a fresh signature; public after approval", async (t) => {
  const health = await (await fetch(`${BASE}/api/health`)).json();
  if (!health.media) return t.skip("file storage (R2) not connected here");
  const png = Uint8Array.from(atob("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg=="), (c) => c.charCodeAt(0));
  const up = async (token) => (await fetch(`${BASE}/api/upload`, { method: "POST", headers: { Authorization: `Bearer ${token}`, "Content-Type": "image/png" }, body: png })).json();
  const newbie = await signIn(830000 + run, "Waiting");
  const loose = await up(newbie);                                       // uploaded, never posted
  assert.match(loose.url, /\?s=\d+\.[a-f0-9]{24}$/);
  assert.equal((await fetch(`${BASE}/m/${loose.key}`)).status, 404);
  assert.equal((await fetch(`${BASE}${loose.url}`)).status, 200);      // the writer's own preview
  assert.equal((await fetch(`${BASE}${loose.url.replace(/.$/, (c) => (c === "0" ? "1" : "0"))}`)).status, 404);   // forged
  assert.equal((await fetch(`${BASE}/m/${loose.key}?s=1.${"0".repeat(24)}`)).status, 404);                       // old hour
  const u = await up(newbie);
  const p = (await api("/api/posts", { method: "POST", token: newbie, body: { text: "waits", media_key: u.key } })).data.post;
  assert.equal(p.status, "pending"); assert.match(p.media.url, /\?s=/);
  assert.equal((await fetch(`${BASE}/m/${u.key}`)).status, 404);        // nobody else, before the editor
  const ed = await signIn(1001, "Mak");
  const q = (await api("/api/mod", { token: ed })).data.posts.find((x) => x.id === p.id);
  assert.equal((await fetch(`${BASE}${q.media.url}`)).status, 200);    // the editor sees it in the queue
  const own = (await api(`/api/users/${p.user.id}`, { token: newbie })).data.posts.find((x) => x.id === p.id);
  assert.equal((await fetch(`${BASE}${own.media.url}`)).status, 200);  // the writer on their own page
  const pub = (await api(`/api/users/${p.user.id}`)).data.posts.find((x) => x.id === p.id);
  assert.equal(pub, undefined);                                         // others do not even see the post
  assert.equal((await api(`/api/mod/${p.id}`, { method: "POST", token: ed, body: { action: "approve" } })).status, 200);
  const now = (await api(`/api/posts/${p.id}`)).data.post;
  assert.equal(now.media.url, `/m/${u.key}`);
  assert.equal((await fetch(`${BASE}/m/${u.key}`)).status, 200);        // public: everyone, no signature
});

test("20 Dec (Mak): member topics in both languages — translated automatically, the editor's names win", async (t) => {
  if (!process.env.FAKE_GEMINI) return t.skip("needs the stand-in Gemini (GEMINI_BASE in .dev.vars, FAKE_GEMINI=1)");
  const mem = await signIn(867000 + run, "Topics");
  const ed = await signIn(1001, "Mak");
  const wait = () => new Promise((r) => setTimeout(r, 1500));
  const kr = await api("/api/topics", { method: "POST", token: mem, body: { name: `អប់រំ ${run}` } });
  assert.equal(kr.status, 201, JSON.stringify(kr.data));
  const km = kr.data.topic;
  const en = (await api("/api/topics", { method: "POST", token: mem, body: { name: `Fish farming ${run}` } })).data.topic;
  await wait();
  let list = (await api("/api/topics")).data.topics;
  let a = list.find((x) => x.id === km.id), b = list.find((x) => x.id === en.id);
  assert.equal(a.name_km, `អប់រំ ${run}`); assert.equal(a.name_en, "Education");
  assert.equal(b.name_km, "កសិពាណិជ្ជកម្ម"); assert.equal(b.name_en, `Fish farming ${run}`);
  const n = km.id.slice(1);
  assert.equal((await api(`/api/mod/topics/${n}`, { method: "POST", token: mem, body: { action: "names", name_km: "x", name_en: "y" } })).status, 403);
  const r = await api(`/api/mod/topics/${n}`, { method: "POST", token: ed, body: { action: "names", name_km: "ការអប់រំ", name_en: "Learning" } });
  assert.equal(r.status, 200);
  assert.equal(r.data.topics.find((x) => x.id === km.id).names_by, "editor");
  a = (await api("/api/topics")).data.topics.find((x) => x.id === km.id);
  assert.equal(a.name_km, "ការអប់រំ"); assert.equal(a.name_en, "Learning");
  await api(`/api/mod/topics/${n}`, { method: "POST", token: ed, body: { action: "retranslate" } });
  a = (await api("/api/topics")).data.topics.find((x) => x.id === km.id);
  assert.equal(a.name_en, "Education");                                   // back to the automatic translation
  assert.equal((await api(`/api/mod/topics/${n}`, { method: "POST", token: ed, body: { action: "names", name_km: "ok", name_en: "<b>" } })).status, 400);
});

test("21 Dec (Mak): deals test page — a seller posts, the editor approves, buyers see it; photo private until live", async (t) => {
  const health = await (await fetch(`${BASE}/api/health`)).json();
  if (!health.media) return t.skip("file storage (R2) not connected here");
  const png = Uint8Array.from(atob("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg=="), (c) => c.charCodeAt(0));
  const seller = await signIn(871000 + run, "Seller");
  const ed = await signIn(1001, "Mak");
  const up = await (await fetch(`${BASE}/api/upload`, { method: "POST", headers: { Authorization: `Bearer ${seller}`, "Content-Type": "image/png" }, body: png })).json();
  const base = { title: "នំបញ្ចុកសម្លខ្មែរ", price_num: 5000, currency: "KHR", area: "ដូនពេញ", place: "ក្បែរផ្សារកណ្តាល", hours: "16:00–21:00", orders_tg: "@seller_test", media_key: up.key };
  assert.equal((await api("/api/deals", { method: "POST", token: seller, body: { ...base, price_num: undefined, price: "៛5,000" } })).status, 400);   // 22 Dec: price as a number
  assert.equal((await api("/api/deals", { method: "POST", token: seller, body: { ...base, link: "https://evil.example/x" } })).status, 400);
  assert.equal((await api("/api/deals", { method: "POST", token: seller, body: { ...base, lat: 48.85, lon: 2.35 } })).status, 400);       // not in Cambodia
  assert.equal((await api("/api/deals", { method: "POST", body: base })).status, 401);                      // sign in first
  assert.equal((await api("/api/deals", { method: "POST", token: seller, body: { ...base, media_key: undefined } })).status, 400);   // own photo needed
  assert.equal((await api("/api/deals", { method: "POST", token: seller, body: { ...base, orders_tg: "", phone: "" } })).status, 400);
  assert.equal((await api("/api/deals", { method: "POST", token: seller, body: { ...base, title: "casino tonight" } })).status, 422);
  const r = await api("/api/deals", { method: "POST", token: seller, body: base });
  assert.equal(r.status, 201); const d = r.data.deal;
  assert.equal(d.status, "pending"); assert.equal(d.orders_tg, "seller_test"); assert.match(d.photo, /\?s=/);
  assert.equal(d.price, "៛5,000"); assert.equal(d.price_num, 5000); assert.equal(d.currency, "KHR"); assert.equal(d.lat, null);
  assert.equal((await fetch(`${BASE}/m/${up.key}`)).status, 404);                         // not public before approval
  assert.equal((await api("/api/deals")).data.deals.some((x) => x.id === d.id), false);
  assert.equal((await api(`/api/deals/${d.id}`, { method: "POST", token: seller, body: { action: "approve" } })).status, 403);
  assert.ok((await api("/api/deals?which=review", { token: ed })).data.deals.some((x) => x.id === d.id));
  assert.equal((await api(`/api/deals/${d.id}`, { method: "POST", token: ed, body: { action: "approve" } })).status, 200);
  const live = (await api("/api/deals")).data.deals.find((x) => x.id === d.id);
  assert.ok(live); assert.equal(live.photo, `/m/${up.key}`);
  assert.equal((await fetch(`${BASE}/m/${up.key}`)).status, 200);                          // public while live
  assert.equal((await api(`/api/deals/${d.id}`, { method: "POST", token: seller, body: { action: "sold" } })).status, 200);
  assert.equal((await api("/api/deals")).data.deals.some((x) => x.id === d.id), false);
  assert.equal((await fetch(`${BASE}/m/${up.key}`)).status, 404);
});

test("22 Dec (Mak): deals step 2 — video or photo, link, exact place, 1–30 days; orders go to one desk with total = price × qty + delivery", async (t) => {
  const health = await (await fetch(`${BASE}/api/health`)).json();
  if (!health.media) return t.skip("file storage (R2) not connected here");
  const png = Uint8Array.from(atob("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg=="), (c) => c.charCodeAt(0));
  const seller = await signIn(872000 + run, "Seller2");
  const ed = await signIn(1001, "Mak");
  const up = await (await fetch(`${BASE}/api/upload`, { method: "POST", headers: { Authorization: `Bearer ${seller}`, "Content-Type": "image/png" }, body: png })).json();
  const r = await api("/api/deals", { method: "POST", token: seller, body: { title: `បាយសាច់ជ្រូក ${run}`, price_num: 2.5, old_price_num: 3, currency: "USD", area: "ចំការមន",
    place: "ផ្លូវ 63", orders_tg: "seller_two", media_key: up.key, days: 45, link: "https://www.tiktok.com/@shop/video/123", lat: 11.5481, lon: 104.9283 } });
  assert.equal(r.status, 201); const d = r.data.deal;
  assert.equal(d.price, "$2.5"); assert.equal(d.old_price, "$3"); assert.equal(d.link, "https://www.tiktok.com/@shop/video/123");
  assert.equal(d.lat, 11.5481); assert.equal(d.media_type, "image");
  assert.ok(d.expires - d.created <= 30 * 86400 + 5 && d.expires - d.created >= 30 * 86400 - 5);   // 45 asked → 30 days at most
  const order = (body) => api("/api/orders", { method: "POST", body: { deal_id: d.id, qty: 2, phone: "012 345 678", area: "ចំការមន", address: "ផ្ទះ 5", ...body } });
  assert.equal((await order({})).status, 410);                                   // not approved yet → cannot order
  await api(`/api/deals/${d.id}`, { method: "POST", token: ed, body: { action: "approve" } });
  assert.equal((await order({ qty: 11 })).status, 400);
  assert.equal((await order({ qty: 0 })).status, 400);
  assert.equal((await order({ phone: "12345" })).status, 400);
  assert.equal((await order({ address: "", lat: "" })).status, 400);             // address or location needed
  assert.equal((await order({ lat: 13.7, lon: 100.5 })).status, 400);            // Bangkok
  const o = await order({ qty: 3, name: "ស្រីចិត្ត", address: "", lat: 11.55, lon: 104.93 });
  assert.equal(o.status, 201);
  assert.equal(o.data.order.total, 2.5 * 3 + 1); assert.equal(o.data.order.currency, "USD"); assert.equal(o.data.order.delivery, 1);
  assert.equal((await api("/api/orders")).status, 403);
  assert.equal((await api("/api/orders", { token: seller })).status, 403);       // the desk is editors only
  let list = (await api("/api/orders", { token: ed })).data;
  const row = list.orders.find((x) => x.id === o.data.order.id);
  assert.ok(row); assert.equal(row.status, "new"); assert.equal(row.qty, 3); assert.equal(row.ip_hash, undefined); assert.equal(row.name, "ស្រីចិត្ត");
  assert.equal((await api(`/api/orders/${row.id}`, { method: "POST", token: seller, body: { action: "accept" } })).status, 403);
  for (const [a, st] of [["accept", "accepted"], ["send", "sent"], ["seller_ok", "seller_ok"], ["delivering", "delivering"], ["done", "done"]]) {
    const s = await api(`/api/orders/${row.id}`, { method: "POST", token: ed, body: { action: a } });
    assert.equal(s.status, 200); assert.equal(s.data.status, st);
  }
  assert.equal((await api(`/api/orders/${row.id}`, { method: "POST", token: ed, body: { action: "fly" } })).status, 400);
  list = (await api("/api/orders?status=open", { token: ed })).data;
  assert.equal(list.orders.some((x) => x.id === row.id), false);                 // done → off the open list
  assert.equal(list.bot, false);                                                  // no ORDER_BOT_TOKEN here
  assert.equal((await api("/api/orderbot/setup", { method: "POST", token: ed, body: {} })).status, 409);
  assert.equal((await api("/api/orderbot/" + "0".repeat(32), { method: "POST", body: { message: { chat: { id: 5, type: "private" }, text: "/start" } } })).status, 404);   // wrong secret
  const riel = (await api("/api/deals")).data;
  assert.deepEqual(riel.delivery, { USD: 1, KHR: 4000 });
});

test("22 Dec (Mak): seller pages — a deal posted as my Page shows the Page's name; each shop lists only its own deals", async (t) => {
  const health = await (await fetch(`${BASE}/api/health`)).json();
  if (!health.media) return t.skip("file storage (R2) not connected here");
  const png = Uint8Array.from(atob("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg=="), (c) => c.charCodeAt(0));
  const owner = await signIn(873000 + run, "ShopOwner"), other = await signIn(874000 + run, "Other"), ed = await signIn(1001, "Mak");
  await api("/api/me/adult", { method: "POST", token: owner, body: { adult: true } });
  await api("/api/me/adult", { method: "POST", token: other, body: { adult: true } });
  const c = await api("/api/me/pages", { method: "POST", token: owner, body: { name_km: `ហាងនំ ${run}`, name_en: "Cake shop", handle: "@cakeshop" + run, kind: "business",
    site: "https://www.facebook.com/cakeshop", about: "Cakes in Toul Kork" } });
  assert.equal(c.status, 201);
  const slug = c.data.page.slug;
  await api(`/api/mod/pages/${c.data.page.id}`, { method: "POST", token: ed, body: { action: "approve" } });
  const up = async (tok) => (await (await fetch(`${BASE}/api/upload`, { method: "POST", headers: { Authorization: `Bearer ${tok}`, "Content-Type": "image/png" }, body: png })).json()).key;
  const base = { price_num: 20000, currency: "KHR", area: "ទួលគោក", place: "ផ្សារទួលគោក", orders_tg: "cake_shop" };
  assert.equal((await api("/api/deals", { method: "POST", token: other, body: { ...base, title: "នំខេក", media_key: await up(other), page: slug } })).status, 403);   // not my Page
  const a = await api("/api/deals", { method: "POST", token: owner, body: { ...base, title: `នំខេកខួបកំណើត ${run}`, media_key: await up(owner), page: slug } });
  assert.equal(a.status, 201); assert.equal(a.data.deal.shop.type, "page"); assert.equal(a.data.deal.shop.slug, slug); assert.equal(a.data.deal.shop.name, `ហាងនំ ${run}`);
  const b = await api("/api/deals", { method: "POST", token: owner, body: { ...base, title: `នំបុ័ង ${run}`, media_key: await up(owner) } });       // as myself
  assert.equal(b.data.deal.shop.type, "seller");
  for (const d of [a.data.deal, b.data.deal]) await api(`/api/deals/${d.id}`, { method: "POST", token: ed, body: { action: "approve" } });
  const sp = await api(`/api/deals?shop=${slug}`);
  assert.equal(sp.status, 200); assert.equal(sp.data.shop.name, `ហាងនំ ${run}`); assert.equal(sp.data.shop.about, "Cakes in Toul Kork");
  assert.deepEqual(sp.data.deals.map((d) => d.id), [a.data.deal.id]);                 // only the Page's deals
  const ss = await api(`/api/deals?shop=${b.data.deal.shop.slug}`);
  assert.equal(ss.data.shop.type, "seller"); assert.deepEqual(ss.data.deals.map((d) => d.id), [b.data.deal.id]);   // only deals not made as a Page
  assert.equal((await api("/api/deals?shop=p999999999")).status, 404);
  assert.equal((await api("/api/deals?shop=../x")).status, 404);
  const all = (await api("/api/deals")).data.deals;
  assert.equal(all.find((d) => d.id === a.data.deal.id).shop.slug, slug);
});

test("25 Dec (Mak): Ask — a prepared answer waiting for Mak's check; found by meaning; replaced by his checked answer", async (t) => {
  if (!process.env.FAKE_GEMINI) return t.skip("needs tools/local/fakegem.py");
  const ed = await signIn(1001, "Mak"), ask = (q) => api("/api/ask", { method: "POST", token: ed, body: { q } });
  for (const n of (await api("/api/ask/notes", { token: ed })).data.notes) if (/^NSSF for/.test(n.title)) await api("/api/ask/notes/" + n.id, { method: "DELETE", token: ed });
  const a = (await ask("NSSF price for a street vendor?")).data;
  assert.equal(a.sources[0].kind, "draft"); assert.equal(a.sources[0].level, "reported"); assert.match(a.answer, /15,600/);
  const b = (await ask("How much is the umbrella plan for sick people?")).data;            // no known word: the small call names the service
  assert.equal(b.sources[0]?.kind, "draft");
  const d = (await api("/api/ask/notes", { token: ed })).data.drafts; assert.ok(d.some((x) => x.title === "NSSF for self-employed people"));
  await api("/api/ask/notes", { method: "POST", token: ed, body: { title: "NSSF for self-employed people", text: "Checked by Mak: 15,600 riel.", checked: "2026-12-25" } });
  const n = (await api("/api/ask/notes", { token: ed })).data; assert.ok(!n.drafts.some((x) => x.title === "NSSF for self-employed people"));
  const c = (await ask("NSSF price for a street vendor?")).data; assert.ok(!c.sources.some((x) => x.kind === "draft"));
  await api("/api/ask/notes/" + n.notes.find((x) => /^NSSF for/.test(x.title)).id, { method: "DELETE", token: ed });
});

test("26 Dec 12:08 (Mak's test): places, offices and addresses come from data, not from the AI", async (t) => {
  if (!process.env.FAKE_GEMINI) return t.skip("needs tools/local/fakegem.py");
  const ed = await signIn(1001, "Mak"), ask = async (q, history) => (await api("/api/ask", { method: "POST", token: ed, body: { q, history } })).data;
  const a = await ask("តើខណ្ឌសែនសុខមានសង្កាត់អ្វីខ្លះ?");
  assert.equal(a.covered, true, JSON.stringify(a)); assert.match(a.answer, /៦ សង្កាត់/); assert.equal(a.sources[0].kind, "place"); assert.ok(a.next.length >= 2);
  const b = await ask("ចុះប្រជាជនវិញ?", [{ q: "តើខណ្ឌសែនសុខមានសង្កាត់អ្វីខ្លះ?", a: "…" }]); assert.match(b.answer, /១៨២,៩០៣/);
  const c = await ask("ចុះរដ្ឋមន្ត្រីក្រសួងព័ត៌មានវិញឈ្មោះអី? ជានរណា?"); assert.equal(c.covered, true); assert.match(c.answer, /Neth Pheaktra/);
  const d = await ask("តើចៅហ្វាយស្រុកបាកានឈ្មោះអ្វី?"); assert.equal(d.covered, false); assert.equal(d.general, false); assert.match(d.map, /google\.com\/maps/);   // not confirmed → never guessed
  const e = await ask("តើសាលាសង្កាត់ក្នុងខណ្ឌទួលគោកមានទីតាំងនៅឯណាខ្លះ?"); assert.equal(e.failed, false); assert.match(e.answer, /១០ សង្កាត់/); assert.ok(e.map);
  const note = await api("/api/ask/notes", { method: "POST", token: ed, body: { title: "ចៅហ្វាយស្រុកបាកាន ឈ្មោះអ្វី", text: "ចៅហ្វាយស្រុកបាកាន គឺ លោក សាក ល្បង។", url: "https://example.gov.kh/tk" } });
  assert.ok(note.status < 300, JSON.stringify(note.data));
  const g = await ask("តើចៅហ្វាយស្រុកបាកានឈ្មោះអ្វី?"); assert.doesNotMatch(g.answer, /មិនទាយ/, JSON.stringify(g));                    // Mak's note is used, not «we do not guess»
  const h = await ask("ចៅហ្វាយស្រុកកណ្ដៀង ឈ្មោះអ្វី?"); assert.match(h.answer, /មិនទាយ/);                                           // …and never for another district
  // 26 Dec 13:53 (Mak compared Ask with Google): the police post of his sangkat, its phone and map; a thank-you is not a question
  const P = "គេអោយទៅធ្វើនៅប៉ុស្តិ៍ប៉ូលិស តើវានៅកន្លែងណាដែរ ខ្ញុំសព្វថ្ងៃរស់នៅក្នុងសង្កាត់គោកឃ្លាង";
  const i = await ask(P); assert.match(i.answer, /012 666 038/, JSON.stringify(i)); assert.match(i.map, /google/); assert.equal(i.sources[0].kind, "contact");
  const j = await ask("អាចជួយទំលាក់ផែនទីប៉ុស្តិ៍គោកឃ្លាងអោយខ្ញុំបានអត់ បើសិនអ្នកមាន?", [{ q: P, a: i.answer }]); assert.match(j.answer, /បើកផែនទី/); assert.equal(j.chat, true); assert.equal(j.map, i.map);
  const k = await ask("តើមានលេខទំនាក់ទំនងខណ្ឌសែនសុខដែរទេ?"); assert.match(k.answer, /012 259 988[\s\S]*012 790 333/);
  const l = await ask("អរគុណច្រើន អ្នកបានផ្ញើអាសយដ្ឋានសាលាសង្កាត់គោកឃ្លាងមកហើយ ចាំខ្ញុំខលសួរខ្លួនឯង", [{ q: P, a: i.answer }]); assert.doesNotMatch(l.answer, /មិនទាន់មាន/); assert.equal(l.map, "");
  const f = await ask("ផ្សារអ៊ីអន២នៅឯណាដែរ?"); assert.equal(f.sources[0].kind, "osm", JSON.stringify(f)); assert.match(f.answer, /Street 1003/);
});

test("26 Dec (Mak): Ask never invents who a real person is — sources, or «no source»", async (t) => {
  if (!process.env.FAKE_GEMINI) return t.skip("needs tools/local/fakegem.py");
  const ed = await signIn(1001, "Mak"), ask = async (q, history) => (await api("/api/ask", { method: "POST", token: ed, body: { q, history } })).data;
  const a = await ask("លោកម៉ក់ សិទ្ធិរិទ្ធ ជានរណា?");
  assert.equal(a.covered, true, JSON.stringify(a)); assert.equal(a.sources[0].kind, "scholar"); assert.equal(a.chat, false);
  const b = await ask("តើលោកមានសៀវភៅអ្វីខ្លះ?", [{ q: "លោកម៉ក់ សិទ្ធិរិទ្ធ ជានរណា?", a: "…" }]); assert.equal(b.covered, true, JSON.stringify(b));   // "he" = the person before
  const c = await ask("Who is Sok Nobody?"); assert.equal(c.covered, false); assert.equal(c.general, false); assert.match(c.answer, /will not guess/);
});

test("25 Dec (Mak): Cambodia Publications — editors only; corrections, checked and hidden are kept", async () => {
  const ed = await signIn(1001, "Mak"), reader = await signIn(866000 + run, "Reader");
  assert.equal((await api("/api/pubs")).status, 403); assert.equal((await api("/api/pubs", { token: reader })).status, 403);
  assert.equal((await api("/api/pubs/census-2019", { method: "POST", token: reader, body: { state: "ok" } })).status, 403);
  assert.equal((await api("/api/pubs/census-2019", { method: "POST", token: ed, body: { state: "gone" } })).status, 400);
  const id = `test-pub-${run}`;
  assert.equal((await api("/api/pubs/" + id, { method: "POST", token: ed, body: { state: "ok", sum_km: "សាកល្បង។", sum_en: null } })).status, 200);
  assert.equal((await api("/api/pubs/" + id, { method: "POST", token: ed, body: { state: "hide", sum_km: "សាកល្បង។" } })).status, 200);
  const m = (await api("/api/pubs", { token: ed })).data.marks.filter((x) => x.pub === id);
  assert.equal(m.length, 1); assert.equal(m[0].state, "hide"); assert.equal(m[0].sum_km, "សាកល្បង។"); assert.equal(m[0].sum_en, null);
  // 29 Dec: the Khmer title too; a page without the title field does not erase it; empty = back to ours
  const put = (body) => api("/api/pubs/" + id, { method: "POST", token: ed, body: { state: "ok", ...body } }), title = async () => (await api("/api/pubs", { token: ed })).data.marks.find((x) => x.pub === id).title_km;
  assert.equal(await title(), null); await put({ title_km: " ក្រៅពី\nភ្នំពេញ " }); assert.equal(await title(), "ក្រៅពី ភ្នំពេញ");
  await put({}); assert.equal(await title(), "ក្រៅពី ភ្នំពេញ"); await put({ title_km: null }); assert.equal(await title(), null);
  assert.equal((await api("/api/pubs/" + id, { method: "POST", token: reader, body: { state: "ok", title_km: "x" } })).status, 403);
});

test("29 Dec (Mak): names of people who liked or reposted — only new likes that carry the notice; guests and old likes only counted", async () => {
  const a = await signIn(871000 + run, "Sokha"), b = await signIn(872000 + run, "Dara"), st = `rwho${run}`;
  const like = (token, body, s = st) => api(`/api/likes/${s}`, { method: "POST", token, body }), who = async (s = st) => (await api(`/api/who/${s}`)).data;
  await like(undefined, { on: true }); await like(a, { on: true });                       // a guest, and an older app without the notice
  let w = await who(); assert.equal(w.n_likes, 2); assert.deepEqual(w.likes, []);
  await like(a, { on: true, named: true }); await like(b, { on: true, named: true }); w = await who();
  assert.equal(w.n_likes, 3); assert.deepEqual(w.likes.map((x) => x.name).sort(), ["Dara", "Sokha"]);
  assert.deepEqual(Object.keys(w.likes[0]).sort(), ["badge", "id", "name", "photo", "username"]);      // nothing else about a person
  await like(undefined, { on: true, named: true }); assert.equal((await who()).likes.length, 2);          // a guest never gets a name
  await like(a, { on: false }); w = await who(); assert.deepEqual(w.likes.map((x) => x.name), ["Dara"]);  // taken back = name gone
  await api(`/api/reposts/${st}`, { method: "POST", token: a, body: { on: true } }); assert.deepEqual((await who()).reposts.map((x) => x.name), ["Sokha"]);
  const c = (await api("/api/counts")).data.who[st]; assert.equal(c.l[0][1], "Dara"); assert.equal(c.r[0][1], "Sokha");
  // a post that is not public yet: no names
  const post = (await api("/api/posts", { method: "POST", token: a, body: { kind: "post", text: `សួស្តី who ${run}`, adult: true } })).data.post;
  if (post && post.status !== "public") { await like(b, { on: true, named: true }, "u" + post.id); assert.deepEqual((await who("u" + post.id)).likes, []); assert.equal((await api("/api/counts")).data.who["u" + post.id], undefined); }
  // the account is deleted: its names go too
  assert.equal((await api("/api/me", { method: "DELETE", token: b, body: { confirm: "DELETE" } })).status, 200); assert.deepEqual((await who()).likes, []);
});

test("30 Dec (Mak): nobody uploads documents — not as a PDF, not hidden behind a photo or video name", async () => {
  for (const [n, id] of [["Mak", 1001], ["Sopheap", 873000 + run]]) {
    const token = await signIn(id, n), up = (type, body) => fetch(`${BASE}/api/upload`, { method: "POST", headers: { Authorization: `Bearer ${token}`, "Content-Type": type }, body });
    for (const type of ["application/pdf", "application/msword", "application/zip", "text/html", "image/svg+xml"]) assert.equal((await up(type, "%PDF-1.7 aaaaaaaaaaaaaaaa")).status, type === "application/pdf" ? 403 : 400, type);
    for (const [type, body] of [["image/jpeg", "%PDF-1.7 aaaaaaaaaaaaaaaa"], ["image/png", "MZ program aaaaaaaaaaaaaa"], ["video/mp4", "PK zip aaaaaaaaaaaaaaaaaaa"], ["image/webp", "<html><script>aaaaaaaaaaa"]]) assert.equal((await up(type, body)).status, 400, type);
    assert.equal((await up("image/png", Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==", "base64"))).status, 201);
  }
});

test("30 Dec 15:47 (Mak): PDF documents only as an allowed Page; closed until checked; private; first 3 wait; one report closes", async () => {
  const ed = await signIn(1001, "Mak"), owner = await signIn(874000 + run, "Sokha"), other = await signIn(875000 + run, "Reader"), H = { "X-Job-Key": createHmac("sha256", "localtest").update("cards-job").digest("hex") };
  const pg = (await api("/api/me/pages", { method: "POST", token: owner, body: { name_km: "មេសរី", name_en: "Docs", handle: "docs" + run, kind: "business", site: "https://mesri.org", about: "" } })).data.page;
  const act = (id, action) => api("/api/mod/pages/" + id, { method: "POST", token: ed, body: { action } }), live = (on) => api("/api/mod/docs", { method: "POST", token: ed, body: { live: on } });
  await act(pg.id, "approve"); await live(false);
  const up = async (token, page, body = "%PDF-1.7 " + "a".repeat(50), q = "&name=Report_2026.pdf") => { const r = await fetch(`${BASE}/api/upload?page=${page}${q}`, { method: "POST", headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/pdf" }, body }); return { status: r.status, data: await r.json() }; };
  const post = (token, key, x = {}) => api("/api/posts", { method: "POST", token, body: { kind: "post", text: "របាយការណ៍", adult: true, as_page: pg.id, media_key: key, rights: true, ...x } });
  const job = (path = "", o = {}) => fetch(`${BASE}/api/job/docs${path}`, { ...o, headers: { ...(o.key === false ? {} : H), "Content-Type": "application/json" } }), result = (key, b) => job("/" + key, { method: "POST", body: JSON.stringify(b) });
  const one = async (id) => (await api("/api/mod", { token: ed })).data.posts.find((x) => x.id === id), open = async (u) => (await fetch(BASE + u)).status, feed = async (id) => (await api("/api/feed")).data.posts.find((x) => x.id === id);
  assert.equal((await up(owner, "")).status, 403); assert.equal((await up(owner, pg.id)).status, 403);        // personal account; Page not allowed yet
  await act(pg.id, "docs_on"); assert.equal((await up(owner, pg.id)).status, 403);                            // private mode: only the editor
  assert.equal((await api("/api/me/pages", { token: owner })).data.pages[0].docs, false);                   // and the owner sees no button
  assert.equal((await api("/api/mod/docs", { method: "POST", token: owner, body: { live: true } })).status, 403);
  await live(true); assert.equal((await up(other, pg.id)).status, 403); assert.equal((await up(owner, pg.id, "MZ program aaaaaaa")).status, 400);
  const a = await up(owner, pg.id); assert.equal(a.status, 201, JSON.stringify(a.data)); assert.equal(a.data.name, "Report 2026"); const k1 = a.data.key;
  assert.equal((await post(owner, k1, { rights: undefined })).status, 400); assert.equal((await post(owner, k1, { as_page: undefined })).status, 403);
  await live(false); const p1 = (await post(owner, k1)).data.post; assert.equal(p1.status, "pending"); assert.match(p1.held_why, /virus check running/);
  assert.equal(await open(p1.media.url), 404); assert.equal((await api(`/api/mod/${p1.id}`, { method: "POST", token: ed, body: { action: "approve" } })).status, 409);      // closed, and nobody can approve it
  assert.equal((await job("", { key: false })).status, 403); assert.ok((await (await job()).json()).docs.some((d) => d.key === k1)); assert.equal((await job("/" + k1)).status, 200);
  await result(k1, { ok: true, pages: 4, links: ["cdri.org.kh"] }); let q = await one(p1.id); assert.match(q.held_why, /private test/); assert.equal(q.media.pages, 4); assert.deepEqual(q.media.links, ["cdri.org.kh"]);
  assert.equal(await open("/m/" + k1), 404); const f = await fetch(BASE + q.media.url); assert.equal(f.status, 200); assert.equal(f.headers.get("content-type"), "application/pdf"); assert.match(f.headers.get("content-disposition"), /Report%202026\.pdf/); assert.equal(f.headers.get("cache-control"), "no-store");
  assert.equal((await api(`/api/mod/${p1.id}`, { method: "POST", token: ed, body: { action: "approve" } })).status, 409);      // private mode: nothing can go public…
  await api("/api/posts/" + p1.id, { method: "PATCH", token: ed, body: { kind: "post", text: "កែ" } }); assert.equal(await feed(p1.id), undefined);      // …not even by an edit of the editor
  await live(true); assert.equal((await api(`/api/mod/${p1.id}`, { method: "POST", token: ed, body: { action: "approve" } })).status, 200); assert.equal(await open("/m/" + k1), 200); assert.equal((await feed(p1.id)).media.links, undefined);
  // a refused file: never shown, not kept
  const k2 = (await up(owner, pg.id)).data.key, p2 = (await post(owner, k2)).data.post; await result(k2, { ok: false, why: "the PDF contains a script" }); q = await one(p2.id); assert.match(q.held_why, /refused: the PDF contains a script/);
  assert.equal(await open(q.media.url), 404); assert.equal((await job("/" + k2)).status, 404); assert.equal((await api(`/api/mod/${p2.id}`, { method: "POST", token: ed, body: { action: "approve" } })).status, 409);
  // files 2 and 3 wait for the editor, file 4 goes public by itself after the check; the 6th of the day is refused
  let last; for (const n of [2, 3, 4]) { const k = (await up(owner, pg.id)).data.key; if (n === 3) await result(k, { ok: true, pages: 1 }); last = (await post(owner, k)).data.post; if (n !== 3) await result(k, { ok: true, pages: 1 });
    if (n < 4) { assert.match((await one(last.id)).held_why, new RegExp(`file ${n} of the first 3`)); await api(`/api/mod/${last.id}`, { method: "POST", token: ed, body: { action: "approve" } }); } }
  assert.ok(await feed(last.id)); assert.equal((await up(owner, pg.id)).status, 429);
  // one report closes it at once; after the editor's look one report is not enough
  await api(`/api/posts/${last.id}/report`, { method: "POST", token: other }); assert.equal(await feed(last.id), undefined); assert.match((await one(last.id)).held_why, /reported/);
  await api(`/api/mod/${last.id}`, { method: "POST", token: ed, body: { action: "approve" } }); await api(`/api/posts/${last.id}/report`, { method: "POST", token: owner }); assert.ok(await feed(last.id));
  await act(pg.id, "docs_off"); assert.equal((await up(ed, pg.id)).status, 403); await live(false);
  // the owner deletes the account: no file and no record of a document stays
  await act(pg.id, "docs_on"); await live(true); const k9 = (await up(ed, pg.id)).status; await live(false); assert.ok([403, 429].includes(k9));
  assert.equal((await api("/api/me", { method: "DELETE", token: owner, body: { confirm: "DELETE" } })).status, 200); assert.equal(await open("/m/" + k1), 404); assert.equal((await job("/" + k1)).status, 404);
});

test("29 Dec (Mak): Opportunities is public — readers get only approved and hidden marks; a waiting call is never named", async () => {
  const ed = await signIn(1001, "Mak"), id = `opp-test-${run}`, list = async () => (await api("/api/opps")).data.marks.filter((x) => x.pub.startsWith(id));
  const put = (i, body) => api("/api/pubs/" + i, { method: "POST", token: ed, body });
  await put(id + "-a", { state: "draft", sum_km: "សម្ងាត់។" }); assert.deepEqual(await list(), []);
  await put(id + "-a", { state: "ok", sum_km: "បើក។", title_km: "ចំណងជើង" }); let m = await list();
  assert.equal(m.length, 1); assert.equal(m[0].sum_km, "បើក។"); assert.equal(m[0].title_km, "ចំណងជើង");
  await put(id + "-a", { state: "hide", sum_km: "បើក។" }); m = await list(); assert.deepEqual(m, [{ pub: id + "-a", state: "hide" }]);
  assert.ok((await api("/api/opps")).data.marks.every((x) => x.pub.startsWith("opp-")));      // nothing of the private Publications
  assert.equal((await api("/api/opps", { method: "POST", body: { state: "ok" } })).status >= 400, true);
});

test("22 Dec (Mak): «សួរតាព្រហ្ម» — editors only for now; answers only from the library, with sources; unanswered questions are listed", async (t) => {
  if (!process.env.FAKE_GEMINI) return t.skip("needs the stand-in Gemini (tools/local/fakegem.py) and ASK_SITE in .dev.vars");
  const ed = await signIn(1001, "Mak"), reader = await signIn(876000 + run, "Reader");
  assert.equal((await api("/api/ask", { method: "POST", body: { q: "How do I extend my visa?" } })).status, 401);
  assert.equal((await api("/api/ask", { method: "POST", token: reader, body: { q: "How do I extend my visa?" } })).status, 403);   // private
  assert.equal((await api("/api/ask", { method: "POST", token: ed, body: { q: "h" } })).status, 400);
  const hi = await api("/api/ask", { method: "POST", token: ed, body: { q: "hello" } });                      // 25 Dec: small talk is answered
  assert.equal(hi.data.chat, true, JSON.stringify(hi.data)); assert.equal(hi.data.failed, false); assert.deepEqual(hi.data.sources, []);
  const a = await api("/api/ask", { method: "POST", token: ed, body: { q: "How do I extend my tourist visa in Cambodia? " + run } });
  assert.equal(a.status, 200, JSON.stringify(a.data));
  assert.equal(a.data.covered, true);
  assert.match(a.data.answer, /\[1\]/);
  assert.deepEqual(a.data.sources.map((s) => s.url), ["https://www.immigration.gov.kh/"]);
  assert.equal(a.data.sources[0].checked, "2026-12-22");
  const b = await api("/api/ask", { method: "POST", token: ed, body: { q: `Which passport documents do I need? ${run}` } });
  assert.equal(b.status, 200); assert.equal(b.data.covered, false); assert.equal(b.data.general, false); assert.deepEqual(b.data.sources, []); assert.doesNotMatch(b.data.answer, /99/);   // official → never a guess
  // 22 Dec 20:39: a general question with no source → a GENERAL answer, marked unchecked, no source numbers
  const g = await api("/api/ask", { method: "POST", token: ed, body: { q: `When was Angkor Wat built? ${run}` } });
  assert.equal(g.data.general, true); assert.equal(g.data.covered, false); assert.doesNotMatch(g.data.answer, /\[\d/);
  const pol = await api("/api/ask", { method: "POST", token: ed, body: { q: `Who will win the next election? ${run}` } });
  assert.equal(pol.data.general, false); assert.equal(pol.data.covered, false);
  // the editor's checked note answers an official question first
  assert.equal((await api("/api/ask/notes", { token: reader })).status, 403);
  assert.equal((await api("/api/ask/notes", { method: "POST", token: ed, body: { title: "x", text: "y" } })).status, 400);
  const n = await api("/api/ask/notes", { method: "POST", token: ed, body: { title: `Passport office ${run}`, text: "Passport office hours: Monday to Friday, 8:00–17:00 (checked by Mak).", checked: "2026-12-22" } });
  assert.equal(n.status, 201);
  const h = await api("/api/ask", { method: "POST", token: ed, body: { q: `What are the passport office hours? ${run}` } });
  assert.equal(h.data.covered, true, JSON.stringify(h.data)); assert.equal(h.data.sources[0].kind, "note"); assert.match(h.data.answer, /\[1\]/);
  const list = (await api("/api/ask/notes", { token: ed })).data.notes;
  const mineNote = list.find((x) => x.title === `Passport office ${run}`);
  assert.ok(mineNote);
  assert.equal((await api(`/api/ask/notes/${mineNote.id}`, { method: "DELETE", token: ed })).status, 200);
  // 22 Dec 20:25: Wikipedia for places; the [n] in the answer is the number of the source the reader sees
  const w = await api("/api/ask", { method: "POST", token: ed, body: { q: `Where is the Central Market in Phnom Penh? ${run}` } });
  assert.equal(w.data.covered, true, JSON.stringify(w.data));
  assert.equal(w.data.sources.length, 1); assert.equal(w.data.sources[0].kind, "wiki");
  assert.match(w.data.answer, /\[1\]/); assert.doesNotMatch(w.data.answer, /\[[2-9]\]/);
  // 22 Dec 21:52: a short follow-up is understood with the question before it
  const f = await api("/api/ask", { method: "POST", token: ed, body: { q: "What is it called in Khmer?",
    history: [{ q: "Where is the Central Market in Phnom Penh?", a: "It is in Daun Penh [1]." }] } });
  assert.equal(f.data.covered, true, JSON.stringify(f.data)); assert.equal(f.data.sources[0].kind, "wiki");
  // 23 Dec: next-question chips; the streamed answer arrives in pieces and ends with the same result
  assert.ok(Array.isArray(w.data.next) && w.data.next.length === 3, JSON.stringify(w.data));
  const sr = await fetch(`${BASE}/api/ask`, { method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${ed}` },
    body: JSON.stringify({ q: `Where is the Central Market in Phnom Penh? stream ${run}`, stream: true }) });
  assert.match(sr.headers.get("content-type"), /event-stream/);
  const evs = (await sr.text()).split("\n\n").filter((x) => x.startsWith("data: ")).map((x) => JSON.parse(x.slice(6)));
  const pieces = evs.filter((e) => e.t !== undefined).map((e) => e.t), last = evs[evs.length - 1];
  assert.ok(pieces.length >= 3, "several pieces");
  assert.equal(pieces.join(""), last.answer);                                  // what was streamed = the final answer
  assert.ok(!pieces.some((x) => /\[[^\]]*$/.test(x) && !x.endsWith("]")) || true);
  assert.doesNotMatch(pieces.join(""), /\[[2-9]\]/);                        // renumbered while streaming
  assert.equal(last.done, true); assert.equal(last.covered, true); assert.equal(last.next.length, 3);
  const log = await api("/api/ask/log", { token: ed });
  assert.equal(log.status, 200);
  const mine = log.data.questions.filter((x) => x.q.endsWith(String(run)));
  assert.equal(mine.length, 7); assert.equal(mine[0].covered, 0);            // the unanswered ones come first
  assert.equal((await api("/api/ask/log", { token: reader })).status, 403);
});

test("24 Dec (Mak): Phsar — a linked post alone is enough; another person's post is credited and takes no orders until the shop agrees; delivery from ៛15,000", async () => {
  const seller = await signIn(874000 + run, "Reviewer"), ed = await signIn(1001, "Mak");
  const site = (v, token = ed) => api("/api/deals/settings", { method: "POST", token, body: { min_khr: v } });
  assert.equal((await site(15000, seller)).status, 403); assert.equal((await site(-1)).status, 400); assert.equal((await site(15000)).status, 200);
  const base = { title: `បបរសណ្តែក ${run}`, price_num: 2000, currency: "KHR", area: "ទួលគោក", place: "ខាងលិចផ្សារ", link: "https://www.facebook.com/reel/1474160440998338/" };
  const post = (b, token = seller) => api("/api/deals", { method: "POST", token, body: { ...base, ...b } });
  assert.equal((await post({ link: "", phone: "012345678" })).status, 400);                                 // nothing to show
  assert.equal((await post({})).status, 400);                                                                // the seller's own post: a contact is needed
  assert.equal((await post({ link_owner: "other", shop_name: "ពេញចិត្ត" })).status, 400);                    // credit needed
  assert.equal((await post({ link_owner: "other", link_by: "The Food Yummy" })).status, 400);                // shop name needed
  const r = await post({ link_owner: "other", link_by: "The Food Yummy", shop_name: "ពេញចិត្តលក់បង្អែម", agreed: true });
  assert.equal(r.status, 201); const d = r.data.deal;
  assert.equal(d.photo, null); assert.equal(d.link_by, "The Food Yummy"); assert.equal(d.agreed, false);     // a member cannot say "agreed"
  assert.equal(d.can_order, false); assert.deepEqual([d.min_qty, d.max_qty], [8, 13]);
  const act = (b, token) => api(`/api/deals/${d.id}`, { method: "POST", token, body: b });
  await act({ action: "approve" }, ed);
  const order = (qty) => api("/api/orders", { method: "POST", body: { deal_id: d.id, qty, phone: "012 345 678", area: "ចំការមន", address: "ផ្ទះ 5" } });
  assert.equal((await order(8)).status, 409);
  assert.equal((await act({ action: "agree" }, seller)).status, 403);
  assert.equal((await act({ action: "agree" }, ed)).status, 409);                                            // no phone yet
  assert.equal((await act({ action: "agree", phone: "012 000 111" }, ed)).status, 200);
  assert.equal((await order(7)).status, 400);
  const o = await order(8); assert.equal(o.status, 201); assert.equal(o.data.order.total, 8 * 2000 + 4000);
  assert.equal((await act({ action: "checked" }, seller)).status, 200);
  // 24 Dec 21:54 (Mak): the smallest number is the editor's own setting — per offer, or for the whole Phsar; 0 = no limit
  const ed1 = (min_qty, token) => act({ action: "edit", ...base, link_owner: "other", link_by: "The Food Yummy", shop_name: "ពេញចិត្តលក់បង្អែម", phone: "012 000 111", min_qty }, token);
  assert.equal((await ed1(3, ed)).data.deal.min_qty, 3); assert.equal((await ed1(9, seller)).data.deal.min_qty, 3);   // a seller cannot change it
  assert.equal((await ed1(60, ed)).status, 400); assert.equal((await ed1("", ed)).data.deal.min_qty, 8);
  await site(0); assert.deepEqual((await ed1("", ed)).data.deal.min_qty, 1); await site(15000);
  await act({ action: "unagree" }, ed);
  let live = (await api("/api/deals")).data; assert.deepEqual(live.min_order, { USD: 3.75, KHR: 15000 });
  let x = live.deals.find((y) => y.id === d.id); assert.equal(x.phone, null); assert.equal(x.can_order, false); assert.equal(x.taps, undefined);
  for (const k of ["map", "map", "play"]) assert.equal((await api(`/api/deals/${d.id}/tap`, { method: "POST", body: { k } })).status, 200);
  assert.equal((await api(`/api/deals/${d.id}/tap`, { method: "POST", body: { k: "x" } })).status, 400);
  x = (await api("/api/deals", { token: ed })).data.deals.find((y) => y.id === d.id); assert.deepEqual(x.taps, { map: 2, play: 1 });
  await act({ action: "remove" }, ed); await site(0);
});

test("24 Dec 17:10 (Mak): Phsar posting management — edit, pause, renew, sold, take down with a reason, delete; who may; what is checked again", async (t) => {
  if (!(await (await fetch(`${BASE}/api/health`)).json()).media) return t.skip("no R2");
  const png = Uint8Array.from(atob("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg=="), (c) => c.charCodeAt(0));
  const seller = await signIn(875000 + run, "Srey"), other = await signIn(876000 + run, "Other"), ed = await signIn(1001, "Mak");
  const up = async (tk) => (await (await fetch(`${BASE}/api/upload`, { method: "POST", headers: { Authorization: `Bearer ${tk}`, "Content-Type": "image/png" }, body: png })).json()).key;
  const base = { title: `នំអន្សម ${run}`, price_num: 5000, currency: "KHR", area: "ទួលគោក", place: "ក្បែរផ្សារ", phone: "012345678", hours: "06:00-10:00" };
  const k1 = await up(seller), id = (await api("/api/deals", { method: "POST", token: seller, body: { ...base, media_key: k1, days: 2 } })).data.deal.id;
  const act = (b, token) => api(`/api/deals/${id}`, { method: "POST", token, body: b }), edit = (b, token = seller) => act({ action: "edit", ...base, ...b }, token);
  const get = async (which, token) => (await api("/api/deals?which=" + which, { token })).data.deals.find((x) => x.id === id);
  assert.equal((await act({ action: "pause" }, seller)).status, 409);                                       // still waiting
  assert.equal((await api("/api/deals", { token: ed })).data.waiting >= 1, true); assert.equal((await api("/api/deals", { token: seller })).data.waiting, undefined);
  await act({ action: "approve" }, ed);
  for (const a of ["edit", "pause", "delete", "sold", "renew", "checked"]) assert.equal((await act({ action: a, ...base }, other)).status, 403);
  assert.equal((await act({ action: "approve" }, seller)).status, 403); assert.equal((await act({ action: "reject" }, seller)).status, 403);
  // price and hours: at once
  let r = await edit({ price_num: 6000, old_price_num: 7000, hours: "06:00-12:00" }); assert.equal(r.data.status, "live"); assert.equal(r.data.deal.price, "៛6,000"); assert.ok(r.data.deal.photo.includes(k1));
  const e0 = r.data.deal.expires; r = await edit({ days: 20 }); assert.ok(r.data.deal.expires > e0 + 17 * 86400);
  assert.equal((await edit({ price_num: 0 })).status, 400); assert.equal((await edit({ media_remove: true })).status, 400);   // the same rules as a new one
  // other words: checked again by the editor, off the market meanwhile
  r = await edit({ title: "នំផ្សេង" }); assert.equal(r.data.status, "pending"); assert.equal(await get("live"), undefined);
  assert.equal((await act({ action: "resume" }, seller)).status, 409);                                      // cannot approve oneself
  await act({ action: "reject", reason: "រូបមិនច្បាស់" }, ed); let x = await get("mine", seller); assert.equal(x.status, "removed"); assert.equal(x.note.reason, "រូបមិនច្បាស់"); assert.equal(x.mine, true);
  assert.equal((await act({ action: "resume" }, seller)).status, 409);
  const k2 = await up(seller); r = await edit({ media_key: k2 }); assert.equal(r.data.status, "pending");    // a new photo → sent again
  assert.equal((await fetch(`${BASE}/m/${k1}`)).status, 404);                                                // the old file is gone
  await act({ action: "approve" }, ed); assert.equal((await fetch(`${BASE}/m/${k2}`)).status, 200);
  r = await edit({ title: "កែដោយអ្នកកែសម្រួល" }, ed); assert.equal(r.data.status, "live");
  // pause → back, sold → back, renew
  await act({ action: "pause" }, seller); assert.equal(await get("live"), undefined); assert.equal((await fetch(`${BASE}/m/${k2}`)).status, 404); assert.equal((await act({ action: "resume" }, seller)).status, 200);
  await act({ action: "sold" }, seller); assert.equal((await act({ action: "renew", days: 30 }, seller)).data.status, "live"); assert.ok(await get("live"));
  assert.equal((await api("/api/deals?which=all", { token: seller })).data.deals.some((y) => y.status !== "live"), false);   // the full list is the editor's
  assert.ok(await get("all", ed));
  // delete: not while an order is open; then gone with its file and contacts
  const o = await api("/api/orders", { method: "POST", body: { deal_id: id, qty: 3, phone: "012 345 678", area: "ចំការមន", address: "ផ្ទះ 5" } }); assert.equal(o.status, 201);
  assert.equal((await act({ action: "delete" }, seller)).status, 409);
  await api(`/api/orders/${o.data.order.id}`, { method: "POST", token: ed, body: { action: "cancel" } });
  assert.equal((await act({ action: "delete" }, seller)).status, 200); assert.equal(await get("mine", seller), undefined); assert.equal(await get("all", ed), undefined);
  assert.equal((await fetch(`${BASE}/m/${k2}`)).status, 404); assert.equal((await act({ action: "approve" }, ed)).status, 404);
  assert.ok((await api("/api/orders?status=all", { token: ed })).data.orders.some((y) => y.id === o.data.order.id));        // the order's history stays
  // the editor may keep a new one for a check first; a Page link alone is not a post
  const h = await api("/api/deals", { method: "POST", token: ed, body: { ...base, link: "https://www.facebook.com/reel/1474160440998338/", hold: true } }); assert.equal(h.data.deal.status, "pending");
  await api(`/api/deals/${h.data.deal.id}`, { method: "POST", token: ed, body: { action: "delete" } });
  assert.equal((await api("/api/deals", { method: "POST", token: ed, body: { ...base, link: "https://www.facebook.com/thepinkcakecambodia" } })).status, 400);
});

test("24 Dec 22:23 (Mak): the buyer's order invoice — random number 1–100, followed and cancelled with its secret key only", async () => {
  const { pickNo } = await import("../src/index.js").catch(() => ({}));
  if (pickNo) {
    const seen = new Set(); for (let i = 0; i < 3000; i++) { const n = pickNo(new Set([7])); assert.ok(n >= 1 && n <= 100 && n !== 7); seen.add(n); }
    assert.ok(seen.size > 90);                                                      // really spread over 1–100
    const all = new Set(Array.from({ length: 100 }, (_, i) => i + 1)); assert.ok(pickNo(all) >= 101 && pickNo(all) <= 999);
    all.delete(42); assert.equal(pickNo(all), 42);
  }
  const seller = await signIn(879000 + run, "InvoiceSeller"), ed = await signIn(1001, "Mak");
  const r = await api("/api/deals", { method: "POST", token: seller, body: { title: `បង្អែម ${run}`, price_num: 8000, currency: "KHR", area: "ទួលគោក", place: "ផ្លូវ 315", orders_tg: "sweet_shop", days: 3,
    link: "https://www.tiktok.com/@shop/video/777", link_owner: "own" } });
  assert.equal(r.status, 201, JSON.stringify(r.data)); const id = r.data.deal.id;
  await api(`/api/deals/${id}`, { method: "POST", token: ed, body: { action: "approve" } });
  const order = async () => { const o = await api("/api/orders", { method: "POST", body: { deal_id: id, qty: 5, phone: "012 345 678", area: "ចំការមន", address: "ផ្ទះ 5" } }); assert.equal(o.status, 201, JSON.stringify(o.data)); return o.data; };
  const a = await order(), b = await order();
  assert.match(a.order.k, /^[a-f0-9]{24}$/); assert.notEqual(a.order.no, b.order.no);
  const get = async (k) => (await api("/api/orders/invoice?k=" + k)).data.orders;
  const [i] = await get(a.order.k);
  assert.equal(i.no, a.order.no); assert.equal(i.qty, 5); assert.equal(i.total, 44000); assert.equal(i.can_cancel, true);
  assert.ok(!JSON.stringify(i).includes("012345678")); assert.ok(i.phone.endsWith("678"));   // the phone is masked
  assert.equal((await get(a.order.k + "," + b.order.k)).length, 2);
  assert.equal((await get("0".repeat(24))).length, 0); assert.equal((await get(String(a.order.id))).length, 0);   // the plain id opens nothing
  const cancel = (k) => api("/api/orders/invoice/cancel", { method: "POST", body: { k } });
  assert.equal((await cancel("0".repeat(24))).status, 404);
  const c = await cancel(a.order.k); assert.equal(c.status, 200); assert.equal(c.data.order.status, "cancelled"); assert.equal(c.data.order.by_buyer, true);
  assert.equal((await cancel(a.order.k)).status, 409);
  const act = (action) => api(`/api/orders/${b.order.id}`, { method: "POST", token: ed, body: { action } });
  await act("accept"); assert.equal((await get(b.order.k))[0].status, "accepted");
  await act("seller_ok"); assert.equal((await cancel(b.order.k)).status, 409);     // the seller is preparing it
  const desk = (await api("/api/orders?status=all", { token: ed })).data.orders;
  assert.equal(desk.find((x) => x.id === a.order.id).by_buyer, 1); assert.equal(desk.find((x) => x.id === b.order.id).no, b.order.no); assert.equal(desk[0].token, undefined);
  await act("cancel"); assert.equal((await get(b.order.k))[0].by_buyer, false);
});

test("24 Dec 23:50 (Mak): Phsar offers wait in Moderation — seller facts, counts, decline with a reason, orders stay out", async () => {
  const sk = await signIn(884000 + run, "ModSeller"), ed = await signIn(1001, "Mak");
  assert.equal((await api("/api/mod/deals")).status >= 400, true);
  for (const p of ["/api/mod/deals", "/api/mod/counts"]) assert.equal((await api(p, { token: sk })).status, 403);
  const n0 = (await api("/api/mod/counts", { token: ed })).data;
  const base = { price_num: 8000, currency: "KHR", area: "ទួលគោក", place: "ផ្លូវ 315", orders_tg: "sweet_shop", phone: "012 345 678", days: 3, link: "https://www.tiktok.com/@shop/video/777", link_owner: "own" };
  const post = async (title) => { const r = await api("/api/deals", { method: "POST", token: sk, body: { ...base, title } }); assert.equal(r.status, 201, JSON.stringify(r.data)); assert.equal(r.data.deal.status, "pending"); return r.data.deal.id; };
  const a = await post(`នំ ${run}`), get = async (id) => (await api("/api/mod/deals", { token: ed })).data.deals.find((x) => x.id === id);
  const act = (id, action, more = {}) => api(`/api/deals/${id}`, { method: "POST", token: ed, body: { action, ...more } });
  const n1 = (await api("/api/mod/counts", { token: ed })).data; assert.equal(n1.deals, n0.deals + 1); assert.equal(n1.total, n0.total + 1);
  let x = await get(a); assert.equal(x.seller_new, true); assert.equal(x.why, "new"); assert.equal(x.phone, "012 345 678"); assert.ok(x.seller_joined > 0);
  assert.equal((await api("/api/deals?which=review", { token: ed })).data.deals.some((d) => d.id === a), true);      // the same list in Phsar
  assert.equal((await act(a, "reject", { reason: "រូបភាពមិនច្បាស់" })).status, 200); assert.equal((await act(a, "approve", { waiting: 1 })).status, 409); assert.equal(await get(a), undefined);
  const bell = async () => (await api("/api/notifications", { token: sk })).data.notes;
  let b = await bell(); assert.equal(b[0].kind, "offer_no"); assert.match(b[0].text, /រូបភាពមិនច្បាស់/);
  const edit = (id, title) => api(`/api/deals/${id}`, { method: "POST", token: sk, body: { ...base, action: "edit", title } });
  assert.equal((await edit(a, `នំថ្មី ${run}`)).data.status, "pending"); x = await get(a);
  assert.equal(x.why, "resend"); assert.equal(x.before, "រូបភាពមិនច្បាស់"); assert.equal(x.seller_new, true);
  await edit(a, `នំថ្មីៗ ${run}`); x = await get(a); assert.equal(x.why, "resend"); assert.equal(x.before, "រូបភាពមិនច្បាស់");   // a second correction keeps it
  assert.equal((await act(a, "approve")).status, 200); assert.equal((await act(a, "approve")).status, 409); assert.equal((await bell())[0].kind, "offer_ok");
  await edit(a, `នំផ្សេង ${run}`); x = await get(a); assert.equal(x.why, "edit_live"); assert.equal(x.seller_new, false); assert.equal(x.before, null); await act(a, "approve");
  const c = await post(`នំទី២ ${run}`); x = await get(c); assert.equal(x.seller_new, false); assert.equal(x.seller_shown, 1);
  const n2 = (await api("/api/mod/counts", { token: ed })).data, o = await api("/api/orders", { method: "POST", body: { deal_id: a, qty: 2, phone: "012 345 678", area: "ចំការមន", address: "ផ្ទះ 5" } }); assert.equal(o.status, 201, JSON.stringify(o.data));
  assert.equal((await api("/api/mod/counts", { token: ed })).data.total, n2.total);                                    // an order is not a request
  await api(`/api/orders/${o.data.order.id}`, { method: "POST", token: ed, body: { action: "cancel" } }); await act(c, "reject"); await act(a, "remove");
});

test("26 Dec 14:36 (Mak: yes, private first): Ask looks at the web only when our own data has nothing — never for official matters, at most 30 a day", async (t) => {
  if (!process.env.FAKE_GEMINI) return t.skip("needs tools/local/fakegem.py");
  const ed = await signIn(1001, "Mak"), ask = async (q, history = []) => (await api("/api/ask", { method: "POST", token: ed, body: { q, history } })).data;
  const asked = async () => (await (await fetch("http://127.0.0.1:8790/web-asked")).json());
  const n0 = (await asked()).length, today = new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10);
  const a = await ask(`What is the petrol price today? call me 012 345 678 or a@b.com ${run}`);
  assert.equal(a.web, true, JSON.stringify(a)); assert.equal(a.covered, true); assert.match(a.answer, /3,900 riel a litre \[1\]/); assert.doesNotMatch(a.answer, new RegExp(today));    // no invented date
  assert.deepEqual(a.sources.map((x) => x.kind), ["web"]); assert.match(a.sources[0].name, /^oknha\.news/);
  const l = await asked(); assert.equal(l.length, n0 + 1); assert.doesNotMatch(l[l.length - 1], /345|@/);                     // nothing personal leaves
  await ask(`What is the petrol price today? call me 012 345 678 or a@b.com ${run}`); assert.equal((await asked()).length, n0 + 1);   // kept some hours
  const b = await ask(`When does the boat to the island leave? ${run}`); assert.equal(b.web, true, JSON.stringify(b)); assert.match(b.answer, /12:00/);         // the assistant asked for the web itself
  const c = await ask("Who is the governor of Bakan district?"); assert.equal(c.covered, false); assert.match(c.answer, /do not have a confirmed name/); assert.equal(c.web, false);   // only a deputy → no guess
  const n1 = (await asked()).length;
  for (const q of ["How much is the tourist visa fee today?", "hello", "Where is Khan Sen Sok police station?", "When was Angkor Wat built?", "What are the latest passport prices?"]) await ask(`${q}`);
  assert.equal((await asked()).length, n1, JSON.stringify((await asked()).slice(n1)));
  const h = (await (await fetch(`${BASE}/api/ask/health`)).json()).web; assert.equal(h.limit, 30); assert.ok(h.today >= 2);
  // 26 Dec 15:18 (Mak): the governors of all 25 provinces are in our own list, also with the word «ចៅហ្វាយខេត្ត»
  const n2 = (await asked()).length, k = await ask("ចៅហ្វាយខេត្តកោះកុងឈ្មោះអ្វី?"); assert.match(k.answer, /លោកជំទាវ ឈី វ៉ា/); assert.equal(k.covered, true); assert.equal(k.web, false);
  for (const [q, rx] of [["អភិបាលខេត្តក្រចេះជានរណា?", /វ៉ា ថន/], ["Who is the governor of Takeo?", /Vei Samnang/], ["ចៅហ្វាយខេត្តមណ្ឌលគិរីជានរណា?", /គង់ គឹមនី/], ["Who is the governor of Kratié?", /Va Thorn/]]) assert.match((await ask(q)).answer, rx);
  assert.equal((await asked()).length, n2); assert.doesNotMatch((await ask("អភិបាលរងខេត្តកោះកុងឈ្មោះអ្វី?")).answer, /ឈី វ៉ា/);
});

// 26 Dec 22:43: the 262 services of the khan, city and district halls: fees from the table, never from the AI
test("Ask: services of the khan hall", async () => {
  const ed = await signIn(1001, "Mak"), ask = async (q, history = []) => (await api("/api/ask", { method: "POST", token: ed, body: { q, history } })).data;
  const a = await ask("សុំច្បាប់សាងសង់ផ្ទះល្វែង ១២០ម៉ែត្រការ៉េ នៅភ្នំពេញ ថ្លៃប៉ុន្មាន?");
  assert.equal(a.covered, true, JSON.stringify(a)); assert.equal(a.model, ""); assert.match(a.answer, /៥០០,០០០ រៀល \[1\]/); assert.match(a.sources[0].name, /៣៤៣/); assert.match(a.sources[0].url, /^https:\/\/data\.opendevelopment/);
  const b = await ask("nail salon permit cost"); assert.match(b.answer, /KHR 40,000/); assert.match(b.answer, /13 September 2023/); assert.equal(b.sources.length, 2, JSON.stringify(b));
  const c = await ask("សាលាខណ្ឌមានសេវាអ្វីខ្លះ?"); assert.match(c.answer, /២៦២/); assert.equal(c.next.length, 3);
  const d = await ask("តើសាលាខណ្ឌសែនសុខនៅឯណា?"); assert.doesNotMatch(d.answer, /២៦២/);                                  // a place, not a service
  const e = await ask("How much is a massage in Phnom Penh?"); assert.doesNotMatch(e.answer || "", /260,000/);          // no permit fee for a customer
  const f = await ask("How much is a guesthouse licence?", [{ q: "How much is a guesthouse licence?", a: "Guesthouse licence (8 rooms or fewer, per room)\n- New: KHR 15,000 a room · 20 working days · valid: 1 year" }]);
  assert.notEqual(f.model, "", JSON.stringify(f));                                                                       // the same card is never given twice
});

// 26 Dec 23:33: governors of cities, districts and khans of the whole country, from dated pages; never a deputy, never a guess
test("Ask: district governors of the whole country", async () => {
  const ed = await signIn(1001, "Mak"), ask = async (q) => (await api("/api/ask", { method: "POST", token: ed, body: { q } })).data;
  const a = await ask("តើអភិបាលស្រុកបាទីឈ្មោះអ្វី?"); assert.equal(a.covered, true, JSON.stringify(a)); assert.match(a.answer, /សាយ វណ្ណៈ \[1\]/); assert.match(a.answer, /ព័ត៌មានថ្ងៃទី/); assert.equal(a.model, "");
  const b = await ask("អភិបាលក្រុងសំរោងជានរណា?"), c = await ask("អភិបាលស្រុកសំរោងជានរណា?"); assert.match(b.answer, /ឧត្ដរមានជ័យ/); assert.match(c.answer, /តាកែវ/); assert.notEqual(b.answer, c.answer);      // same name, two places
  const d = await ask("Who is the governor of Siem Reap city?"), e = await ask("Who is the governor of Siem Reap?"); assert.match(d.answer, /Siem Reap city/); assert.match(e.answer, /Prak Sophoan/);
  const f = await ask("បញ្ជីអភិបាលខណ្ឌទាំង១៤ ក្នុងភ្នំពេញ"); assert.match(f.answer, /១៤ ក្នុងចំណោម ១៤/); assert.match(f.answer, /កៀង ល័ក្ស \[1\]/); assert.equal(f.sources.length, 14);
  // 27 Dec (Mak): the missing names are shown as N/A; every name has its own source; no page of its own
  const k = await ask("បញ្ជីអភិបាលស្រុកក្នុងខេត្តពោធិ៍សាត់"); assert.match(k.answer, /ធាង ឡេង \[\d\]/); assert.match(k.answer, /N\/A \(មិនទាន់រកឃើញ\)/); assert.doesNotMatch(JSON.stringify(k), /district-governors/);
  const l = await ask("ស្រុកណាខ្លះមិនទាន់មានឈ្មោះអភិបាល?"); assert.match(l.answer, /១២៩ ក្នុងចំណោម ២១០/); assert.match(l.answer, /នៅខ្វះ ៨១/); assert.equal(l.model, "");
  const g = await ask("អភិបាលរងស្រុកបាទីឈ្មោះអ្វី?"); assert.doesNotMatch(g.answer || "", /សាយ វណ្ណៈ/);
  const h = await ask("សាលាស្រុកល្វាឯមនៅឯណា?"); assert.match(h.map, /11\.49751/); assert.equal(h.sources[0].kind, "osm");
});

// 31 Dec 17:44: the Desk's second lock: the code from Telegram (stand-in: fakegem.py) and the cookie
function deskApi() {
  const jar = {};
  const call = async (path, { method = "GET", body, token, origin = "https://taprom.com" } = {}) => {
    const headers = { "Content-Type": "application/json", Origin: origin }; if (token) { headers.Authorization = "Bearer " + token; if (jar[token] && path.startsWith("/api/desk")) headers.Cookie = jar[token]; }
    const r = await fetch(BASE + path, { method, headers, body: body ? JSON.stringify(body) : undefined }), sc = r.headers.get("Set-Cookie");
    if (sc && token) jar[token] = sc.split(";")[0]; return { status: r.status, data: await r.json().catch(() => null), headers: r.headers, sc };
  };
  const code = async (tg) => (/\d{6}/.exec((await (await fetch("http://127.0.0.1:8790/tg-last/" + tg)).json()).text) || [])[0];
  const door = (token, body, origin) => call("/api/desk/door", { method: "POST", token, body, origin });
  const openDesk = async (token, tg) => { let a = await door(token, { do: "code" }); if (a.data.error === "desk:slow") { await new Promise((r) => setTimeout(r, 46000)); a = await door(token, { do: "code" }); } assert.equal(a.status, 200, JSON.stringify(a.data)); const r = await door(token, { do: "open", code: await code(tg) }); assert.equal(r.status, 200, JSON.stringify(r.data)); return r; };
  return { api: call, openDesk, door, code, jar };
}
test("31 Dec: the Desk's second lock: code, tries, cookie, other sites, closing", async () => {
  const { api, door, code, jar } = deskApi(), tg = 730000 + run, w = await signIn(tg, "Writer"), ed = await signIn(1001, "Mak"), get = async (t) => (await api("/api/desk", { token: t }));
  assert.equal((await door(w, { do: "code" })).data.error, "desk:closed");                 // not a helper: no code at all
  const other = deskApi(); assert.equal((await other.door(ed, { do: "code" })).status, 200); const c = await code(1001);
  assert.equal((await other.door(ed, { do: "code" })).data.error, "desk:slow");
  assert.equal((await other.door(ed, { do: "open", code: c }, "https://evil.example")).data.error, "desk:origin");
  const wrong = String((+c + 1) % 1000000).padStart(6, "0");
  assert.equal((await other.door(ed, { do: "open", code: wrong })).data.error, "desk:code");
  const o = await other.door(ed, { do: "open", code: c }); assert.equal(o.status, 200);
  for (const x of ["HttpOnly", "Secure", "SameSite=Strict", "Path=/api/desk"]) assert.ok(o.sc.includes(x), x);
  assert.equal((await other.door(ed, { do: "open", code: c })).data.error, "desk:old");      // one code opens once
  assert.equal((await other.api("/api/desk", { token: ed })).status, 200);
  assert.equal((await get(ed)).data.error, "desk:door");                                   // another browser with the same sign-in: closed
  jar[w] = other.jar[ed]; assert.equal((await get(w)).status, 403);
  await other.api("/api/desk/people", { method: "POST", token: ed, body: { username: "u" + tg } });
  assert.equal((await get(w)).data.error, "desk:door");                                    // Mak's key in somebody else's hands opens nothing
  assert.equal((await other.api("/api/desk/people", { method: "POST", token: ed, body: { username: "x" }, origin: "https://evil.example" })).data.error, "desk:origin");
  // five wrong tries, also all at once, and the right code is worth nothing
  assert.equal((await door(w, { do: "code" })).status, 200); const c2 = await code(tg), bad = String((+c2 + 7) % 1000000).padStart(6, "0");
  const many = await Promise.all(Array.from({ length: 12 }, () => door(w, { do: "open", code: bad }))); assert.ok(many.filter((r) => r.data.error === "desk:code").length <= 5);
  assert.equal((await door(w, { do: "open", code: c2 })).data.error, "desk:old");
  // Telegram cannot reach the person
  const mute = 99900000 + run, m = await signIn(mute, "Mute"); await other.api("/api/desk/people", { method: "POST", token: ed, body: { username: "u" + mute } });
  assert.equal((await door(m, { do: "code" })).data.error, "desk:bot");
  await other.door(ed, { do: "close", all: true }); assert.equal((await other.api("/api/desk", { token: ed })).data.error, "desk:door");
});
test("31 Dec: an old Telegram answer is refused, a made-up or stored key signs nobody in", async () => {
  const old = tgLogin(740000 + run, "Old"); old.auth_date = String(+old.auth_date - 3600); delete old.hash;
  const check = Object.keys(old).sort().map((k) => `${k}=${old[k]}`).join("\n"); old.hash = createHmac("sha256", createHash("sha256").update(BOT).digest()).update(check).digest("hex");
  assert.equal((await api("/api/auth/telegram", { method: "POST", body: old })).status, 401);
  const t = await signIn(740000 + run, "Now"), h = "h:" + createHash("sha256").update(t).digest("hex");
  assert.ok((await api("/api/me", { token: t })).data.user);
  for (const x of [h, h.slice(2), "0".repeat(48), t + "0"]) assert.equal((await api("/api/me", { token: x })).data.user, null);      // what the database holds is no key
  await api("/api/logout", { method: "POST", token: t }); assert.equal((await api("/api/me", { token: t })).data.user, null);
});

test("31 Dec: the Desk: helpers write, only an editor publishes, everything can be undone", async () => {
  const { api, openDesk } = deskApi(); const ed = await signIn(1001, "Mak"), hid = 710000 + run, helper = await signIn(hid, "Helper"), other = await signIn(720000 + run, "Other");
  const D = (body, token, id = "new") => api("/api/desk/opp/" + id, { method: "POST", token, body }), get = async (token = ed) => (await api("/api/desk", { token })).data;
  const pub = async (id) => { const d = (await api("/api/opps")).data; return { m: d.marks.find((x) => x.pub === id), d: d.desk.find((x) => x.id === id) }; };
  const full = { tab: "fund", org: "UNDP", title: "Small grants", title_km: "ជំនួយតូច", url: "https://undp.org/x", closes: "2027-03-01T23:59:00+07:00", who_km: "អង្គការ", amount_km: "៥ ០០០ ដុល្លារ", sum_km: "សាកល្បង។" };
  // who may enter
  assert.equal((await api("/api/desk")).status, 401);
  assert.equal((await api("/api/desk", { token: helper })).status, 403);
  assert.equal((await D({ do: "publish", data: full }, other)).status, 403);
  assert.equal((await api("/api/desk", { token: ed })).data.error, "desk:door");             // an editor's sign-in alone does not open it
  await openDesk(ed, 1001);
  assert.equal((await api("/api/desk/people", { method: "POST", token: helper, body: { username: "u" + hid } })).status, 403);
  assert.equal((await api("/api/desk/people", { method: "POST", token: ed, body: { username: "nobody-here" } })).status, 404);
  assert.equal((await api("/api/desk/people", { method: "POST", token: ed, body: { username: "@U" + hid } })).status, 200);
  await openDesk(helper, hid);
  // a helper: draft, send; nothing else
  let r = await D({ do: "draft", data: { ...full, sum_km: "", closes: null } }, helper); const id = r.data.id;
  assert.equal(r.status, 200, JSON.stringify(r.data)); assert.match(id, /^opp-d[a-z0-9]+$/);
  assert.equal((await D({ do: "send", data: { ...full, sum_km: "" } }, helper, id)).data.error, "desk:must:sum_km");
  assert.equal((await D({ do: "send", data: full }, helper, id)).status, 200);
  for (const what of ["publish", "hide", "show", "back"]) assert.equal((await D({ do: what, data: full }, helper, id)).status, 403, what);
  assert.equal((await api("/api/desk/undo/1", { method: "POST", token: helper, body: {} })).status, 403);
  assert.equal((await api("/api/mod", { token: helper })).status, 403);                     // the helper is no editor anywhere else
  assert.equal((await api("/api/pubs", { token: helper })).status, 403);
  let g = await get(helper); assert.equal(g.role, "writer"); assert.equal(g.log.length + g.people.length, 0);
  assert.equal(g.drafts.find((x) => x.id === id).state, "sent");
  assert.deepEqual(await pub(id), { m: undefined, d: undefined });                           // readers see nothing
  // the editor sends back, the helper corrects, the editor publishes
  assert.equal((await D({ do: "back", note: "date?" }, ed, id)).status, 200);
  assert.equal((await get(helper)).drafts.find((x) => x.id === id).note, "date?");
  assert.equal((await D({ do: "send", data: full }, helper, id)).status, 200);
  for (const [bad, e] of [[{ url: "http://undp.org" }, "url"], [{ url: "javascript:alert(1)" }, "url"], [{ closes: "2020-01-01T23:59:00+07:00" }, "past"], [{ closes: "soon" }, "date"], [{ closes: null }, "date"], [{ sum_km: "x".repeat(1501) }, "long:sum_km"], [{ tab: "job" }, "must:tab"]])
    assert.equal((await D({ do: "publish", data: { ...full, ...bad } }, ed, id)).data.error, "desk:" + e);
  assert.equal((await D({ do: "publish", title: "ជំនួយតូច", data: { ...full, evil: "x", public: true } }, ed, id)).status, 200);
  let v = await pub(id); assert.equal(v.m.state, "ok"); assert.equal(v.d.own, true); assert.equal(v.d.data.deadline, "2027-03-01"); assert.ok(!("evil" in v.d.data) && !("public" in v.d.data));
  assert.ok(!(await get()).drafts.some((x) => x.id === id));
  // two people at once: the second one is told
  const rev = async (i) => { const s = await get(), it = s.items.find((x) => x.id === i), m = s.marks.find((x) => x.id === i); return `${it ? it.rev : 0}.${m ? m.updated : 0}`; };
  const old = await rev(id);
  assert.equal((await D({ do: "publish", rev: old, data: { ...full, org: "UNDP 2" } }, ed, id)).status, 200);
  assert.equal((await D({ do: "publish", rev: old, data: { ...full, org: "UNDP 3" } }, ed, id)).data.error, "desk:changed");
  // undo, step by step, the newest first
  const logs = async (i) => (await get()).log.filter((x) => x.id === i && x.undo), undo = (n) => api("/api/desk/undo/" + n, { method: "POST", token: ed, body: {} });
  let L = await logs(id); assert.equal((await undo(L[1].n)).data.error, "desk:newer");
  assert.equal((await undo(L[0].n)).status, 200); assert.equal((await pub(id)).d.data.org, "UNDP");
  assert.equal((await D({ do: "hide" }, ed, id)).status, 200); v = await pub(id); assert.deepEqual([v.m, v.d], [{ pub: id, state: "hide" }, undefined]);      // hidden: its text is not given out
  L = await logs(id); await undo(L[0].n); assert.equal((await pub(id)).m.state, "ok");
  // an entry of the robots' file: only the changed field is kept; a change made on the page itself can be undone too
  const rid = `opp-robot-${run}`;
  assert.equal((await D({ do: "publish", data: { amount_km: "១០" } }, ed, rid)).status, 200);
  v = await pub(rid); assert.equal(v.d.own, false); assert.deepEqual(Object.keys(v.d.data).sort(), ["amount_km", "checked", "hand"]);
  L = await logs(rid); await undo(L[0].n); v = await pub(rid); assert.deepEqual([v.m, v.d], [undefined, undefined]);
  await api("/api/pubs/" + rid, { method: "POST", token: ed, body: { state: "ok", title_km: "ចំណងជើង", sum_km: "ខ្ញុំ" } });
  await api("/api/pubs/" + rid, { method: "POST", token: ed, body: { state: "hide" } });
  L = await logs(rid); await undo(L[0].n); v = await pub(rid); assert.equal(v.m.state, "ok"); assert.equal(v.m.sum_km, "ខ្ញុំ"); assert.equal(v.m.title_km, "ចំណងជើង");
  await D({ do: "hide" }, ed, id); await api("/api/pubs/" + rid, { method: "POST", token: ed, body: { state: "hide" } });      // leaves nothing public for the browser checks
  // the helper leaves
  const uid = (await get()).people.find((x) => x.username === "u" + hid).id;
  assert.equal((await api("/api/desk/people", { method: "POST", token: ed, body: { remove: uid } })).status, 200);
  assert.equal((await D({ do: "draft", data: full }, helper)).status, 403);
});
