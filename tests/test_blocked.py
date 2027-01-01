"""1 Jan 2027: no Gemini credit (HTTP 402) must be said loudly, and the run must stop asking."""
import io
import urllib.error
import urllib.request

import pytest

from khmerasian import brief


@pytest.mark.parametrize("code,word,calls", [(402, "credit is used up", 1), (403, "refuses our Gemini key", 1), (503, "", 2)])
def test_refused(monkeypatch, code, word, calls):
    asked = []

    def no(req, timeout=0):
        asked.append(1)
        raise urllib.error.HTTPError(req.full_url, code, "x", None, io.BytesIO(b""))
    monkeypatch.setattr(urllib.request, "urlopen", no)
    monkeypatch.setitem(brief.BLOCKED, "code", 0)
    monkeypatch.setitem(brief.FLEX, "on", False)
    for _ in range(2):
        with pytest.raises(urllib.error.HTTPError):
            brief._post("gemini-3.6-flash", "k", "hi")
    assert len(asked) == calls
    line = brief.blocked_line()
    assert (word in line and line.startswith("🔴")) if word else line == ""
