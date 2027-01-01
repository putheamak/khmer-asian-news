"""Command line:

python -m khmerasian radar            scan, rank, save data/radar.md and send the Telegram digest
python -m khmerasian radar --no-send  same, without Telegram
python -m khmerasian feedcheck [--probe] how many headlines each source gives (data/feedcheck.md)
python -m khmerasian watch [--no-send]  tonight's drama/film picks for the website (docs/watch.json)
python -m khmerasian tip --link URL --headline "..." [--note "..."] [--page "Page name"]
                                      add a Facebook post to tips.yaml
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone

import yaml

from .common import ROOT, load_config, load_yaml, log_to_file


def add_tip(link: str, headline: str, note: str = "", page: str = "") -> None:
    data = load_yaml("tips.yaml", {}) or {}
    tips = [t for t in (data.get("tips") or []) if t]
    tips.append({"added": datetime.now(timezone.utc).isoformat(timespec="minutes"), "link": link.strip(),
                 "headline": headline.strip(), "note": note.strip(), "page": page.strip() or "Facebook"})
    data["tips"] = tips[-200:]
    header = ("# Facebook tip line. Add a Facebook post you saw going viral: its link and its headline in your own\n"
              "# words (Khmer or English). The radar looks for news outlets covering the same story.\n"
              "# Easiest: GitHub > Actions > 'Add a Facebook tip'. Tips older than 3 days are ignored.\n")
    (ROOT / "tips.yaml").write_text(header + yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(prog="khmerasian")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("radar")
    r.add_argument("--no-send", action="store_true")
    r.add_argument("--hand", action="store_true", help="only publish the summaries Claude wrote (data/hand_briefs.json)")
    sub.add_parser("news-list", help="stories that wait for a summary (NEWS-DAILY.md)")
    sub.add_parser("song-week", help="the song chart of the last 7 days (SONGS-WEEKLY.md)")
    ns = sub.add_parser("news-save", help="check and keep written summaries (NEWS-DAILY.md)")
    ns.add_argument("file")
    fc = sub.add_parser("feedcheck")
    fc.add_argument("--probe", action="store_true")
    w = sub.add_parser("watch")
    w.add_argument("--no-send", action="store_true")
    w.add_argument("--why", action="store_true", help="only print why each episode of the pinned series is shown or not")
    w.add_argument("--probe", default="", help="only print which full films of these channels (@a,@b) can play in Cambodia")
    w.add_argument("--films", action="store_true", help="only print the films the cinema can choose from")
    b = sub.add_parser("bayon")
    b.add_argument("--check", action="store_true", help="only show which channels are found")
    b.add_argument("--public", action="store_true", help="only refresh the public service videos (public_service.yaml)")
    sub.add_parser("asklib", help="re-read the official pages of the «សួរតាព្រហ្ម» library")
    o = sub.add_parser("officewatch", help="passport / visa / fee news of government offices → the editor's Telegram")
    o.add_argument("--daily", action="store_true", help="do nothing if it already ran today")
    o.add_argument("--search", action="store_true", help="only print old posts about fees and documents")
    o.add_argument("--before", type=int, help="with --search: start from this post number and go back")
    t = sub.add_parser("tip")
    t.add_argument("--link", required=True)
    t.add_argument("--headline", required=True)
    t.add_argument("--note", default="")
    t.add_argument("--page", default="")
    a = ap.parse_args()
    if a.cmd == "news-list":
        from .hand import show
        show(load_config())
        return
    if a.cmd == "song-week":
        from .hand import song_week
        print(song_week())
        return
    if a.cmd == "news-save":
        from .hand import save
        raise SystemExit(save(load_config(), a.file))
    if a.cmd == "radar" and a.hand:
        from .radar import run_hand
        run_hand(load_config(), send=not a.no_send)
        return
    if a.cmd == "radar":
        from .radar import run
        log_to_file()
        run(load_config(), send=not a.no_send)
    elif a.cmd == "feedcheck":
        from .collect import feedcheck
        print(feedcheck(load_config(), a.probe))
    elif a.cmd == "watch":
        from .watch import probe, why, run as watch_run
        if a.films:
            from .cinema import pool
            feat, films = pool(load_config())
            for f in feat + sorted(films, key=lambda f: (f["channel"], -f["views"])):
                print(f"{f['channel'][:8]} | {f['minutes']}m | {f['genre'] or '-'} | {f['views']:,} | {f['title']} | {f['id']}")
        if a.why or a.probe or a.films:
            print(why(load_config()) if a.why else "")
            print(probe([h.strip() for h in a.probe.split(",") if h.strip()]) if a.probe else "")
            return
        watch_run(load_config(), send=not a.no_send)
    elif a.cmd == "bayon":
        from . import bayon
        if a.check:
            print(bayon.check(load_config()))
        elif a.public:
            print(bayon.public_service(), "public service videos")
        else:
            bayon.public_service()
            bayon.run(load_config())
    elif a.cmd == "asklib":
        from . import asklib
        asklib.run(load_config())
    elif a.cmd == "officewatch":
        from . import officewatch
        if a.search:
            print(officewatch.search(load_config(), start=a.before))
        elif a.daily and officewatch.ran_today():
            print("office watch already ran today")
        else:
            officewatch.run(load_config())
    elif a.cmd == "tip":
        add_tip(a.link, a.headline, a.note, a.page)


if __name__ == "__main__":
    main()
