import sys, html
from pathlib import Path
DOCS = Path(sys.argv[1])
BASE = "https://taprom.com/"
REPO = "https://github.com/putheamak/khmer-asian-news"
HEAD = """<!DOCTYPE html>
<html lang="km"><head><script>/* Taprom (15 Dec): the old address and www. go to https://taprom.com — same page */(function(h){{if(h==="putheamak.github.io"||h==="www.taprom.com"){{location.replace("https://taprom.com/"+location.pathname.replace(/^\/khmer-asian-news\/?/,"").replace(/^\//,"")+location.search+location.hash)}}}})(location.hostname)</script><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><title>{title} · ខ្មែរ-អាស៊ី Khmer-Asian News</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Kantumruy+Pro:wght@400;600;700&family=Moul&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#fff,#0d1226);--soft:light-dark(#f1f3f9,#161d38);--ink:light-dark(#0f1424,#eef0fa);--mute:light-dark(#5b6378,#9aa3c2);--line:light-dark(#e4e7ef,#232b4d);--blue:light-dark(#0a2f9e,#7f9cff)}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.75 "Kantumruy Pro",system-ui,sans-serif}}
a{{color:var(--blue)}}main{{max-width:720px;margin:0 auto;padding:20px 18px 60px}}
.top{{display:flex;align-items:center;gap:12px;padding:10px 0 18px;border-bottom:1px solid var(--line)}}
.top a.home{{font-family:Moul,serif;color:var(--blue);text-decoration:none;font-size:19px}}
.top .sp{{flex:1}}.top a.back{{font-size:14px}}
h1{{font-size:26px;margin:22px 0 4px}}h2{{font-size:19px;margin:26px 0 6px}}
.en{{color:var(--mute);font-size:15px;line-height:1.65;border:1px solid var(--line);border-radius:12px;padding:10px 14px;margin:10px 0 14px}}
.en h2,.en h1{{color:var(--ink)}}ul{{padding-left:22px}}li{{margin:4px 0}}
.upd{{color:var(--mute);font-size:14px}}
footer{{border-top:1px solid var(--line);margin-top:36px;padding-top:14px;display:flex;flex-wrap:wrap;gap:6px 14px;font-size:14px}}
footer a{{color:var(--mute);text-decoration:none}}
</style></head><body><main>
<div class="top"><a class="home" href="./">ខ្មែរ-អាស៊ី</a><span class="sp"></span><a class="back" href="./">← ត្រឡប់ទៅទំព័រដើម · Back to home</a></div>
"""
FOOT = """<footer><a href="about.html">អំពីយើងខ្ញុំ · About</a><a href="policy.html">គោលការណ៍វិចារណកថា · Editorial policy</a>
<a href="privacy.html">ឯកជនភាព · Privacy</a><a href="terms.html">លក្ខខណ្ឌ · Terms</a><a href="about.html#contact">ទំនាក់ទំនង · Contact</a>
<a href="sitemap.html">ផែនទីគេហទំព័រ · Sitemap</a><span style="color:var(--mute)">© 2026 Khmer-Asian News</span></footer>
</main></body></html>
"""
UPD = '<p class="upd">ធ្វើបច្ចុប្បន្នភាព ៣ ធ្នូ ២០២៦ · Updated 3 December 2026</p>'

def page(name, title, body):
    (DOCS / name).write_text(HEAD.format(title=html.escape(title)) + body + FOOT, encoding="utf-8")

