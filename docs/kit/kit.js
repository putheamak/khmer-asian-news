"use strict";
// 2 Jan 2027 (Mak): the Share kit. Nothing is posted from here: a person copies the words, saves the picture and posts by hand.
const API=location.hostname==="taprom.com"?location.origin:"https://khmerasian-api.putheamak.workers.dev",LINK="https://taprom.com/s/";
let SESSION=null,lang="km";try{SESSION=localStorage.getItem("kan_session");lang=JSON.parse(localStorage.getItem("kan2")||"{}").lang||"km"}catch(e){}
const CH=["fb","gr","tg","tt","pt"];
const T={km:{h:"កញ្ចប់ចែករំលែក",sub:"រូបភាព អត្ថបទ និងតំណ ត្រៀមរួចសម្រាប់ផុសដោយដៃ។ ទំព័រនេះមិនផុសអ្វីដោយខ្លួនឯងទេ។",tst:"🔒 ឯកជន",fb:"Facebook Page",gr:"ក្រុម Facebook",tg:"Telegram",tt:"TikTok",pt:"ម្ចាស់ទំព័រផ្សេង",other:"ផ្សេងៗ",
 now:"ណែនាំឱ្យផុសថ្ងៃនេះ",all:"ឱកាសទាំងអស់",opps:"បញ្ជី៖ ឱកាសជិតផុតកំណត់",oppss:n=>`${KM(n)} ឱកាស ក្នុងការផុសតែមួយ`,left:n=>n<1?"បិទថ្ងៃនេះ":n===1?"បិទថ្ងៃស្អែក":`នៅសល់ ${KM(n)} ថ្ងៃ`,always:"ពេញមួយឆ្នាំ",posted:"បានផុស",
 clicks:"អ្នកបើកតំណ",c1:"បណ្តាញ",c2:"៧ ថ្ងៃ",c3:"សរុប",cn:"រាប់តែចំនួនអ្នកចុចតំណរបស់កញ្ចប់នេះ។ មិនរក្សាទុកថាអ្នកណាចុចទេ។ ការចុចសាករបស់អ្នកក៏ត្រូវរាប់ដែរ។",people:n=>`${KM(n)} ដង`,
 pic:"១. រូបភាព",dl:"ទាញយក",share:"ចែករំលែករូប",feed:"ផុស",story:"Story / TikTok",txt:"២. អត្ថបទ",cm:"៣. Comment ទី ១ (មានតំណ)",copy:"ចម្លង",copied:"បានចម្លង",mark:"សម្គាល់ថាបានផុស",marked:"✓ បានផុស",other2:"🔁 ប្តូរឃ្លាដើម",back:"← បញ្ជី",link:"តំណ",
 h_fb:"ដាក់រូប និងអត្ថបទ រួចផុស។ បន្ទាប់មក ដាក់តំណក្នុង comment ទី ១ ភ្លាម។",h_gr:"ផុសតែ ២ ឬ ៣ ក្រុមក្នុងមួយថ្ងៃ ហើយប្តូរឃ្លាដើមរាល់ពេល។ សូមអានច្បាប់របស់ក្រុមជាមុន។",h_tg:"ផ្ញើរូបជាមួយអត្ថបទនេះ។ តំណអាចដាក់ក្នុងអត្ថបទបាន។",h_tt:"ប្រើរូប Story ឬថតវីដេអូខ្លី រួចនិយាយតាមអត្ថបទនេះ។ ដាក់តំណ taprom.com ក្នុង bio។",h_pt:"ផ្ញើតាម inbox ទៅម្ចាស់ទំព័រ ជាមួយរូប។ កុំដាក់តំណក្នុង comment របស់ទំព័រធំៗ។",
 chk:d=>`ព័ត៌មាននេះពិនិត្យថ្ងៃទី ${KM(d)}។ សូមបើកទំព័រផ្លូវការមើលម្តងទៀត មុនផុស។`,off:"បើកទំព័រផ្លូវការ ↗",kit:"🧰 បង្កើត Facebook Page",kits:"រូបគម្រប ឈ្មោះ និងអត្ថបទ ត្រៀមរួច",gate:"ទំព័រនេះសម្រាប់និពន្ធនាយកប៉ុណ្ណោះ។ សូមចូលគណនីនៅទំព័រដើម រួចត្រឡប់មកវិញ។",home:"ទៅទំព័រដើម",err:"ភ្ជាប់មិនបាន។ សូមព្យាយាមម្តងទៀត។",card:"រូបនៃតំណត្រូវបានរក្សាទុក",none:"មិនមានឱកាសទេ។"},
en:{h:"Share kit",sub:"Picture, words and link, ready to post by hand. This page never posts anything by itself.",tst:"🔒 Private",fb:"Facebook Page",gr:"Facebook groups",tg:"Telegram",tt:"TikTok",pt:"Other page owners",other:"Other",
 now:"Suggested for today",all:"All opportunities",opps:"List: closing soon",oppss:n=>`${n} opportunities in one post`,left:n=>n<1?"Closes today":n===1?"Closes tomorrow":`${n} days left`,always:"All year",posted:"Posted",
 clicks:"People who opened a link",c1:"Channel",c2:"7 days",c3:"Total",cn:"Only taps on links of this kit are counted, never who tapped. Your own test taps count too.",people:n=>`${n} ×`,
 pic:"1. Picture",dl:"Download",share:"Share picture",feed:"Post",story:"Story / TikTok",txt:"2. Words",cm:"3. First comment (with the link)",copy:"Copy",copied:"Copied",mark:"Mark as posted",marked:"✓ Posted",other2:"🔁 Another first line",back:"← List",link:"Link",
 h_fb:"Add the picture and the words, then post. Right after, put the link in the first comment.",h_gr:"Only 2 or 3 groups a day, with another first line each time. Read the group's rules first.",h_tg:"Send the picture with these words. Here the link can be in the text.",h_tt:"Use the Story picture, or film a short video and say these words. Put taprom.com in your bio.",h_pt:"Send it to the page's inbox, with the picture. Do not put links in the comments of big pages.",
 chk:d=>`These facts were checked on ${d}. Please open the official page once more before you post.`,off:"Open the official page ↗",kit:"🧰 Create the Facebook Page",kits:"Cover picture, name and texts, ready",gate:"This page is for the editor only. Please sign in on the home page, then come back.",home:"Go to the home page",err:"Could not connect. Please try again.",card:"Link picture saved",none:"No opportunities."}};
