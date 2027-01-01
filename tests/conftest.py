import pytest


@pytest.fixture(autouse=True)
def _no_real_failed_file(monkeypatch, tmp_path):
    """Tests never write data/ai_failed.json (11 Dec)."""
    import khmerasian.brief as B
    monkeypatch.setattr(B, "FAILED", tmp_path / "ai_failed_auto.json")
import pytest


@pytest.fixture(autouse=True)
def _no_real_written_summaries(tmp_path, monkeypatch):
    """1 Jan 2027: the summaries waiting in data/hand_briefs.json are real data; a test must never see them."""
    monkeypatch.setattr("khmerasian.hand.FILE", tmp_path / "no_hand_briefs.json")
