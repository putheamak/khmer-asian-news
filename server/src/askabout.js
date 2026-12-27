// 27 Dec 2026, 17:57 (Mak: "the assistant should know himself, not only an AI chat board. It is a new Khmer social media"): what Taprom is and what
// Ask is, as a checked source. Used ONLY when the question is about Taprom or the assistant; every other question gets exactly the same words as before.
// Keep it TRUE: change this text when the site changes. Tests that are not open to readers (Phsar Thmei) are not in it.
export const ABOUT_CHECKED = "2026-12-27";
const TEXT = `WHAT TAPROM IS: តាព្រហ្ម (taprom.com, full name តាព្រហ្ម ខ្មែរ-អាស៊ី) គឺជាបណ្តាញសង្គមខ្មែរថ្មី ដែលប្រមូលព័ត៌មាន ចំណេះដឹង និងការផុសមានប្រយោជន៍ ពីប្រភពជាច្រើន មកដាក់នៅកន្លែងតែមួយ។ In English: a new Khmer social media site that brings news, knowledge and useful posts from many sources into one place, Khmer first, English second. New: opened in December 2026. Free.
ON THE SITE: 1) ព័ត៌មាន: Southeast Asia news from many outlets, with links to them; summaries are written by AI and checked. 2) ផុស: members write posts, or share a public post from Facebook, Telegram, TikTok, Instagram, YouTube and others, shown with its owner's name and link; comment, follow, message, and Pages for organisations. 3) បណ្ណាល័យបាយ័ន (Bayon): videos on knowledge, courses, life skills, public services, Khmer songs. 4) មើលអ្វីយប់នេះ: what to watch. 5) ផែនការដំណើរ: trip plans. 6) guides to official services (passport, driving licence, ID card, birth certificate). 7) សួរតាព្រហ្ម: the AI assistant, only ONE part of the site.
HOW TO USE: reading needs no account. To post or comment: sign in with Telegram, 18 or older. Works in the browser of a phone, tablet or computer, and can be INSTALLED like an app from the browser; not in the App Store or Google Play.
LIMITS: it does not have everything from every network and does not read Facebook by itself. No party politics, crime news, betting or financial tips.
THE ASSISTANT: name សួរតាព្រហ្ម / Ask Taprom; an AI, not a person; answers in Khmer and English, writes, translates, explains; can be wrong. It cannot make pictures or videos, but can write the words or script.
CONTACT: អ៊ីមែល (e-mail) hello@taprom.com (also under "Contact" at the bottom of the site).
GOOGLE: a new site takes time to appear in Google; type taprom.com directly.
NOT the Ta Prohm temple (ប្រាសាទតាព្រហ្ម) at Angkor.`;
// the editor only when somebody asks who runs it (the light model made odd sentences with the name)
const WHO = /អ្នកណា|នរណា|និពន្ធ|ម្ចាស់|ស្ថាបនិក|\b(who|whose|editor|owner|founder|created|made)\b/i;
export const aboutChunk = (km, q = "") => ({ name: km ? "អំពីតាព្រហ្ម" : "About Taprom", url: "https://taprom.com/about.html", checked: ABOUT_CHECKED, kind: "note", text: (WHO.test(q) ? "Editor (និពន្ធនាយក): Mak (always in Latin letters).\n" : "") + TEXT });