const $=id=>document.getElementById(id),t=k=>T[lang][k],esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])),KM=s=>String(s).replace(/\d/g,d=>"០១២៣៤៥៦៧៨៩"[d]),N=n=>lang==="km"?KM(n):String(n);
const MON=["មករា","កុម្ភៈ","មីនា","មេសា","ឧសភា","មិថុនា","កក្កដា","សីហា","កញ្ញា","តុលា","វិច្ឆិកា","ធ្នូ"];
const PP=ms=>Math.floor((ms+7*3600e3)/864e5),days=p=>PP(Date.parse(p.closes))-PP(Date.now());
let K=null,L=[],CUR="",TAB="fb",OPEN=0;
async function api(p,o={}){const h=SESSION?{Authorization:"Bearer "+SESSION}:{};if(o.json)h["Content-Type"]="application/json";const r=await fetch(API+p,{method:o.json||o.raw?"POST":"GET",headers:h,body:o.raw||(o.json?JSON.stringify(o.json):undefined)});if(!r.ok){const e=new Error("x");e.status=r.status;throw e}return r.json()}
function toast(m){const e=$("toast");e.textContent=m;e.hidden=false;clearTimeout(toast.t);e.onclick=()=>e.hidden=true;toast.t=setTimeout(()=>e.hidden=true,Math.min(14000,Math.max(3500,2000+m.length*85)))}

