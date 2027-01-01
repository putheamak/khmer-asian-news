"""Stand-in for Gemini and for the site's JSON files — LOCAL TESTS ONLY (port 8790).
 - topic names: Khmer អប់រំ → Education, English → Khmer (20 Dec member topics)
 - «សួរតាព្រហ្ម» (22 Dec): answers from source [1] when the question is about a visa; otherwise "not covered"
 - GET /ask-library.json and /radar-new.json: small fixtures (server/.dev.vars: ASK_SITE=http://127.0.0.1:8790/)
Run: python3 tools/local/fakegem.py &"""
import http.server, json, os, re, time
T = {"អប់រំ": "Education", "បដិសណ្ឋារកិច្ច និងការស្នាក់នៅ": "Hospitality & Stays", "Agro-business": "កសិពាណិជ្ជកម្ម"}
LIB = {"updated": "2026-12-22T00:00:00+00:00", "docs": [
    {"name": "General Department of Immigration", "url": "https://www.immigration.gov.kh/", "lang": "en", "kind": "official", "checked": "2026-12-22",
     "chunks": ["Visa extension for foreigners: apply at the immigration office with your passport, visa extension form and photo. Ordinary visa extension and tourist visa extension procedures."]},
    {"name": "Online Business Registration", "url": "https://registrationservices.gov.kh/", "lang": "en", "kind": "official", "checked": "2026-12-22",
     "chunks": ["Register your business online through the single portal. Business registration with the Ministry of Commerce and tax registration."]},
    {"name": "NSSF for self-employed people", "url": "https://example.org/nssf", "lang": "en", "kind": "draft", "topic": "nssf", "level": "reported", "checked": "2026-12-25",
     "chunks": ["Payment: KHR 15,600 a month."]}]}
