"""AI summaries for talking points (Gemini). Mak's choice (3 Dec 2026): automatic, clearly labelled.

Rules for the writer, so it cannot add what the outlets did not say:
- it sees ONLY the outlets' headlines and the short descriptions they published;
- no outside facts, no numbers that are not in that text, no opinions, no party politics;
- 3-5 sentences in Khmer and in English, plus a Khmer and an English headline;
- the last sentence says what it means for Cambodia / Southeast Asia, or honestly that there is no direct link yet;
- official names and titles use the exact forms in config.yaml `names:`.

Checks before anything is published (Mak, 4 Dec 2026). A summary that fails is NOT published: the story shows its
outlets' own headlines only.
1. Code check: every number (dates, amounts, percentages) in the summary must be in the outlets' text; every name
   in the English summary must be in the outlets' text (when there are English outlets) or in `names:`.
2. A second AI reads the summary next to the sources and lists every claim the sources do not support.
   One rewrite is allowed with that feedback; if it still fails, the story stays headline-only.
A story that failed twice is not tried again (it keeps its headlines). Every result goes into the editor's report.
Needs the GEMINI_API_KEY secret; without it nothing happens. At most `brief: max_per_run` new summaries a run.
"""
from __future__ import annotations

import http.client
import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .common import log

PROMPT = """You write short, neutral news summaries for Khmer-Asian News, a Khmer-lens Southeast Asia news site.

Below are headlines (and short descriptions where available) from {n} independent news outlets about ONE story.
Write ONLY from this text. Do not add any fact, name, number, date or quote that is not in it. If the outlets
disagree, say so. No opinions, no advice, no party politics. Write numbers with digits exactly as the outlets do
(do not round, convert or add up numbers). Keep the STRENGTH of the outlets' words: never make news sound worse or
better than they wrote it (for example "turmoil" or "difficulties" is not "crisis", "fall" is not "collapse").
Write so that an ordinary Cambodian reader understands it at once: say in plain words what any acronym, agency or
programme is (only from the text given; if the text does not say what it is, describe it simply or leave it out).

Return JSON with exactly these keys:
- "title_km": a clear Khmer headline (natural, standard Khmer used by Cambodian news media)
- "title_en": a clear English headline
- "brief_km": 3 to 5 short sentences in Khmer: what happened, who, where, when (only if given)
- "brief_en": the same in English
- "photo_words": 2 or 3 plain English words to search a free stock-photo library for ONE neutral photo of the
  story's TOPIC (not the event): no names of people, companies or brands, no violence, no flags (e.g. "rice field
  harvest", "airport plane", "bank building"). Answer "none" if the story is about a specific culture, tradition,
  ceremony, religion or people (a stock photo from another country would misrepresent it).
- "background_km" and "background_en" (Mak, 14 Dec, option A): ONE short sentence (at most 25 English words) of
  general, well-known, certain background that helps an ordinary reader understand the story — what a group, body,
  event or place in the story is, e.g. "The G20 is the group of the world's 20 largest economies." /
  «G20 គឺជាក្រុមនៃសេដ្ឋកិច្ចធំៗទាំង ២០ របស់ពិភពលោក។». It is general knowledge, NOT news: nothing about what happened in
  this story, what anyone said or did now, no opinion, no prediction, no number or date unless it is part of a name or
  you are certain. Write "" for both when the story needs no background or you are not completely sure.
  It is checked separately; do NOT repeat it in brief_km / brief_en. When you give it, brief_km / brief_en have 3 or 4
  sentences (the site puts the background sentence after their first sentence: 5 sentences at most).
"What this means" (Mak, 11 Dec 2026): the LAST sentence says what the news means for people in Cambodia or Southeast
Asia ONLY when there is a real link, and only one of these two kinds:
  a) the outlets say it; or
  b) a well-known, certain fact links it, e.g. "Cambodia uses the US dollar widely, so a US Federal Reserve rate rise
     can make dollar loans in Cambodia more expensive", or "Cambodia is an ASEAN member, so the new ASEAN rule
     applies to it". Write the fact plainly and use "can/may": never predict ("will…").
Global news gets this sentence only when it strongly affects the world economy or people in the region.
NEVER write empty sentences such as "this highlights…", "this reflects…", "this marks a milestone…", "this
underlines…", "this shows the importance of…", and never a "no direct link reported yet" sentence. If there is no
real link, end with another key point from the outlets instead (tip 1 below).
Length: 3 to 5 SHORT sentences. When the outlets give few details, each sentence still gives a DIFFERENT fact from
them (who, what, where, when, how much, what happens next as reported); background in brackets helps the reader.
Khmer: write dates, months and number words in Khmer (ថ្ងៃទី៧ ខែធ្នូ, ៧,៥ ពាន់លានដុល្លារ, ៩១៩ លានដុល្លារ); leave no English
word untranslated except names and short forms. Use official names exactly as in NAMES.

Mak's 4 tips (9 Dec 2026):
1. No repeating: each sentence gives the reader a new key point. Do not restate the headline, do not write a sentence
   only about which outlet reported or published it (the outlets are listed under the story).
2. Key takeaways in plain Khmer: turn a hard phrase into its meaning, e.g. "Chinese companies use an estimated 60% of
   Southeast Asia's computing power" = "an industry estimate says firms from China use about 60% of the AI computing
   capacity in Southeast Asian data centres". Natural Khmer, never word-for-word translation of English.
3. Who is who: a company, fund or organisation readers may not know gets, in brackets, what it is and its home
   country, e.g. "GIC (Singapore's state investment fund)", "LIC (India's state life-insurance company)".
4. Explain group names, e.g. "ASEAN-6 (the six largest economies in ASEAN: Indonesia, Thailand, Singapore, Vietnam,
   the Philippines and Malaysia)".
Background in brackets (tips 3 and 4) may come from general knowledge only when it is certain and well known; if not
sure, leave it out. The news itself comes only from the outlets' text.
{names}{fix}
Outlets:
{items}
"""

