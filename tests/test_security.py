"""31 Dec 2026 (Mak: "make sure data and system security"): the rules that must never quietly disappear."""
import re
from pathlib import Path

H = Path("docs/_headers").read_text(encoding="utf-8")
DESK = Path("server/src/desk.js").read_text(encoding="utf-8")
SERVER = Path("server/src/index.js").read_text(encoding="utf-8")


def test_browser_rules():
    desk = H.split("/desk/*")[1]
    assert "frame-ancestors 'none'" in desk and "script-src 'self';" in desk and "default-src 'none'" in desk and "no-store" in desk
    site = H.split("/desk/*")[0]
    assert "frame-ancestors 'self' https://web.telegram.org" in site and "Strict-Transport-Security" in site and "nosniff" in site


def test_the_desk_runs_only_its_own_script():
    s = Path("docs/desk/index.html").read_text(encoding="utf-8")
    assert re.findall(r"<script[^>]*>", s) == ['<script src="desk.js?v=1">'] or re.fullmatch(r'<script src="desk\.js\?v=\d+">', "".join(re.findall(r"<script[^>]*>", s)))
    assert not re.search(r"\son\w+=", s) and "eval(" not in Path("docs/desk/desk.js").read_text(encoding="utf-8")


def test_the_second_lock():
    r = DESK.split("export async function deskRoute")[1]
    lock, first = r.index('throw err("door", 401)'), r.index('p === "/api/desk") {')
    assert lock < first and r.index("origins.includes") < lock                  # nothing of the Desk is answered before the lock
    assert "HttpOnly; Secure; SameSite=Strict" in DESK and "tries < 5" in DESK


def test_sign_ins_are_kept_as_fingerprints():
    assert "bind(await sessionKey(token), user.id" in SERVER and "SIGN_FRESH = 15 * 60" in SERVER


def test_no_keys_in_the_files():
    bad = re.compile(r"AIza[0-9A-Za-z_-]{35}|\b\d{8,10}:AA[0-9A-Za-z_-]{32,}|gh[pousr]_[0-9A-Za-z]{36}|github_pat_\w{40,}|-----BEGIN [A-Z ]*PRIVATE KEY")
    for d in ("docs", "server/src", "tools", "khmerasian", ".github"):
        for f in Path(d).rglob("*"):
            if f.suffix in (".js", ".mjs", ".py", ".html", ".json", ".yml", ".yaml", ".toml", ".sh") and f.is_file():
                assert not bad.search(f.read_text(encoding="utf-8", errors="replace")), f
