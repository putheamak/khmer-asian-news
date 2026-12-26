"""26 Dec (Mak): $0.65 a day for the radar from 1 January 2027, shared so the evening run is never without money."""
from datetime import datetime
from khmerasian.brief import daily_budget
from khmerasian.common import load_config


def test_limit_by_date_and_run():
    cfg = load_config()
    at = lambda *a: daily_budget(cfg, datetime(*a))
    assert at(2026, 12, 31, 18, 50) == 1.0                                        # nothing changes before January
    assert at(2027, 1, 1, 6, 50) == round(0.65 * 0.45, 4)
    assert at(2027, 1, 1, 14, 50) == at(2027, 1, 1, 17, 10) == round(0.65 * 0.75, 4)   # also the backup of 17:07
    assert at(2027, 1, 1, 18, 50) == at(2027, 3, 1, 20, 30) == 0.65


def test_without_dated_limit():
    assert daily_budget({"brief": {"daily_budget_usd": 0.5}}) == 0.5
