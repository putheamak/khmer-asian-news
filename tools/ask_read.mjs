// prints the words around the governors' offices in given newspaper stories (WordPress API), to settle who holds a post after a reshuffle. ONLY = "host/id host/id"
const UA = { "User-Agent": "TapromBot/1.0 (+https://taprom.com/)" };
for (const p of process.env.ONLY.split(/[ ,]+/)) { const [h, id] = p.split("/"), H = { k: "https://www.kampucheathmey.com", s: "https://sppthmey.com.kh", h: "https://kohsantepheapdaily.com.kh", f: "https://flashnewsdaily.com.kh", j: "https://www.jianhuadaily.com" }[h];
  try { const x = await (await fetch(`${H}/wp-json/wp/v2/posts/${id}?_fields=title,content,date,link`, { headers: UA })).json(), t = (x.title.rendered + " . " + x.content.rendered).replace(/<[^>]+>/g, " ").replace(/&[a-z#0-9]+;|[\u200b\s]+/g, " "); let last = 0, o = [];
    for (const m of t.matchAll(/អភិបាល ?(ស្តីទី ?)?(នៃ ?គណៈ ?អភិបាល ?)?(ស្រុក|ក្រុង|ខណ្ឌ)/g)) { if (m.index < last) continue; o.push(t.slice(Math.max(0, m.index - 70), last = m.index + 110)); if (o.length > 9) break; }
    console.log(`DIS READ ${p} ${x.date?.slice(0, 10)} «${x.title.rendered.slice(0, 150)}» ${o.join(" … ")}`); } catch (e) { console.log(`DIS READ ${p} ${e}`); }
  await new Promise((f) => setTimeout(f, 700)); }