CHECK = """You are the fact checker of a news site. Compare the SUMMARY with the SOURCES (headlines and short
descriptions from news outlets). The summary may only say what the sources say.

List every problem:
- a fact, name, number, date, place, cause or quote in the summary that is not in the sources;
- a number or date that differs from the sources;
- a person, title or organisation named wrongly (official forms: see NAMES, if given). The official form with a
  plain word before it (អង្គការ, ក្រុមហ៊ុន, ធនាគារ…) or its English short form in brackets, e.g. «អង្គការ យូណេស្កូ
  (UNESCO)», IS the official form: not a problem. The full English name without its short form in brackets
  ("European Union" for "European Union (EU)") is also correct: not a problem;
- the Khmer and English versions saying different things;
- a word stronger or weaker than the sources use, in English or in Khmer (for example "crisis" / វិបត្តិ for
  "turmoil", "collapse" for "fall"), or a Khmer word that does not match the TERMS list, if given;
- opinion, advice or party politics.
- a summary an ordinary reader cannot understand (an unexplained acronym, group name or programme, a vague
  sentence, Khmer that reads like a word-for-word translation of English);
- a company, fund or organisation ordinary Cambodians may not know, named without saying in brackets what it is and
  which country it comes from;
- a sentence that repeats the headline or another sentence, says only which outlet reported or published it, or is
  filler (such as "no direct link to Cambodia has been reported yet").
BACKGROUND (only if the summary has background_km / background_en lines): ONE sentence of general knowledge that need
NOT be in the sources. Judge it on its own and STRICTLY. Start each problem with it with "BACKGROUND:". It is a
problem when it is wrong, not certain, not well known, says anything about this event or what someone did or said in
it, gives opinion or a prediction, has a number or date you cannot confirm, repeats another sentence, or the Khmer
and English say different things. If you are not sure it is right, it is a problem.
Background in brackets (what a company or organisation is and where it comes from, what an acronym or group name
means) may come from general knowledge: accept it when it is correct and well known; list it as a problem if it is
wrong or you are not sure. Everything outside the brackets must be in the sources.
A sentence about what the story means for Cambodia or the region is allowed when the sources support it, OR when it
states a well-known, certain fact as the link (e.g. Cambodia uses the US dollar widely; Cambodia is an ASEAN member)
worded with "can/may". List it as a problem when it predicts ("will…"), is an empty phrase ("this highlights /
reflects / marks / underlines…"), or the link is not certain.

Return JSON: {{"ok": true or false, "problems": ["...", "..."]}}  (ok is true only when there are no problems)
{names}
SOURCES:
{items}

SUMMARY:
{summary}
"""

# 28 Dec 2026 23:15 (Mak: "ok good please do it"): both tries failed over a small extra detail → cut ONLY that detail, then the full check again.
TRIM = """A fact checker found problems in this short news summary. Repair it by DELETING only. In each language you may
- delete a whole sentence, or
- delete ONE run of words inside a sentence, when the rest is still a complete, natural, correct sentence.
Never add, replace, translate or reorder a word. Delete the SAME thing in Khmer and in English, so both still say the same.
Delete as little as possible, but everything the problems name: a detail not in the sources, a sentence that repeats. Never delete a word
such as "not", "may", "about", "alleged" from a sentence you keep. If deleting cannot repair it, return "" for both.
Return JSON with exactly: "brief_km", "brief_en".

SOURCES:
{items}

PROBLEMS:
{problems}

SUMMARY:
title_km: {title_km}
title_en: {title_en}
brief_km: {brief_km}
brief_en: {brief_en}
"""

_KM_DIGITS = str.maketrans("០១២៣៤៥៦៧៨៩", "0123456789")
_NUM = re.compile(r"\d+(?:[.,]\d+)*")
_WORDS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8",
          "nine": "9", "ten": "10", "eleven": "11", "twelve": "12", "hundred": "100", "thousand": "1000",
          "million": "1000000", "billion": "1000000000", "first": "1", "second": "2", "third": "3", "fourth": "4",
          "fifth": "5", "half": "50", "dozen": "12", "zero": "0"}
