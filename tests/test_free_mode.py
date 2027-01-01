"""1 Jan 2027 (Mak): news summaries on Google's free key: nothing paid, the other model checks, a used-up model rests."""
import io
import json
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from khmerasian import brief
from khmerasian.common import load_config


@pytest.fixture
def free(monkeypatch):
    monkeypatch.setattr(brief.time, "sleep", lambda s: None)
    for k, v in {"on": True, "good": ["good-1", "good-2"], "light": ["light-1", "light-2"], "gap": {"good": 0, "light": 0}, "last": {}, "dry": {}}.items():
        monkeypatch.setitem(brief.FREE, k, v)
    monkeypatch.setitem(brief.BLOCKED, "code", 0)
    monkeypatch.setattr(brief, "USAGE", {"calls": 0, "in": 0, "out": 0, "tasks": {}})
    return brief.FREE


def google(monkeypatch, refuse=None):
    asked = []

    class R(io.BytesIO):
        def __enter__(self): return self
        def __exit__(self, *a): return False

    def go(req, timeout=0):
        m = req.full_url.split("/models/")[1].split(":")[0]
        asked.append((m, json.loads(req.data)))
        if refuse and m in refuse:
            raise urllib.error.HTTPError(req.full_url, 429, "x", None, io.BytesIO(refuse[m]))
        return R(json.dumps({"candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}}], "usageMetadata": {"promptTokenCount": 9, "candidatesTokenCount": 9}}).encode())
    monkeypatch.setattr(urllib.request, "urlopen", go)
    return asked


def test_jobs_go_to_the_right_model(free, monkeypatch):
    asked = google(monkeypatch)
    brief._post("good-1", "k", "x")
    brief._post("good-1", "k", "x", light=True)
    brief._post("good-2", "k", "x", light=True)
    assert brief.ai_check("good-1", "k", "x", {"title_km": "a"}, "") == []
    assert [m for m, _ in asked] == ["good-1", "light-1", "light-2", "good-2"]
    assert all("service_tier" not in b for _, b in asked)
    assert brief.cost({}) == 0.0 and "$0" in brief.free_line()


def test_used_up_model_rests_and_the_other_works_alone(free, monkeypatch):
    asked = google(monkeypatch, {"good-2": b'{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}'})
    for _ in range(2):
        with pytest.raises(Exception):
            brief._post("good-2", "k", "x")
    assert len(asked) == 1 and "good-2" in free["dry"]
    assert brief.checker("good-1") == "good-1"


def test_only_too_fast_is_asked_once_more(free, monkeypatch):
    asked = google(monkeypatch, {"good-1": b'{"quotaId": "PerMinute"}'})
    with pytest.raises(urllib.error.HTTPError):
        brief._post("good-1", "k", "x")
    assert len(asked) == 2


def test_the_radar_cannot_reach_the_paid_key():
    y = Path(".github/workflows/radar.yml").read_text(encoding="utf-8")
    if load_config()["brief"]["free"]["enabled"]:
        assert "secrets.GEMINI_FREE_KEY" in y and "secrets.GEMINI_API_KEY" not in y
