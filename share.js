"use strict";
/* Instagram-style images drawn in the browser. Colours and fonts come from the site's CSS, so they follow the theme.
   Photos are our own thumbs/ copies: ACE's image host does not let a page read its pixels back. */
window.shareImage=(()=>{
const SITE="lucas-ygo.github.io/top-bins-slabs";
const load=src=>new Promise(r=>{const i=new Image;i.onload=()=>r(i);i.onerror=()=>r(null);i.src=src});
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
async function start(w,h,top){
  T={bg:css("--grass"),panel:css("--panel"),chalk:css("--chalk"),soft:css("--soft"),card:css("--card"),ink:css("--ink"),cond:css("--cond"),body:css("--body"),cw:css("--cw")};
  await Promise.all([document.fonts.load(font(60,800,T.cond)),document.fonts.load(font(30,600,T.body))]).catch(()=>{});
  const c=document.createElement("canvas");c.width=W=w;c.height=H=h;x=c.getContext("2d");
  x.fillStyle=T.bg;x.fillRect(0,0,w,h);x.fillStyle=T.card;x.fillRect(0,0,w,12);
  const logo=await load(document.querySelector(".brand img").src);if(logo)x.drawImage(logo,48,top,84,84);
  text("Top Bins Slabs",152,top+47,52,{align:"left",max:W-200});text("Unofficial fan archive",152,top+80,26,{align:"left",w:600,fam:T.body,fill:T.soft});
  return c}
const foot=y=>{text(SITE,W/2,y,30,{w:600,fam:T.body,fill:T.chalk});text("Not run or endorsed by ACE Grading",W/2,y+36,22,{w:500,fam:T.body,fill:T.soft})};

async function one(it,story){
  const [w,h]=story?[1080,1920]:[1080,1350],c=await start(w,h,story?150:48);
  const img=it.ph?await load(`thumbs/${it.c}.webp`):null;
  const py=story?290:164,ph=story?1070:830;photo(img,90,py,w-180,ph);
  let y=py+ph+(story?70:52);
  const g=it.g==="A"?"ACE Authentic":"ACE "+it.g;x.fontStretch="normal";x.font=font(46,800,T.cond);const gw=x.measureText(g).width+56;
  box((w-gw)/2,y-44,gw,66,33,T.card);text(g,w/2,y+5,46,{fill:T.ink});
  y+=88;text(it.n,w/2,y,70);
  y+=46;text(it.set[0]+(it.no?" · "+it.no:""),w/2,y,30,{w:500,fam:T.body,fill:T.soft});
  const extra=[it.x&&it.x[1],it.x&&it.x[0].length===4?"Subgrades "+it.x[0].join(" / "):""].filter(Boolean).join("  ·  ");
  y+=42;if(extra)text(extra,w/2,y,28,{w:600,fam:T.body});
  foot(h-(story?190:58));return c}
async function grid(items,total,title){
  const c=await start(1080,1350,40),cols=3,rows=Math.ceil(items.length/cols);
  text(title,W/2,194,48);
  const imgs=await Promise.all(items.map(it=>it.ph?load(`thumbs/${it.c}.webp`):null));
  const ch=rows<3?500:338,cw=320,top=220+(1024-rows*ch)/2;
  items.forEach((it,i)=>{const inRow=Math.min(cols,items.length-Math.floor(i/cols)*cols),bx=(W-inRow*cw)/2+(i%cols)*cw,by=top+Math.floor(i/cols)*ch;photo(imgs[i],bx+8,by+6,cw-16,ch-12)});
  foot(H-58);return c}

const png=c=>new Promise((r,j)=>c.toBlob(b=>b?r(b):j(),"image/png"));
function dialog(){
  let d=document.getElementById("share");if(d)return d;
  d=document.createElement("dialog");d.id="share";d.setAttribute("aria-label","Share image");document.body.append(d);
  d.addEventListener("close",()=>{if(history.state&&history.state.sh)history.back()});
  addEventListener("popstate",()=>{if(d.open&&!(history.state&&history.state.sh))d.close()});
  return d}
async function show(make,file,formats){
  const d=dialog();
  d.innerHTML=`<div class="shwrap"><div class="shfmt">${formats.map((f,i)=>`<button type="button" data-f="${i}">${f}</button>`).join("")}</div><img alt="Preview of your image"><p class="note" role="status">Making image…</p><div class="acts"><button type="button" class="main" data-send>Share</button><a data-save>Save</a><button type="button" data-shut>Close</button></div></div>`;
  const img=d.querySelector("img"),note=d.querySelector("p"),save=d.querySelector("[data-save]"),send=d.querySelector("[data-send]");
  let job=0;
  const draw=async i=>{const n=++job;send.disabled=true;note.textContent="Making image…";
    d.querySelectorAll("[data-f]").forEach(b=>b.setAttribute("aria-pressed",+b.dataset.f===i));
    try{const b=await png(await make(i));if(n!==job)return;blob=b;name=file(i)}catch(e){note.textContent="Couldn’t make the image. Try again.";return}
    URL.revokeObjectURL(img.src);img.src=URL.createObjectURL(blob);save.href=img.src;save.download=name;note.textContent="";send.disabled=false;
    send.hidden=!(navigator.canShare&&navigator.canShare({files:[new File([blob],name,{type:"image/png"})]}))};
  d.querySelectorAll("[data-f]").forEach(b=>b.onclick=e=>{e.stopPropagation();draw(+b.dataset.f)});
  send.onclick=e=>{e.stopPropagation();navigator.share({files:[new File([blob],name,{type:"image/png"})]}).catch(()=>{})};
  d.querySelector("[data-shut]").onclick=e=>{e.stopPropagation();d.close()};
  d.showModal();history.pushState({...history.state,sh:1},"");draw(0)}
return{
  slab:it=>show(i=>one(it,i===1),i=>`top-bins-${it.c}-${i?"story":"post"}.png`,["Post","Story"]),
  grid:(items,total,title)=>show(()=>grid(items,total,title),()=>"top-bins-slabs.png",[])};
})();
