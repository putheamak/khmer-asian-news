"""30 Dec 2026: at 14:47 YouTube's feeds often answer 503 → its official API, then one more try after a pause. Never a longer wait on a normal run."""
import io
import json
import urllib.error
from datetime import datetime, timezone

import pytest
from khmerasian import collect as C

NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
CH = {"name": "TVK", "channel_id": "UC" + "a" * 22, "outlet": "TVK", "lang": "km"}
CFG = {"youtube_channels": [CH], "radar": {"youtube_retry_seconds": 180}}
FEED = (f'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>ព័ត៌មាន</title><link rel="alternate" href="https://www.youtube.com/watch?v=v1"/>'
        f"<published>{NOW}</published></entry></feed>").encode()


@pytest.fixture
def net(monkeypatch):
    st = {"feed": [], "api": True, "slept": [], "asked": []}

    def urlopen(req, timeout=0):
        url = req if isinstance(req, str) else req.full_url
        st["asked"].append(url.split("?")[0].rsplit("/", 1)[-1])
        if "feeds/videos.xml" in url:
            if st["feed"].pop(0):
                return io.BytesIO(FEED)
            raise urllib.error.HTTPError("https://www.youtube.com", 503, "Service Unavailable", {}, None)
        if not st["api"]:
            raise urllib.error.HTTPError("https://api", 403, "quota", {}, None)
        if "playlistItems" in url:
            return io.BytesIO(json.dumps({"items": [{"snippet": {"title": "ព័ត៌មាន & កីឡា", "publishedAt": NOW, "resourceId": {"videoId": "v1"}}},
                                                    {"snippet": {"title": "Private video", "resourceId": {"videoId": "v2"}}}]}).encode())
        return io.BytesIO(json.dumps({"items": [{"id": "v1", "statistics": {"viewCount": "1200"}}]}).encode())
    monkeypatch.setattr(C.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(C.time, "sleep", st["slept"].append)
    monkeypatch.setattr(C, "load_tips", lambda days: [])
    monkeypatch.setenv("YOUTUBE_API_KEY", "k")
    return st


def test_a_normal_run_does_not_wait_or_use_the_api(net):
    net["feed"] = [True]
    assert len(C.collect(CFG)) == 1 and net["slept"] == [] and net["asked"] == ["videos.xml"]


def test_the_api_answers_at_once_in_the_same_form(net):
    net["feed"] = [False]
    [v] = C.collect(CFG)
    assert v["title"] == "ព័ត៌មាន & កីឡា" and v["link"] == "https://www.youtube.com/watch?v=v1" and v["views"] == 1200
    assert v["source"] == "TVK" and v["origin"] == "youtube" and v["media"] == "video" and net["slept"] == []


def test_one_more_try_when_the_api_fails_too(net):
    net["feed"], net["api"] = [False, True], False
    assert len(C.collect(CFG)) == 1 and net["slept"] == [180]


def test_only_one_more_try(net):
    net["feed"], net["api"] = [False, False], False
    assert C.collect(CFG) == [] and net["slept"] == [180]


def test_without_a_key(net, monkeypatch):
    monkeypatch.delenv("YOUTUBE_API_KEY")
    net["feed"] = [False, True]
    assert len(C.collect(CFG)) == 1 and net["slept"] == [180]