// ---------- the words (always Khmer: they are for readers) ----------
// the DAY and the hour both from `closes`, in Cambodia time (`deadline` is the day the organisation names: for a US call it can be one day earlier)
const kh=p=>new Date(Date.parse(p.closes)+7*3600e3).toISOString().slice(0,10),date=p=>{const [y,m,d]=kh(p).split("-");return `ថ្ងៃទី${KM(+d)} ខែ${MON[m-1]} ឆ្នាំ${KM(y)}`};
function clock(p){const x=new Date(Date.parse(p.closes)+7*3600e3),h=x.getUTCHours(),m=x.getUTCMinutes();if(h===23&&m===59)return"";const w=h<12?"ព្រឹក":h<17?"រសៀល":h<20?"ល្ងាច":"យប់";return ` ម៉ោង ${KM(h%12||12)}:${KM(String(m).padStart(2,"0"))} ${w} (ម៉ោងកម្ពុជា)`}
const when=p=>p.closes?date(p)+clock(p):p.always?"ទទួលពាក្យពេញមួយឆ្នាំ":p.when_km||"សូមមើលទំព័រផ្លូវការ";
const FIRST=p=>p.tab==="study"?["🎓 ឱកាសសិក្សា៖","តើអ្នកស្គាល់អ្នកណាដែលកំពុងរកឱកាសសិក្សាទេ?","ព័ត៌មានសម្រាប់អ្នកចង់បន្តការសិក្សា និងស្រាវជ្រាវ៖"]:["📢 ឱកាសថ្មី៖","តើអ្នក ឬក្រុមរបស់អ្នក កំពុងរកមូលនិធិសម្រាប់គម្រោងទេ?","ព័ត៌មានសម្រាប់អ្នកមានគម្រោង ឬគំនិតថ្មី៖"];
const url=(id,ch)=>`${LINK}${id}?f=${ch}`;
const facts=p=>`⏰ ផុតកំណត់៖ ${when(p)}\n${p.tab==="fund"?"💰 ទឹកប្រាក់":"🎁 អត្ថប្រយោជន៍"}៖ ${p.amount_km}\n👥 អ្នកណាដាក់ពាក្យបាន៖ ${p.who_km}`;
const FREE="តាព្រហ្មមិនទទួលពាក្យ ហើយមិនគិតប្រាក់ទេ។ សូមដាក់ពាក្យតាមទំព័រផ្លូវការតែប៉ុណ្ណោះ។",TAGS=p=>p.tab==="study"?"#អាហាររូបករណ៍ #ឱកាស #Taprom":"#មូលនិធិ #ឱកាស #Taprom";
function words(p,ch){
 if(p.id==="opps"){const one=(x,i)=>`${KM(i+1)}. ${x.title_km}\n   ⏰ ${when(x)}\n   ${x.tab==="fund"?"💰":"🎁"} ${x.amount_km}\n   👥 ${x.who_km}`,body=p.list.map(one).join("\n\n"),h=["📢 ឱកាស "+KM(p.list.length)+" ជិតផុតកំណត់ហើយ","ឱកាសទាំងនេះជិតបិទហើយ។ តើមានមួយណាសមនឹងអ្នកទេ?","កុំឱ្យខកខាន៖ ឱកាស "+KM(p.list.length)+" ដែលជិតផុតកំណត់"];
  if(ch==="tt")return `${h[0]}\n\n${p.list.map((x,i)=>`${KM(i+1)}. ${x.title_km} (${x.closes?date(x):when(x)})`).join("\n")}\n\nព័ត៌មានពេញ៖ taprom.com/opportunities\n#ឱកាស #អាហាររូបករណ៍ #Cambodia #Taprom`;
  if(ch==="pt")return partner(body,p);
  return `${ch==="gr"?h[OPEN%3]:h[0]}\n\n${body}\n\n${ch==="tg"?"👉 ព័ត៌មានពេញ និងតំណផ្លូវការ៖ "+url("opps","tg"):"👉 តំណផ្លូវការនៅក្នុង comment ទី ១"}\n\n${FREE}\n\n#ឱកាស #អាហាររូបករណ៍ #មូលនិធិ #Taprom`}
 const f=FIRST(p),body=`${p.title_km}\n(${p.org})\n\n${facts(p)}\n\n${p.sum_km}${p.note_km?`\n\nℹ️ ${p.note_km}`:""}`;
 if(ch==="tt")return `${f[0]} ${p.title_km}\n\n⏰ ${when(p)}\n👥 ${p.who_km}\n\nព័ត៌មានពេញ៖ taprom.com/opportunities\n${TAGS(p)} #Cambodia`;
 if(ch==="pt")return partner(body,p);
 return `${ch==="gr"?f[OPEN%3]:f[0]} ${body}\n\n${ch==="tg"?"👉 ព័ត៌មានពេញ និងតំណផ្លូវការ៖ "+url(p.id,"tg"):"👉 តំណផ្លូវការនៅក្នុង comment ទី ១"}\n\n${FREE}\n\n${TAGS(p)}`}
const partner=(b,p)=>`សួស្តី! យើងខ្ញុំមកពី តាព្រហ្ម (taprom.com) គេហទំព័រព័ត៌មានជាភាសាខ្មែរ។ យើងខ្ញុំយល់ថាព័ត៌មាននេះអាចមានប្រយោជន៍សម្រាប់អ្នកតាមដានទំព័ររបស់អ្នក។ រូបភាព និងអត្ថបទត្រៀមរួចហើយ សូមប្រើដោយសេរី មិនគិតប្រាក់ទេ។ បើអាច សូមដាក់ «ប្រភព៖ Taprom»។ សូមអរគុណ!\n\n— — —\n\n${b}\n\n👉 ${url(p.id,"pt")}\nប្រភព៖ Taprom`;
const comment=(p,ch)=>`👉 ព័ត៌មានពេញ និងតំណទៅទំព័រផ្លូវការ៖\n${url(p.id,ch)}`;

