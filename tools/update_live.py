"""Read only: does the LIVE page carry the 1 Jan rule (no refresh by itself), and do page and version.json agree?"""
import json, re, time, urllib.request
g = lambda u: urllib.request.urlopen(urllib.request.Request(u + "?t=%d" % time.time(), headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode()
h, v = g("https://taprom.com/"), json.loads(g("https://taprom.com/version.json"))["v"]
print("SONGS update rule live:", "function listening()" in h and "quietNow" not in h, "| same version:", re.search(r'const BUILD="(\w+)"', h)[1] == v)
