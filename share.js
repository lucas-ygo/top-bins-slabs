"use strict";
/* Instagram-style images drawn in the browser. Colours and fonts come from the site's CSS, so they follow the theme.
   Photos come from the copies in thumbs/ (older slabs), else through an image relay, because ACE's image host does not let a page read its pixels back. */
window.shareImage=(()=>{
const NOCOPY="Couldn’t fetch this card’s photo for the image. Please try again later.";
const SITE="lucas-ygo.github.io/top-bins-slabs";
const load=(src,cors)=>new Promise(r=>{const i=new Image;if(cors)i.crossOrigin="anonymous";i.onload=()=>r(i);i.onerror=()=>r(null);i.src=src});
/* a slab's photo for drawing: our own copy, or, for newer slabs, ACE's photo through the free wsrv.nl image
   relay, which adds the header that lets a page copy the picture (Lucas's choice, 28 Dec 2026) */
const RELAY="https://wsrv.nl/?url=collectible-images.ams3.cdn.digitaloceanspaces.com/public/collectible/";
const slabImg=async c=>await load(`thumbs/${c}.webp`)||await load(`${RELAY}${c}/${c}_front.webp`,true);
const css=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();
let T,x,W,H,blob=null,name="";
/* headline text uses the theme's own weight */
const font=(px,w,fam)=>`${w===800&&fam===T.cond?T.cw:w} ${px}px ${fam}`;
function text(s,cx,y,px,{w=800,fam=T.cond,fill=T.chalk,max=W-100,align="center"}={}){
  x.textAlign=align;x.fillStyle=fill;const narrow=()=>x.fontStretch=w===800&&fam===T.cond&&T.cw==="900"?"condensed":"normal";x.font=font(px,w,fam);narrow();
  while(px>18&&x.measureText(s).width>max){x.font=font(--px,w,fam);narrow()}
  let t=s;while(t.length>4&&x.measureText(t).width>max)t=t.slice(0,-2).trimEnd()+"…";
  x.fillText(t,cx,y)}
function box(bx,by,bw,bh,r,fill){x.beginPath();x.roundRect(bx,by,bw,bh,r);x.fillStyle=fill;x.fill()}
const look=()=>document.documentElement.dataset.theme;
function photo(img,bx,by,bw,bh,it,tilt=-.012){
  if(!img){box(bx,by,bw,bh,16,T.panel);return}
  const k=Math.min(bw/img.width,bh/img.height),w=img.width*k,h=img.height*k;
  const px=bx+(bw-w)/2,py=by+(bh-h)/2;
  if(look()!=="sticker"){x.save();x.shadowColor="rgba(0,0,0,.45)";x.shadowBlur=36;x.shadowOffsetY=14;x.drawImage(img,px,py,w,h);x.restore();return}
  /* a sticker pressed slightly crooked, with foil round the ACE 10s */
  const m=Math.max(8,w*.035),sw=w-m*2,sh=h*sw/w,fh=sh+m*2;
  x.save();x.translate(bx+bw/2,by+bh/2);x.rotate(tilt);
  let fill="#fff";if(it&&it.g==="10"){fill=x.createLinearGradient(-w/2,-fh/2,w/2,fh/2);
    ["#e9c46a","#fff3bf","#9bf6ff","#ffc6ff","#fff3bf","#d4a017"].forEach((c,i)=>fill.addColorStop(i/5,c))}
  x.shadowColor="rgba(23,36,74,.3)";x.shadowBlur=18;x.shadowOffsetY=8;box(-w/2,-fh/2,w,fh,6,fill);x.shadowColor="transparent";
  const sky=x.createLinearGradient(-sw/2,-sh/2,sw/2,sh/2);sky.addColorStop(0,"#bfe0ff");sky.addColorStop(.55,"#eef7ff");sky.addColorStop(1,"#ffe9a8");
  box(-sw/2,-sh/2,sw,sh,4,sky);x.drawImage(img,-sw/2,-sh/2,sw,sh);x.restore()}
async function start(w,h,top,wide){
  T={bg:css("--grass"),panel:css("--panel"),chalk:css("--chalk"),soft:css("--soft"),card:css("--card"),ink:css("--ink"),cond:css("--cond"),body:css("--body"),cw:css("--cw")};
  await Promise.all([document.fonts.load(font(60,800,T.cond)),document.fonts.load(font(30,600,T.body))]).catch(()=>{});
  const c=document.createElement("canvas");c.width=W=w;c.height=H=h;x=c.getContext("2d");
  const k=look(),band=top+100;x.fillStyle=T.bg;x.fillRect(0,0,w,h);
  if(k==="sticker"){x.fillStyle="rgba(23,36,74,.09)";for(let py=band+30;py<h;py+=26)for(let px=12;px<w;px+=26){x.beginPath();x.arc(px,py,2.2,0,7);x.fill()}
    x.fillStyle="#1746a2";x.fillRect(0,0,w,band);x.fillStyle="#ffcc1a";x.fillRect(0,band,w,9);x.fillStyle="#d8232a";x.fillRect(0,band+9,w,7)}
  else if(k==="programme"){x.fillStyle="#b3202e";x.fillRect(0,0,w,band);x.fillStyle="#fffaf0";x.fillRect(0,band+4,w,4);x.fillStyle="#b3202e";x.fillRect(0,band+12,w,3)}
  else if(k==="floodlights"){const g=x.createRadialGradient(w*.85,-h*.2,0,w*.85,-h*.2,h*.8);g.addColorStop(0,"#2b3a63");g.addColorStop(1,T.bg);x.fillStyle=g;x.fillRect(0,0,w,h)}
  else{x.fillStyle=T.card;x.fillRect(0,0,w,12)}
  const dark=k==="sticker"||k==="programme",head=dark?"#fff":T.chalk;T.head=head;
  const logo=await load(document.querySelector(".brand img").src);
  if(logo){if(k==="sticker")box(44,top-4,92,92,16,"#fff");x.drawImage(logo,48,top,84,84)}
  if(k==="sticker"){const s="TOP BINS SLABS",o={align:"left",max:W-200};x.save();x.transform(1,0,-.16,1,.16*(top+47),0);
    text(s,160,top+51,56,{...o,fill:"#d8232a"});text(s,156,top+47,56,{...o,fill:"#ffcc1a"});x.restore()}
  else text("Top Bins Slabs",152,top+47,52,{align:"left",max:W-200,fill:head});
  text("Unofficial fan archive",152,top+80,26,{align:"left",max:380,w:600,fam:T.body,fill:dark?"#fff":T.soft});
  return c}
const foot=(y,cx=W/2)=>{text(SITE,cx,y,30,{w:600,fam:T.body,fill:T.chalk});text("Affiliate code LUCAS5: 5% off ACE grading · Not run or endorsed by ACE",cx,y+36,22,{w:500,fam:T.body,fill:T.soft,max:cx===W/2?W-60:720})};

/* the Instagram sizes offered, as [name, width, height] */
const FORMATS=[["Portrait post",1080,1350],["Square post",1080,1080],["Story or Reel",1080,1920],["Landscape post",1080,566]];
const grade=it=>it.g==="A"?"ACE Authentic":"ACE "+it.g;
const extras=it=>[it.x&&it.x[1],it.x&&it.x[0].length===4?"Subgrades "+it.x[0].join(" / "):""].filter(Boolean);
/* grade pill, name, set and details, centred on cx; y is the pill's baseline */
function details(it,cx,y,max,lines){
  const g=grade(it);x.fontStretch="normal";x.font=font(46,800,T.cond);const gw=x.measureText(g).width+56;
  box(cx-gw/2,y-44,gw,66,33,T.card);text(g,cx,y+5,46,{fill:T.ink,max});
  y+=88;
  if(look()==="sticker"){x.font=font(70,800,T.cond);x.fontStretch="condensed";const nw=Math.min(max,x.measureText(it.n.toUpperCase()).width+60);
    box(cx-nw/2,y-60,nw,80,6,it.g==="10"?"#d8232a":"#1746a2");text(it.n.toUpperCase(),cx,y,70,{max:nw-40,fill:"#fff"})}
  else text(it.n,cx,y,70,{max});
  y+=46;text(it.set[0]+(it.no?" · "+it.no:""),cx,y,30,{w:500,fam:T.body,fill:T.soft,max});
  for(const s of lines){y+=42;text(s,cx,y,28,{w:600,fam:T.body,max})}}
async function one(it,[,w,h]){
  const story=h>1600,wide=w>h,c=await start(w,h,story?150:h<1200?32:48,wide);
  const img=it.ph?await slabImg(it.c):null;
  if(it.ph&&!img)throw new Error(NOCOPY);
  if(wide){photo(img,48,152,250,394,it);details(it,690,230,700,extras(it));foot(h-62,690);return c}
  const py=(story?150:h<1200?32:48)+116,end=h-(story?190:58);
  const ph=Math.min(1070,end-py-290);photo(img,90,py+(story?0:8),w-180,ph-8,it);
  details(it,w/2,py+ph+(story?70:52),w-100,extras(it).length?[extras(it).join("  ·  ")]:[]);
  foot(end);return c}
/* the grid's title: a name strip in the sticker album look, plain lettering in the others */
function heading(s,y){
  if(look()!=="sticker")return text(s,W/2,y,58);
  s=s.toUpperCase();x.font=font(56,800,T.cond);x.fontStretch="condensed";const bw=Math.min(W-100,x.measureText(s).width+72);
  box((W-bw)/2,y-52,bw,72,8,"#1746a2");text(s,W/2,y,56,{max:bw-48,fill:"#fff"})}
async function grid(items,title,[,w,h]){
  const story=h>1600,wide=w>h,top=story?150:h<1200?28:40,c=await start(w,h,top,wide);
  /* take the first slabs whose photos load */
  const cols=wide?5:3,want=wide?5:9,list=[],imgs=[];
  for(let i=0;i<items.length&&list.length<want;i+=9){const some=items.slice(i,i+9),got=await Promise.all(some.map(it=>slabImg(it.c)));
    some.forEach((it,k)=>{if(got[k]&&list.length<want){list.push(it);imgs.push(got[k])}})}
  if(!list.length)throw new Error(NOCOPY);
  /* a few slabs get bigger ones in fewer columns; the title and the slabs are then centred together,
     so there is always room under the header stripe and no gap between title and cards */
  const n=list.length,per=n<cols?n:n===4?2:cols,rows=Math.ceil(n/per),end=h-(story?190:58);
  const head=wide?0:108,from=top+(wide?124:148),space=end-(wide?36:52)-from;
  const cw=Math.min((w-(wide?60:100))/per,(space-head)/rows/1.55,wide?260:story&&per<3?760:560),ch=cw*1.55;
  const y0=from+(space-head-rows*ch)/2;
  if(wide)text(title,w-48,top+60,34,{align:"right",max:520,fill:T.head});else heading(title,y0+62);
  list.forEach((it,i)=>{const inRow=Math.min(per,n-Math.floor(i/per)*per),bx=(w-inRow*cw)/2+(i%per)*cw,by=y0+head+Math.floor(i/per)*ch;photo(imgs[i],bx+8,by+6,cw-16,ch-12,list[i],[-.022,.018,-.008][i%3])});
  foot(end);return c}

const png=c=>new Promise((r,j)=>c.toBlob(b=>b?r(b):j(),"image/png"));
function dialog(){
  let d=document.getElementById("share");if(d)return d;
  d=document.createElement("dialog");d.id="share";d.setAttribute("aria-label","Share image");document.body.append(d);
  d.addEventListener("close",()=>{if(history.state&&history.state.sh)history.back()});
  addEventListener("popstate",()=>{if(d.open&&!(history.state&&history.state.sh))d.close()});
  return d}
async function show(make,file){
  const d=dialog();
  d.innerHTML=`<div class="shwrap"><p class="shhead">Choose a format</p><div class="shfmt">${FORMATS.map(([n,w,h],i)=>`<button type="button" data-f="${i}">${n}<small>${w} × ${h}</small></button>`).join("")}</div><img alt="Preview of your image"><p class="note" role="status">Making image…</p><div class="acts"><button type="button" class="main" data-send>Share</button><a data-save>Save</a><button type="button" data-shut>Close</button></div></div>`;
  const img=d.querySelector("img"),note=d.querySelector(".note"),save=d.querySelector("[data-save]"),send=d.querySelector("[data-send]");
  let job=0;
  const draw=async i=>{const n=++job;send.disabled=true;note.textContent="Making image…";
    d.querySelectorAll("[data-f]").forEach(b=>b.setAttribute("aria-pressed",+b.dataset.f===i));
    try{const b=await png(await make(FORMATS[i]));if(n!==job)return;blob=b;name=file(FORMATS[i])}catch(e){if(n===job){note.textContent=e&&e.message===NOCOPY?NOCOPY:"Couldn’t make the image. Try again.";img.removeAttribute("src")}return}
    URL.revokeObjectURL(img.src);img.src=URL.createObjectURL(blob);save.href=img.src;save.download=name;note.textContent="";send.disabled=false;
    send.hidden=!(navigator.canShare&&navigator.canShare({files:[new File([blob],name,{type:"image/png"})]}))};
  d.querySelectorAll("[data-f]").forEach(b=>b.onclick=e=>{e.stopPropagation();draw(+b.dataset.f)});
  send.onclick=e=>{e.stopPropagation();navigator.share({files:[new File([blob],name,{type:"image/png"})]}).catch(()=>{})};
  d.querySelector("[data-shut]").onclick=e=>{e.stopPropagation();d.close()};
  d.showModal();history.pushState({...history.state,sh:1},"");draw(0)}
return{
  slab:it=>show(f=>one(it,f),f=>`top-bins-${it.c}-${f[1]}x${f[2]}.png`),
  grid:(items,title)=>show(f=>grid(items,title,f),f=>`top-bins-slabs-${f[1]}x${f[2]}.png`)};
})();