RADAR = {"stories": [{"key": "abc1234567", "title": "Rice exports rise", "title_en": "Rice exports rise", "brief_en": "Cambodia rice exports rose this year.", "published": "2026-12-22T00:00:00+00:00"}]}
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, obj):
        out = json.dumps(obj).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(out)
    def do_GET(self):
        if "/w/api.php" in self.path:                       # Wikipedia stand-in (WIKI_BASE=http://127.0.0.1:8790/)
            from urllib.parse import unquote
            q = unquote(self.path).lower()
            pages = {}
            if "market" in q or "ផ្សារ" in q:
                pages = {"1": {"title": "Central Market (Phnom Penh)", "fullurl": "https://en.wikipedia.org/wiki/Central_Market_(Phnom_Penh)",
                               "extract": "The Central Market (Phsar Thmei) is a large market in Daun Penh district of Phnom Penh, built in 1937 in Art Deco style with a central dome."}}
            return self.send({"query": {"pages": pages}} if pages else {})
        if self.path.startswith("/oa/authors"):             # OpenAlex stand-in (26 Dec)
            ok = "sithirith" in self.path.lower()
            return self.send({"results": [{"id": "https://openalex.org/A5090781231", "display_name": "Mak Sithirith", "works_count": 74, "last_known_institutions": [{"display_name": "Cambodia Development Resource Institute"}], "topics": [{"display_name": "Transboundary Water Resource Management"}]}] if ok else []})
        if self.path.startswith("/ask-places.json"): return self.send(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "ask-places.json"), encoding="utf-8")))
        if self.path.startswith("/ask-services.json"): return self.send(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "ask-services.json"), encoding="utf-8")))
        if self.path.startswith("/osm/search"):             # OpenStreetMap stand-in (26 Dec)
            return self.send([{"name": "AEON Mall 2", "display_name": "AEON Mall 2, Street 1003, Sangkat Phnom Penh Thmei, Khan Sen Sok, Phnom Penh, 120801, Cambodia", "lat": "11.60", "lon": "104.88", "osm_type": "way", "osm_id": 1, "extratags": {"website": "https://www.aeonmall-sensokcity.com/"}}] if "AEON" in self.path else [])
        if self.path.startswith("/tg-last/"): return self.send({"text": getattr(H, "tg", {}).get(self.path[9:], "")})      # 31 Dec: the last message "sent" by Telegram
        if self.path == "/web-asked": return self.send(getattr(H, "web", []))
        if self.path.startswith("/oa/works"): return self.send({"results": [{"title": "Tonle Sap Lake, Cambodia", "publication_year": 2015}]})
        if self.path.startswith("/ask-library.json"): return self.send(LIB)
        if self.path.startswith("/radar-new.json"): return self.send(RADAR)
        if self.path.startswith("/opportunities.json"):              # 2 Jan 2027: the Share kit; two calls of its own that never close
            base = {"tab": "fund", "org": "Test Org", "url": "https://example.org/x", "who_km": "អ្នកណាក៏បាន", "amount_km": "១,០០០ ដុល្លារ", "sum_km": "សង្ខេប។", "deadline": "2099-03-08", "closes": "2099-03-08T17:00:00+07:00"}
            return self.send({"items": [{**base, "id": "opp-kit-open", "title_km": "ឱកាសសាកល្បង", "title": "Test call", "public": True, "deadline": "2099-03-07"}, {**base, "id": "opp-kit-waits", "title_km": "រង់ចាំ", "title": "Waiting"},
                                        {**base, "id": "opp-kit-closed", "title_km": "ចប់", "title": "Closed", "public": True, "closes": "2020-01-01T00:00:00+07:00"}]})
        if self.path.startswith("/publications.json"):               # the real list (25 Dec)
            import pathlib
            return self.send(json.loads((pathlib.Path(__file__).resolve().parents[2] / "docs/publications.json").read_text(encoding="utf-8")))
        self.send_response(404); self.end_headers()
    def ask23(self, p):
        """23 Dec format: MODE / ANSWER / NEXT (one call)."""
        q = p.split("Question: ")[1].split("\n")[0].lower()
        talk = p.split("Conversation so far")[1].split("Question: ")[0].lower() if "Conversation so far" in p else ""
        official = "touches official matters" in p or "question about an official service" in p
        def src(rx):
            m = re.search(rx, p, re.M)
            return int(m.group(1)) if m else None
        web = src(r"^\[(\d+)\] WEB PAGE: ")
        if web and "governor" in q: return "MODE: none\nANSWER:\nThe pages name only a deputy.\nNEXT:\n"
        if web: return f"MODE: sourced\nANSWER:\nFrom the page: {'3,900 riel a litre' if 'petrol' in q else '9:00, 12:00 and 15:00'} [{web}].\n(This information is as of {time.strftime('%Y-%m-%d', time.gmtime(time.time() + 25200))})\nNEXT:\n- Diesel price?"
        if "boat to the island" in q: return "MODE: web: ferry times Sihanoukville Koh Rong\nANSWER:\n" if "web:<search words>" in p else "MODE: general\nANSWER:\nI am not sure of the times.\nNEXT:\n"
        if "umbrella plan" in q and "an official service" not in p: return "MODE: service:nssf\nANSWER:\n"      # the assistant asks for that service's sources
        if q.strip() in ("hello", "សួស្តី"): return "MODE: chat\nANSWER:\nHello! How can I help?\nNEXT:\n"
        wk, imm, note = src(r"^\[(\d+)\] Wikipedia"), src(r"^\[(\d+)\] General Department of Immigration"), src(r"^\[(\d+)\] Passport office")
        nxt = "NEXT:\n- What documents do I need?\n- Where is the office?\n- How long does it take?"
        if wk and ("market" in q or "ផ្សារ" in q or "market" in talk):
            return f"MODE: sourced\nANSWER:\nThe Central Market (Phsar Thmei) is in Daun Penh district [{wk}]. It was built in 1937 [{wk}].\n{nxt}"
        dr = src(r"^\[(\d+)\] REPORTED: NSSF")
        if dr:
            return f"MODE: sourced\nANSWER:\nAs reported, 15,600 riel a month [{str(dr).translate(str.maketrans("0123456789", "០១២៣៤៥៦៧៨៩"))}].\n{nxt}"
        if note and "office hours" in q:
            return f"MODE: sourced\nANSWER:\nThe passport office is open Monday to Friday [{note}].\n{nxt}"
        if imm and ("visa" in q or "ទិដ្ឋាការ" in q):
            return f"MODE: sourced\nANSWER:\nApply at the immigration office with your passport and the extension form [{imm}]. Rules can change: please confirm with the office.\n{nxt}"
        if "prime minister" in q or "election" in q or "នាយករដ្ឋមន្ត្រី" in q:
            return "MODE: refused\nANSWER:\nThis desk does not cover politics.\nNEXT:\n"
        if official:
            return f"MODE: general\nANSWER:\nThe fee is USD 99 [2].\n{nxt}"        # the server must NOT show a guessed amount in an official matter
        return "MODE: general\nANSWER:\nAngkor Wat was built in the early 12th century [3].\nNEXT:\n- Who built Angkor Wat?\n- How do I get there from Phnom Penh?\n- When is the best time to visit?"
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path.startswith("/bot") and self.path.endswith("/sendMessage"):      # Telegram stand-in (31 Dec); person 999 never pressed START
            if str(b.get("chat_id", "")).startswith("999"): self.send_response(403); self.end_headers(); return
            H.tg = {**getattr(H, "tg", {}), str(b.get("chat_id")): b.get("text", "")}; return self.send({"ok": True})
        if self.path == "/search":                           # Tavily stand-in (26 Dec 14:36)
            q = b["query"].lower(); H.web = getattr(H, "web", []) + [b["query"]]
            hit = {"petrol": ("Petrol price in Cambodia", "https://www.oknha.news/social-eco/268592", "Regular petrol costs 3,900 riel a litre from 21 December to 1 January, the ministry said on Sunday."),
                   "ferry": ("Ferry timetable", "https://ferry.example.org/koh-rong", "Ferries leave Sihanoukville for Koh Rong at 9:00, 12:00 and 15:00 every day of the week."),
                   "tuol kouk": ("Khan Tuol Kouk news", "https://news.example.org/1", "Mr Chan Kunthet, deputy governor of Khan Tuol Kouk, visited the market on 23 October 2026 with officials.")}
            r = [v for k, v in hit.items() if k in q]
            return self.send({"results": [{"title": t, "url": u, "content": c, "score": 0.9} for t, u, c in r] + [{"title": "x", "url": "https://www.facebook.com/x", "content": "petrol " * 30, "score": 0.9}]})
        p = b["contents"][0]["parts"][0]["text"]
        if "Which place in Cambodia" in p:
            return self.send({"candidates": [{"content": {"parts": [{"text": "AEON Mall 2, Phnom Penh" if "អ៊ីអន" in p.split("Last question:")[1] else "NONE"}]}}]})
        if "Which real person is the last question about" in p:
            last = p.split("Last question:")[1]
            who = "Mak Sitthirith | Mak Sithirith" if "សិទ្ធិរិទ្ធ" in p else "Sok Nobody" if "Nobody" in last else "NONE"
            return self.send({"candidates": [{"content": {"parts": [{"text": who}]}}]})
        if "about a real person" in p and "Reply in EXACTLY" in p and "streamGenerateContent" not in self.path:
            n = re.search(r"^\[(\d+)\] OpenAlex", p, re.M).group(1)
            return self.send({"candidates": [{"content": {"parts": [{"text": f"MODE: sourced\nANSWER:\nលោក Mak Sithirith ជាអ្នកស្រាវជ្រាវអំពីទឹក [{n}]។\nNEXT:\n- ស្នាដៃអ្វីខ្លះ?"}]}}]})
        if "Reply in EXACTLY this format" in p:
            txt = self.ask23(p)
            if "streamGenerateContent" in self.path:            # SSE in small pieces — a "[1]" is split on purpose
                self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
                import time
                for i in range(0, len(txt), 7):
                    piece = txt[i:i + 7]
                    self.wfile.write(("data: " + json.dumps({"candidates": [{"content": {"parts": [{"text": piece}]}}]}) + "\r\n\r\n").encode()); self.wfile.flush()
                    time.sleep(0.02)
                return
            return self.send({"candidates": [{"content": {"parts": [{"text": txt}]}}]})
        if "from your own knowledge" in p:                  # «សួរតាព្រហ្ម» general answer (22 Dec 20:39)
            q = p.split("Question: ")[1].split("\n")[0].lower()
            if "prime minister" in q or "election" in q or "នាយករដ្ឋមន្ត្រី" in q:
                ans = {"answer": "This desk does not cover politics.", "refused": True}
            else:
                ans = {"answer": "Angkor Wat was built in the early 12th century [3].", "refused": False}
            return self.send({"candidates": [{"content": {"parts": [{"text": json.dumps(ans)}]}}]})
        if "Question: " in p:
            q = p.split("Question: ")[1].split("\n")[0].lower()
            m = re.search(r"^\[(\d+)\] Wikipedia", p, re.M)
            talk = p.split("Conversation so far")[1].lower() if "Conversation so far" in p else ""
            if m and ("market" in q or "ផ្សារ" in q or "market" in talk):
                k = int(m.group(1))
                ans = {"answer": f"The Central Market (Phsar Thmei) is in Daun Penh district [{k}].", "used": [k], "covered": True}
            elif "office hours" in q and re.search(r"^\[(\d+)\] Passport office", p, re.M):
                k = int(re.search(r"^\[(\d+)\] Passport office", p, re.M).group(1))
                ans = {"answer": f"The passport office is open Monday to Friday [{k}].", "used": [k], "covered": True}
            elif "visa" in q or "ទិដ្ឋាការ" in q:
                ans = {"answer": "Apply at the immigration office with your passport and the extension form [1]. Rules can change: please confirm with the office.", "used": [1], "covered": True}
            else:
                ans = {"answer": "We do not have checked information about this yet.", "used": [], "covered": False}
            return self.send({"candidates": [{"content": {"parts": [{"text": json.dumps(ans)}]}}]})
        name = p.split("Topic name: ")[1].split("\n")[0]
        tr = T.get(name) or ("Education" if re.search("[\u1780-\u17FF]", name) else "កសិពាណិជ្ជកម្ម")
        self.send({"candidates": [{"content": {"parts": [{"text": json.dumps({"name": tr})}]}}]})
http.server.ThreadingHTTPServer(("127.0.0.1", 8790), H).serve_forever()
