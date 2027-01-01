# The week's songs: one summary every Friday, 17:36

Mak, 1 Jan 2027, 21:40: "Ok once a week to summary the song." His standing order for this ONE weekly story; no other singer or celebrity news.
Nobody watches this run: ask nothing. No paid AI, no subagents, at most 10 web calls.

1. `git pull`; if "Talking points radar" runs, wait for it (never cancel). `pip install --break-system-packages -q -r requirements.txt pytest`.
2. `python -m khmerasian song-week`: places per day, new songs, days as #1. Then fresh numbers: start workflow `song-chart.yml` (`gh api -X POST repos/putheamak/khmer-asian-news/actions/workflows/song-chart.yml/dispatches -f ref=main`) and read its log (lines CHART; the title of a song that is not on our page is there too).
   If the chart was not stored on at least 4 of the 7 days, say in the story which days it covers.
3. Write ONE story, like a news summary: what was #1 and for how many days, the highest new song, the biggest climb, how many views (say "worldwide"), and when the chart was read (day and hour in Cambodia). 3 to 5 sentences, the same number in Khmer and English.
   - Words: "YouTube's popular music chart for Cambodia". Never "most listened by Cambodians N times". No lyrics, not one line. No gossip, no opinion on a song. Song titles and names exactly as on YouTube.
   - Every place number comes from the chart that is read, never from a position on our page.
   - Background on a singer only from a page read in this run.
4. File outside the repository, key `song-week-YYYYMMDD`: the fields of NEWS-DAILY.md step 5, photo_words "none", and
   `"own": {"topics": ["people"], "countries": ["cambodia"], "song": "<YouTube id of the main song, if it is on our page; else \\"1\\">", "refs": [{source: "YouTube · <channel>", title, link}, … the songs named], "media": [{"type": "video", "link": "https://www.youtube.com/watch?v=<main song>", "source": "<channel>", "published": "<its time>"}]}`.
   The main song must be one that our song page shows (docs/songs.json), because the button under the story opens that page and tells its place now.
5. Steps 6 to 10 of NEWS-DAILY.md (check, read again, tests, commit only data/hand_briefs.json, publish with hand=true, prove it live). Not between 18:42 and 19:10.
   Just before publishing, compare the place numbers in the story with the chart once more.
6. Message to Mak (SendUserMessage), short: the title, the top 3, anything to check.
