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
function photo(img,bx,by,bw,bh){
  if(!img){box(bx,by,bw,bh,16,T.panel);return}
  const k=Math.min(bw/img.width,bh/img.height),w=img.width*k,h=img.height*k;
  x.save();x.shadowColor="rgba(0,0,0,.45)";x.shadowBlur=36;x.shadowOffsetY=14;x.drawImage(img,bx+(bw-w)/2,by+(bh-h)/2,w,h);x.restore()}
async function start(w,h,top,wide){
  T={bg:css("--grass"),panel:css("--panel"),chalk:css("--chalk"),soft:css("--soft"),card:css("--card"),ink:css("--ink"),cond:css("--cond"),body:css("--body"),cw:css("--cw")};
  await Promise.all([document.fonts.load(font(60,800,T.cond)),document.fonts.load(font(30,600,T.body))]).catch(()=>{});
  const c=document.createElement("canvas");c.width=W=w;c.height=H=h;x=c.getContext("2d");
  x.fillStyle=T.bg;x.fillRect(0,0,w,h);x.fillStyle=T.card;x.fillRect(0,0,w,12);
  const logo=await load(document.querySelector(".brand img").src);if(logo)x.drawImage(logo,48,top,84,84);
  text("Top Bins Slabs",152,top+47,52,{align:"left",max:W-200});text("Unofficial fan archive",152,top+80,26,{align:"left",max:380,w:600,fam:T.body,fill:T.soft});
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
  y+=88;text(it.n,cx,y,70,{max});
  y+=46;text(it.set[0]+(it.no?" · "+it.no:""),cx,y,30,{w:500,fam:T.body,fill:T.soft,max});
  for(const s of lines){y+=42;text(s,cx,y,28,{w:600,fam:T.body,max})}}
async function one(it,[,w,h]){
  const story=h>1600,wide=w>h,c=await start(w,h,story?150:h<1200?32:48,wide);
  const img=it.ph?await slabImg(it.c):null;
  if(it.ph&&!img)throw new Error(NOCOPY);
  if(wide){photo(img,48,142,250,400);details(it,690,230,700,extras(it));foot(h-62,690);return c}
  const py=(story?150:h<1200?32:48)+116,end=h-(story?190:58);
  const ph=Math.min(1070,end-py-290);photo(img,90,py,w-180,ph);
  details(it,w/2,py+ph+(story?70:52),w-100,extras(it).length?[extras(it).join("  ·  ")]:[]);
  foot(end);return c}
async function grid(items,title,[,w,h]){
  const story=h>1600,wide=w>h,top=story?150:h<1200?28:40,c=await start(w,h,top,wide);
  /* take the first slabs whose photos load */
  const cols=wide?5:3,want=wide?5:9,list=[],imgs=[];
  for(let i=0;i<items.length&&list.length<want;i+=9){const some=items.slice(i,i+9),got=await Promise.all(some.map(it=>slabImg(it.c)));
    some.forEach((it,k)=>{if(got[k]&&list.length<want){list.push(it);imgs.push(got[k])}})}
  if(!list.length)throw new Error(NOCOPY);
  const rows=Math.ceil(list.length/cols),end=h-(story?190:58);
  if(wide)text(title,w-48,top+60,34,{align:"right",max:520});else text(title,w/2,top+154,48);
  const from=wide?top+104:top+180,space=end-36-from,cw=wide?200:320,ch=Math.min(space/rows,cw*1.62),y0=from+(space-rows*ch)/2;
  list.forEach((it,i)=>{const inRow=Math.min(cols,list.length-Math.floor(i/cols)*cols),bx=(w-inRow*cw)/2+(i%cols)*cw,by=y0+Math.floor(i/cols)*ch;photo(imgs[i],bx+8,by+6,cw-16,ch-12)});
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