page("about.html", "អំពីយើងខ្ញុំ About", f"""
<h1>អំពីខ្មែរ-អាស៊ី</h1>{UPD}
<p>ខ្មែរ-អាស៊ី គឺជាគេហទំព័រព័ត៌មានអាស៊ីអាគ្នេយ៍ ដែលមើលតាមទស្សនៈខ្មែរ។ យើងខ្ញុំសរសេរជាភាសាខ្មែរជាមុន និងភាសាអង់គ្លេសជាបន្ទាប់។ អត្ថបទនីមួយៗឆ្លើយសំណួរមួយ៖ <b>តើរឿងនេះមានន័យយ៉ាងណាសម្រាប់ប្រជាជនកម្ពុជា?</b></p>
<h2>យើងខ្ញុំសរសេរអំពីអ្វី</h2>
<ul><li>សេដ្ឋកិច្ច</li><li>វិនិយោគ និងពាណិជ្ជកម្ម (ច្បាប់ និងគោលនយោបាយ មិនមែនដំបូន្មានវិនិយោគទេ)</li><li>ទេសចរណ៍ក្នុងតំបន់</li><li>ការងារនៅបរទេស និងព័ត៌មានមានប្រយោជន៍ រួមទាំងការព្រមានអំពីការបោកប្រាស់</li><li>មនុស្ស និងវប្បធម៌</li></ul>
<p>យើងខ្ញុំមិនសរសេរអំពីកីឡា នយោបាយបក្សពួក ឧក្រិដ្ឋកម្ម តារាល្បី ល្បែងភ្នាល់ ឬដំបូន្មានហិរញ្ញវត្ថុទេ។</p>
<h2>ឥតគិតថ្លៃ និងកូដបើកចំហ</h2>
<p>អ្នកអានមិនចាំបាច់បង់ប្រាក់ ហើយគេហទំព័រនេះមិនមានការផ្សាយពាណិជ្ជកម្មទេ។ កូដរបស់គេហទំព័រជាកូដបើកចំហ នៅលើ <a href="{REPO}">GitHub</a>។</p>
<h2 id="contact">ទំនាក់ទំនង</h2>
<p>និពន្ធនាយក៖ ម៉ាក់ (Puthea Mak)។ ដើម្បីរាយការណ៍កំហុស ស្នើកែតម្រូវ ឬផ្ញើព័ត៌មាន សូមបើក «Issue» នៅលើ <a href="{REPO}/issues">GitHub</a>។</p>
<div class="en"><h1>About Khmer-Asian News</h1>
<p>Khmer-Asian News is Southeast Asian news seen through a Khmer lens, written in Khmer first and English second. Every story answers one question: <b>what does this mean for Cambodians?</b></p>
<p>We cover the economy; investment and trade (rules and policy, never investment tips); travel in the region; working abroad and useful information, including scam warnings; and people and culture. We do not cover sport, party politics, crime, celebrities, betting or financial tips.</p>
<p>Free to read, no advertising, open-source code on <a href="{REPO}">GitHub</a>.</p>
<h2>Contact</h2><p>Editor: Mak (Puthea Mak). To report an error, ask for a correction or send a tip, open an issue on <a href="{REPO}/issues">GitHub</a>.</p></div>
""")

