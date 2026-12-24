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
  if(fb(l))return {src:`https://www.facebook.com/plugins/post.php?href=${e(l)}&show_text=true&width=${Math.min(500,Math.max(350,Math.round(W)))}`,height:680,scroll:1};
  let m=l.match(/instagram\.com\/(?:[\w.]+\/)?(p|reels?|tv)\/([\w-]+)/);if(m)return {src:`https://www.instagram.com/${m[1]==="reels"?"reel":m[1]}/${m[2]}/embed/`,height:680,scroll:1};
  m=l.match(/t\.me\/(?:s\/)?(\w+\/\d+)/);if(m)return {src:`https://t.me/${m[1]}?embed=1&userpic=false`,height:520,scroll:1};
  return null}
 return {info,player,name,isVideo}})();
