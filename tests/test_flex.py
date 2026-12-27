"""Half-price Flex mode and dated prices (Mak, 25 Dec)."""
import io
import json
import urllib.error

import pytest

from khmerasian import brief as B
from khmerasian.common import load_config

ANSWER = {"candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}}],
          "usageMetadata": {"promptTokenCount": 1000, "candidatesTokenCount": 600, "thoughtsTokenCount": 400}}


class Google:
    """Stand-in for Google: `flex` = what each Flex call does ("ok", a HTTP code, or "slow")."""
    def __init__(self, flex):
        self.flex, self.tiers = list(flex), []

    def __call__(self, req, timeout=0):
        tier = json.loads(req.data).get("service_tier", "normal")
        self.tiers.append(tier)
        do = self.flex.pop(0) if tier == "flex" else "ok"
        if do == "slow":
            raise TimeoutError
        if do != "ok":
            raise urllib.error.HTTPError(req.full_url, do, "x", {}, io.BytesIO())
        return io.BytesIO(json.dumps(ANSWER).encode())


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.setattr(B, "USAGE", {"calls": 0, "in": 0, "out": 0, "tasks": {}})
    monkeypatch.setattr(B, "FLEX", {**B.FLEX, "spent": 0.0, "fails": 0, "refused": 0, "timeouts": 0, "until": 0.0})
    clock = {"t": 1000.0}
    monkeypatch.setattr(B.time, "monotonic", lambda: clock["t"])
    monkeypatch.setattr(B.time, "sleep", lambda s: clock.update(t=clock["t"] + s))
    B.CLOCK = clock
    B.set_flex({"flex": {"enabled": True}})


def ask(monkeypatch, flex, calls):
    g = Google(flex)
    monkeypatch.setattr(B.urllib.request, "urlopen", g)
    for _ in range(calls):
        assert B._post("gemini-3.6-flash", "k", "p", level="medium") == {"ok": True}
    return g.tiers


def test_flex_costs_half(monkeypatch):
    assert ask(monkeypatch, ["ok"], 1) == ["flex"]
    cfg = {"brief": {"prices": [{"from": "2027-01-01", "in": 1.5, "out": 7.5}]}}
    assert B.cost(cfg, day="2027-01-02") == pytest.approx((1000 * 1.5 + 1000 * 7.5) / 1e6 / 2)
    assert B.cost(cfg, B.USAGE["tasks"]["write"], "2027-01-02") == pytest.approx(0.0045)


@pytest.mark.parametrize("bad", [503, 429])
def test_a_refused_call_is_asked_once_more_at_half_price(monkeypatch, bad):
    assert ask(monkeypatch, [bad, "ok", "ok"], 2) == ["flex", "flex", "flex"]
    assert B.USAGE["calls"] == B.USAGE["flex_calls"] == 2 and B.FLEX["spent"] == 5


@pytest.mark.parametrize("bad", [[503, 503], [503, 429], [400], ["slow"]])
def test_failed_flex_call_is_answered_by_the_normal_mode(monkeypatch, bad):
    assert ask(monkeypatch, bad + ["ok"], 2) == ["flex"] * len(bad) + ["normal", "flex"]
    assert B.USAGE["calls"] == 2 and B.USAGE["flex_calls"] == 1


def test_two_failed_calls_in_a_row_rest_flex_for_two_minutes(monkeypatch):
    assert ask(monkeypatch, [503, 503, "slow"], 4) == ["flex", "flex", "normal", "flex", "normal", "normal", "normal"]
    assert "2 refused, 1 no answer" in B.flex_line()
    B.CLOCK["t"] += 121
    assert ask(monkeypatch, ["ok"], 1) == ["flex"]


def test_flex_time_limit_and_switch(monkeypatch):
    B.FLEX["spent"] = B.FLEX["max_minutes"] * 60
    assert ask(monkeypatch, [], 1) == ["normal"]
    B.FLEX["spent"] = 0
    B.set_flex({})
    assert ask(monkeypatch, [], 1) == ["normal"]


def test_price_doubles_on_1_january():
    cfg = load_config()
    assert B.prices(cfg, "2026-12-31") == (0.75, 3.75)
    assert B.prices(cfg, "2027-01-01") == (1.50, 7.50)
    assert B.prices({}, "2026-12-31") == (1.50, 7.50)