page("policy.html", "គោលការណ៍វិចារណកថា Editorial policy", f"""
<h1>គោលការណ៍វិចារណកថា</h1>{UPD}
<h2>ប្រភព</h2>
<p>រឿងនីមួយៗផ្អែកលើប្រភពដែលអាចពិនិត្យបាន ហើយយើងខ្ញុំដាក់តំណភ្ជាប់ទៅអត្ថបទដើមជានិច្ច។ «ព័ត៌មានថ្មីៗ» បង្ហាញតែរឿងដែលមានប្រភពឯករាជ្យយ៉ាងហោចណាស់ពីរ។ ប្រភពដែលមានម្ចាស់តែមួយ រាប់ជាប្រភពតែមួយ។</p>
<h2 id="ai">ការប្រើ AI</h2>
<p>រ៉ាដាប្រធានបទ (ការស្វែងរក និងរាប់ប្រភព) ដំណើរការដោយស្វ័យប្រវត្តិ ដោយគ្មាន AI។ <b>សេចក្តីសង្ខេបនៃព័ត៌មានថ្មីៗ</b> សរសេរដោយ AI ដោយស្វ័យប្រវត្តិ ពីចំណងជើង និងការពិពណ៌នាខ្លីៗ ដែលប្រភពព័ត៌មានបានផ្សាយតែប៉ុណ្ណោះ ហើយមានស្លាក «សង្ខេបដោយ AI»។ មុនពេលផ្សាយ សេចក្តីសង្ខេបនីមួយៗត្រូវឆ្លងកាត់ការត្រួតពិនិត្យពីរ៖ (១) កម្មវិធីពិនិត្យថា រាល់លេខ កាលបរិច្ឆេទ និងឈ្មោះ មាននៅក្នុងប្រភព (២) AI ទីពីរ ប្រៀបធៀបប្រយោគនីមួយៗជាមួយប្រភព។ ឈ្មោះ និងងារផ្លូវការ ត្រូវប្រើតាមបញ្ជីដែលនិពន្ធនាយកកំណត់។ បើមិនឆ្លងការត្រួតពិនិត្យ សេចក្តីសង្ខេបមិនត្រូវបានផ្សាយទេ ហើយរឿងនោះបង្ហាញតែចំណងជើងរបស់ប្រភពប៉ុណ្ណោះ។ អ្នកអានអាចចុច «⚑ រាយការណ៍កំហុស»។ បើមានអ្នកអានពីរនាក់រាយការណ៍ សេចក្តីសង្ខេបត្រូវបានលាក់ រហូតដល់និពន្ធនាយកពិនិត្យ។ និពន្ធនាយកទទួលរបាយការណ៍រាល់ពេលរ៉ាដាដំណើរការ។ ប្រភពដើមតែងតែបង្ហាញនៅខាងក្រោម។ អត្ថបទផ្សេងទៀតរបស់យើងខ្ញុំ អាចត្រូវបានព្រាងដោយមានជំនួយពី AI ប៉ុន្តែនិពន្ធនាយកពិនិត្យការពិត និងអនុម័ត មុនពេលផ្សាយ។ <b>យើងខ្ញុំមិនប្រើ AI ដើម្បីបង្កើតរូបភាព ឬវីដេអូណាមួយឡើយ។</b> កំណត់ត្រាការប្រើ AI ប្រចាំថ្ងៃ (ចំនួនការត្រួតពិនិត្យ និងតម្លៃ)៖ <a href="ai-usage.html">ការប្រើ AI</a>។</p>
<h2>រូបភាព និងវីដេអូ</h2>
<p>យើងខ្ញុំបង្កប់ (embed) ការផុសដើមពី Telegram, Facebook ឬ YouTube ដោយបញ្ជាក់ប្រភព ឬប្រើរូបភាពដែលមានអាជ្ញាប័ណ្ណសេរី រូបភាពផ្លូវការ ឬរូបភាពដែលមានការអនុញ្ញាត។ យើងខ្ញុំមិនយករូបភាពរបស់អ្នកដទៃមកដាក់លើម៉ាស៊ីនមេរបស់យើងខ្ញុំទេ។ ពេលគ្មានប្រភពណាផុសអ្វីដែលយើងខ្ញុំអាចបង្កប់បាន ប្រធានបទនោះបង្ហាញរូបតំណាង ពីបណ្ណាល័យរូបភាពឥតគិតថ្លៃ (Unsplash, Pexels) ដោយបញ្ជាក់ឈ្មោះអ្នកថត និងតំណភ្ជាប់ ហើយមានស្លាក «រូបតំណាង» តែក្នុងករណីដែល AI ពិនិត្យឃើញថារូបភាពនោះត្រូវនឹងរឿង។ បើមិនត្រូវទេ រឿងនោះគ្មានរូបភាព។ រូបភាពទាំងនេះបង្ហាញប្រធានបទ មិនមែនរូបព្រឹត្តិការណ៍ទេ។ យើងខ្ញុំមិនចម្លងរូបភាពពីគេហទំព័រព័ត៌មានទេ ព្រោះរូបទាំងនោះជាធម្មតាមានអាជ្ញាប័ណ្ណពីភ្នាក់ងាររូបភាព សម្រាប់តែគេហទំព័រនោះប៉ុណ្ណោះ។ ផ្នែក «មើលអ្វីយប់នេះ» ចាក់វីដេអូពីប៉ុស្តិ៍ផ្លូវការរបស់ម្ចាស់កម្មសិទ្ធិតែប៉ុណ្ណោះ។</p>
<h2>រឿងងាយរសើប</h2>
<p>រឿងទាក់ទងនឹងព្រំដែន យោធា ដីធ្លី ឬសង្គ្រាម ត្រូវបានសរសេរដោយប្រុងប្រយ័ត្ន ផ្អែកលើការពិត និងប្រភពផ្លូវការ ហើយបង្ហាញទស្សនៈផ្សេងៗដែលពាក់ព័ន្ធ។</p>
<h2>ការកែតម្រូវ</h2>
<p>ប្រសិនបើយើងខ្ញុំធ្វើខុស យើងខ្ញុំនឹងកែវាឱ្យបានឆាប់ ហើយសរសេរកំណត់ចំណាំនៅក្នុងអត្ថបទ អំពីអ្វីដែលបានកែ។ សូមរាយការណ៍កំហុសតាម <a href="{REPO}/issues">GitHub</a>។</p>
<h2>ឯករាជ្យភាព</h2>
<p>យើងខ្ញុំមិនទទួលប្រាក់ ដើម្បីសរសេរ ឬមិនសរសេររឿងណាមួយទេ។ យើងខ្ញុំមិនគាំទ្របក្សនយោបាយណាមួយឡើយ។</p>
<div class="en"><h1>Editorial policy</h1>
<h2>Sources</h2><p>Every story rests on sources you can check, and we always link to the original articles. "Talking points" only shows stories reported by at least two independent outlets; outlets with the same owner count as one.</p>
<h2>Use of AI</h2><p>The talking-points radar (finding stories and counting sources) runs automatically, without AI. <b>Talking-point summaries</b> are written automatically by AI, only from the headlines and short descriptions the news outlets published, and are labelled "AI summary". Before a summary is published it must pass two checks: (1) a program checks that every number, date and name in it appears in the sources; (2) a second AI compares each sentence with the sources. Official names and titles must follow a list kept by the editor. A summary that fails is not published: the story shows only the outlets' own headlines. Readers can tap "⚑ Report a mistake"; when two readers report a summary, it is hidden until the editor checks it. The editor gets a report after every radar run. The original sources are always shown below. Our other stories may be drafted with AI help, but the editor checks the facts and approves them before they are published. <b>We never use AI to generate any image or video.</b> Daily record of AI use (fact checks and cost): <a href="ai-usage.html">AI usage</a>.</p>
<h2>Photos and video</h2><p>We embed the original post from Telegram, Facebook or YouTube with credit, or use free-licence, official or permitted media. We never re-host other people's photos. When no outlet published a post we may embed, a talking point shows a photo that illustrates its topic, from free photo libraries (Unsplash, Pexels), with the photographer's name and a link, labelled "Illustration", and only when an AI check finds that the photo fits the story; otherwise the story has no photo. These photos show the topic, not the event. We never copy photos from news websites: those are usually licensed from photo agencies for that website only. "Watch tonight" only plays videos from the rights holders' official channels.</p>
<h2>Sensitive stories</h2><p>Stories about borders, the military, land or war are written with extra care, based on facts and official sources, and include the relevant sides.</p>
<h2>Corrections</h2><p>If we get something wrong, we fix it quickly and add a note to the story saying what changed. Report errors on <a href="{REPO}/issues">GitHub</a>.</p>
<h2>Independence</h2><p>We take no money to publish or not publish any story, and we support no political party.</p></div>
""")

