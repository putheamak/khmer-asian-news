"""16 Dec (Mak + audit): the single-source exception is only for urgent news, readable in Cambodia."""
import yaml
from khmerasian.radar import has_word, is_critical, blocked_here

CFG = yaml.safe_load(open("config.yaml", encoding="utf-8"))


def crit(title, source, link, countries=(), summary=""):
    return is_critical({"title": title, "sensitive": False, "refs": [], "countries": list(countries)},
                       {"source": source, "link": link, "title": title, "summary": summary}, CFG)


def test_whole_words():
    assert not has_word("aboitiz power in the visayas", ["visa"])
    assert has_word("new visa fees for tourists", ["visa fee*"])
    assert has_word("thousands evacuated", ["evacuat*"])
    assert has_word("ការព្រមានពីការឆបោក", ["ឆបោក"])


def test_ordinary_business_news_is_not_urgent():
    assert not crit("Angkas and Wildflour plan IPOs in 2027", "Inquirer – Business", "https://business.inquirer.net/1")
    assert not crit("Micron, Apple and Visa record US$12 billion top-up tax charges", "Straits Times", "https://www.straitstimes.com/1")
    assert not crit("Philippine sari-sari owners warn over proposed 233% sugary drink tax hike", "Inquirer – Business",
                    "https://business.inquirer.net/2", ["philippines"])


def test_party_politics_never():
    assert not crit("Democrat Party criticises Thai PM over floods", "CNA", "https://www.channelnewsasia.com/1")


def test_blocked_in_cambodia():
    assert blocked_here("https://www.bangkokpost.com/business/1", CFG)
    assert blocked_here("https://www.thairath.co.th/news/1", CFG)
    assert not blocked_here("https://www.channelnewsasia.com/asia/1", CFG)
    assert not crit("Flash floods hit northern provinces, thousands evacuated", "Bangkok Post", "https://www.bangkokpost.com/thailand/1")


def test_real_urgent_news_still_passes():
    assert crit("Flash floods hit northern provinces, thousands evacuated", "CNA", "https://www.channelnewsasia.com/asia/2")
    assert crit("Cambodia raises fuel prices from Friday", "TVK website", "https://tvk.gov.kh/x", ["cambodia"])
    assert not crit("Vietnam raises fuel prices from Friday", "VnExpress", "https://e.vnexpress.net/x", ["vietnam"])


def test_aftermath_is_not_an_alert():
    """23 Dec: an Antara story about reopened schools went live as a single-source critical story."""
    link = "https://en.antaranews.com/news/1"
    assert not crit("Some 98 pct of Sumatra's flood-hit places of worship, schools reopened", "Antara", link)
    assert crit("Thousands evacuated as flash floods hit Sumatra", "Antara", link)
