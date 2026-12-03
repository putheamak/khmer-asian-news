"""Text helpers for Khmer and English headlines.

Khmer is written without spaces between words, so headlines are split into words with khmer-nltk.
If khmer-nltk is not installed, Khmer text falls back to overlapping 3-character pieces, which still
lets two headlines about the same story be matched, only less precisely.
"""
from __future__ import annotations

import re
from functools import lru_cache

KHMER_RX = re.compile(r"[ក-៿]")
KHMER_DIGITS = str.maketrans("០១២៣៤៥៦៧៨៩", "0123456789")

EN_STOP = set("""a an the and or of to in on for at by with from as is are was were be been has have had it its this that
these those after before over under into about amid new says said say will would could may can not no than more most
up down out off his her their our your who what when where why how vs via per amid during""".split())
KM_STOP = {"និង", "នៅ", "ក្នុង", "ជា", "បាន", "ដែល", "របស់", "ទៅ", "ពី", "មាន", "នឹង", "ការ", "សម្រាប់", "ឱ្យ", "អោយ",
           "ថា", "ទៅកាន់", "លោក", "ក៏", "ហើយ", "នេះ", "នោះ", "គឺ", "ទេ", "មួយ", "ចំនួន", "ដល់", "តាម", "លើ", "ក្រោម",
           "ដើម្បី", "ខណៈ", "ទាំង", "ឯកឧត្តម", "លោកជំទាវ", "សម្តេច", "ប្រទេស", "ឆ្នាំ", "ខែ", "ថ្ងៃ", "ៗ", "។", "៖"}


def is_khmer(text: str) -> bool:
    return len(KHMER_RX.findall(text or "")) >= 3


@lru_cache(maxsize=1)
def _khmer_tokenizer():
    try:
        import logging as _l
        _l.getLogger("khmer-nltk").setLevel(_l.WARNING)
        from khmernltk import word_tokenize
        return word_tokenize
    except Exception:  # noqa: BLE001
        return None


def _en_stem(w: str) -> str:
    for suf in ("ings", "ing", "ies", "es", "s", "ed"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            w = w[: -len(suf)] + ("y" if suf == "ies" else "")
            break
    return w[:-1] if len(w) > 4 and w.endswith("e") else w     # collapse / collapses / collapsed -> collaps


@lru_cache(maxsize=20000)
def tokens(text: str) -> frozenset[str]:
    """Meaningful words of a headline (Khmer and English mixed), lower-case, without small words."""
    text = (text or "").translate(KHMER_DIGITS)
    out: set[str] = set()
    for w in re.findall(r"[A-Za-z][A-Za-z\-']+|\d{2,}", text):
        w = w.lower().strip("-'")
        if w not in EN_STOP and len(w) > 2:
            out.add(_en_stem(w))
    km = "".join(ch if KHMER_RX.match(ch) else " " for ch in text)
    for chunk in km.split():
        tok = _khmer_tokenizer()
        words = tok(chunk) if tok else [chunk[i:i + 3] for i in range(max(1, len(chunk) - 2))]
        out.update(w for w in words if w.strip() and w not in KM_STOP and len(w) >= 2)
    return frozenset(out)


def hit(keyword: str, text: str) -> bool:
    """Keyword match. Khmer keywords match anywhere; Latin keywords must start a word ('port' not in 'support')."""
    k = keyword.lower()
    if KHMER_RX.search(k):
        return k in text
    if len(k) <= 4:            # short words and abbreviations must be whole words ('aff' not in 'affairs', 'tax' not in 'taxi')
        return re.search(r"(?<![a-z0-9])" + re.escape(k) + r"s?(?![a-z0-9])", text) is not None
    return re.search(r"(?<![a-z0-9])" + re.escape(k), text) is not None


def hits(keywords: list[str], text: str) -> list[str]:
    t = (text or "").lower()
    return [k for k in keywords or [] if hit(k, t)]