page("privacy.html", "ឯកជនភាព Privacy", f"""
<h1>គោលការណ៍ឯកជនភាព</h1>{UPD}
<p>យើងខ្ញុំប្រមូលព័ត៌មានអំពីអ្នក ឱ្យតិចបំផុតតាមដែលអាចធ្វើបាន។</p>
<ul>
<li><b>គ្មានការផ្សាយពាណិជ្ជកម្ម និងគ្មានកម្មវិធីតាមដាន</b>៖ យើងខ្ញុំមិនប្រើ Google Analytics, Facebook Pixel ឬការផ្សាយពាណិជ្ជកម្មទេ។</li>
<li><b>ទិន្នន័យក្នុងកម្មវិធីរុករករបស់អ្នក</b>៖ ការជ្រើសរើសភាសា អត្ថបទដែលអ្នករក្សាទុក ការចូលចិត្ត និងភាគរឿងដែលអ្នកមើលដល់ ត្រូវបានរក្សាទុកតែក្នុងកម្មវិធីរុករករបស់អ្នក (localStorage) ប៉ុណ្ណោះ មិនផ្ញើមកយើងខ្ញុំទេ។ អ្នកអាចលុបវាបាន ដោយសម្អាតទិន្នន័យកម្មវិធីរុករក។</li>
<li><b>គណនី (ចូលដោយ Telegram)</b>៖ ពេលអ្នកចូលគណនី ដើម្បីផុស យើងខ្ញុំទទួលបានពី Telegram តែ លេខសម្គាល់ Telegram ឈ្មោះ ឈ្មោះអ្នកប្រើ (@username) និងតំណរូបភាពប្រវត្តិរូបរបស់អ្នកប៉ុណ្ណោះ។ <b>យើងខ្ញុំមិនទទួលបានលេខទូរស័ព្ទរបស់អ្នកទេ។</b> យើងខ្ញុំរក្សាទុកការផុសរបស់អ្នក និងរបាយការណ៍ដែលអ្នកធ្វើ។ ឈ្មោះ និងរូបភាពរបស់អ្នក បង្ហាញជាមួយការផុសរបស់អ្នក។ ទិន្នន័យនេះរក្សាទុកនៅលើ Cloudflare។</li>
<li><b>លុបគណនី</b>៖ អ្នកអាចលុបការផុសរបស់អ្នកបានគ្រប់ពេល។ ដើម្បីលុបគណនីទាំងស្រុង សូមស្នើតាម <a href="{REPO}/issues">GitHub</a>។</li>
<li><b>មតិយោបល់</b>៖ មតិយោបល់លើអត្ថបទ នៅតែស្ថិតក្នុងរបៀបសាកល្បង ហើយរក្សាទុកតែក្នុងកម្មវិធីរុករករបស់អ្នក។</li>
<li><b>ខ្លឹមសារពីភាគីទីបី</b>៖ ការផុសពី Telegram និងវីដេអូ YouTube (ប្រើ youtube-nocookie.com) ផ្ទុកពីក្រុមហ៊ុនទាំងនោះ ហើយគោលការណ៍ឯកជនភាពរបស់ពួកគេអនុវត្ត។ វីដេអូមិនចាក់ទេ រហូតដល់អ្នកចុច ▶។</li>
<li><b>ម៉ាស៊ីនមេ</b>៖ គេហទំព័រនេះដាក់នៅលើ GitHub Pages ដែលអាចកត់ត្រាអាសយដ្ឋាន IP ដើម្បីសុវត្ថិភាព តាមគោលការណ៍ឯកជនភាពរបស់ GitHub។</li>
</ul>
<p>សំណួរ៖ សូមបើក «Issue» នៅលើ <a href="{REPO}/issues">GitHub</a>។</p>
<div class="en"><h1>Privacy policy</h1>
<p>We collect as little about you as possible.</p>
<ul><li><b>No ads, no trackers:</b> no Google Analytics, no Facebook Pixel, no advertising.</li>
<li><b>Data in your browser:</b> your language choice, saved stories, likes and the episode you reached are stored only in your browser (localStorage) and never sent to us. Clear your browser data to remove them.</li>
<li><b>Accounts (Telegram sign-in):</b> when you sign in to post, Telegram gives us only your Telegram id, name, username and profile-photo link. <b>We never receive your phone number.</b> We store your posts and any reports you make. Your name and photo appear with your posts. This data is stored on Cloudflare.</li>
<li><b>Deleting:</b> you can delete your posts at any time. To delete your whole account, ask on <a href="{REPO}/issues">GitHub</a>.</li>
<li><b>Comments:</b> comments on stories are still in test mode and stored only in your browser.</li>
<li><b>Third-party content:</b> Telegram posts and YouTube videos (via youtube-nocookie.com) load from those companies, and their privacy policies apply. Videos do not load until you press ▶.</li>
<li><b>Hosting:</b> the site runs on GitHub Pages, which may log IP addresses for security under GitHub's privacy statement.</li></ul>
<p>Questions: open an issue on <a href="{REPO}/issues">GitHub</a>.</p></div>
""")