_MONTHS = {"january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
           "november", "december", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"}
# capitalised words that are not names (or are general place words the summary may use)
_COMMON = {"the", "a", "an", "this", "that", "these", "it", "its", "in", "on", "at", "for", "of", "and", "but", "no",
           "there", "people", "cambodia", "cambodian", "cambodians", "khmer", "southeast", "asia", "asian", "asean",
           "ai", "mr", "ms", "mrs", "dr", "prime", "minister", "ministry", "government", "president", "king",
           "national", "royal", "kingdom", "international", "university", "province", "city", "district"}


_WORDS.update({"sixth": "6", "seventh": "7", "eighth": "8", "ninth": "9", "tenth": "10"})   # 11 Dec: The Banker "eighth"
_KM_DECIMAL = re.compile(r"([០-៩]+),([០-៩]{1,2})(?![០-៩])")   # Khmer decimal comma: ៧,៥ = 7.5 (11 Dec: read as 75)


def numbers(text: str) -> set[str]:
    """Numbers in a text, normalised (Khmer digits → 0-9, '1,200' → '1200', '3.0' → '3', '៧,៥' → '7.5')."""
    out = set()
    text = _KM_DECIMAL.sub(r"\1.\2", text)
    for m in _NUM.findall(text.translate(_KM_DIGITS)):
        n = m.replace(",", "")
        if n.count(".") > 1:            # 1.200.000 (dots as thousands) → 1200000
            n = n.replace(".", "")
        if "." in n:
            n = n.rstrip("0").rstrip(".")
        out.add(n.lstrip("0") or "0")
    return out


def _latin(text: str) -> bool:
    """Mostly Latin letters (an English headline), not Khmer."""
    lat = len(re.findall(r"[A-Za-z]", text))
    km = len(re.findall(r"[\u1780-\u17FF]", text))
    return lat > 0 and lat >= 3 * km


def source_text(refs: list[dict]) -> str:
    return "\n".join(f"{r.get('source', '')} {r.get('title', '')} {r.get('summary', '')}" for r in refs)


# Country and nationality words are background, never a made-up name: outlets write "US", the AI "United States"
# (9 Dec: two good stories were lost to that). The checker AI still judges whether the country is right.
_PLACES = set("""united states america american britain british kingdom england english uk europe european union
australia australian new zealand canada canadian japan japanese korea korean south north china chinese taiwan taiwanese
hong kong india indian pakistan bangladesh sri lanka nepal singapore singaporean malaysia malaysian indonesia indonesian
thailand thai vietnam vietnamese philippines philippine filipino cambodia cambodian khmer laos lao myanmar burmese brunei
timor-leste east timor mongolia russia russian ukraine ukrainian germany german france french italy italian spain spanish
netherlands dutch switzerland swiss sweden norway denmark finland ireland belgium poland turkey turkish iran israel saudi
arabia arab emirates uae qatar oman kuwait egypt africa african nigeria kenya brazil mexico argentina asia asian pacific
asia-pacific middle east gulf asean southeast""".split())


# Well-known bodies the outlets often write only as a short form (11 Dec: "Fed", "WB" were spelled out and rejected).
_SHORT = {"fed": "federal reserve", "wb": "world bank", "imf": "international monetary fund", "adb": "asian development bank",
          "un": "united nations", "who": "world health organization", "wto": "world trade organization",
          "amro": "asean+3 macroeconomic research office", "ecb": "european central bank"}
_SMALL = {"of", "and", "the", "for", "&", "on", "de"}


def _spelled_out(src: str) -> str:
    """Words that are the spelled-out form of a short form the outlets used (MME → Ministry of Mines and Energy).
    Tip 3/4 asks the writer to explain short forms, so the spelled-out words are background, not a made-up name."""
    out = []
    for ab in set(re.findall(r"\b[A-Z][A-Za-z&+]{1,7}\b", src)):
        if sum(c.isupper() for c in ab) >= 2 or ab.lower() in _SHORT:
            out.append(_SHORT.get(ab.lower(), ""))
    return " ".join(out)


def _acronym_words(text: str, src: str) -> set[str]:
    """Capitalised words in `text` whose run of initials is a short form found in the sources."""
    abbr = {a.upper() for a in re.findall(r"\b[A-Z][A-Z&]{1,7}\b", src)}
    ok = set()
    for run in re.findall(r"(?:[A-Z][a-z]+(?:\s+(?:of|and|the|for|&)\s+|\s+))+[A-Z][a-z]+", text):
        words = run.split()
        for i in range(len(words)):              # "China Greater Bay Area": the spelled-out part may start later (12 Dec)
            part = words[i:]
            initials = "".join(w[0] for w in part if w.lower() not in _SMALL).upper()
            if len(initials) >= 2 and (initials in abbr or any(a.endswith(initials) for a in abbr)):   # USDA → Department of Agriculture
                ok |= {w.lower() for w in part}
                break
    return ok


def code_check(brief: dict, refs: list[dict], names: list[dict] | None = None, countries: list[str] | None = None) -> list[str]:
    """Problems a program can find for sure: numbers and English names that are not in the sources."""
    src = source_text(refs)
    have = numbers(src) | {v for w, v in _WORDS.items() if re.search(rf"\b{w}\b", src, re.I)}
    gloss = " ".join(f"{n.get('en', '')} {n.get('km', '')}" for n in names or [])
    have |= numbers(gloss)
    problems = []
    # Background in brackets (what a body is, ASEAN+3, "the six largest economies") is judged by the AI checker,
    # in both languages; the code checks numbers in the news itself (11 Dec: AMRO "+3" was rejected).
    summary = " ".join(re.sub(r"\([^()]*\)", " ", brief.get(k, ""))
                       for k in ("title_km", "title_en", "brief_km", "brief_en"))
    for n in sorted(numbers(summary) - have):
        # a number the outlets wrote another way (e.g. "1.2 million" for 1,200,000) also fails: better safe
        problems.append(f"number {n} is not in the sources")
    # Names can only be checked by code when every outlet wrote in English: a name taken from a Khmer outlet is
    # spelled in Khmer there (the checker AI covers those). Headlines are in Title Case, so only the brief is checked.
    english_only = refs and all(_latin(f"{r.get('title', '')} {r.get('summary', '')}") for r in refs)
    if english_only:
        low = (src + " " + gloss + " " + _spelled_out(src)).lower()
        en = re.sub(r"\([^()]*\)", " ", brief.get("brief_en", ""))   # background in brackets: the AI checker judges it (9 Dec)
        allowed = _COMMON | _MONTHS | _PLACES | {c.lower() for c in countries or []} | _acronym_words(en, src)
        for sent in re.split(r"(?<=[.!?:;—–\"“”(])\s*|\n", en):
            words = re.findall(r"[A-Za-z][A-Za-z'’\-]*", sent)
            for w in words[1:]:                      # the first word of a sentence is capitalised anyway
                base = w.strip("'’-").removesuffix("'s").removesuffix("’s")
                if not base[:1].isupper() or base.lower() in allowed:
                    continue
                parts = [x for x in re.split(r"[-’']", base.lower()) if x]
                if not all(x in low or x.rstrip("s") in low or x[:max(4, len(x) - 3)] in low for x in parts):
                    # (word parts and stems also match: Seattle-Singapore, Chinese ~ China, Investors ~ investor)
                    problems.append(f"name '{base}' is not in the sources")
    return list(dict.fromkeys(problems))


# 1 Jan 2027: the prepaid Gemini credit ran out on 31 Dec 15:24 and the radar only said "no new stories": Mak found out a day later.
# 402 = no credit left, 401/403 = the key is refused. Asking again is useless until Mak acts, so the run stops asking and says it loudly.
BLOCKED = {"code": 0}


def blocked_line() -> str:
    """The first lines of the editor's Telegram message when Google refuses to work for us; "" when all is well."""
    c = BLOCKED["code"]
    if not c:
        return ""
    if c == 402:
        return ("🔴 ព័ត៌មានថ្មីឈប់ផ្សាយ៖ ឥណទាន Gemini (Google AI) អស់ហើយ។ សូមបញ្ចូលប្រាក់៖ https://ai.studio/projects\n"
                "🔴 NEWS HAS STOPPED: the prepaid Gemini credit is used up. Buy credits (and turn on auto-reload) at the link above. "
                "The next run then publishes again by itself.\n\n")
    return (f"🔴 ព័ត៌មានថ្មីឈប់ផ្សាយ៖ Google មិនទទួលសោ Gemini ទេ (HTTP {c})។ សូមប្រាប់ Claude។\n"
            f"🔴 NEWS HAS STOPPED: Google refuses our Gemini key (HTTP {c}). Please tell Claude.\n\n")


# Free mode (Mak, 1 Jan 2027: pause the paid Gemini, "can any ways be for free?"). config `brief: free`; radar.yml then gives the radar ONLY the free
# key (a Google project without billing), so it can cost nothing. Measured that day: the good models together answer only about 20 times a day, the light
# ones about 500 each. The light ones write decent Khmer but pass each other's wrong words ("ពិនិត្យពិច័យ" for "scrutiny"). So: a light model writes, the
# other light one checks, and a GOOD model must say yes at the end (about one good call a story). No good yes = not published, tried again next run.
# The day starts again at midnight in California (15:00 in Cambodia).
FREE = {"on": False, "good": [], "light": [], "gap": {}, "last": {}, "dry": {}, "slow": {}, "until": 0.0, "timeout": 75}


def set_free(bc: dict) -> None:
    f = bc.get("free") or {}
    if not FREE["until"]:                            # the clock of the run starts once
        FREE["until"] = time.monotonic() + 60 * f.get("max_minutes", 25)
    FREE.update(on=f.get("enabled") is True, timeout=f.get("timeout_seconds", 75), good=list(f.get("good_models") or [bc.get("model", "gemini-3.6-flash")] + list(bc.get("fallback_models", ["gemini-3.8-flash"]))),
                light=list(f.get("light_models") or []), gap={"good": f.get("good_gap_seconds", 13), "light": f.get("light_gap_seconds", 5)})


def free_model(model: str, light: bool) -> str:
    """The free model for this job: a small job asked of the first (second…) good model goes to the first (second…) light one."""
    if light and FREE["light"] and model in FREE["good"]:
        return FREE["light"][min(FREE["good"].index(model), len(FREE["light"]) - 1)]
    return model


def writers() -> list[str]:
    """The good free models that still work, the best first; one that rests now comes after those that are ready."""
    now = time.monotonic()
    ok = [m for m in FREE["good"] if m not in FREE["dry"]]
    return sorted(ok, key=lambda m: FREE["last"].get(m, -1e9) + FREE["gap"].get("good", 0) > now + 1)


def checker(model: str) -> str:
    """Free mode: the light model that did NOT write the summary looks at it first."""
    other = [m for m in FREE["light"] if m != model]
    return other[0] if other else model


def _free_send(send, model: str, light: bool, body: dict) -> dict:
    """One free call: not faster than Google allows; asked once more when it was only too fast or busy."""
    if model in FREE["dry"]:
        raise RuntimeError(f"{model}: the free number of today is used up")
    for again in (True, False):
        wait = FREE["last"].get(model, -1e9) + FREE["gap"]["light" if light else "good"] - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        FREE["last"][model] = time.monotonic()
        try:
            d = send(body, FREE["timeout"])
            FREE["slow"].pop(model, None)
            return d
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 503):
                raise
            try:
                said = e.read().decode("utf-8", "replace")
            except Exception:  # noqa: BLE001
                said = ""
            if e.code == 429:
                ids = sorted(set(re.findall(r'"quotaId":\s*"([^"]+)"', said)))
                if "PerDay" in said:
                    FREE["dry"][model] = 1
                    log.warning("Free model %s: today's number is used up (%s)", model, ", ".join(ids))
                    raise
                log.info("Free model %s: too many at once (%s)", model, ", ".join(ids) or "no reason given")
            if e.code != 429 or len(FREE["good"]) > 2 or not again:      # busy: this model rests 30 s, the caller goes to the other one at once (1 Jan: waiting cost 20 minutes)
                FREE["last"][model] = time.monotonic() + 30
                raise
            log.info("Free model %s busy (HTTP %s): once more in 40 s", model, e.code)
            time.sleep(40)
        except (OSError, http.client.HTTPException):     # free calls can hang for minutes (26 Dec): two in a row and the model rests for this run
            FREE["slow"][model] = FREE["slow"].get(model, 0) + 1
            log.warning("Free model %s gave no answer in %s s", model, FREE["timeout"])
            if FREE["slow"][model] >= 2 and model in FREE["good"]:
                FREE["dry"][model] = 1
            raise
    raise RuntimeError("not reached")


