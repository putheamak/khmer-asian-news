/* 24 Dec 2026 21:54 (Mak): a message at every visit from a browser — install Taprom as an app on the computer, tablet or phone.
   Shown once per visit (✕ closes it until the next visit), never inside the installed app, never when it is already installed.
   Chrome/Edge/Samsung: the browser's own install window. iPhone/iPad, Mac Safari, Firefox: the steps in words. Inside
   Facebook/Telegram/TikTok…: apps cannot be installed there → how to open the site in the real browser. */
"use strict";
(()=>{const W=window,D=document,q=new URLSearchParams(location.search),ua=navigator.userAgent;
 const mem=(s,k,v)=>{try{if(v===undefined)return s.getItem(k);v===null?s.removeItem(k):s.setItem(k,v)}catch(e){return null}};
 const app=matchMedia("(display-mode: standalone)").matches||matchMedia("(display-mode: window-controls-overlay)").matches||navigator.standalone===true;
 if(app){mem(localStorage,"kan_inst","1");return}                       // opened as the app: this device has it
 if((q.has("shot")&&!q.has("inst"))||q.has("tg")||(W.Telegram&&W.Telegram.WebApp&&W.Telegram.WebApp.initData))return;
 let BIP=W.__bip||null,box=null;const closed=()=>mem(sessionStorage,"kan_inst_x")==="1";
 const iosDev=/iPhone|iPad|iPod/.test(ua)||(/Macintosh/.test(ua)&&navigator.maxTouchPoints>1),inApp=/FBAN|FBAV|FB_IAB|Instagram|Line\/|musical_ly|BytedanceWebview|TikTok|Twitter|LinkedInApp|Messenger|Telegram|; wv\)/i.test(ua),
  ff=/Firefox|FxiOS/.test(ua),android=/Android/.test(ua),macSafari=/Macintosh/.test(ua)&&/Version\/(1[7-9]|[2-9]\d)/.test(ua)&&!/Chrome|Chromium|Edg/.test(ua)&&!iosDev;
 const T={km:{h:"តាព្រហ្ម ជាកម្មវិធី",p:"សូមបង្កើតកម្មវិធី «តាព្រហ្ម» ក្នុងកុំព្យូទ័រ ថេបឡែត ឬទូរស័ព្ទរបស់លោកអ្នក ដោយចុចប៊ូតុង Install",b:"Install",x:"បិទ",how:"របៀបដំឡើង",
   ios:"១. ចុចប៊ូតុង ចែករំលែក (ប្រអប់មានព្រួញឡើងលើ)\n២. ជ្រើស «Add to Home Screen»\n៣. ចុច «Add»",mac:"ម៉ឺនុយ File → «Add to Dock…» → «Add»",ffa:"ម៉ឺនុយ ⋮ → «Install» ឬ «Add to Home screen»",ffd:"Firefox លើកុំព្យូទ័រមិនអាចដំឡើងបានទេ។ សូមបើក taprom.com ក្នុង Chrome ឬ Edge រួចចុច Install",
   cr:"បើឃើញ «Open in app» នៅរបារខាងលើ កម្មវិធីមានក្នុងកុំព្យូទ័រនេះរួចហើយ — សូមចុចវា ដើម្បីបើក។\nបើមិនឃើញ៖ ចុច ⋮ → «Cast, save, and share» → «Install page as app…»",ed:"បើមានកម្មវិធី «Taprom» ក្នុងកុំព្យូទ័រនេះរួចហើយ សូមបើកវាពី Start ឬ Desktop។\nបើមិនទាន់មាន៖ ចុច ⋯ → «More tools» → «Apps» → «Install this site as an app»",cra:"បើមាន «Taprom» លើអេក្រង់ទូរស័ព្ទរួចហើយ សូមបើកពីទីនោះ។\nបើមិនទាន់មាន៖ ចុច ⋮ → «Add to Home screen» → «Install»",
   inapp:"កម្មវិធីនេះមិនអាចដំឡើងបានទេ។ សូមចុច ⋯ ឬ ⋮ នៅជ្រុងខាងលើ រួចជ្រើស «Open in browser» ហើយចុច Install ម្ដងទៀត",ok:"បានដំឡើងហើយ ✅ សូមបើក «Taprom» ពីអេក្រង់របស់អ្នក"},
  en:{h:"Taprom as an app",p:"Please create the Taprom app on your laptop, tablet or mobile here",b:"Install",x:"Close",how:"How to install",
   ios:"1. Tap the Share button (a box with an arrow up)\n2. Choose “Add to Home Screen”\n3. Tap “Add”",mac:"Menu File → “Add to Dock…” → “Add”",ffa:"Menu ⋮ → “Install” or “Add to Home screen”",ffd:"Firefox on a computer cannot install it. Open taprom.com in Chrome or Edge, then press Install",
   cr:"If you see “Open in app” in the bar above, Taprom is already on this computer: click it to open.\nIf not: ⋮ → “Cast, save, and share” → “Install page as app…”",ed:"If Taprom is already on this computer, open it from Start or the desktop.\nIf not: ⋯ → “More tools” → “Apps” → “Install this site as an app”",cra:"If Taprom is already on your home screen, open it there.\nIf not: ⋮ → “Add to Home screen” → “Install”",
   inapp:"This app cannot install it. Tap ⋯ or ⋮ in the top corner, choose “Open in browser”, then press Install again",ok:"Installed ✅ Open “Taprom” from your screen"}};
 const L=()=>T[D.documentElement.lang==="en"?"en":"km"];
 let NYW=0;
 const css=`.insb{position:fixed;z-index:480;right:16px;bottom:16px;width:min(400px,calc(100vw - 24px));box-sizing:border-box;background:#0d1a4d;color:#fff;border:1px solid rgba(255,255,255,.18);border-radius:20px;padding:16px;box-shadow:0 12px 40px rgba(5,12,45,.38);font-family:"Kantumruy Pro",sans-serif;display:grid;grid-template-columns:52px minmax(0,1fr) 44px;gap:4px 12px;align-items:start;animation:insb .28s ease-out}
 .insb img{width:52px;height:52px;border-radius:13px;display:block}.insb b{font-size:16px;line-height:1.5;display:block}.insb p{margin:2px 0 0;font-size:14px;line-height:1.7;color:#d5dcf7;white-space:pre-line}
 .insb .ix{width:44px;height:44px;margin:-8px -8px 0 0;border:0;border-radius:50%;background:none;color:#d5dcf7;font-size:20px;cursor:pointer}.insb .ix:hover{background:rgba(255,255,255,.12)}
 .insb .ib{grid-column:1/-1;margin-top:10px;min-height:48px;border:0;border-radius:999px;background:#fff;color:#0a2f9e;font:700 16px "Kantumruy Pro",sans-serif;cursor:pointer}.insb .ib:hover{background:#e9eefc}
 .insb button:focus-visible{outline:3px solid #ffd24a;outline-offset:2px}.insb .st{grid-column:1/-1;margin-top:10px;padding:10px 12px;border-radius:12px;background:rgba(255,255,255,.1);color:#fff}
 @media (max-width:719px){.insb{left:12px;right:12px;width:auto;bottom:calc(72px + env(safe-area-inset-bottom,0px))}}@media (max-width:600px){.insb.insb-pen{bottom:calc(140px + env(safe-area-inset-bottom,0px))}}@keyframes insb{from{opacity:0;transform:translateY(16px)}}@media (prefers-reduced-motion:reduce){.insb{animation:none}}@media print{.insb{display:none}}body:has([aria-modal=true]) .insb,body:has(dialog[open]) .insb{display:none}`;
 // Chrome/Edge give no install window: nearly always because the app is installed already (24 Dec 22:41, Mak: "I have seen no message").
 // They cannot tell us which, so the message says both; once a day, so it does not tire people who have the app.
 const quiet=()=>/Chrome\//.test(ua)&&!inApp&&!iosDev?(android?"cra":/Edg\//.test(ua)?"ed":"cr"):null,today=()=>new Date().toDateString();
 function hide(keep){if(box){box.remove();box=null}if(!keep)mem(sessionStorage,"kan_inst_x","1")}
 function steps(){return inApp?"inapp":iosDev?"ios":macSafari?"mac":ff?(android?"ffa":"ffd"):null}
 function show(){if(box||closed()||!D.body)return;if(W.Orders&&W.Orders.open())return;   // a waiting order is more important than this message (24 Dec 22:23)
  {const n=D.querySelector("#nybox"),r=n&&n.getBoundingClientRect();if(r&&r.bottom>60&&r.bottom>innerHeight-400&&NYW++<5){setTimeout(show,4000);return}}   // 31 Dec 2026: on small phones it covered the New Year icons: wait up to 20 s while they are on screen
  if(D.querySelector("dialog[open]")){setTimeout(show,4000);return}   // not over an open window
  const t=L(),s=D.createElement("style");s.textContent=css;box=D.createElement("section");box.className="insb"+(D.getElementById("fab")?" insb-pen":"");box.setAttribute("aria-label",t.h);
  box.innerHTML=`<img src="/icon-192.png" alt="" width="52" height="52"><div><b></b><p class="tx"></p></div><button type="button" class="ix">✕</button><button type="button" class="ib"></button>`;box.append(s);
  box.querySelector("b").textContent=t.h;box.querySelector(".tx").textContent=t.p;box.querySelector(".ix").setAttribute("aria-label",t.x);box.querySelector(".ib").textContent=t.b;
  box.querySelector(".ix").onclick=()=>hide();box.querySelector(".ib").onclick=go;
  const k=!BIP&&!steps()&&quiet();if(k){mem(localStorage,"kan_inst_day",today());box.querySelector(".tx").textContent=t[k];box.querySelector(".ib").remove()}
  D.body.append(box)}
 async function go(){if(BIP){const e=BIP;BIP=W.__bip=null;try{await e.prompt();const r=await e.userChoice;if(r&&r.outcome==="accepted")done();else hide()}catch(x){hide()}return}
  const k=steps(),t=L();if(!k||!box){hide();return}let p=box.querySelector(".st");if(!p){p=D.createElement("p");p.className="st";p.setAttribute("role","status");box.querySelector(".ib").before(p)}p.textContent=t[k];box.querySelector(".ib").remove()}
 function done(){mem(localStorage,"kan_inst","1");if(!box)return;box.querySelector(".tx").textContent=L().ok;const b=box.querySelector(".ib");if(b)b.remove();setTimeout(()=>hide(),6000)}
 addEventListener("appinstalled",done);
 // Chrome, Edge, Samsung Internet send this only while the app is NOT installed on the device
 addEventListener("beforeinstallprompt",e=>{e.preventDefault();BIP=W.__bip=e;mem(localStorage,"kan_inst",null);if(box&&!box.querySelector(".ib")&&!box.querySelector(".st"))hide(1);setTimeout(show,1500)});
 const start=()=>setTimeout(()=>{if(BIP)show();else if(steps()&&mem(localStorage,"kan_inst")!=="1")show();else if(!steps()&&quiet())setTimeout(()=>{if(BIP)show();else if(mem(localStorage,"kan_inst_day")!==today())show()},2500)},2500);
 D.readyState==="complete"?start():addEventListener("load",start)})();