page("terms.html", "លក្ខខណ្ឌប្រើប្រាស់ Terms", f"""
<h1>លក្ខខណ្ឌប្រើប្រាស់</h1>{UPD}
<ul>
<li><b>អានដោយឥតគិតថ្លៃ</b>៖ អ្នកអាចអាន និងចែករំលែកតំណភ្ជាប់ទៅអត្ថបទរបស់យើងខ្ញុំដោយសេរី។ ប្រសិនបើដកស្រង់ សូមដកស្រង់ខ្លីៗ និងបញ្ជាក់ «ខ្មែរ-អាស៊ី» ជាមួយតំណភ្ជាប់។</li>
<li><b>ខ្លឹមសាររបស់អ្នកដទៃ</b>៖ រូបភាព វីដេអូ និងការផុសដែលបានបង្កប់ ជាកម្មសិទ្ធិរបស់ម្ចាស់ដើម។</li>
<li><b>មិនមែនជាដំបូន្មាន</b>៖ ព័ត៌មានអំពីសេដ្ឋកិច្ច ការវិនិយោគ ឬការងារនៅបរទេស គឺសម្រាប់ជាព័ត៌មានប៉ុណ្ណោះ មិនមែនជាដំបូន្មានហិរញ្ញវត្ថុ ឬច្បាប់ទេ។ សូមពិនិត្យជាមួយស្ថាប័នផ្លូវការ មុនពេលសម្រេចចិត្ត។</li>
<li><b>ច្បាប់សម្រាប់ការពិភាក្សា</b>៖ សូមគោរពគ្នា។ មិនអនុញ្ញាតការនិយាយនយោបាយបក្សពួក ការផ្សាយពាណិជ្ជកម្ម ការជេរប្រមាថ ព័ត៌មានផ្ទាល់ខ្លួនរបស់អ្នកដទៃ ឬតំណភ្ជាប់បោកប្រាស់ឡើយ។ មតិដែលមានតំណភ្ជាប់ លេខទូរស័ព្ទ ឬពាក្យនយោបាយ ត្រូវរង់ចាំការពិនិត្យ ហើយយើងខ្ញុំអាចលុបមតិណាមួយដែលបំពានច្បាប់ទាំងនេះ។</li>
<li><b>ការផុសរបស់អ្នក</b>៖ អ្នកទទួលខុសត្រូវចំពោះអ្វីដែលអ្នកផុស។ ផុសតែអ្វីដែលពិត និងមានប្រយោជន៍ សម្រាប់ប្រធានបទទាំង ៥ របស់យើងខ្ញុំ។ មិនអនុញ្ញាតព័ត៌មានក្លែងក្លាយ ការបោកប្រាស់ កីឡា ល្បែងភ្នាល់ ឬនយោបាយបក្សពួកឡើយ។ សមាជិកថ្មី៖ ការផុស ៣ ដំបូង បង្ហាញលើទំព័រដើម បន្ទាប់ពីនិពន្ធនាយកពិនិត្យ។ ការផុសដែលមានតំណ លេខទូរស័ព្ទ ឬពាក្យនយោបាយ ត្រូវរង់ចាំការពិនិត្យជានិច្ច។ យើងខ្ញុំអាចលុបការផុស ឬហាមឃាត់គណនី ដែលបំពានច្បាប់ទាំងនេះ។ មិនលើសពី ១០ ការផុសក្នុងមួយថ្ងៃ។</li>
<li><b>ផុសពីបណ្តាញសង្គម</b>៖ «ផុស» បង្ហាញការផុសដើមពី Facebook, Telegram, TikTok, Instagram ឬ YouTube តាមរយៈការបង្កប់ (embed) ដោយមានតំណទៅប្រភពដើម។ យើងខ្ញុំមិនចម្លង ឬរក្សាទុករូបភាព ឬវីដេអូនោះទេ។ ផុសតែការផុសសាធារណៈប៉ុណ្ណោះ។</li>
<li><b>កូដ</b>៖ កូដរបស់គេហទំព័រជាកូដបើកចំហ នៅលើ <a href="{REPO}">GitHub</a>។</li>
</ul>
<div class="en"><h1>Terms of use</h1>
<ul><li><b>Free to read:</b> read and share links to our stories freely. If you quote us, keep quotes short and credit "Khmer-Asian News" with a link.</li>
<li><b>Other people's content:</b> embedded photos, videos and posts belong to their original owners.</li>
<li><b>Not advice:</b> information on the economy, investment or working abroad is for information only, not financial or legal advice. Check with official bodies before deciding.</li>
<li><b>Discussion rules:</b> be respectful. No party politics, advertising, abuse, other people's personal details or scam links. Comments with links, phone numbers or political words wait for review, and we may remove any comment that breaks these rules.</li>
<li><b>Your posts:</b> you are responsible for what you post. Post only what is true and useful for our five topics. No fake news, scams, sport, betting or party politics. New members: your first 3 posts reach the home feed after the editor reviews them. Posts with links, phone numbers or political words always wait for review. We may remove posts or ban accounts that break these rules. At most 10 posts a day.</li>
<li><b>ផុស from social networks:</b> ផុស shows the original public post from Facebook, Telegram, TikTok, Instagram or YouTube as an embed, with a link to the source. We do not copy or store those photos or videos. Share public posts only.</li>
<li><b>Code:</b> the site's code is open source on <a href="{REPO}">GitHub</a>.</li></ul></div>
""")

