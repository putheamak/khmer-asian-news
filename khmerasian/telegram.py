"""Send the digest to the editor's Telegram chat (read-only: the radar does not act on replies)."""
from __future__ import annotations

import json
import os
import urllib.request

from .common import log


def send_message(text: str) -> bool:
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not (token and chat):
        log.info("Telegram not set up (TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID missing): digest not sent")
        return False
    ok = True
    for part in _split(text, 3900):
        body = json.dumps({"chat_id": chat, "text": part, "disable_web_page_preview": True}).encode()
        req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=body,
                                     headers={"Content-Type": "application/json"})
        try:
            urllib.request.urlopen(req, timeout=30).read()
        except Exception as e:  # noqa: BLE001
            log.warning("Telegram send failed: %s", e)
            ok = False
    return ok


def _split(text: str, size: int) -> list[str]:
    parts, cur = [], ""
    for block in text.split("\n\n"):
        if len(cur) + len(block) + 2 > size and cur:
            parts.append(cur)
            cur = ""
        cur = f"{cur}\n\n{block}" if cur else block
    return parts + ([cur] if cur else [])