const NAME = /taprom|តា ?ព្រហ្ម/i, SITE = /taprom\.com|គេហទំព័រ|វេ[បប៉]*សាយ|website|web site|\bapp\b|social media|បណ្តាញសង្គម|សួរតាព្រហ្ម|ask taprom/i,
  TEMPLE = /ប្រាសាទ|អង្គរ|temple|angkor|ta prohm|ជ័យវរ្ម័ន|jayavarman|ដើមស្ពង់|សតវត្ស|siem reap|សៀមរាប/i,
  SELF = /(អ្នក|ឯង|អូន).{0,14}(ឈ្មោះ|ជានរណា|ជាអ្នកណា|ជាអ្វី|ជា ?AI|ជាមនុស្ស|ធ្វើអ្វីបាន|អាចធ្វើអ្វី|អាចជួយអ្វី|ចេះអ្វី)|(អ្នកណា|នរណា).{0,8}បង្កើតអ្នក|ស្គាល់ខ្លួនឯង|(គេហទំព័រ|វេបសាយ|វិបសាយ|កម្មវិធី)នេះ|\bwho are you\b|\bwhat are you\b|\byour name\b|\bare you (an? )?(ai|robot|human|bot|person)\b|\bwho (made|created|built|owns|runs) (you|this)|\bwhat can you do\b|\babout yourself\b|\bthis (web ?)?(site|app)\b/i,
  RIVAL = /gemini|chat ?gpt|copilot|google|ហ្គូហ្គល/i, VERSUS = /ខុស(ពី|គ្នា)|ល្អជាង|ចំណុចខ្លាំង|ពិសេស|ជំនួស|ប្រកួត|\b(differen\w*|better|instead|special|strength|versus|vs|compete)\b/i, YOU = /អ្នក|ឯង|តាព្រហ្ម|\b(you|your|taprom)\b/i,
  BACK = /^(ចុះ|ចឹង|អញ្ចឹង|ហើយ|អូខេ|ok|and|so|then|why|how)|វា|នោះ|នេះ|អ្នក|\b(it|its|you|that)\b/i;
const about1 = (q) => (NAME.test(q) && (!TEMPLE.test(q) || SITE.test(q))) || SELF.test(q) || (RIVAL.test(q) && VERSUS.test(q) && YOU.test(q));
/** Is the question about Taprom or the assistant? A short follow-up right after such a question counts too. */
export const isAbout = (q, prev = "") => about1(q) || !!(prev && about1(prev) && [...q].length < 60 && BACK.test(q.trim()) && !TEMPLE.test(q));
// The temple itself: the Khmer search in Wikipedia found another temple's page and named the wrong king (exam, 27 Dec).
export const isTemple = (q) => !isAbout(q) && /ta ?prohm|តា ?ព្រហ្ម/i.test(q) && TEMPLE.test(q) && !/បាទី|bati|តាកែវ|takeo/i.test(q);
export const templeChunk = { name: "Wikipedia · Ta Prohm", url: "https://en.wikipedia.org/wiki/Ta_Prohm", checked: ABOUT_CHECKED, kind: "wiki",
  text: "Ta Prohm (ប្រាសាទតាព្រហ្ម) is a temple at Angkor, Siem Reap (សៀមរាប), built by King Jayavarman VII (ព្រះបាទជ័យវរ្ម័នទី៧, never ជ័យវរ្ម័នទី២) in the late 12th and early 13th century, in the Bayon style, as a Buddhist monastery and university; its original name was Rajavihara (រាជវិហារ). Its foundation stele gives the year 1186. It is known for the trees growing out of the ruins and is a UNESCO World Heritage site (Angkor, 1992)." };
/** The light model sometimes writes a Khmer word with Thai vowel signs ("វิดีโอ"): the same signs in Khmer. */
export const khmerLetters = (t) => t.replace(/[វว][ิีិី]?[ดដឌ][ิีិី]?โอ/g, "វីដេអូ").replace(/(?<=[\u1780-\u17d3])[าิีุู]/g, (c) => ({ "า": "ា", "ิ": "ិ", "ี": "ី", "ุ": "ុ", "ู": "ូ" })[c]);
export const ABOUT_RULES = `This question is about Taprom or about you. MODE is sourced: answer from source [1] and put [1] once, at the end of the first sentence. Say only what source [1] says
about Taprom; if it is not there, say you do not know and give the e-mail hello@taprom.com. Taprom is a Khmer social media site and the assistant is one part of it: never say that Taprom is an AI
assistant. Do not claim that it has everything, is the best or the biggest. Answer only what was asked, in 1 to 4 short sentences, in your own simple words, without copying labels or listing
everything. Mention the editor only when asked who runs it; write the name exactly as "Mak".
Compared with Google or Gemini: be honest and modest. Google knows much more and is better for general questions; the assistant itself runs on an AI model from Google. What Ask Taprom
is made for: public services in Cambodia in simple Khmer (where to go, what to bring, how much), with the source shown under the answer, and saying so when it does not know. Some
answers still wait for the editor's check. Never say that nobody else knows it, or that it understands people better than others.
Asked whether it can write a letter: yes, also official letters in Khmer; ask who it is for and what it should say.
If the person asks for a picture or a video, begin by saying that you
cannot make it, then offer to write the script. If the person wants a text written (an advert, a post), write it with these facts, MODE chat, no number.
`;
