// Read-only check (13 Dec): for the latest Facebook posts, does Facebook's own page say the post holds a video/reel?
// Prints link SHAPES only (letters/numbers masked), never the text or who posted.
let s = "";
process.stdin.on("data", (d) => (s += d)).on("end", async () => {
  const mask = (u) => String(u || "").replace(/[A-Za-z0-9_-]{5,}/g, (m) => (/^(watch|share|posts|videos|reel|reels|photo|photos|permalink|facebook|video)$/i.test(m) ? m : "#"));
  for (const r of JSON.parse(s)[0].results) {
    try {
      const res = await fetch(r.link, { headers: { "User-Agent": "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)", "Accept-Language": "en" } });
      const h = (await res.text()).slice(0, 600000);
      const g = (p) => { const m = h.match(new RegExp(`<meta[^>]+property=["']${p}["'][^>]+content=["']([^"']+)`, "i")); return m ? m[1] : ""; };
      const inPage = h.match(/facebook\.com\\?\/(reel|[\w.]+\\?\/videos)\\?\/\d+/);
      const vidNo = h.match(/"video_id"\s*:\s*"(\d{6,})"/) || h.match(/\\?\/videos\\?\/(\d{6,})/) || h.match(/\\?\/reel\\?\/(\d{6,})/) || h.match(/[?&]v=(\d{6,})/);
      const ogImg = g("og:image") ? "yes" : "no", tw = h.match(/<meta[^>]+name=["']twitter:player["'][^>]+content=["']([^"']+)/i);
      console.log(r.id, mask(r.link), "| HTTP", res.status, "| og:type", g("og:type") || "-", "| og:url", mask(g("og:url")) || "-",
        "| og:video", g("og:video") || g("og:video:url") || g("og:video:secure_url") ? "yes" : "no", "| reel/video link in page:", inPage ? mask(inPage[0]) : "no", "| video number found:", vidNo ? "yes (" + String(vidNo[1]).length + " digits)" : "no", "| twitter:player:", tw ? mask(tw[1]) : "no", "| og:image:", ogImg);
      // does Facebook's VIDEO player accept this address? (its page is HTML: a playable video vs. an "unavailable" note)
      const pv = await fetch("https://www.facebook.com/plugins/video.php?show_text=false&width=380&href=" + encodeURIComponent(r.link),
        { headers: { "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36", "Accept-Language": "en" } });
      const ph = (await pv.text()).slice(0, 800000);
      console.log("   video player for", r.id, "| HTTP", pv.status, "| bytes", ph.length, "| playable:", /playable_url|"hd_src"|"sd_src"|browser_native_(sd|hd)_url|<video/.test(ph) ? "yes" : "no",
        "| unavailable note:", /video (is )?unavailable|isn't available|not available|can't be embedded|content isn't available/i.test(ph) ? "yes" : "no");
    } catch (e) { console.log(r.id, "error", e.message); }
  }
});
