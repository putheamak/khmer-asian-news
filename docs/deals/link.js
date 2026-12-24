/* 24 Dec 2026 (Mak): a linked post (Facebook, TikTok, YouTube, Instagram, Telegram) shown on a Phsar Thmei offer.
   Only its picture first (from the app's own servers, nothing copied); the app's player opens when somebody taps ▶.
   Used by index.html and order.html. LinkPost.info(link) → {thumb,w,h,gone}; LinkPost.player(link,width) → {src,ratio|height}. */
"use strict";
window.LinkPost=(()=>{const M={};
 const yt=l=>{const m=l.match(/(?:youtu\.be\/|[?&]v=|\/shorts\/|\/embed\/|\/live\/)([\w-]{11})/);return m&&m[1]};
 const tt=l=>{const m=l.match(/tiktok\.com\/.*\/(?:video|photo)\/(\d+)/);return m&&m[1]};
 const fb=l=>/facebook\.com|fb\.(watch|me)/.test(l),fbVid=l=>/facebook\.com\/([^?#]+\/videos?\/|reel\/|watch\/?\?v=|share\/[rv]\/)|fb\.watch/.test(l);
 const name=l=>/tiktok\.com/.test(l)?"TikTok":/instagram\.com/.test(l)?"Instagram":/youtu/.test(l)?"YouTube":/t\.me\//.test(l)?"Telegram":"Facebook";
 const isVideo=l=>!!(yt(l)||tt(l)||fbVid(l)||/instagram\.com\/(.+\/)?(reel|tv)/.test(l));
 // a post, not the shop's whole page or profile (24 Dec: a bakery's Page link opened "This post is no longer available")
 const isPost=l=>!!(yt(l)||tt(l)||fbVid(l)||/facebook\.com\/([^/?#]+\/(posts|photos)\/|photo(\.php)?\/?\?|permalink\.php\?|story\.php\?|groups\/[^/]+\/(posts|permalink)\/|share\/(p\/)?\w)/.test(l)||/fb\.me\//.test(l)||/v[tm]\.tiktok\.com|tiktok\.com\/t\//.test(l)||/instagram\.com\/(.+\/)?(p|reels?|tv|share)\//.test(l)||/t\.me\/(s\/)?\w+\/\d+/.test(l));
 function saved(l,d){let m={};try{m=JSON.parse(localStorage.getItem("kan_dlk")||"{}")||{}}catch(e){}if(!d){const x=m[l];return x&&Date.now()-x.t<432e5?x:null}
  m[l]={...d,t:Date.now()};const k=Object.keys(m);if(k.length>120)delete m[k[0]];try{localStorage.setItem("kan_dlk",JSON.stringify(m))}catch(e){}}
 function info(l,api,fresh){if(!fresh){if(M[l])return M[l];const s=saved(l);if(s)return M[l]=Promise.resolve(s)}
  const j=u=>fetch(u,fresh?{cache:"no-store"}:{}).then(r=>r.ok?r.json():{}).catch(()=>({}));let p;
  if(yt(l))p=Promise.resolve({thumb:`https://i.ytimg.com/vi/${yt(l)}/hqdefault.jpg`,w:/shorts/.test(l)?9:16,h:/shorts/.test(l)?16:9});
  else if(tt(l))p=j("https://www.tiktok.com/oembed?url="+encodeURIComponent(l.split("?")[0])).then(d=>d.thumbnail_url?{thumb:d.thumbnail_url,w:9,h:16}:j(api+"/api/tt?url="+encodeURIComponent(l)).then(d=>({thumb:d.thumb||null,w:9,h:16})));
  else if(fb(l)&&!/share\/p\//.test(l))p=j(api+"/api/fb?"+(fresh?"fresh=1&":"")+"url="+encodeURIComponent(l)).then(d=>({thumb:d.thumb||null,w:d.w,h:d.h,gone:!d.thumb&&[400,404,410].includes(d.code)}));
  else p=Promise.resolve({});
  return M[l]=p.then(d=>{if(d.thumb&&!yt(l))saved(l,d);return d})}
 function player(l,W,d){const e=encodeURIComponent;d=d||{};
  if(yt(l))return {src:`https://www.youtube-nocookie.com/embed/${yt(l)}?autoplay=1&playsinline=1&rel=0`,ratio:/shorts/.test(l)?9/16:16/9};
  if(tt(l))return {src:`https://www.tiktok.com/player/v1/${tt(l)}?autoplay=1&rel=0&description=0&music_info=0`,ratio:9/16};
  if(fbVid(l)){const r=d.w&&d.h?d.w/d.h:/reel|share\/r/.test(l)?9/16:16/9;return {src:`https://www.facebook.com/plugins/video.php?href=${e(l)}&show_text=false&width=${Math.max(220,Math.round(W))}&autoplay=true`,ratio:Math.max(9/16,r)}}
  if(fb(l))return {sdk:1,width:Math.min(500,Math.max(350,Math.round(W)))};   // a photo post: only Facebook's own code knows its height
  let m=l.match(/instagram\.com\/(?:[\w.]+\/)?(p|reels?|tv)\/([\w-]+)/);if(m)return {src:`https://www.instagram.com/${m[1]==="reels"?"reel":m[1]}/${m[2]}/embed/`,height:680,scroll:1};
  m=l.match(/t\.me\/(?:s\/)?(\w+\/\d+)/);if(m)return {src:`https://t.me/${m[1]}?embed=1&userpic=false`,height:520,scroll:1};
  return null}
 // Facebook's photo post inside box; ok(height) when drawn, no() when Facebook does not answer
 let SDK=null;function sdk(){return SDK||(SDK=new Promise((ok,no)=>{if(window.FB)return ok(window.FB);const r=document.createElement("div");r.id="fb-root";document.body.prepend(r);window.fbAsyncInit=()=>{FB.init({xfbml:false,version:"v21.0"});ok(FB)};
  const s=document.createElement("script");s.async=true;s.crossOrigin="anonymous";s.src="https://connect.facebook.net/km_KH/sdk.js";s.onerror=()=>{SDK=null;no()};document.head.appendChild(s)}))}
 function fbPost(box,l,w){box.innerHTML=`<div class="fb-post" data-width="${w}" data-show-text="true"></div>`;box.firstChild.setAttribute("data-href",l);return sdk().then(F=>new Promise((ok,no)=>{const t=setTimeout(no,12000);F.XFBML.parse(box,()=>{const f=box.querySelector("iframe");if(f){clearTimeout(t);ok(f)}})}))}
 // 24 Dec 22:41: the picture this device already knows, so a card is drawn WITH it (no blank box first)
 const known=l=>{const s=yt(l)?{thumb:`https://i.ytimg.com/vi/${yt(l)}/hqdefault.jpg`}:saved(l);return (s&&s.thumb)||null};
 return {known,info,player,name,isVideo,isPost,fbPost}})();