def free_line() -> str:
    """One line for the editor's Telegram."""
    if not FREE["on"]:
        return ""
    return "\n   🆓 Free mode: $0. Calls by model: " + (" · ".join(f"{m.replace('gemini-', '')} {n}" for m, n in (USAGE.get("models") or {}).items()) or "none") + (
        f"\n   Used up (again from 15:00) or too slow: {', '.join(FREE['dry'])}" if FREE["dry"] else "")


def _post(model: str, key: str, prompt: str, task: str = "write", light: bool = False, level: str | None = None) -> dict:
    """One Gemini call (JSON answer). light=True: little "thinking" (Mak, 4 Dec 2026) for simple jobs such as
    choosing a photo or spotting repeats; writing and fact-checking keep full thinking. Tokens are counted per task."""
    gen = {"temperature": 0.1, "responseMimeType": "application/json"}
    if FREE["on"]:
        model = free_model(model, light)
    if light:
        gen["thinkingConfig"] = {"thinkingLevel": LIGHT_LEVEL} if model.startswith("gemini-3") else {"thinkingBudget": 0}
    elif level:                                      # writing / checking (Mak, 9 Dec 22:10): lighter thinking, same quality rules
        gen["thinkingConfig"] = {"thinkingLevel": level} if model.startswith("gemini-3") else {"thinkingBudget": BUDGET_25.get(level, 2048)}
    body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": gen}

    def send(b: dict, timeout: float = 60) -> dict:
        req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                     data=json.dumps(b).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": key})
        if BLOCKED["code"]:
            raise urllib.error.HTTPError(req.full_url, BLOCKED["code"], "not asked again in this run", None, None)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (401, 402, 403):
                BLOCKED["code"] = e.code
                log.error("Google refuses the AI: HTTP %s. No summaries until this is solved.", e.code)
            raise
    d = None if FREE["on"] else _flex(send, body)    # half price (Mak, 25 Dec); None = use the normal mode
    flex = d is not None
    try:
        d = d if flex else _free_send(send, model, light, body) if FREE["on"] else send(body)
    except urllib.error.HTTPError as e:
        if e.code != 400 or "thinkingConfig" not in gen:
            raise
        log.warning("Light thinking not accepted by %s; calling with normal thinking", model)
        gen.pop("thinkingConfig")
        d = send(body)
    u = d.get("usageMetadata") or {}                 # exact tokens Google charges for (thinking counts as output)
    t_in = int(u.get("promptTokenCount") or 0)
    t_out = int(u.get("candidatesTokenCount") or 0) + int(u.get("thoughtsTokenCount") or 0)
    USAGE["calls"] += 1
    m_ = USAGE.setdefault("models", {})
    m_[model] = m_.get(model, 0) + 1
    USAGE["in"] += t_in
    USAGE["out"] += t_out
    k = USAGE["tasks"].setdefault(task, {"calls": 0, "in": 0, "out": 0})
    k["calls"] += 1
    k["in"] += t_in
    k["out"] += t_out
    if flex:                                         # counted apart: these tokens cost half
        for u_ in (USAGE, k):
            u_["flex_calls"] = u_.get("flex_calls", 0) + 1
            u_["flex_in"] = u_.get("flex_in", 0) + t_in
            u_["flex_out"] = u_.get("flex_out", 0) + t_out
    parts = [x for x in d["candidates"][0]["content"]["parts"] if x.get("text") and not x.get("thought")]
    return json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", parts[0]["text"].strip()))


# Google's "Flex" mode (Mak, 25 Dec): the same model at half price, but slower and sometimes refused. Google never moves a
# refused call to the normal mode by itself, so we do. Stories must stay on time: a call waits at most `timeout` seconds, and after
# `max_minutes` of Flex in one run (waiting included) the rest of the run uses the normal mode.
# 27 Dec (Mak): a refused call (503/429) is asked once more after `retry_seconds`, then that ONE call uses the normal mode. After 2 failed
# calls in a row Flex rests `pause_seconds` and is tried again (before: off for the rest of the run, so only 5 of 42 calls cost half).
FLEX = {"on": False, "timeout": 150, "max_minutes": 15, "retry": 5, "pause": 120, "until": 0.0,
        "spent": 0.0, "fails": 0, "refused": 0, "timeouts": 0}


def set_flex(bc: dict) -> None:
    f = bc.get("flex") or {}
    FLEX.update(on=f.get("enabled") is True, timeout=f.get("timeout_seconds", 150), max_minutes=f.get("max_minutes", 15),
                retry=f.get("retry_seconds", 5), pause=f.get("pause_seconds", 120))


