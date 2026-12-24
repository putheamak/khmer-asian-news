/* 24 Dec 2026 22:23 (Mak): "remind me of my waiting invoice". The buyer's order invoices are kept on this device (kan_orders: the
   secret key of each invoice, nothing else about the person). While an order is open, a small button «🧾 #37 · កំពុងដឹក» stays on
   Home and Phsar and opens the invoice; when the status changes, it says so. Orders.list / add / news are used by order.html too. */
"use strict";
window.Orders=(()=>{const D=document,API=location.hostname==="taprom.com"?location.origin:"https://khmerasian-api.putheamak.workers.dev";
 const get=()=>{try{const a=JSON.parse(localStorage.getItem("kan_orders")||"[]");return Array.isArray(a)?a.filter(x=>x&&/^[a-f0-9]{24}$/.test(x.k)):[]}catch(e){return []}};
 const put=a=>{try{localStorage.setItem("kan_orders",JSON.stringify(a.slice(0,20)))}catch(e){}};
 const KM=s=>String(s).replace(/\d/g,d=>"០១២៣៤៥៦៧៨៩"[d]),en=()=>D.documentElement.lang==="en",OVER=["done","cancelled"];
 const ST={new:["រង់ចាំ Order Desk","Waiting for the Order Desk"],accepted:["Order Desk បានទទួល","Order Desk has it"],sent:["កំពុងសួរអ្នកលក់","Asking the seller"],seller_ok:["អ្នកលក់កំពុងរៀបចំ","The seller is preparing it"],
  seller_no:["យើងខ្ញុំនឹងទូរស័ព្ទទៅអ្នក","We will call you"],delivering:["កំពុងដឹកមកអ្នក","On the way"],done:["បានដល់ហើយ","Delivered"],cancelled:["បានបោះបង់","Cancelled"]};
 const word=s=>(ST[s]||[s,s])[en()?1:0];
 function add(k,o){const a=get().filter(x=>x.k!==k);a.unshift({k,no:o.no,s:o.status,t:Math.floor(Date.now()/1000)});put(a)}
 async function ask(keys){if(!keys.length)return [];const r=await fetch(API+"/api/orders/invoice?k="+keys.join(","),{cache:"no-store"});if(!r.ok)throw new Error("no answer");return (await r.json()).orders||[]}
 // fresh states of the open ones; returns those that changed since this device last looked
 async function news(){const a=get(),open=a.filter(x=>!OVER.includes(x.s)&&Date.now()/1000-x.t<7*86400);if(!open.length)return {open:[],changed:[]};
  const F=await ask(open.map(x=>x.k)),changed=[];for(const x of a){const f=F.find(y=>y.k===x.k);if(f&&f.status!==x.s){x.s=f.status;x.no=f.no;changed.push(f)}}if(changed.length){const now=get();put(now.map(x=>a.find(y=>y.k===x.k)||x))}
  return {open:F.filter(f=>!OVER.includes(f.status)),changed}}
 const href=k=>"/deals/order.html?k="+k;
 if(D.currentScript&&D.currentScript.hasAttribute("data-pill")){let el=null,tm=null;
  const css=`.opill{position:fixed;z-index:470;left:16px;bottom:16px;max-width:calc(100vw - 32px);box-sizing:border-box;min-height:48px;display:flex;align-items:center;gap:8px;padding:8px 18px;border-radius:999px;background:#0a2f9e;color:#fff;font:700 15px/1.5 "Kantumruy Pro",sans-serif;text-decoration:none;box-shadow:0 8px 28px rgba(5,12,45,.35)}.opill span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.opill.new{background:#0d7a3e}.opill:focus-visible{outline:3px solid #ffd24a;outline-offset:2px}@media (max-width:719px){.opill{left:12px;bottom:calc(16px + env(safe-area-inset-bottom,0px));padding:8px 14px;font-size:14px}.opill.opill-home{bottom:calc(76px + env(safe-area-inset-bottom,0px));max-width:calc(100vw - 100px)}}@media print{.opill{display:none}}`;
  const show=(o,n,fresh)=>{if(!el){const s=D.createElement("style");s.textContent=css;D.head.append(s);el=D.createElement("a");el.className="opill"+(location.pathname.startsWith("/deals")?"":" opill-home");el.setAttribute("role","status");D.body.append(el)}
   el.href=n>1?"/deals/order.html?mine=1":href(o.k);el.classList.toggle("new",!!fresh);el.innerHTML="<b>🧾</b><span></span>";el.lastChild.textContent=n>1&&!fresh?(en()?`${n} open orders`:`ការកុម្ម៉ង់ ${KM(n)} កំពុងរង់ចាំ`):`#${o.no} · ${word(o.status)}`;el.setAttribute("aria-label",(en()?"My order: ":"ការកុម្ម៉ង់របស់ខ្ញុំ៖ ")+el.lastChild.textContent)};
  const tick=async()=>{clearTimeout(tm);if(!get().some(x=>!OVER.includes(x.s))){if(el&&!el.classList.contains("new")){el.remove();el=null}return}
   if(!D.hidden){try{const r=await news(),c=r.changed[0];if(c){show(c,1,true);try{navigator.vibrate&&navigator.vibrate(200)}catch(e){}}else if(r.open.length)show(r.open[0],r.open.length,false);else if(el){el.remove();el=null}}catch(e){}}
   tm=setTimeout(tick,30000)};
  const go=()=>setTimeout(tick,600);D.readyState==="complete"?go():addEventListener("load",go);D.addEventListener("visibilitychange",()=>{if(!D.hidden)tick()});addEventListener("pageshow",e=>{if(e.persisted)tick()})}
 return {get,put,add,ask,news,word,href,KM,open:()=>get().some(x=>!OVER.includes(x.s))}})();