// ---------- the pictures: drawn here from the facts on the page, so a correction is always in them ----------
const seg=typeof Intl!=="undefined"&&Intl.Segmenter?new Intl.Segmenter("km",{granularity:"word"}):null;
const parts=s=>{const a=[];for(const line of String(s).split(/\s+/).filter(Boolean)){const w=seg?[...seg.segment(line)].map(x=>x.segment):line.split("\u200b");w.forEach((x,i)=>{if(a.length&&i&&/^[\p{P}ៗ។៕%]+$/u.test(x)&&!/^[«(“]/.test(x))a[a.length-1].s+=x;else if(a.length&&i&&/[«(“]$/.test(a[a.length-1].s))a[a.length-1].s+=x;else a.push({s:x,sp:i===0&&a.length>0})})}return a};
function wrap(c,s,w){const out=[];let l="";for(const p of parts(s)){const n=l+(p.sp&&l?" ":"")+p.s;if(l&&c.measureText(n).width>w){out.push(l);l=p.s}else l=n}if(l)out.push(l);return out}
function fit(c,s,w,sizes,max,weight){for(const z of sizes){c.font=`${weight} ${z}px "Kantumruy Pro"`;const l=wrap(c,s,w);if(l.length<=max&&l.every(x=>c.measureText(x).width<=w))return{z,l}}const z=sizes[sizes.length-1];c.font=`${weight} ${z}px "Kantumruy Pro"`;const l=wrap(c,s,w);if(l.length>max){l.length=max;l[max-1]=l[max-1].replace(/.{0,2}$/u,"…")}return{z,l}}
const put=(c,f,x,y,lh,weight)=>{c.font=`${weight} ${f.z}px "Kantumruy Pro"`;f.l.forEach(s=>{y+=f.z*lh;c.fillText(s,x,y-f.z*(lh-1)*.55)});return y};
let LOGO=null;const ready=(async()=>{await Promise.all(['500 40px "Kantumruy Pro"','700 40px "Kantumruy Pro"','400 40px Moul'].map(f=>document.fonts.load(f,"កខABC123"))).catch(()=>{});LOGO=new Image();LOGO.src="/icon-192.png";await LOGO.decode().catch(()=>{})})();
function round(c,x,y,w,h,r){c.beginPath();c.roundRect(x,y,w,h,r);c.fill()}
function brand(c,x,y,s){if(LOGO&&LOGO.width){c.save();c.beginPath();c.roundRect(x,y,s,s,s*.22);c.clip();c.drawImage(LOGO,x,y,s,s);c.restore()}c.font=`400 ${s*.42}px Moul`;c.fillText("តាព្រហ្ម",x+s*1.25,y+s*.5);c.font=`700 ${s*.27}px "Kantumruy Pro"`;c.fillText("taprom.com",x+s*1.25,y+s*.92)}
const BLUE="#0a2f9e",GOLD="#ffd166",INK="#0f1424",MUTE="#565f76";
function sheet(w,h){const k=document.createElement("canvas");k.width=w;k.height=h;const c=k.getContext("2d");c.textBaseline="alphabetic";c.fillStyle="#fff";c.fillRect(0,0,w,h);return[k,c]}
function draw(p,w,h){const [k,c]=sheet(w,h),M=72,W=w-2*M,tall=h>1500,top=tall?250:64;
 if(p.id==="opps"){const hh=tall?560:318;c.fillStyle=BLUE;c.fillRect(0,0,w,hh);c.fillStyle="#fff";brand(c,M,top,84);put(c,fit(c,`ឱកាស ${KM(p.list.length)} ជិតផុតកំណត់`,W,[84,76,68],2,700),M,top+92,1.5,700);
  const foot=h-(tall?330:120),rh=Math.min(tall?210:230,(foot-hh-20)/p.list.length);p.list.forEach((x,i)=>{const y=hh+18+i*rh,[,m,d]=kh(x).split("-");if(i){c.fillStyle="#e1e5ee";c.fillRect(M,y-4,W,2)}
   c.fillStyle="#fff3d6";round(c,M,y+12,150,rh-28,18);c.fillStyle="#6b4a00";c.textAlign="center";c.font='700 62px "Kantumruy Pro"';c.fillText(KM(+d),M+75,y+rh/2+10);c.font='700 30px "Kantumruy Pro"';c.fillText(MON[m-1],M+75,y+rh/2+54);c.textAlign="left";
   c.fillStyle=INK;const f=fit(c,x.title_km,W-180,[36,34,32,30],2,700),y2=put(c,f,M+180,y+(f.l.length>1?6:24),1.45,700);c.fillStyle=MUTE;put(c,fit(c,x.amount_km,W-180,[29,26],1,500),M+180,y2,1.5,500)});
  c.fillStyle=BLUE;c.fillRect(0,foot,w,h-foot);c.fillStyle="#fff";c.font='700 38px "Kantumruy Pro"';c.fillText("ព័ត៌មានពេញ៖ taprom.com/opportunities",M,foot+74);return k}
 // one opportunity: title on blue, three facts on white
 c.fillStyle="#fff";c.font='10px "Kantumruy Pro"';const ti=fit(c,p.title_km,W,[80,72,64,56,50],4,700),hh=top+84+40+ti.l.length*ti.z*1.5+74+40;
 c.fillStyle=BLUE;c.fillRect(0,0,w,hh);c.fillStyle="#fff";brand(c,M,top,84);let y=put(c,ti,M,top+84+30,1.5,700);c.fillStyle="#c9d4ff";put(c,fit(c,p.org,W,[32,28,25],1,500),M,y+8,1.5,500);
 const foot=h-(tall?330:120),rows=[["ថ្ងៃផុតកំណត់",when(p),1],[p.tab==="fund"?"ទឹកប្រាក់":"អត្ថប្រយោជន៍",p.amount_km],["អ្នកណាដាក់ពាក្យបាន",p.who_km]];
 for(const big of [48,44,40,36,32,28]){const fs=rows.map(r=>fit(c,r[1],W-(r[2]?48:0),[big],4,700)),need=fs.reduce((a,f)=>a+f.l.length*f.z*1.5+54,0)+50,cut=rows.some((r,i)=>fs[i].l.join("").endsWith("…"));if((need>foot-hh-20||cut)&&big>28)continue;
  const gap=Math.min(46,(foot-hh-need)/3);y=hh+gap*.8;rows.forEach((r,i)=>{const f=fs[i],bh=f.l.length*f.z*1.5;c.fillStyle=MUTE;c.font='500 30px "Kantumruy Pro"';c.fillText(r[0],M,y+34);y+=46;if(r[2]){c.fillStyle="#fff3d6";round(c,M,y,W,bh+24,18);c.fillStyle="#6b4a00";put(c,f,M+24,y+10,1.5,700);y+=bh+34}else{c.fillStyle=INK;put(c,f,M,y,1.5,700);y+=bh+8}y+=gap});break}
 c.fillStyle=BLUE;c.fillRect(0,foot,w,h-foot);c.fillStyle="#fff";c.font='700 36px "Kantumruy Pro"';c.fillText("ព័ត៌មានពេញ៖ taprom.com/opportunities",M,foot+72);return k}
function wide(p){const [k,c]=sheet(1200,630),M=64;c.fillStyle=BLUE;c.fillRect(0,0,1200,630);c.fillStyle="#fff";brand(c,M,44,76);put(c,fit(c,p.title_km,1072,[66,60,54,48,42],3,700),M,138,1.5,700);
 c.fillStyle="#fff3d6";round(c,M,452,1072,136,22);c.fillStyle="#6b4a00";put(c,fit(c,"ផុតកំណត់៖ "+when(p),1016,[36,32,28],1,700),M+28,458,1.55,700);put(c,fit(c,p.amount_km,1016,[30,27,24],1,500),M+28,518,1.55,500);return k}
function cover(){const [k,c]=sheet(1640,624);c.fillStyle=BLUE;c.fillRect(0,0,1640,624);c.fillStyle="#08257e";c.beginPath();c.moveTo(0,560);for(let i=0;i<=8;i++)c.quadraticCurveTo(i*205+102,470+(i%2)*40,i*205+205,560);c.lineTo(1640,624);c.lineTo(0,624);c.fill();
 c.textAlign="center";c.fillStyle="#fff";c.font="400 104px Moul";c.fillText("តាព្រហ្ម",820,205);c.font='700 44px "Kantumruy Pro"';c.fillText("ព័ត៌មាន · ឱកាស · សេវាសាធារណៈ",820,310);c.font='500 36px "Kantumruy Pro"';c.fillStyle="#dbe3ff";c.fillText("ជាភាសាខ្មែរ ងាយយល់ មានប្រភពច្បាស់លាស់",820,372);c.fillStyle=GOLD;c.font='700 40px "Kantumruy Pro"';c.fillText("taprom.com",820,446);return k}
const blob=(k,q=.92)=>new Promise(r=>k.toBlob(r,"image/jpeg",q));
async function save(k,name){const a=document.createElement("a"),u=URL.createObjectURL(await blob(k));a.href=u;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),30000)}
// the preview picture of the opportunity's own link: made again only when a fact in it changed
const sig=p=>{let h=5381;for(const x of [K.design,p.title_km,when(p),p.amount_km].join("|"))h=(h*33^x.codePointAt(0))>>>0;return h.toString(36)};
async function linkPicture(p){if(p.id==="opps")return;const c=K.cards.find(x=>x.id===p.id),s=sig(p);if(c&&c.sig===s)return;try{const r=await api(`/api/kit/${p.id}/card?sig=${s}`,{raw:await blob(wide(p),.9)});K.cards=K.cards.filter(x=>x.id!==p.id).concat({id:p.id,v:r.v,sig:s})}catch(e){if(e.status!==409)toast(t("err"))}}

