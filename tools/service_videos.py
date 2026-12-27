"""27 Dec 2026 (Mak): look on YouTube for videos about Cambodia's One Window Service (ច្រកចេញចូលតែមួយ). Prints a list; publishes nothing.
A person reads the list and puts the good ones in config.yaml `bayon: public_service`. 100 of the 10,000 free API units per search word.
Run: workflow "Public service videos (reads only)"."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khmerasian.bayon import api_feed, yt_api

WORDS = ["ការិយាល័យច្រកចេញចូលតែមួយ", "អង្គភាពច្រកចេញចូលតែមួយ", "សេវារដ្ឋបាល ច្រកចេញចូលតែមួយ", "ច្រកចេញចូលតែមួយ រាជធានីភ្នំពេញ", "ច្រកចេញចូលតែមួយ ខណ្ឌ",
         "ច្រកចេញចូលតែមួយ ខេត្ត", "របៀបស្នើសុំ អាជ្ញាបណ្ណ ច្រកចេញចូលតែមួយ", "ABA សេវារដ្ឋបាល ច្រកចេញចូលតែមួយ", "ការិយាល័យប្រជាពលរដ្ឋ ច្រកចេញចូលតែមួយ", "ក្រសួងមហាផ្ទៃ ច្រកចេញចូលតែមួយ",
         "One Window Service Office Cambodia", "One Window Service Unit Cambodia OWSU", "OWSO Cambodia"]


OFFICES = ["UCjMmbsJhu4r7e0R5TKuGHeQ", "UCr9Z2cV7cXPcfNCtY2Mdxag", "UCyF2ALKEcB9blOmHM7oHIFg", "UChwNwSkThIn7bh8fg3Xrk1Q", "UCJmbbyvlI9-eLl85tPA2IgQ", "UCV_Npk2OxWu3o-rSr-N6QZQ", "UCYI0ihG1-hDYg4gzus4GR_w"]   # the one-window offices' own channels: owso.gov.kh, Kandal, Preah Sihanouk, Kampong Cham city, Kampong Cham, Kampot, Kien Svay


def main(words):
    found = {}
    for cid in OFFICES:
        for v in re.findall(r"<yt:videoId>([^<]+)", api_feed(cid, 2).decode()):
            found.setdefault(v, []).append("office")
    for w in words:
        for kind in ("any", "short"):
            d = yt_api("search", part="snippet", q=w, type="video", maxResults=50, regionCode="KH", safeSearch="strict", videoEmbeddable="true", videoDuration=kind)
            for it in d.get("items") or []:
                found.setdefault(it["id"]["videoId"], []).append(w)
    ids, out = list(found), []
    for i in range(0, len(ids), 50):
        for v in yt_api("videos", part="snippet,contentDetails,status,statistics", id=",".join(ids[i:i + 50])).get("items", []):
            sn = v["snippet"]; text = sn["title"] + " " + sn.get("description", "")
            if "office" not in found[v["id"]] and not re.search(r"ច្រកចេញ|ច្រក\s*ចេញ|one[- ]window|owso|owsu", text, re.I):
                continue
            bl = (v["contentDetails"].get("regionRestriction") or {})
            ok = v["status"].get("embeddable") and v["status"].get("privacyStatus") == "public" and "KH" not in bl.get("blocked", []) and ("allowed" not in bl or "KH" in bl["allowed"]) \
                and not (v["contentDetails"].get("contentRating") or {}).get("ytRating")
            out.append({"id": v["id"], "office": "office" in found[v["id"]], "ok": bool(ok), "kids": bool(v["status"].get("madeForKids")), "t": sn["title"], "ch": sn["channelTitle"], "cid": sn["channelId"], "d": sn["publishedAt"][:10],
                        "len": v["contentDetails"].get("duration"), "v": int(v.get("statistics", {}).get("viewCount") or 0), "x": re.sub(r"\s+", " ", sn.get("description", ""))[:260]})
    print(len(found), "found,", len(out), "name the one-window service")
    for v in sorted(out, key=lambda v: -v["v"]):
        print("@@" + json.dumps(v, ensure_ascii=False))


main(sys.argv[1:] or WORDS)