def _flex(send, body: dict) -> dict | None:
    if not FLEX["on"] or time.monotonic() < FLEX["until"] or FLEX["spent"] >= FLEX["max_minutes"] * 60:
        return None
    t0 = time.monotonic()
    why = ""
    try:
        for again in (True, False):
            try:
                d = send({**body, "service_tier": "flex"}, FLEX["timeout"])
                FLEX["fails"] = 0
                return d
            except urllib.error.HTTPError as e:
                FLEX["refused"] += 1
                why = f"HTTP {e.code}"
                if not again or e.code not in (429, 503):
                    break
                time.sleep(FLEX["retry"])
            except (OSError, ValueError, http.client.HTTPException) as e:       # no answer in time (Google may still bill it: reported), or cut off: not asked again
                FLEX["timeouts"] += 1
                why = e.__class__.__name__
                break
    finally:
        FLEX["spent"] += time.monotonic() - t0
    FLEX["fails"] += 1
    rest = FLEX["fails"] >= 2
    if rest:
        FLEX.update(fails=0, until=time.monotonic() + FLEX["pause"])
    log.warning("Flex call failed (%s): using the normal mode%s", why, f" for the next {FLEX['pause']} s" if rest else "")
    return None


def flex_line() -> str:
    """One line for the editor's Telegram: how much of this run was half price."""
    if not FLEX["on"]:
        return ""
    line = f"\n   Half price (Flex): {USAGE.get('flex_calls', 0)} of {USAGE['calls']} calls"
    if FLEX["refused"] or FLEX["timeouts"]:
        line += f" · {FLEX['refused']} refused, {FLEX['timeouts']} no answer in time → normal mode"
    return line


LIGHT_LEVEL = "low"
# Thinking for writing and fact-checking summaries: config `brief: thinking:` (Mak, 9 Dec 22:10: lighter thinking to save
# money, quality still a must; the code check, AI fact check and one rewrite stay; Mak corrects by hand after it goes live).
THINK = {"write": None, "check": None}           # None = the model's normal (full) thinking
BUDGET_25 = {"low": 512, "medium": 2048, "high": 8192}   # the same levels for the 2.5 fallback model (thinking tokens)


def set_thinking(bc: dict) -> None:
    t = bc.get("thinking") or {}
    for k in THINK:
        v = t.get(k)
        THINK[k] = v if v in ("low", "medium", "high") else None


# Gemini use in this run (every call goes through _post): calls and tokens, priced with config `brief: price_*`
USAGE = {"calls": 0, "in": 0, "out": 0, "tasks": {}}


def prices(cfg: dict, day: str | None = None) -> tuple[float, float]:
    """Price per 1M tokens (in, out) on that day (Cambodia date): config `brief: prices`, the newest one already started."""
    from datetime import datetime, timedelta, timezone
    bc = cfg.get("brief") or {}
    day = day or (datetime.now(timezone.utc) + timedelta(hours=7)).date().isoformat()
    now = [p for p in sorted(bc.get("prices") or [], key=lambda p: str(p["from"])) if str(p["from"]) <= day]
    return (now[-1]["in"], now[-1]["out"]) if now else (1.50, 7.50)     # unknown = the full price, never too low


def daily_budget(cfg: dict, now=None) -> float:
    """The $ limit that holds right now (Mak, 26 Dec: $0.65 a day from 1 Jan 2027). `budget_from` = the limits with their start date.
    A limit with `shares` keeps money for the later runs: [[hour, share], …] = before that hour (Cambodia) at most this part of the day."""
    from datetime import datetime, timedelta, timezone
    bc = cfg.get("brief") or {}
    now = now or datetime.now(timezone.utc) + timedelta(hours=7)
    act = [b for b in sorted(bc.get("budget_from") or [], key=lambda b: str(b["from"])) if str(b["from"]) <= now.date().isoformat()]
    if not act:
        return float(bc.get("daily_budget_usd", 1.0))
    for hour, share in act[-1].get("shares") or []:
        if now.hour < hour:
            return round(act[-1]["usd"] * share, 4)
    return float(act[-1]["usd"])


def cost(cfg: dict, u: dict | None = None, day: str | None = None) -> float:
    if FREE["on"]:
        return 0.0
    u = u or USAGE
    p_in, p_out = prices(cfg, day)
    return ((u["in"] - u.get("flex_in", 0) / 2) * p_in + (u["out"] - u.get("flex_out", 0) / 2) * p_out) / 1e6


def usage_today(cfg: dict) -> dict:
    """Today's totals so far (Cambodia date), from data/ai_usage.json, plus this run."""
    from .common import DATA, read_json
    from datetime import datetime, timedelta, timezone
    day = (datetime.now(timezone.utc) + timedelta(hours=7)).date().isoformat()
    log_ = read_json(DATA / "ai_usage.json", {})
    t = log_.get(day) or {"calls": 0, "in": 0, "out": 0, "usd": 0.0, "stories": 0}
    return {**t, "day": day, "usd": t.get("usd", 0.0) + cost(cfg, day=day)}


def save_usage(cfg: dict, stories_published: int, report: list | None = None) -> dict:
    """Add this run to data/ai_usage.json (kept 60 days). Returns today's totals."""
    from .common import DATA, read_json, write_json
    t = usage_today(cfg)
    log_ = read_json(DATA / "ai_usage.json", {})
    old = log_.get(t["day"]) or {"calls": 0, "in": 0, "out": 0, "usd": 0.0, "stories": 0, "runs": 0}
    new = {"calls": old["calls"] + USAGE["calls"], "in": old["in"] + USAGE["in"], "out": old["out"] + USAGE["out"],
           "usd": round(old.get("usd", 0.0) + cost(cfg, day=t["day"]), 4), "stories": old.get("stories", 0) + stories_published,
           "runs": old.get("runs", 0) + 1,
           "blocked": BLOCKED["code"],                 # of the newest run: the Desk shows it (1 Jan)
           "flex_calls": old.get("flex_calls", 0) + USAGE.get("flex_calls", 0),   # half-price calls (25 Dec)
           # fact-check record (Mak, 5 Dec): how many summaries passed, failed, needed a rewrite, were checked again
           "passed": old.get("passed", 0) + sum(1 for x in report or [] if x.startswith("✅")),
           "failed": old.get("failed", 0) + sum(1 for x in report or [] if x.startswith("❌")),
           "rewritten": old.get("rewritten", 0) + sum(1 for x in report or [] if x.startswith("✅") and "rewritten" in x),
           "rechecked_rewritten": old.get("rechecked_rewritten", 0) + sum(1 for x in report or [] if x.startswith("♻️")),
           "fact_checks": old.get("fact_checks", 0) + (USAGE["tasks"].get("check") or {}).get("calls", 0),
           "tasks": {k: {f: (old.get("tasks") or {}).get(k, {}).get(f, 0) + v[f] for f in ("calls", "in", "out")}
                     for k, v in {**{k: {"calls": 0, "in": 0, "out": 0} for k in (old.get("tasks") or {})}, **USAGE["tasks"]}.items()}}
    log_[t["day"]] = new
    write_json(DATA / "ai_usage.json", dict(sorted(log_.items())[-60:]))
    write_json(DATA.parent / "docs" / "ai-usage.json", {"note": "Gemini use by Khmer-Asian News, per day (Cambodia time). "
               "Tokens are the numbers Google returns with every answer (usageMetadata); cost uses the prices in config.yaml.",
               "price_in": prices(cfg)[0], "price_out": prices(cfg)[1],
               "days": dict(sorted(log_.items())[-60:])})
    return {**new, "day": t["day"]}