// ---------- the page ----------
const posted=(id,ch)=>K.posts.find(x=>x.id===id&&x.ch===ch),hit=(id,ch,w)=>K.hits.filter(x=>(!id||x.id===id)&&(!ch||x.ch===ch)).reduce((a,x)=>a+x[w],0);
const soon=()=>{const s=L.filter(p=>p.closes&&days(p)<=21).slice(0,5);return s.length>1?{id:"opps",tab:"fund",title_km:t("opps"),list:s,org:""}:null};
const get=id=>id==="opps"?soon():L.find(p=>p.id===id);
function chrome(){document.documentElement.lang=lang;$("h1").textContent=t("h");$("sub").textContent=t("sub");$("tst").textContent=t("tst");document.querySelectorAll("[data-l]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.l===lang))}
function row(p){const ch=CH.filter(c=>posted(p.id,c)),n=hit(p.id,"","n");return `<button type="button" class="row" data-go="${p.id}"><span><b>${esc(p.id==="opps"?t("opps"):lang==="km"?p.title_km:p.title)}</b><small>${p.id==="opps"?t("oppss")(p.list.length):esc(p.org)}${ch.length?` · ${t("posted")}: ${ch.map(c=>t(c)).join(", ")}`:""}${n?` · ${t("people")(n)}`:""}</small></span>${p.closes?`<span class="tag ${days(p)<=7?"w":""}">${t("left")(days(p))}</span>`:p.always?`<span class="tag">${t("always")}</span>`:"<span></span>"}</button>`}
function list(){const s=soon(),next=L.find(p=>p.closes&&days(p)>=4&&!posted(p.id,"fb"))      /* people need some days to prepare */;return (next?`<section class="card now"><h2>⭐ ${t("now")}</h2>${row(next)}</section>`:"")
 +`<section class="card"><h2>${t("all")} (${N(L.length)})</h2>${s?row(s):""}${L.map(row).join("")||`<p>${t("none")}</p>`}</section>
 <section class="card"><h2>${t("clicks")}</h2><table><tr><th>${t("c1")}</th><th>${t("c2")}</th><th>${t("c3")}</th></tr>${[...CH,"other"].filter(c=>c!=="other"||hit("",c,"n")).map(c=>`<tr><td>${t(c)}</td><td>${N(hit("",c,"week"))}</td><td>${N(hit("",c,"n"))}</td></tr>`).join("")}</table><p class="mu">${t("cn")}</p></section>
 <section class="card"><button type="button" class="row" data-go="page"><span><b>${t("kit")}</b><small>${t("kits")}</small></span><span>›</span></button></section>`}
const box=(id,l,v,s)=>`<label class="lb" for="${id}">${l}</label><textarea id="${id}"${s?' class="s"':""} lang="km">${esc(v)}</textarea><div class="acts"><button type="button" class="btn pri" data-copy="${id}">${t("copy")}</button>`;
function one(p){const d=posted(p.id,TAB),link=TAB==="fb"||TAB==="gr";return `<p><button type="button" class="btn" data-go="">${t("back")}</button></p><section class="card"><h2>${esc(p.id==="opps"?t("opps"):p.title_km)}</h2>
 ${p.id==="opps"?"":`<p class="hint">${esc(t("chk")(p.checked||"—"))} <a href="${esc(p.url)}" target="_blank" rel="noopener">${t("off")}</a></p>`}
 <div class="tabs">${CH.map(c=>`<button type="button" data-tab="${c}" aria-pressed="${c===TAB}">${posted(p.id,c)?"✓ ":""}${t(c)}</button>`).join("")}</div><p class="mu">${t("h_"+TAB)}</p>
 <span class="lb">${t("pic")}</span><div class="cv" id="cv"></div><div class="acts"><button type="button" class="btn pri" data-dl="feed">⬇ ${t("dl")} (${t("feed")})</button><button type="button" class="btn" data-dl="story">⬇ ${t("dl")} (${t("story")})</button>${navigator.canShare?`<button type="button" class="btn" data-dl="share">${t("share")}</button>`:""}</div>
 ${box("w1",t("txt"),words(p,TAB))}${TAB==="gr"?`<button type="button" class="btn" data-first>${t("other2")}</button>`:""}</div>${link?box("w2",t("cm"),comment(p,TAB),1)+"</div>":""}
 <div class="acts" style="margin-top:20px"><button type="button" class="btn${d?" done":""}" data-mark aria-pressed="${!!d}">${t(d?"marked":"mark")}</button>${hit(p.id,TAB,"n")?`<span class="tag g" style="align-self:center">${t("clicks")}: ${N(hit(p.id,TAB,"n"))}</span>`:""}</div></section>`}
const PAGEKIT={name:"តាព្រហ្ម ខ្មែរ-អាស៊ី · Taprom",bio:"ព័ត៌មាន ឱកាស និងសេវាសាធារណៈ ជាភាសាខ្មែរងាយយល់ · taprom.com",
 about:"តាព្រហ្ម (taprom.com) ជាគេហទំព័រព័ត៌មានជាភាសាខ្មែរ។ យើងខ្ញុំសង្ខេបព័ត៌មានពីប្រភពច្រើន ប្រមូលឱកាសមូលនិធិ និងអាហាររូបករណ៍ ហើយពន្យល់សេវាសាធារណៈឱ្យងាយយល់។ រាល់ព័ត៌មានមានតំណទៅប្រភពដើម។ យើងខ្ញុំមិនគិតប្រាក់ពីអ្នកអាន ហើយមិនទទួលពាក្យជំនួសស្ថាប័នណាទេ។",
 first:"សួស្តី! នេះជាទំព័រ Facebook របស់ តាព្រហ្ម។\n\nនៅទីនេះ អ្នកនឹងឃើញ៖\n📢 មូលនិធិ និងអាហាររូបករណ៍ ដែលអ្នកនៅកម្ពុជាអាចដាក់ពាក្យ\n🏛️ ការពន្យល់អំពីសេវាសាធារណៈ ជាភាសាខ្មែរងាយយល់\n📰 ព័ត៌មានសំខាន់ៗ ដែលមានប្រភពច្បាស់លាស់\n\nសូមចុច Follow ដើម្បីកុំឱ្យខកខាន។ តើអ្នកចង់ដឹងព័ត៌មានអ្វីជាងគេ? សូមសរសេរក្នុង comment។"};
const STEPS={km:["ក្នុង Facebook ចុច ម៉ឺនុយ → Pages → Create ។ ប្រភេទ៖ Media/News company ។","ដាក់ឈ្មោះ និង Bio ខាងក្រោម។","ទាញយករូបប្រវត្តិ និងរូបគម្រប រួចដាក់លើទំព័រ។","ដាក់ Website៖ https://taprom.com","បើកការផ្ទៀងផ្ទាត់ពីរជាន់ (two-factor) លើគណនី Facebook របស់អ្នក។ ទំព័រមានសុវត្ថិភាពស្មើនឹងគណនីអ្នក។","ផុសសារស្វាគមន៍ ហើយ Pin វា។ បន្ទាប់មក ផុសឱកាស ១ ក្នុងមួយថ្ងៃ។"],
 en:["In Facebook: Menu → Pages → Create. Category: Media/News company.","Use the name and the bio below.","Download the profile picture and the cover, and add them.","Website: https://taprom.com","Turn on two-factor sign-in for your own Facebook account. The Page is only as safe as your account.","Post the welcome words and pin them. Then post 1 opportunity a day."]};
function pagekit(){return `<p><button type="button" class="btn" data-go="">${t("back")}</button></p><section class="card"><h2>${t("kit")}</h2><ol>${STEPS[lang].map(x=>`<li>${esc(x)}</li>`).join("")}</ol><div class="cv" id="cv"></div><div class="acts"><button type="button" class="btn pri" data-dl="cover">⬇ ${lang==="km"?"រូបគម្រប":"Cover"}</button><a class="btn" href="/icon-512.png" download="taprom-profile.png">⬇ ${lang==="km"?"រូបប្រវត្តិ":"Profile picture"}</a></div>
 ${[["name",lang==="km"?"ឈ្មោះ":"Name"],["bio","Bio"],["about",lang==="km"?"អំពីទំព័រ":"About"],["first",lang==="km"?"ការផុសទី ១":"First post"]].map(([k,l])=>box("k_"+k,l,PAGEKIT[k],k!=="first")+"</div>").join("")}</section>`}
async function show(){if(!K)return;chrome();const p=CUR&&CUR!=="page"?get(CUR):null;if(CUR&&CUR!=="page"&&!p)CUR="";$("m").innerHTML=CUR==="page"?pagekit():p?one(p):list();const v=$("cv");if(!v)return;await ready;if(!v.isConnected)return;
 if(CUR==="page"){const k=cover();k.style.cssText="height:auto;width:100%";v.replaceChildren(k);return}v.replaceChildren(draw(p,1080,1350),draw(p,1080,1920));linkPicture(p)}
document.addEventListener("click",async e=>{const q=s=>e.target.closest(s);let b;
 if(b=q("[data-l]")){lang=b.dataset.l;try{const s=JSON.parse(localStorage.getItem("kan2")||"{}");s.lang=lang;localStorage.setItem("kan2",JSON.stringify(s))}catch(x){}chrome();if(K)show();else if(ERR)gate(ERR);return}
 if(b=q("[data-go]")){location.hash=b.dataset.go;return}
 if(b=q("[data-tab]")){TAB=b.dataset.tab;const y=scrollY;await show();scrollTo(0,y);return}
 if(q("[data-first]")){OPEN++;$("w1").value=words(get(CUR),TAB);return}
 if(b=q("[data-copy]")){const a=$(b.dataset.copy);try{await navigator.clipboard.writeText(a.value)}catch(x){a.select();document.execCommand("copy")}toast(t("copied"));return}
 if(b=q("[data-mark]")){b.disabled=true;const on=!posted(CUR,TAB),id=CUR,ch=TAB;try{await api(`/api/kit/${id}/posted`,{json:{ch,on}});K.posts=K.posts.filter(x=>!(x.id===id&&x.ch===ch));if(on)K.posts.push({id,ch,at:Date.now()/1e3});const y=scrollY,w=$("w1").value;await show();if($("w1"))$("w1").value=w;scrollTo(0,y)}catch(x){toast(t("err"));b.disabled=false}return}
 if(b=q("[data-dl]")){const k=b.dataset.dl,c=document.querySelectorAll("#cv canvas");if(!c.length)return;const n="taprom-"+(k==="cover"?"cover":CUR.replace(/^opp-/,"")+(k==="story"?"-story":""))+".jpg";
  if(k==="share"){const f=new File([await blob(c[TAB==="tt"?1:0])],n,{type:"image/jpeg"});try{if(navigator.canShare({files:[f]}))await navigator.share({files:[f]});else save(c[0],n)}catch(x){}return}save(c[k==="story"?1:0],n)}});
function go(){CUR=decodeURIComponent(location.hash.slice(1));OPEN=0;show();scrollTo(0,0)}
addEventListener("hashchange",()=>{if(K)go()});
let ERR="";function gate(k){ERR=k;$("m").innerHTML=`<section class="card"><p>${t(k)}</p>${k==="gate"?`<div class="acts"><a class="btn pri" href="/">${t("home")}</a></div>`:""}</section>`}
(async()=>{chrome();let k;try{if(!SESSION)return gate("gate");k=await api("/api/kit")}catch(e){return gate(e.status===401||e.status===403?"gate":"err")}
 try{const [d,m]=await Promise.all([fetch("/opportunities.json",{cache:"no-cache"}).then(r=>r.json()),api("/api/opps")]),I=d.items.map(x=>({...x})),M=Object.fromEntries(m.marks.map(x=>[x.pub,x]));
  for(const x of m.desk||[]){if(x.own)I.push({...x.data,id:x.id});else{const p=I.find(y=>y.id===x.id);if(p)Object.assign(p,x.data)}}
  // only what readers can see now: never a call that still waits for Mak
  L=I.filter(p=>{const s=(M[p.id]||{}).state;return (s==="ok"||p.public&&s!=="hide")&&(!p.closes||Date.parse(p.closes)>Date.now())}).map(p=>{const x=M[p.id]||{};return{...p,title_km:x.title_km||p.title_km,sum_km:x.sum_km||p.sum_km}}).filter(p=>!p.soon).sort((a,b)=>(a.closes?Date.parse(a.closes):9e15)-(b.closes?Date.parse(b.closes):9e15));
  K=k;go()}catch(e){gate("err")}})();
