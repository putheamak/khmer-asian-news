"""28 Dec (Mak): pages of nssf.gov.kh/health-facilities saved in his own browser (Ctrl+S) → every partner place once, with its map point.
The site repeats 11 of 12 cards on each scroll. No scripts of the page are run. Use: python3 -I tools/nssf_html.py page.html > province.json"""
import html, json, re, sys
KIND = {"មន្ទីរពេទ្យជាតិ": "N", "មន្ទីរពេទ្យបង្អែក": "H", "មណ្ឌលសុខភាព": "C", "គ្លីនិកឯកជន": "P"}
clean = lambda t: re.sub(r"\s+", " ", re.sub(r"[\u200b-\u200d\ufeff]", "", html.unescape(re.sub(r"<!--.*?-->|<[^>]+>", " ", t, flags=re.S)))).strip()

def cards(page):
    out, seen, order = [], set(), []
    for b in page.split('class="cus-hf-box"')[1:]:
        name = clean(re.search(r'font-weight:bold[^>]*>(.*?)</div>', b, re.S).group(1))
        ps = [clean(x) for x in re.findall(r'<p class="p-ann[^>]*>(.*?)</p>', b, re.S)]
        kind = next((p.split("៖", 1)[1].strip() for p in ps if p.startswith("ប្រភេទ")), ""); addr = next((p.split("៖", 1)[1].strip() for p in ps if "ស័យដ្ឋាន" in p[:12]), "")
        q = re.search(r"google\.com/maps\?q=([\d.]+)\s*,\s*([\d.]+)", html.unescape(b)); rest = [p for p in ps if not p.startswith("ប្រភេទ") and "ស័យដ្ឋាន" not in p[:12]]
        order.append(name)
        if (name, addr) in seen: continue
        seen.add((name, addr)); out.append({"km": name, "t": KIND.get(kind, "?" + kind), "a": addr, "pos": [float(q[1]), float(q[2])] if q else None, **({"more": rest} if rest else {})})
    return out, order

if __name__ == "__main__":
    out, order = cards(open(sys.argv[1], encoding="utf-8").read())
    print(json.dumps(out, ensure_ascii=False, indent=0)); print(len(order), "cards,", len(out), "places", file=sys.stderr)
