"""26 Dec 16:24 (Mak): a LinkedIn post shared out of Taprom is shown as its writer's post, and every shared card says where it is from."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import cards  # noqa: E402

NAME = '<a data-tracking-control-name="public_post_embed_feed-actor-name" href="x"> {} </a>'
WORDS = '<p data-test-id="{}" class="y">{}</p>'
LINK = "https://www.linkedin.com/posts/piseth_x-activity-7409000000000000000-ab"


def read(monkeypatch, body):
    monkeypatch.setattr(cards, "_get", lambda *a, **k: "<article>" + body + "</article>")
    return cards.original_words(LINK, "linkedin")


def test_linkedin_writer_and_words(monkeypatch):
    assert read(monkeypatch, NAME.format("Piseth Sam") + WORDS.format("main-feed-activity-embed-card__commentary", "A snapshot<br>of <a>banks</a> &amp; more")) == ("A snapshot of banks & more", "Piseth Sam")


def test_reshared_without_words_keeps_the_first_writer(monkeypatch):
    body = NAME.format("Dara") + '<div data-test-id="feed-reshare-content">' + NAME.format("Piseth Sam") + WORDS.format("feed-reshare-content__commentary", "A snapshot") + "</div>"
    assert read(monkeypatch, body) == ("A snapshot", "Piseth Sam")


def test_card_names_the_writer_not_taprom():
    h = cards.source_page("A <snapshot>", "linkedin", "Piseth Sam", "km")
    assert "Piseth Sam" in h and "LinkedIn" in h and "&lt;snapshot&gt;" in h and "taprom.com" in h
    assert "data:image/png" not in h and "Moul" not in h                      # no Taprom logo


def test_one_template_for_every_network():
    assert set(cards.PLAT) == set(cards.SOURCE_LOOK)
    for plat, net in cards.PLAT.items():
        assert net in cards.source_page("words", plat, "", "en")


def test_facebook_names(monkeypatch):
    def fb(title, words=""):
        monkeypatch.setattr(cards, "_get", lambda *a, **k: f'<meta property="og:title" content="{title}"><meta property="og:description" content="{words}">')
        return cards.original_words("https://www.facebook.com/reel/1", "facebook")
    assert fb("64K views · 5K reactions | A long story about rice | Phnom Penh Post", "A long story about rice") == ("A long story about rice", "Phnom Penh Post")
    assert fb("64K views · 5K reactions | A long story about rice") == ("A long story about rice", "")          # words, never taken for a name
    assert fb("A long story about rice and more", "A long story about rice and more things")[1] == ""
    assert fb("Log in to Facebook", "Log in") == ("", "")


def test_same_words():
    assert cards.same_words("#ok A snapshot of banks.", "A snapshot of banks. More words") and not cards.same_words("Worth reading", "A snapshot of banks")
