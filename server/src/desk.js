// 31 Dec 2026 (Mak): the Desk — the site's content kept by people, with forms instead of code (page: docs/desk/).
// Rules: 1. only an editor (owner) publishes, hides, undoes and names helpers; a helper ("writer") writes drafts and sends them.
//        2. what a person wrote wins over the robots' files, field by field; a robot never writes here.
//        3. every change is in desk_log with the state before it, so everything can be undone.
// A new kind of content = one entry in KINDS + one form in docs/desk/index.html.
const err = (code, status = 400) => Object.assign(new Error("desk:" + code), { status });
const now = () => Math.floor(Date.now() / 1000);
const TEXT = { org: 160, title: 300, title_km: 400, who_km: 400, who_en: 400, amount_km: 400, amount_en: 400, sum_km: 1500, sum_en: 1500, note_km: 700, note_en: 700, when_km: 200, when_en: 200 };
const WHEN = ["closes", "deadline", "always", "ask", "soon"];
const MUST = ["tab", "org", "title", "title_km", "url", "who_km", "amount_km", "sum_km"];

// strict = it goes public now; a draft may be half finished
export function cleanOpp(d, { own, strict }) {
  const o = {};
  for (const k in TEXT) if (k in d) { const v = String(d[k] ?? "").replace(/[ \t]+/g, " ").trim(); if (v.length > TEXT[k]) throw err("long:" + k); o[k] = v; }
  if ("tab" in d) { if (!["fund", "study"].includes(d.tab)) throw err("must:tab"); o.tab = d.tab; }
  if ("url" in d) {
    o.url = String(d.url ?? "").trim().slice(0, 600);
    if (strict || o.url) { let u = null; try { u = new URL(o.url); } catch { /* not a link */ } if (!u || u.protocol !== "https:" || !u.hostname.includes(".") || u.username) { if (strict) throw err("url"); } }
  }
  if (WHEN.some((k) => k in d)) {
    for (const k of WHEN) o[k] = null;
    if (d.closes) {
      const t = Date.parse(d.closes);
      if (!/^\d{4}-\d\d-\d\dT\d\d:\d\d:00\+07:00$/.test(d.closes) || !(t > 0)) throw err("date");
      if (strict && t <= Date.now()) throw err("past");
      o.closes = d.closes; o.deadline = d.closes.slice(0, 10);
    } else if (d.always) o.always = true; else if (d.soon) o.soon = true; else if (d.ask) o.ask = true;
  }
  if (strict) {
    for (const k of MUST) if (own ? !o[k] : k in o && !o[k]) throw err("must:" + k);
    if (own && !(o.closes || o.always || o.soon || o.ask)) throw err("date");
    if (o.soon && !o.when_km && (own || "when_km" in o)) throw err("must:when_km");
  }
  return o;
}
const KINDS = { opp: { id: /^opp-[a-z0-9-]{3,56}$/, clean: cleanOpp } };

const parse = (s) => { try { return JSON.parse(s); } catch { return {}; } };
async function snap(db, kind, id) {
  const [i, m, t] = await db.batch([
    db.prepare("SELECT own, data, rev FROM desk_items WHERE kind = ? AND id = ?").bind(kind, id),
    db.prepare("SELECT state, sum_km, sum_en, updated FROM pub_marks WHERE pub = ?").bind(id),
    db.prepare("SELECT title_km FROM pub_titles WHERE pub = ?").bind(id)]);
  const it = i.results[0], mk = m.results[0];
  return { item: it ? { own: it.own, data: parse(it.data), rev: it.rev } : null, mark: mk || null, title_km: t.results[0]?.title_km || null, rev: `${it?.rev || 0}.${mk?.updated || 0}` };
}
const logRow = (db, kind, id, title, action, before, uid) => db.prepare("INSERT INTO desk_log (kind, id, title, action, before, by_user, created) VALUES (?, ?, ?, ?, ?, ?, ?)")
  .bind(kind, id, String(title || "").slice(0, 200) || null, action, before ? JSON.stringify(before) : null, uid, now());
const markRow = (db, id, state, km, en, uid) => db.prepare("INSERT INTO pub_marks (pub, state, sum_km, sum_en, by_user, updated) VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(pub) DO UPDATE SET state = excluded.state, sum_km = excluded.sum_km, sum_en = excluded.sum_en, by_user = excluded.by_user, updated = MAX(excluded.updated, pub_marks.updated + 1)")
  .bind(id, state, km || null, en || null, uid, now());
const itemRow = (db, kind, id, own, data, uid) => db.prepare("INSERT INTO desk_items (kind, id, own, data, rev, by_user, updated) VALUES (?, ?, ?, ?, 1, ?, ?) ON CONFLICT(kind, id) DO UPDATE SET own = excluded.own, data = excluded.data, rev = desk_items.rev + 1, by_user = excluded.by_user, updated = excluded.updated")
  .bind(kind, id, own ? 1 : 0, JSON.stringify(data), uid, now());

