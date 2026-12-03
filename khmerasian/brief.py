"""AI summaries for talking points (Gemini). Mak's choice (3 Dec 2026): automatic, clearly labelled
"AI summary, not yet checked by the editor".

Rules for the writer, so it cannot add what the outlets did not say:
- it sees ONLY the outlets' headlines and the short descriptions they published;
- no outside facts, no numbers that are not in that text, no opinions, no party politics;
- 3-5 sentences in Khmer and in English, plus a Khmer and an English headline;
- the last sentence says what it means for Cambodia / Southeast Asia, or honestly that there is no direct link yet.
Needs the GEMINI_API_KEY secret; without it nothing happens. At most `brief: max_per_run` new summaries a run.
"""
from __future__ import annotations

import json
import os
import urllib.request

from .common import log

PROMPT = """You write short, neutral news summaries for Khmer-Asian News, a Khmer-lens Southeast Asia news site.

Below are headlines (and short descriptions where available) from {n} independent news outlets about ONE story.
Write ONLY from this text. Do not add any fact, name, number, date or quote that is not in it. If the outlets
disagree, say so. No opinions, no advice, no party politics.

Return JSON with exactly these keys:
- "title_km": a clear Khmer headline (natural, standard Khmer used by Cambodian news media)
- "title_en": a clear English headline
- "brief_km": 3 to 5 short sentences in Khmer: what happened, who, where, when (only if given)
- "brief_en": the same in English
The LAST sentence of each brief says what this means for people in Cambodia or Southeast Asia. If the text gives
no real link to Cambodia or the region, say honestly that there is no direct link reported yet. Do not invent one.

Outlets:
{items}
"""


def _call(model: str, key: str, prompt: str) -> dict | None:
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"}}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                 data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.loads(r.read())
    text = d["candidates"][0]["content"]["parts"][0]["text"]
    out = json.loads(text)
    if not all(isinstance(out.get(k), str) and out[k].strip() for k in ("title_km", "title_en", "brief_km", "brief_en")):
        return None
    return out


def add_briefs(stories: list[dict], cfg: dict) -> int:
    key = os.environ.get("GEMINI_API_KEY")
    bc = cfg.get("brief") or {}
    if not key or bc.get("enabled", True) is False:
        return 0
    models = [bc.get("model", "gemini-3.6-flash")] + list(bc.get("fallback_models", ["gemini-2.5-flash"]))
    done = 0
    for s in stories:
        if s.get("brief_km") or done >= bc.get("max_per_run", 20):
            continue
        items = "\n".join(f"- {r['source']}: {r['title']}" + (f" | {r['summary']}" if r.get("summary") else "")
                          for r in s["refs"])
        prompt = PROMPT.format(n=len(s["refs"]), items=items)
        for model in models:
            try:
                out = _call(model, key, prompt)
            except Exception as e:  # noqa: BLE001
                log.warning("Gemini %s failed for %s: %s", model, s["key"], e)
                continue
            if out:
                s.update({k: out[k].strip() for k in ("title_km", "title_en", "brief_km", "brief_en")}, ai=model)
                done += 1
                break
    log.info("AI summaries written: %d", done)
    return done
