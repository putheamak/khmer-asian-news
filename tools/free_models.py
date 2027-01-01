"""Which models answer on the free key right now? Reads only, costs nothing. One small Khmer writing task for each. (1 Jan 2027)"""
import json, os, time, urllib.error, urllib.request
K = os.environ["GEMINI_API_KEY"]; B = "https://generativelanguage.googleapis.com/v1beta/"
H = {"x-goog-api-key": K, "Content-Type": "application/json"}
d = json.load(urllib.request.urlopen(urllib.request.Request(B + "models?pageSize=200", headers=H), timeout=30))
names = [m["name"].split("/")[1] for m in d["models"] if "generateContent" in m.get("supportedGenerationMethods", [])]
print("LIST", " ".join(names))
ask = [m for m in names if any(w in m for w in ("flash", "hydrogen", "gemma-4")) and not any(w in m for w in ("tts", "image", "live", "audio", "latest", "transcribe", "robot", "computer", "2.0", "1.5", "omni"))]
P = 'Write news in JSON {"title_km","title_en","brief_km","brief_en"}; brief = 3 sentences, plain Khmer, only these facts: Cambodia exported 12 million tonnes of rice and paddy in 2026, 8% more than 2025, the Ministry of Agriculture said. Vietnam was the largest buyer.'
for m in ask[:16]:
    t = time.time()
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(B + f"models/{m}:generateContent", headers=H, data=json.dumps({"contents": [{"parts": [{"text": P}]}], "generationConfig": {"temperature": 0.1}}).encode()), timeout=75))
        print("MODEL", m, f"{time.time() - t:.0f}s", " ".join(r["candidates"][0]["content"]["parts"][-1]["text"].split())[:520])
    except urllib.error.HTTPError as e:
        b = e.read().decode("utf-8", "replace"); import re
        print("MODEL", m, f"{time.time() - t:.0f}s HTTP {e.code}", re.findall(r'"quotaId": "([^"]+)"|"quotaValue": "(\d+)"', b)[:4] or " ".join(b.split())[:160])
    except Exception as e:  # noqa: BLE001
        print("MODEL", m, f"{time.time() - t:.0f}s {e!r}")