def _call(model: str, key: str, prompt: str) -> dict | None:
    out = _post(model, key, prompt, level=THINK["write"])
    if not all(isinstance(out.get(k), str) and out[k].strip() for k in ("title_km", "title_en", "brief_km", "brief_en")):
        return None
    return out


def sentences(text: str, km: bool) -> list[str]:
    parts = re.split(r"(?<=[។?!])\s*", text) if km else re.split(r"(?<=[.!?])\s+(?=[\"“‘'(]?[A-Z0-9])", text)
    return [p.strip() for p in parts if p.strip()]


# words that change how sure or how strong a sentence is: a cut may never take one out of a sentence that stays
_HEDGE = re.compile(r"\b(?:not|no|never|without|may|might|can|could|would|should|about|around|nearly|almost|over|under|up to|at least|more than|less than|"
                    r"alleged\w*|suspected|reported\w*|expected|estimated|planned|plans?|proposed|accused|if|unless|until|only|some)\b"
                    r"|មិន|គ្មាន|ពុំ|អាច|ប្រហែល|ជិត|ជាង|យ៉ាងតិច|សង្ស័យ|ចោទ|រំពឹង|ព្យាករ|គ្រោង|ស្នើ|ប្រសិន|បើ|លុះ|តែ", re.I)


def only_cut(old: str, new: str, km: bool) -> bool:
    """True when `new` is `old` with whole sentences, or one run of words inside a sentence, taken out: nothing added, changed or moved."""
    def plain(x: str) -> str:
        return re.sub(r"[\s\u200b-\u200d,.។!?]+", "" if km else " ", x).strip().lower()
    left = sentences(old, km)
    for n in sentences(new, km):
        a = plain(n)
        while left:
            o = left.pop(0)
            b = plain(o)
            if a == b:
                break
            i = 0
            while i < min(len(a), len(b)) and a[i] == b[i]:
                i += 1
            j = 0
            while j < min(len(a), len(b)) - i and a[-1 - j] == b[-1 - j]:
                j += 1
            if len(a) < len(b) and i + j >= len(a) and len(a) >= 12 and sorted(x.lower() for x in _HEDGE.findall(o)) == sorted(x.lower() for x in _HEDGE.findall(n)):
                break
        else:
            return False
    return True


def trim(model: str, key: str, items: str, out: dict, probs: list[str], least: int = 3) -> dict | None:
    """The summary with only the wrong detail taken out, or None. The caller checks it again in full: a cut never publishes by itself."""
    got = _post(model, key, TRIM.format(items=items, problems="\n".join(f"- {p}" for p in probs[:8]), **{k: out[k] for k in ("title_km", "title_en", "brief_km", "brief_en")}),
                task="trim", light=True)
    new = {k: str(got.get(k) or "").strip() for k in ("brief_km", "brief_en")}
    if not all(new.values()) or any(new[k] == out[k] for k in new):
        return None
    n = {k: len(sentences(v, k == "brief_km")) for k, v in new.items()}
    if n["brief_km"] != n["brief_en"] or n["brief_en"] < 2 or n["brief_en"] + bool(out.get("background_en")) < least:
        log.info("Cut summary not used: %d Khmer and %d English sentences left", n["brief_km"], n["brief_en"])
        return None
    if not all(only_cut(out[k], new[k], k == "brief_km") for k in new):
        log.info("Cut summary not used: it changed more than it cut")
        return None
    return {**out, **new}


def ai_check(model: str, key: str, items: str, brief: dict, names: str) -> list[str]:
    summary = "\n".join(f"{k}: {brief[k]}" for k in ("title_km", "title_en", "brief_km", "brief_en", "background_km", "background_en") if brief.get(k))
    text = CHECK.format(items=items, summary=summary, names=names)

    def verdict(out: dict) -> list[str]:
        probs = [str(p) for p in (out.get("problems") or []) if str(p).strip()]
        if out.get("ok") is not True and not probs:
            probs = ["the checker did not confirm the summary"]
        return probs
    if not FREE["on"]:
        return verdict(_post(model, key, text, task="check", level=THINK["check"]))
    # free mode: first the other light model (many calls a day) finds the plain mistakes; only what passes goes to a GOOD model, whose yes is needed
    probs = verdict(_post(checker(model), key, text, task="check", level=THINK["check"]))
    if probs:
        return probs
    for m in writers()[:4]:
        try:
            return verdict(_post(m, key, text, task="final", level=THINK["check"]))
        except Exception as e:  # noqa: BLE001
            log.warning("Final check: %s gave no answer (%s)", m, e.__class__.__name__)
    raise RuntimeError("no good free model could check")      # no good check = no publish


def terms_block(terms: list[dict]) -> str:
    if not terms:
        return ""
    lines = "\n".join(f"- {t['en']} = {t['km']}" + (f" ({t['note']})" if t.get("note") else "") for t in terms if t.get("en") and t.get("km"))
    return f"\nTERMS: translate these words into Khmer exactly like this (English = Khmer):\n{lines}\n"


def names_block(names: list[dict]) -> str:
    if not names:
        return ""
    lines = "\n".join(f"- {n['km']} = {n['en']}" for n in names if n.get("km") and n.get("en"))
    return f"\nNAMES: when one of these people or bodies is in the story, write the name exactly like this (Khmer = English):\n{lines}\n"


def facts_block(facts: list[str]) -> str:
    """Facts the AI may remember in an old form (Mak, 27 Dec 2026: ASEAN has 11 members, not 10). For the writer AND the checker."""
    if not facts:
        return ""
    return ("\nFACTS: background that is certain today. Your own memory may be older: these lines win. Never write an older\n"
            "form, and never list the form below as a problem:\n" + "\n".join(f"- {f}" for f in facts) + "\n")


# "ASEAN is a regional organisation of 10 countries" -> 11. Only sentences that say what ASEAN IS: "ASEAN had 10 members
# until 2025", "10 ASEAN ministers met" and "the 10 other members" stay as they are.
_ASEAN_EN = re.compile(r"(\bASEAN(?: \([^()]*\))? (?:is|has|comprises|includes|consists of|groups)\b(?:(?!\b(?:other|until|before|was|were|had)\b)[^.!?]){0,90}?)\b(10|ten)\b(?=[ -](?:(?:south-?east asian|member|asean) ?)*(?:countries|nations|states|members|economies|member|nation|country)\b)", re.I)
_ASEAN_KM = re.compile(r"(អាស៊ាន(?: ?\([^()]*\))? ?(?:គឺ)?(?:ជា|មាន)(?:(?!ផ្សេងទៀត|កាលពី|មុន)[^។!?]){0,90}?(?:ប្រទេស|រដ្ឋ|សមាជិក)(?:សមាជិក)? ?(?:ចំនួន|ទាំង)? ?)(១០|10|ដប់)(?![0-9០-៩.,មួ])(?! ?(?:ផ្សេង|ឆ្នាំ|លាន|ពាន់|ភាគរយ))")