// the edits/hides made on the Opportunities page itself are in the same history (called by pubMarks)
export async function deskBefore(env, id, state, uid) {
  if (!KINDS.opp.id.test(id)) return;
  const b = await snap(env.DB, "opp", id);
  await logRow(env.DB, "opp", id, b.title_km || b.item?.data.title_km, state === "hide" ? "hide" : state === "ok" ? "publish" : "edit", b, uid).run();
}
// for the pages: what people wrote. public = only what is approved
export async function deskOver(env, all) {
  const r = await env.DB.prepare(`SELECT i.id, i.own, i.data FROM desk_items i ${all ? "" : "JOIN pub_marks m ON m.pub = i.id AND m.state = 'ok'"} WHERE i.kind = 'opp'`).all();
  return r.results.map((x) => ({ id: x.id, own: !!x.own, data: parse(x.data) }));
}

export async function deskRoute(req, env, me, m, p, { owner, json, tell }) {
  const db = env.DB;
  if (!me) throw err("signin", 401);
  if (!owner && !(await db.prepare("SELECT role FROM desk_people WHERE user_id = ?").bind(me.id).first())) throw err("closed", 403);
  let mm;
  if (m === "GET" && p === "/api/desk") {
    const q = [
      db.prepare("SELECT i.id, i.own, i.data, i.rev, i.updated, u.name AS by_name FROM desk_items i LEFT JOIN users u ON u.id = i.by_user WHERE i.kind = 'opp'"),
      db.prepare("SELECT m.pub AS id, m.state, m.sum_km, m.sum_en, m.updated, t.title_km FROM pub_marks m LEFT JOIN pub_titles t ON t.pub = m.pub WHERE m.pub LIKE 'opp-%'"),
      db.prepare("SELECT d.id, d.own, d.data, d.state, d.note, d.updated, d.by_user, u.name AS by_name FROM desk_drafts d LEFT JOIN users u ON u.id = d.by_user WHERE d.kind = 'opp' ORDER BY d.updated DESC")];
    if (owner) q.push(db.prepare("SELECT l.n, l.kind, l.id, l.title, l.action, l.before IS NOT NULL AS undo, l.created, u.name AS by_name FROM desk_log l LEFT JOIN users u ON u.id = l.by_user ORDER BY l.n DESC LIMIT 80"),
      db.prepare("SELECT d.user_id AS id, d.role, d.created, u.name, u.username FROM desk_people d JOIN users u ON u.id = d.user_id ORDER BY d.created"));
    const r = (await db.batch(q)).map((x) => x.results);
    return json({ role: owner ? "owner" : "writer", me: { id: me.id, name: me.name }, items: r[0].map((x) => ({ ...x, data: parse(x.data) })), marks: r[1],
      drafts: r[2].map(({ by_user, ...x }) => ({ ...x, data: parse(x.data), mine: by_user === me.id })), log: r[3] || [], people: r[4] || [] }, 200, { "Cache-Control": "no-store" });
  }
  if (m !== "POST") throw err("missing", 404);
  const b = await req.json().catch(() => ({}));

  if (p === "/api/desk/people") {
    if (!owner) throw err("owner", 403);
    if (b.remove) {
      const u = await db.prepare("SELECT name FROM users WHERE id = ?").bind(+b.remove).first();
      await db.batch([db.prepare("DELETE FROM desk_people WHERE user_id = ?").bind(+b.remove), logRow(db, "people", String(+b.remove), u?.name, "person_out", null, me.id)]);
      return json({ ok: true });
    }
    const name = String(b.username || "").trim().replace(/^@/, "").toLowerCase();
    if (!name) throw err("person");
    const f = (await db.prepare("SELECT u.id, u.name, u.banned, c.adult FROM users u LEFT JOIN consents c ON c.user_id = u.id WHERE LOWER(u.username) = ? LIMIT 2").bind(name).all()).results;
    if (f.length !== 1 || f[0].banned) throw err("person", 404);
    if (!f[0].adult) throw err("adult");
    if ((await db.prepare("SELECT COUNT(*) AS n FROM desk_people").first()).n >= 10) throw err("many", 429);
    await db.batch([db.prepare("INSERT OR IGNORE INTO desk_people (user_id, role, added_by, created) VALUES (?, 'writer', ?, ?)").bind(f[0].id, me.id, now()), logRow(db, "people", String(f[0].id), f[0].name, "person_in", null, me.id)]);
    return json({ ok: true, name: f[0].name });
  }
  if ((mm = p.match(/^\/api\/desk\/undo\/(\d{1,9})$/))) {
    if (!owner) throw err("owner", 403);
    const l = await db.prepare("SELECT * FROM desk_log WHERE n = ?").bind(+mm[1]).first();
    if (!l || !l.before || !KINDS[l.kind]) throw err("missing", 404);
    const last = await db.prepare("SELECT MAX(n) AS n FROM desk_log WHERE kind = ? AND id = ? AND before IS NOT NULL").bind(l.kind, l.id).first();
    if (last.n !== l.n) throw err("newer", 409);                       // step by step: the newest change of an entry first
    const was = parse(l.before), cur = await snap(db, l.kind, l.id), q = [];
    if (was.item) q.push(itemRow(db, l.kind, l.id, was.item.own, was.item.data, me.id));
    else if (cur.item && !cur.item.own) q.push(db.prepare("DELETE FROM desk_items WHERE kind = ? AND id = ?").bind(l.kind, l.id));
    const state = !was.item && cur.item?.own ? "hide" : was.mark?.state || "draft";      // the first publishing of an entry made by hand: it is hidden, not lost
    q.push(markRow(db, l.id, state, was.mark?.sum_km, was.mark?.sum_en, me.id));
    q.push(was.title_km ? db.prepare("INSERT INTO pub_titles (pub, title_km, by_user, updated) VALUES (?, ?, ?, ?) ON CONFLICT(pub) DO UPDATE SET title_km = excluded.title_km").bind(l.id, was.title_km, me.id, now()) : db.prepare("DELETE FROM pub_titles WHERE pub = ?").bind(l.id));
    q.push(logRow(db, l.kind, l.id, l.title, "undo", cur, me.id));
    await db.batch(q);
    return json({ ok: true, state });
  }
  if ((mm = p.match(/^\/api\/desk\/(\w+)\/([a-z0-9-]{3,60})$/)) && KINDS[mm[1]]) {
    const kind = mm[1], K = KINDS[kind], fresh = mm[2] === "new", id = fresh ? `opp-d${Date.now().toString(36)}${Math.random().toString(36).slice(2, 5)}` : mm[2];
    if (!K.id.test(id)) throw err("missing", 404);
    const cur = await snap(db, kind, id), dr = await db.prepare("SELECT * FROM desk_drafts WHERE kind = ? AND id = ?").bind(kind, id).first();
    const own = !!(fresh || cur.item?.own || dr?.own), title = String(b.title || "").slice(0, 200);
    if (b.do === "draft" || b.do === "send") {
      if (dr && dr.by_user !== me.id && !owner) throw err("busy", 409);
      const d = K.clean(b.data || {}, { own, strict: b.do === "send" });
      if (fresh && (await db.prepare("SELECT COUNT(*) AS n FROM desk_drafts WHERE by_user = ?").bind(me.id).first()).n >= 40) throw err("many", 429);
      const st = b.do === "send" ? "sent" : dr && owner && dr.by_user !== me.id ? dr.state : "draft";
      await db.batch([
        db.prepare("INSERT INTO desk_drafts (kind, id, own, data, state, note, by_user, updated) VALUES (?, ?, ?, ?, ?, NULL, ?, ?) ON CONFLICT(kind, id) DO UPDATE SET data = excluded.data, state = excluded.state, note = NULL, updated = excluded.updated")
          .bind(kind, id, own ? 1 : 0, JSON.stringify(d), st, me.id, now()),
        ...(b.do === "send" ? [logRow(db, kind, id, title, "send", null, me.id)] : [])]);
      if (b.do === "send" && !owner && dr?.state !== "sent") tell(`📝 ${me.name}: ${title || id}\nhttps://taprom.com/desk/#opp/${id}`);
      return json({ ok: true, id });
    }
    if (b.do === "drop") {
      if (!dr) throw err("missing", 404);
      if (dr.by_user !== me.id && !owner) throw err("owner", 403);
      await db.batch([db.prepare("DELETE FROM desk_drafts WHERE kind = ? AND id = ?").bind(kind, id), logRow(db, kind, id, title, "drop", null, me.id)]);
      return json({ ok: true });
    }
    if (!owner) throw err("owner", 403);
    if (b.do === "back") {
      if (!dr) throw err("missing", 404);
      await db.batch([db.prepare("UPDATE desk_drafts SET state = 'back', note = ?, updated = ? WHERE kind = ? AND id = ?").bind(String(b.note || "").trim().slice(0, 500) || null, now(), kind, id), logRow(db, kind, id, title, "back", null, me.id)]);
      return json({ ok: true });
    }
    if (!fresh && b.rev !== undefined && b.rev !== cur.rev) throw err("changed", 409);   // somebody else changed it while this form was open
    if (b.do === "publish") {
      const d = K.clean(b.data || {}, { own, strict: true });
      d.checked = new Date(Date.now() + 7 * 3600e3).toISOString().slice(0, 10); d.hand = true;
      await db.batch([itemRow(db, kind, id, own, d, me.id), markRow(db, id, "ok", null, null, me.id), db.prepare("DELETE FROM pub_titles WHERE pub = ?").bind(id),
        db.prepare("DELETE FROM desk_drafts WHERE kind = ? AND id = ?").bind(kind, id), logRow(db, kind, id, title, "publish", cur, me.id)]);
      return json({ ok: true, id });
    }
    if (b.do === "hide" || b.do === "show") {
      await db.batch([markRow(db, id, b.do === "hide" ? "hide" : "ok", cur.mark?.sum_km, cur.mark?.sum_en, me.id), logRow(db, kind, id, title, b.do, cur, me.id)]);
      return json({ ok: true, id });
    }
  }
  throw err("missing", 404);
}
