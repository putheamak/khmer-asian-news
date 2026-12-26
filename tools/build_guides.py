"""docs/guide/: public guide pages from guides.yaml (Mak, 26 Dec 2026). python3 tools/build_guides.py docs
Khmer first, English second, sources and date on every page. A draft page is for editors only (hidden text, noindex, no link to it)."""
import html, json, sys
from pathlib import Path
import yaml
DOCS = Path(sys.argv[1] if len(sys.argv) > 1 else "docs"); ROOT = Path(__file__).resolve().parents[1]
CFG = yaml.safe_load((ROOT / "guides.yaml").read_text(encoding="utf-8")); PL = json.loads((ROOT / "docs/ask-places.json").read_text(encoding="utf-8"))
e = lambda s: html.escape(str(s), quote=True); kd = lambda s: str(s).translate(str.maketrans("0123456789", "០១២៣៤៥៦៧៨៩"))
MK = "មករា កុម្ភៈ មីនា មេសា ឧសភា មិថុនា កក្កដា សីហា កញ្ញា តុលា វិច្ឆិកា ធ្នូ".split(); ME = "January February March April May June July August September October November December".split()
def day(d, km):
    p = str(d).split("-"); y, m = p[0], int(p[1]); n = str(int(p[2])) if len(p) > 2 else ""
    return (f"ថ្ងៃទី {kd(n)} ខែ{MK[m-1]} ឆ្នាំ {kd(y)}" if n else f"ខែ{MK[m-1]} ឆ្នាំ {kd(y)}") if km else f"{n} {ME[m-1]} {y}".strip()
def link(t):                                                        # phone numbers and web addresses in the text can be tapped
    import re
    t = e(t)
    t = re.sub(r"(?<![\w.])(1271|0\d{2} \d{3} \d{3,4})(?!\d)", lambda m: f'<a href="tel:{m[1].replace(" ", "")}">{m[1]}</a>', t)
    return re.sub(r"(?<![\w/.])((?:driverlicense\.mpwt|online\.gdi)\.gov\.kh)", r'<a href="https://\1/" target="_blank" rel="noopener">\1</a>', t)
I = {"id": '<rect x="3" y="5" width="18" height="14" rx="2.5"/><circle cx="8.5" cy="11" r="2"/><path d="M5.5 16c.6-1.5 1.7-2.2 3-2.2s2.400.7 3 2.2M14.500 10h3.500M14.500 13.500h3.500"/>',
     "pass": '<rect x="5" y="3" width="14" height="18" rx="2.500"/><circle cx="12" cy="10.500" r="3.500"/><path d="M8.500 10.500h7M12 7c1.300 1 1.300 6 0 7c-1.300-1-1.300-6 0-7M9 17.500h6"/>',
     "baby": '<path d="M6 3h9l4 4v14H6z"/><path d="M15 3v4h4"/><circle cx="12.500" cy="12" r="2.200"/><path d="M8.800 18c.6-2 2-2.900 3.700-2.900s3.100.9 3.700 2.900"/>',
     "car": '<path d="M4 16v-3.500l2-5.500h12l2 5.500V16z"/><path d="M4 12.500h16M5.500 16v2.500M18.500 16v2.500"/><path d="M7.500 14.300h.1M16.500 14.300h.1"/>',
     "map": '<path d="M12 21s-6.500-5.800-6.500-11a6.500 6.500 0 0 1 13 0c0 5.200-6.500 11-6.500 11z"/><circle cx="12" cy="10" r="2.400"/>',
     "go": '<path d="M9 6l6 6-6 6"/>', "warn": '<path d="M12 4 3 19.500h18z"/><path d="M12 10v4.500M12 17h.1"/>'}