def fix_facts(s: dict) -> bool:
    """Correct an old ASEAN member count in a story's text by program, whatever the AI wrote. True = something changed."""
    changed = False
    for k in ("brief_en", "bg_en", "background_en", "brief_km", "bg_km", "background_km"):
        t = s.get(k)
        if not isinstance(t, str) or not t:
            continue
        new = (_ASEAN_EN.sub(lambda m: m[1] + ("11" if m[2] == "10" else "eleven"), t) if k.endswith("_en")
               else _ASEAN_KM.sub(lambda m: m[1] + {"១០": "១១", "10": "11", "ដប់": "ដប់មួយ"}[m[2]], t))
        if new != t:
            s[k], changed = new, True
    return changed


_SENT_EN = re.compile(r"(?<=[.!?])\s+")
_SENT_KM = re.compile(r"(?<=[។!?])\s*")


def background_ok(bg_km: str, bg_en: str) -> bool:
    """Code guards for the one background sentence (14 Dec): both languages, one sentence each, short."""
    bg_km, bg_en = (bg_km or "").strip(), (bg_en or "").strip()
    if not bg_km or not bg_en:
        return False
    if len(bg_en.split()) > 30 or len(bg_km) > 260:
        return False
    return len([x for x in _SENT_EN.split(bg_en) if x.strip()]) == 1 and len([x for x in _SENT_KM.split(bg_km) if x.strip()]) == 1


def with_background(text: str, bg: str, km: bool) -> str:
    """The background sentence goes after the summary's first sentence."""
    parts = [x for x in (_SENT_KM if km else _SENT_EN).split(text.strip()) if x.strip()]
    if not bg or not parts:
        return text
    return " ".join([parts[0].strip(), bg.strip(), *(x.strip() for x in parts[1:])]).strip()


def without_background(s: dict) -> dict:
    """The checked parts of a published summary: the background sentence is taken out again (for re-checks)."""
    b = {k: s[k] for k in ("title_km", "title_en", "brief_km", "brief_en")}
    for lang in ("km", "en"):
        bg = s.get(f"bg_{lang}")
        if bg:
            b[f"brief_{lang}"] = re.sub(r"\s{2,}", " ", b[f"brief_{lang}"].replace(bg, "")).strip()
            b[f"background_{lang}"] = bg
    return b


PROMPT_V = 4   # 4 (14 Dec): one background sentence allowed — stories that failed over it get one more chance; bump when the writing rules change: stories that failed under older rules get one more chance (11 Dec)
FAILED = Path(__file__).resolve().parent.parent / "data" / "ai_failed.json"


def today() -> str:
    return datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m-%d")


