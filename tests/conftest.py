import pytest


@pytest.fixture(autouse=True)
def _no_real_failed_file(monkeypatch, tmp_path):
    """Tests never write data/ai_failed.json (11 Dec)."""
    import khmerasian.brief as B
    monkeypatch.setattr(B, "FAILED", tmp_path / "ai_failed_auto.json")
