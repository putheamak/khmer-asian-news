"""data/owso_services_2026.txt → rows (used by tools/build_services.py and by the Excel file)."""
from pathlib import Path
def rows(path=Path(__file__).resolve().parent.parent / "data/owso_services_2026.txt"):
    out, sec, g, page = [], None, {}, 0
    for ln in Path(path).read_text(encoding="utf-8").splitlines():
        if not ln.strip() or ln[0] == "#": continue
        f = ln.split("|")
        if f[0] == "P": page = int(f[1])
        elif f[0] == "S": sec, g = (int(f[1]), f[2], f[3]), {}
        elif f[0] in "ABC": g = {k: v for k, v in g.items() if k < f[0]} | {f[0]: (f[1], f[2])}
        else:
            assert len(f) == 7, ln
            out.append(dict(no=int(f[0]), km=f[1], en=f[2], fee=f[3], days=f[4], valid=f[5], per=f[6], page=page, sector=sec, groups=[g[k] for k in sorted(g)]))
    assert [r["no"] for r in out] == list(range(1, len(out) + 1))
    return out