def _load_failed() -> dict:
    try:
        d = json.loads(FAILED.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    return {k: v for k, v in d.items() if v.get("day", "") >= (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d")}


def _save_failed(d: dict) -> None:
    try:
        FAILED.write_text(json.dumps(d, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        log.warning("Could not save %s: %s", FAILED, e)


CHECK_V = 2    # bump when the check rules change: published summaries are checked again (4 Dec: word strength, TERMS)


def recheck(stories: list[dict], cfg: dict, report: list) -> int:
    """Check summaries made under older rules again; a summary that fails is removed and written again."""
    key = os.environ.get("GEMINI_API_KEY")
    bc = cfg.get("brief") or {}
    set_thinking(bc)
    set_flex(bc)
    set_free(bc)
    if not key:
        return 0
    nb = names_block(cfg.get("names") or []) + terms_block(cfg.get("terms") or []) + facts_block(cfg.get("facts") or [])
    n = 0
    for s in stories:
        if not s.get("brief_km") or s.get("check_v", 1) >= CHECK_V or n >= bc.get("max_recheck", 30):
            continue
        if usage_today(cfg)["usd"] >= daily_budget(cfg):
            break
        items = "\n".join(f"- {r['source']}: {r['title']}" + (f" | {r.get('snip')}" if r.get("snip") else "") for r in s["refs"])
        brief = without_background(s)
        try:
            probs = code_check(brief, s["refs"], cfg.get("names") or []) or ai_check(s.get("ai") or bc.get("model", "gemini-3.6-flash"), key, items, brief, nb)
        except Exception as e:  # noqa: BLE001
            log.warning("Re-check failed for %s: %s", s["key"], e)
            continue
        n += 1
        if probs:
            for k in ("title_km", "title_en", "brief_km", "brief_en", "ai", "checked", "bg_km", "bg_en"):
                s.pop(k, None)
            report.append(f"♻️ Re-checked, written again: {(brief['title_en'])[:60]} — {probs[0][:90]}")
        else:
            s["check_v"] = CHECK_V
    return n


def publish_target(cfg: dict, now=None) -> int | None:
    """New summaries this run may publish (Mak, 29 Dec: about 10 a day from 1 Jan 2027). None = no such limit.
    `publish_from` = the limits with their start date; `evening` holds from 17:00 Cambodia time."""
    from datetime import datetime, timedelta, timezone
    now = now or datetime.now(timezone.utc) + timedelta(hours=7)
    act = [b for b in sorted((cfg.get("brief") or {}).get("publish_from") or [], key=lambda b: str(b["from"]))
           if str(b["from"]) <= now.date().isoformat()]
    if not act:
        return None
    return int(act[-1].get("evening", act[-1]["per_run"]) if now.hour >= 17 else act[-1]["per_run"])


def by_turns(stories: list[dict], cfg: dict) -> list[dict]:
    """With a limit per run the order decides who gets a place: urgent single-source news first, then the regions
    take turns by their share (Cambodia 40%, Asia 40%, Western 20%), each region in the order it came."""
    share = (cfg.get("regions") or {}).get("quota") or {"cambodia": 0.4, "asia": 0.4, "western": 0.2}
    seen: dict = {}
    keyed = []
    for i, s in enumerate(stories):
        if s.get("brief_km"):                        # already has its summary: takes no turn
            keyed.append((9e9, i, s))
            continue
        if s.get("critical"):
            keyed.append((-1, i, s))
            continue
        r = s.get("region")
        seen[r] = seen.get(r, 0) + 1
        keyed.append(((seen[r] - 0.5) / (share.get(r) or 0.1), i, s))
    return [s for _, _, s in sorted(keyed, key=lambda k: k[:2])]


def add_briefs(stories: list[dict], cfg: dict, report: list | None = None) -> int:
    """Write and check summaries. `report` (if given) gets one line per story tried: for the editor's Telegram."""
    key = os.environ.get("GEMINI_API_KEY")
    bc = cfg.get("brief") or {}
    set_thinking(bc)
    set_flex(bc)
    set_free(bc)
    if not key or bc.get("enabled", True) is False:
        return 0
    models = [bc.get("model", "gemini-3.6-flash")] + list(bc.get("fallback_models", ["gemini-3.8-flash"]))
    names = cfg.get("names") or []
    nb = names_block(names) + terms_block(cfg.get("terms") or []) + facts_block(cfg.get("facts") or [])
    countries = [w for v in (cfg.get("countries") or {}).values() if isinstance(v, dict)
                 for phrase in (v.get("en") or []) + [v.get("label", "")] for w in str(phrase).split()]
    done = 0
    report = report if report is not None else []
    failed = _load_failed()
    target = publish_target(cfg)
    for s in (stories if target is None else by_turns(stories, cfg)):
        if target is not None and done >= target:
            report.append(f"🎯 {target} new summaries published: this run's number is reached, the rest is not paid for")
            break
        if s.get("ai_failed") and s["key"] not in failed:
            s.pop("ai_failed")                       # counted while Google gave no answer (31 Dec, 1 Jan)
        if s.get("brief_km") or s.get("ai_failed", 0) >= 2 or done >= bc.get("max_per_run", 20):
            continue
        f = failed.get(s["key"])
        if f and f.get("v") == PROMPT_V and len(s["refs"]) <= f.get("refs", 0):
            continue                                 # failed before with the same outlets: do not pay again (11 Dec)
        if usage_today(cfg)["usd"] >= daily_budget(cfg):
            if not any("budget" in x for x in report):
                report.append(f"💰 Daily AI budget (${daily_budget(cfg):.2f} up to this run) reached: no more summaries in this run")
            break
        if FREE["on"] and (all(m in FREE["dry"] for m in FREE["good"]) or time.monotonic() > FREE["until"]):
            report.append("🆓 The free AI calls or the time of this run are used up: no more summaries in this run")
            break
        items = "\n".join(f"- {r['source']}: {r['title']}" + (f" | {r.get('summary') or r.get('snip')}" if r.get("summary") or r.get("snip") else "")
                          for r in s["refs"])
        title = s.get("title", "")[:70]
        fix, result = "", None
        for attempt in (1, 2, 3) if FREE["on"] else (1, 2):      # light calls are plenty: one more try
            prompt = PROMPT.format(n=len(s["refs"]), items=items, names=nb, fix=fix)
            out = model_used = None
            for model in FREE["light"] if FREE["on"] else models:
                try:
                    out = _call(model, key, prompt)
                except Exception as e:  # noqa: BLE001
                    log.warning("Gemini %s failed for %s: %s", model, s["key"], e)
                    if FREE["on"] and time.monotonic() > FREE["until"]:
                        break
                    continue
                if out:
                    model_used = model
                    break
            if not out:
                break
            pw = str(out.get("photo_words") or "").strip().lower()   # photo search words from the same call (12 Dec)
            bg = {k: str(out.get(k) or "").strip() for k in ("background_km", "background_en")}
            out = {k: out[k].strip() for k in ("title_km", "title_en", "brief_km", "brief_en")}
            if background_ok(bg["background_km"], bg["background_en"]):
                out.update(bg)                       # checked by the AI checker on its own (code checks: news only)
            fix_facts(out)                           # 27 Dec: ASEAN has 11 members
            probs = code_check(out, s["refs"], names, countries)
            if not probs or attempt == 1:
                # 11 Dec: on the first try the AI check runs even when the code check failed, so the one rewrite
                # fixes ALL problems at once (before, it fixed a name and then failed on something new)
                try:
                    probs = probs + ai_check(model_used, key, items, out, nb)
                except Exception as e:  # noqa: BLE001  (no check = no publish)
                    probs = probs + [f"the fact check could not run ({e.__class__.__name__})"]
            if probs and all(p.strip().upper().startswith("BACKGROUND") for p in probs):
                # only the background sentence failed: drop it, the checked news is published (no paid rewrite)
                log.info("Background sentence dropped for %s: %s", s["key"], "; ".join(probs))
                out.pop("background_km", None); out.pop("background_en", None)
                probs = []
            if not probs:
                result = (out, model_used, attempt)
                break
            log.info("Summary check failed (try %d) for %s: %s", attempt, s["key"], "; ".join(probs))
            first = "\n".join(f"{k}: {out[k]}" for k in ("title_km", "title_en", "brief_km", "brief_en", "background_km", "background_en") if out.get(k))
            fix = ("\nYour first version is below, with the fact checker's problems. EDIT it: keep every sentence that "
                   "was right, change only what the problems name, and leave a detail out if the sources do not "
                   "support it. Do not add anything new.\nProblems:\n" + "\n".join(f"- {p}" for p in probs[:8]) +
                   "\nFirst version:\n" + first + "\n")
        cut = False
        tc = bc.get("trim") or {}
        if not result and out and probs and tc.get("enabled") and usage_today(cfg)["usd"] < daily_budget(cfg):
            try:
                if any(p.strip().upper().startswith("BACKGROUND") for p in probs):
                    out.pop("background_km", None); out.pop("background_en", None)
                left = trim(model_used, key, items, out, [p for p in probs if not p.strip().upper().startswith("BACKGROUND")], int(tc.get("min_sentences", 3)))
                if left:
                    again = code_check(left, s["refs"], names, countries) or ai_check(model_used, key, items, left, nb)
                    if again:
                        log.info("Cut summary failed the check for %s: %s", s["key"], "; ".join(again))
                    else:
                        log.info("Cut summary passed for %s\n  before: %s\n  after:  %s", s["key"], out["brief_en"], left["brief_en"])
                        result, cut = (left, model_used, 3), True
            except Exception as e:  # noqa: BLE001  (no check = no publish)
                log.warning("Cutting failed for %s: %s", s["key"], e)
        if result:
            out, model_used, attempt = result
            bgk, bge = out.pop("background_km", ""), out.pop("background_en", "")
            if bgk and bge:                          # the one background sentence, after the first sentence (14 Dec)
                out["brief_km"] = with_background(out["brief_km"], bgk, True)
                out["brief_en"] = with_background(out["brief_en"], bge, False)
                s.update(bg_km=bgk, bg_en=bge)
            else:
                s.pop("bg_km", None); s.pop("bg_en", None)
            s.update(out, ai=model_used, checked=True, check_v=CHECK_V)
            s.pop("ai_failed", None)
            w = re.sub(r"[^a-z ]", "", pw)[:40].strip()
            from .photos import BAD_WORDS
            if w == "none" or (w and not BAD_WORDS.search(w)):     # saves the photo step's own word call (Mak, 12 Dec)
                s.setdefault("photo_words", w)
            done += 1
            report.append(f"✅ {title}" + (" (rewritten once)" if attempt == 2 else " (wrong detail cut out, checked again)" if cut else "") + (" (+1 background sentence)" if bgk and bge else ""))
        else:
            judged = bool(out) and not any("could not run" in p for p in probs)
            if judged:                               # 1 Jan: only a summary that was written, checked and refused counts; "no answer" is tried again
                s["ai_failed"] = s.get("ai_failed", 0) + 1
                failed[s["key"]] = {"refs": len(s["refs"]), "v": PROMPT_V, "day": today()}
            why = probs[0] if out and probs else "the AI did not answer"
            report.append(f"❌ {title} — headline only: {why}")
    _save_failed(failed)
    log.info("AI summaries written and checked: %d", done)
    return done