PAGES = [("", "ទំព័រដើម", "Home"), ("about.html", "អំពីយើងខ្ញុំ", "About"), ("policy.html", "គោលការណ៍វិចារណកថា", "Editorial policy"),
         ("privacy.html", "ឯកជនភាព", "Privacy"), ("terms.html", "លក្ខខណ្ឌប្រើប្រាស់", "Terms of use"), ("sitemap.html", "ផែនទីគេហទំព័រ", "Sitemap")]
SECTIONS = [("ព័ត៌មានថ្មីៗ", "Talking points"), ("មើលអ្វីយប់នេះ", "Watch tonight"), ("ព័ត៌មានតាមប្រធានបទ", "Topic feeds"), ("បានរក្សាទុក", "Saved")]
page("sitemap.html", "ផែនទីគេហទំព័រ Sitemap", f"""
<h1>ផែនទីគេហទំព័រ · Sitemap</h1>{UPD}
<h2>ទំព័រ · Pages</h2><ul>{"".join(f'<li><a href="{u or "./"}">{km} · {en}</a></li>' for u, km, en in PAGES)}</ul>
<h2>ផ្នែកនៅលើទំព័រដើម · Sections of the home page</h2><ul>{"".join(f'<li><a href="./">{km} · {en}</a></li>' for km, en in SECTIONS)}</ul>
<h2>ប្រធានបទ · Topics</h2><ul><li>សេដ្ឋកិច្ច · Economy</li><li>វិនិយោគ និងពាណិជ្ជកម្ម · Invest &amp; trade</li><li>ទេសចរណ៍ · Travel SEA</li><li>ការងារ និងព័ត៌មានមានប្រយោជន៍ · Working abroad &amp; useful</li><li>មនុស្ស និងវប្បធម៌ · People &amp; culture</li></ul>
""")
(DOCS / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>{BASE}{u}</loc><lastmod>2026-12-03</lastmod></url>\n" for u, _, _ in PAGES) + "</urlset>\n", encoding="utf-8")
print("ok")