svg = lambda k, n=22: f'<svg viewBox="0 0 24 24" width="{n}" height="{n}" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{I[k]}</svg>'
CSS = """:root{color-scheme:light dark;--bg:light-dark(#fff,#0d1226);--soft:light-dark(#f1f3f9,#161d38);--ink:light-dark(#0f1424,#eef0fa);--mute:light-dark(#566079,#9aa3c2);--line:light-dark(#dfe3ee,#28315a);--blue:light-dark(#0a2f9e,#8ea8ff);--gold:light-dark(#fff5d6,#3a3115);--goldt:light-dark(#5a4100,#f1d58a)}
*{box-sizing:border-box}[hidden]{display:none!important}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.8 "Kantumruy Pro",system-ui,sans-serif}a{color:var(--blue)}
.wrap{max-width:720px;margin:0 auto;padding:0 18px 64px}.top{display:flex;align-items:center;gap:12px;padding:12px 0;border-bottom:1px solid var(--line)}.top a{text-decoration:none}.brand{font-family:Moul,serif;font-size:19px}.sp{flex:1}.top .all{font-size:15px;min-height:44px;display:flex;align-items:center}
h1{font-size:clamp(24px,6vw,31px);line-height:1.5;margin:26px 0 10px;text-wrap:balance}h2{font-size:20px;line-height:1.5;margin:34px 0 8px}.short{font-size:18px;margin:0 0 18px}
.facts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));margin:0;border-top:1px solid var(--line)}.facts div{padding:10px 12px 10px 0;border-bottom:1px solid var(--line);min-width:0}.facts dt{color:var(--mute);font-size:14.5px}.facts dd{margin:0;font-weight:600;overflow-wrap:anywhere}@media(min-width:640px){.facts{grid-template-columns:repeat(4,minmax(0,1fr))}}
ol,ul{margin:0;padding-left:26px}li{margin:6px 0;padding-left:4px}ol li::marker{color:var(--blue);font-weight:700}p{margin:10px 0}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:16px}th,td{text-align:left;padding:9px 12px 9px 0;border-bottom:1px solid var(--line);vertical-align:top}th{color:var(--mute);font-weight:600;font-size:14.5px}
.num td:not(:first-child){white-space:nowrap}
.note{display:flex;gap:10px;background:var(--gold);color:var(--goldt);border-radius:12px;padding:12px 14px;margin:28px 0 0;font-size:16px}.note svg{flex:none;margin-top:4px}.note a{color:inherit}
.src{margin-top:34px;font-size:15px;color:var(--mute)}.src h2{font-size:17px;color:var(--ink);margin:0 0 4px}.src ul{padding-left:20px}
.find{background:var(--soft);border-radius:14px;padding:16px;margin-top:34px}.find h2{margin:0 0 4px}.find p{margin:0 0 10px;font-size:15px;color:var(--mute)}.sel{display:grid;gap:10px}@media(min-width:640px){.sel{grid-template-columns:repeat(3,1fr)}}select{font:inherit;color:inherit;width:100%;min-height:48px;padding:8px 12px;border:1px solid var(--line);border-radius:10px;background:var(--bg)}.hit{margin-top:14px}.hit b{display:block}.btn{display:inline-flex;align-items:center;gap:8px;min-height:46px;padding:8px 18px;margin:8px 8px 0 0;border-radius:999px;border:1px solid var(--blue);font-weight:600;text-decoration:none;background:var(--bg)}
.gov{list-style:none;padding:0;border-top:1px solid var(--line)}.gov li{margin:0;padding:10px 0;border-bottom:1px solid var(--line);display:grid;grid-template-columns:minmax(0,2fr) minmax(0,3fr);gap:2px 14px}.gov b{font-weight:600}.gov small{grid-column:2;color:var(--mute);font-size:14.5px;overflow-wrap:anywhere}
.en{border-top:3px solid var(--line);margin-top:48px;font-size:16px;line-height:1.7}.en h1{font-size:23px}.en .short{font-size:16.5px}
.more{list-style:none;padding:0;border-top:1px solid var(--line)}.more li{margin:0;padding:0;border-bottom:1px solid var(--line)}.more a{display:flex;align-items:center;gap:12px;min-height:56px;padding:8px 0;text-decoration:none;color:var(--ink);font-weight:600}.more a>svg:first-child{color:var(--blue);flex:none}.more a span{flex:1;min-width:0}
.draft{background:var(--gold);color:var(--goldt);border-radius:12px;padding:12px 16px;margin:16px 0 0;font-size:15.5px}.draft ul{padding-left:20px}footer{border-top:1px solid var(--line);margin-top:44px;padding-top:14px;display:flex;flex-wrap:wrap;gap:4px 16px;font-size:15px}footer a{color:var(--mute);text-decoration:none;min-height:40px;display:flex;align-items:center}
:focus-visible{outline:3px solid var(--blue);outline-offset:2px}"""
GATE = """<p id="gate" class="wrap" style="padding-top:28px">ទំព័រនេះជាសេចក្តីព្រាង សម្រាប់អ្នកកែសម្រួលប៉ុណ្ណោះ។ <a href="/">ត្រឡប់ទៅ តាព្រហ្ម</a></p>
<script>(async()=>{try{const s=localStorage.getItem("kan_session");if(!s)return;const a=location.hostname==="taprom.com"?location.origin:"https://khmerasian-api.putheamak.workers.dev",r=await fetch(a+"/api/me",{headers:{Authorization:"Bearer "+s}}),d=await r.json();if(d.user&&d.user.editor){document.getElementById("page").hidden=false;document.getElementById("gate").remove()}}catch(e){}})()</script>"""
FIND = """<section class="find" id="find"><h2>រកលេខប៉ុស្តិ៍នគរបាលរបស់អ្នក</h2><p>លេខទាំងនេះមកពីបញ្ជីឆ្នាំ ២០២០ ហើយអាចផ្លាស់ប្តូរ។ បើហៅមិនចូល សូមចុច «ផែនទី»។</p>
<div class="sel"><select id="fp" aria-label="រាជធានី ខេត្ត"><option value="">រាជធានី ខេត្ត…</option></select><select id="fd" aria-label="ក្រុង ស្រុក ខណ្ឌ" disabled><option value="">ក្រុង ស្រុក ខណ្ឌ…</option></select><select id="fc" aria-label="ឃុំ សង្កាត់" disabled><option value="">ឃុំ សង្កាត់…</option></select></div><div class="hit" id="hit" aria-live="polite"></div></section>
<script>(async()=>{const $=i=>document.getElementById(i),esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));let d;try{d=await(await fetch("/ask-places.json")).json()}catch(e){$("find").hidden=true;return}
const has=new Set(Object.keys(d.police).map(k=>k.length%2?"0"+k:k)),z=c=>c.length%2?"0"+c:c,pol=c=>d.police[c]||d.police[c.replace(/^0/,"")];
const fill=(el,l,t)=>{el.innerHTML=`<option value="">${t}</option>`+l.map(x=>`<option value="${x[0]}">${esc(x[1])}</option>`).join("");el.disabled=!l.length};
const P=d.P.filter(p=>[...has].some(k=>k.startsWith(z(p.c))));fill($("fp"),P.map(p=>[z(p.c),p.km]),"រាជធានី ខេត្ត…");
const show=(c,name,big)=>{const x=pol(c),q=(big?"អធិការដ្ឋាននគរបាល":"ប៉ុស្តិ៍នគរបាលរដ្ឋបាល")+name,map="https://www.google.com/maps/search/?api=1&query="+encodeURIComponent(q+" "+$("fp").selectedOptions[0].text);
 $("hit").innerHTML=`<b>${esc(q)}</b>`+(x?`<a class="btn" href="tel:${x.tel.split(/[\\/,]/)[0].replace(/\\D/g,"")}">${esc(x.tel)}</a>`:`<span>យើងខ្ញុំមិនទាន់មានលេខទេ។ </span>`)+`<a class="btn" href="${map}" target="_blank" rel="noopener">ផែនទី</a>`};
$("fp").onchange=()=>{const v=$("fp").value;$("hit").innerHTML="";fill($("fd"),v?d.D.filter(x=>z(x.c).startsWith(v)).map(x=>[z(x.c),x.km]):[],"ក្រុង ស្រុក ខណ្ឌ…");fill($("fc"),[],"ឃុំ សង្កាត់…")};
$("fd").onchange=()=>{const v=$("fd").value;$("hit").innerHTML="";fill($("fc"),v?d.C.filter(x=>z(x[0]).startsWith(v)).map(x=>[z(x[0]),x[1]]):[],"ឃុំ សង្កាត់…");if(v&&pol(v))show(v,$("fd").selectedOptions[0].text,true)};
$("fc").onchange=()=>{const v=$("fc").value;if(v)show(v,$("fc").selectedOptions[0].text)}})()</script>"""
def part(p, km):
    o = [f"<h2>{e(p['h'])}</h2>"]
    if p.get("steps"): o.append("<ol>" + "".join(f"<li>{link(x)}</li>" for x in p["steps"]) + "</ol>")
    if p.get("list"): o.append("<ul>" + "".join(f"<li>{link(x)}</li>" for x in p["list"]) + "</ul>")
    if p.get("table"): o.append(f'<div class="tw"><table{" class=num" if all(len(c) < 16 for r in p["table"][1:] for c in r[1:]) else ""}><thead><tr>' + "".join(f"<th>{e(c)}</th>" for c in p["table"][0]) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{link(c)}</td>" for c in r) + "</tr>" for r in p["table"][1:]) + "</tbody></table></div>")
    if p.get("p"): o.append(f"<p>{link(p['p'])}</p>")
    return "".join(o)
def governors(km):
    G = [o for o in PL["offices"] if "overnor" in o["en"]]; pro = [o for o in G if not o.get("khan")]; pp = next(o for o in pro if "Phnom Penh" in o["en"])
    pro = [pp] + sorted((o for o in pro if o is not pp), key=lambda o: o["en"])
    def row(o):
        place = o["km"].replace("អភិបាល", "", 1) if km else o["en"].replace("Governor of ", "")
        when = o.get("seen") or o.get("since"); host = o["url"].split("/")[2].removeprefix("www.").removeprefix("m.")
        said = (("ចាប់ពី" if not o.get("seen") else "ព័ត៌មាន") + day(when, True)) if km else (("since " if not o.get("seen") else "news of ") + day(when, False))
        name = o["name_km"] + (f" ({o['name_en']})" if o["name_en"] else "") if km else (o["name_en"] or o["name_km"])
        return f'<li><span>{e(place)}</span><b>{e(name)}</b><small>{e(said)} · <a href="{e(o["url"])}" target="_blank" rel="noopener">{e(host)}</a></small></li>'
    return (f"<h2>{'រាជធានី ខេត្ត' if km else 'Phnom Penh and the provinces'}</h2><ul class=\"gov\">" + "".join(map(row, pro)) + f"</ul><h2>{'ខណ្ឌនៃរាជធានីភ្នំពេញ' if km else 'Khans of Phnom Penh'}</h2><ul class=\"gov\">" + "".join(row(o) for o in G if o.get("khan")) + "</ul>")
def district_governors(km):                          # 26 Dec 23:33: the whole country, by province; "not found yet" is said openly
    o = []; K = set(PL["K"]); G = PL["G"]
    for P in PL["P"]:
        D = [d for d in PL["D"] if d["c"].zfill(4)[:2] == P["c"].zfill(2)]; cap = P["c"] == "12"; have = sum(d["c"] in G for d in D)
        head = (("រាជធានី" if cap else "ខេត្ត") + P["km"]) if km else P["en"]; num = (lambda n: str(n).translate(str.maketrans("0123456789", "០១២៣៤៥៦៧៨៩"))) if km else str
        o.append(f'<h2>{e(head)} <small>({num(have)}/{num(len(D))})</small></h2><ul class="gov">')
        for d in D:
            kind = 2 if cap else 1 if d["c"] in K else 0; place = ["ស្រុក", "ក្រុង", "ខណ្ឌ"][kind] + d["km"] if km else ("Khan " + d["en"] if cap else d["en"] + (" city" if kind else " district")); g = G.get(d["c"])
            if not g: o.append(f'<li><span>{e(place)}</span><b style="font-weight:400">{"មិនទាន់រកឃើញ" if km else "not found yet"}</b></li>'); continue
            host = g[3].split("/")[2].removeprefix("www.").removeprefix("m."); said = ("ព័ត៌មាន" if km else "news of ") + day(g[2], km)
            o.append(f'<li><span>{e(place)}</span><b>{e(("លោកស្រី " if g[1] == "F" else "លោក ") + g[0] if km else g[0])}</b><small>{e(said)} · <a href="{e(g[3])}" target="_blank" rel="noopener">{e(host)}</a></small></li>')
        o.append("</ul>")
    return "".join(o)
def body(g, km):
    t = g["km" if km else "en"]; o = [f"<h1>{e(t['title'])}</h1>" if km else f'<h1 id="en">{e(t["title"])}</h1>', f'<p class="short">{link(t["short"])}</p>']
    if t.get("facts"): o.append('<dl class="facts">' + "".join(f"<div><dt>{e(a)}</dt><dd>{link(b)}</dd></div>" for a, b in t["facts"]) + "</dl>")
    o += [part(p, km) for p in t["parts"]]
    if g.get("governors"): o.append(governors(km))
    if g.get("district_governors"): o.append(district_governors(km))
    if g.get("police") and km: o.append(FIND)
    if t.get("note"): o.append(f'<p class="note">{svg("warn")}<span>{link(t["note"])}</span></p>')
    return "".join(o)
def page(path, title, desc, inner, draft, url, ld=None):
    robots = "index, follow" if CFG["google"] and not draft else "noindex, nofollow"
    ld = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")}</script>' if ld and not draft else ""
    out = f"""<!DOCTYPE html>
<html lang="km"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} · តាព្រហ្ម</title><meta name="description" content="{e(desc)}"><meta name="robots" content="{robots}"><link rel="canonical" href="{e(url)}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="article"><meta property="og:url" content="{e(url)}"><meta property="og:image" content="https://taprom.com/icon-512.png"><link rel="icon" href="/logo-32.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Kantumruy+Pro:wght@400;600;700&family=Moul&display=swap" rel="stylesheet">{ld}
<style>{CSS}</style></head><body>{GATE if draft else ""}<div class="wrap" id="page"{" hidden" if draft else ""}>
<div class="top"><a class="brand" href="/">តាព្រហ្ម</a><span class="sp"></span><a class="all" href="/guide/">មគ្គុទ្ទេសក៍ទាំងអស់</a></div>
{inner}
<footer><a href="/about.html">អំពីយើងខ្ញុំ · About</a><a href="/policy.html">គោលការណ៍វិចារណកថា · Policy</a><a href="/privacy.html">ឯកជនភាព · Privacy</a><a href="/about.html#contact">រាយការណ៍កំហុស · Report an error</a></footer>
</div></body></html>
"""
    path.parent.mkdir(parents=True, exist_ok=True); path.write_text(out, encoding="utf-8")
G = CFG["guides"]; row = lambda g: f'<li><a href="/guide/{g["slug"]}/">{svg(g["icon"], 26)}<span>{e(g["km"]["title"])}</span>{svg("go", 18)}</a></li>'
for g in G:
    draft = g["status"] != "ok"; url = f"{CFG['site']}{g['slug']}/"; km = g["km"]
    src = "".join(f'<li><a href="{e(u)}" target="_blank" rel="noopener">{e(n)}</a>{" · " + day(d, True) if d else ""}</li>' for n, u, d in g["sources"])
    who = "ព័ត៌មាននេះបានពិនិត្យជាមួយប្រភព" if not draft else "ព័ត៌មាននេះបានអានពីប្រភព"
    inner = (f'<div class="draft"><b>សេចក្តីព្រាង — រង់ចាំម៉ាក់ពិនិត្យ</b><ul>' + "".join(f"<li>{link(x)}</li>" for x in g["review"]) + "</ul></div>" if draft else "") + "<article>" + body(g, True) \
        + f'<section class="src"><h2>{"ប្រភព" if src else "កាលបរិច្ឆេទ"}</h2>{"<ul>" + src + "</ul>" if src else ""}<p>{who} {day(g["checked"], True)}។ តាព្រហ្ម មិនមែនជាការិយាល័យរដ្ឋទេ។ · <a href="#en">Read in English</a></p></section>' \
        + "</article>" + f'<article class="en" lang="en">{body(g, False)}<p class="src">Read from the sources on {day(g["checked"], False)}. Taprom is not a government office.</p></article>'
    others = [x for x in G if x is not g and (draft or x["status"] == "ok")]
    if others: inner += f'<h2>មគ្គុទ្ទេសក៍ផ្សេងទៀត</h2><ul class="more">{"".join(map(row, others))}</ul>'
    page(DOCS / "guide" / g["slug"] / "index.html", km["title"], km["desc"], inner, draft, url,
         {"@context": "https://schema.org", "@type": "Article", "headline": km["title"], "description": km["desc"], "inLanguage": "km", "dateModified": g["checked"], "mainEntityOfPage": url, "publisher": {"@type": "Organization", "name": "Taprom", "url": "https://taprom.com/"}})
opened = [g for g in G if g["status"] == "ok"]; alld = not opened
page(DOCS / "guide" / "index.html", "មគ្គុទ្ទេសក៍សេវា និងឯកសារ", "មគ្គុទ្ទេសក៍ខ្លីៗជាភាសាខ្មែរ អំពីឯកសារ និងសេវារដ្ឋនៅកម្ពុជា ជាមួយប្រភព និងកាលបរិច្ឆេទ។",
     f'<h1>មគ្គុទ្ទេសក៍សេវា និងឯកសារ</h1><p class="short">ចម្លើយខ្លីៗ ងាយយល់ ជាមួយប្រភព និងកាលបរិច្ឆេទ។<br><span lang="en">Short guides to documents and public services in Cambodia.</span></p><ul class="more">{"".join(map(row, opened or G))}</ul>', alld, CFG["site"])
# only pages that are open AND shown to Google are listed for search engines
(DOCS / "guide" / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"  <url><loc>{CFG['site']}{g['slug']}/</loc><lastmod>{g['checked']}</lastmod></url>\n" for g in opened if CFG["google"]) + "</urlset>\n", encoding="utf-8")
print(len(G), "guides,", len(opened), "open, google:", CFG["google"])
