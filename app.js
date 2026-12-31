"use strict";
{
const $=s=>document.querySelector(s);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt=n=>n.toLocaleString("en-GB");
const GN={10:"Gem Mint",9:"Mint",8:"NM-MT",7:"Near Mint",6:"EX-MT",5:"EX",4:"VG",3:"Good",2:"Fair",1:"Poor",A:"Authentic, no number grade"};
const gname=g=>GN[g.split(" ")[0]]+(g.includes("OC")?", off centre":"");
const gnum=g=>g==="A"?0:parseFloat(g)-(g.includes(" ")?.5:0);
const ACE="https://collectible-images.ams3.cdn.digitaloceanspaces.com/public/collectible/";
/* Photo sources. "files": thumbs/<cert>.webp. "sheets": 5x5 contact sheets, s/<n>.webp (set with <html data-photos="sheets">). */
const SHEETS=document.documentElement.dataset.photos==="sheets";
const SHIRT='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 3 3 6l2 5 2-1v11h10V10l2 1 2-5-5-3c-1 3-7 3-8 0z"/></svg>';
/* the thin bar: how much of the range from the first football cert we know to the newest has been checked.
   scan.json says how far down the older-cert scan has got; everything above that has been looked at. */
function scanBar(sc){const b=$("#scanbar");if(!b||!sc.next||!D.length)return;
  let lo=189812,hi=0;  /* the earliest football cert found, even before it is in the gallery */for(const it of D){if(it.c<lo)lo=it.c;if(it.c>hi)hi=it.c}
  const done=Math.max(0,Math.min(1,(hi-sc.next)/(hi-lo))),pc=done>=1?"100":(done*100).toFixed(done<.995?0:1);
  b.hidden=false;b.title="Share of cert numbers checked between the first and newest football certs we know";
  b.innerHTML=`<div class="track" role="progressbar" aria-label="Certs checked" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${pc}"><span style="width:${(done*100).toFixed(1)}%"></span></div><p><span>First #${lo}</span><b>${pc}% of certs checked</b><span>Newest #${hi}</span></p>`}
let HEADS={},BADGES={},FACES={},SALE=new Map,SALEAT=0,LAST={},HIST={},SOLD=new Map,SOLDAT=0;
/* one formatter for each kind: making a new one for every price was slow */
const GBP=[0,2].map(d=>new Intl.NumberFormat("en-GB",{minimumFractionDigits:d,maximumFractionDigits:2}));
const gbp=n=>"£"+GBP[n%1?1:0].format(n);
/* round player picture cut from one of our slab photos (faces.py); initials where we have no checked face */
const face=name=>HEADS[name]?`<img class="face" src="heads/${HEADS[name][0]}.webp" alt="" loading="lazy" width="48" height="48">`
  :FACES[name]?`<img class="face" src="faces/${FACES[name]}.webp" alt="" loading="lazy" width="48" height="48">`
  :`<span class="face" aria-hidden="true">${esc(name.split(/\s+/).map(w=>w[0]).filter((c,i,a)=>!i||i===a.length-1).join(""))}</span>`;
let D=[],SETS=[],P=[],view=[],shown=0,cur=-1,favs=new Set(),owned=new Set(),cols=3;
try{favs=new Set(JSON.parse(localStorage.getItem("topBinsSaved")||"[]"));owned=new Set(JSON.parse(localStorage.getItem("topBinsOwned")||"[]"));cols=Math.min(4,Math.max(1,+localStorage.getItem("topBinsCols")||3))}catch(e){}
const F={w:[],g:new Set(),y:"",m:new Set(),k:new Set(),t:"",ta:"",s:-1,p:-1,fav:false,own:false,q:"",sg:new Set(),r:new Set(),lb:new Set(),l:new Set(),pp:new Set(),nt:false,sale:false,sold:false,nw:false};
/* rare-card filters, read from the version text on ACE's cert page, e.g. "Gold /50 · Pristine Autograph" */
const RARE=[["auto","Autograph",t=>/\bauto|signature/i.test(t)],["relic","Relic or patch",t=>/relic|memorabilia|patch|jersey|swatch/i.test(t)],
  ["num","Numbered",t=>/\/\d+/.test(t)],["low","/25 or rarer",t=>{const m=/(\d*)\/(\d+)/.exec(t);return !!m&&+m[2]<=25}],
  ["one","1 of 1",t=>/(^|\D)1\/1(\D|$)/.test(t)],["gold","Gold",t=>/^[^·]*\bgold\b/i.test(t)]];
/* the print run from ACE's version text ("Gold /10", "1/1"): lower is rarer; unnumbered sorts last */
const printRun=x=>{const m=x&&/(\d*)\/(\d+)/.exec(x[1]);return m&&+m[2]?+m[2]:1e9};
const runTag=(it,sel)=>$(sel).value==="low"&&it.pr<1e9?`<span class="run">${it.pr===1?"1 of 1":"Out of "+it.pr}</span>`:"";
const rareFlags=x=>new Set(x?RARE.filter(f=>f[2](x[1])).map(f=>f[0]):[]);
const fold=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/['’.]/g,"");

function pic(it){
  if(!it.ph)return `<span class="none">${SHIRT}No photo yet</span>`;
  if(SHEETS){const n=it.si%25;return `<span class="sh" role="img" aria-label="${esc(it.n)} slab" data-bg="s/${Math.floor(it.si/25)}.webp" style="background-size:500% 500%;background-position:${n%5*25}% ${Math.floor(n/5)*25}%"></span>`}
  return `<img src="${ACE}${it.c}/${it.c}_front.webp" alt="${esc(it.n)} slab" loading="lazy" decoding="async" width="400" height="670" onerror="slabFallback(this,${it.c})">`}
/* if ACE's photo will not load, older slabs still have our small copy in thumbs/ */
window.slabFallback=(img,c)=>{img.onerror=()=>{img.onerror=null;img.alt="Photo not loading"};img.src=`thumbs/${c}.webp`};
/* sheets load only when a slab is near the screen */
const bgIO=new IntersectionObserver(es=>{for(const e of es)if(e.isIntersecting){e.target.style.backgroundImage=`url(${e.target.dataset.bg})`;bgIO.unobserve(e.target)}},{rootMargin:"500px"});
const watchBg=r=>r.querySelectorAll("[data-bg]").forEach(x=>bgIO.observe(x));
/* a name too long for a narrow slab gets smaller lettering rather than being broken mid-word */
const fitIO=new IntersectionObserver(es=>{const near=es.filter(e=>e.isIntersecting).map(e=>e.target);
  near.forEach(el=>fitIO.unobserve(el));
  for(let pass=0;pass<2;pass++){const sizes=near.map(el=>el.scrollWidth>el.clientWidth+1?Math.max(9,Math.floor(parseFloat(getComputedStyle(el).fontSize)*el.clientWidth/el.scrollWidth)):0);
    near.forEach((el,i)=>{if(sizes[i])el.style.setProperty("font-size",sizes[i]+"px","important")})}},{rootMargin:"600px"});
const fitNames=r=>r.querySelectorAll(".slab .nm").forEach(el=>{el.style.removeProperty("font-size");fitIO.unobserve(el);fitIO.observe(el)});

/* label on gallery slabs with a live listing: the lowest asking price, or the current bid if only auctions */
/* a bundle's price is for more than one card, so it is never shown as one slab's price. Spotted from the title:
   bundle wording, or "&" plus the name of a player who is not on this slab. */
const BUNDLE=/bundle|\bjob ?lot\b|\blot of\b|\bx ?[2-9]\b|\b[2-9] ?x ?(cards?|slabs?)\b|\b(two|three|[2-9]) (cards|slabs)\b|graded set|\bslabs\b|\bpair of\b/i;
function isBundle(it,title){if(BUNDLE.test(title))return true;
  if(!/&| and /i.test(title)||it.n.includes("&"))return false;const t=fold(title),me=fold(it.n);
  return P.some(n=>{const f=fold(n);return f.includes(" ")&&!me.includes(f)&&!f.includes(me)&&t.includes(f)})}
const saleTag=it=>{const all=(SALE.get(it.c)||[]).filter(l=>!l.n);if(!all.length)return "";const now=all.filter(l=>!l.a||l.b),ask=l=>l.a?l.b:l.p;
  return now.length?`<span class="fs">Buy now ${gbp(Math.min(...now.map(ask)))}</span>`:`<span class="fs bid">Auction ${gbp(Math.min(...all.map(l=>l.p)))}</span>`};
const when=t=>new Date(t*1000).toLocaleString("en-GB",{day:"numeric",month:"short",hour:"numeric",minute:"2-digit"});
/* "b" is the Buy It Now price on an auction that has one, "e" the auction's end time */
/* Lucas's eBay partner tags: for live eBay UK listings only, never searches, sold items or other sites */
const EPN="mkcid=1&mkrid=710-53481-19255-0&siteid=3&campid=5339294813&toolid=80005&mkevt=1";
const ebayURL=l=>`https://www.ebay.co.uk/itm/${encodeURIComponent(l.id)}${l.u?"":"?"+EPN}`;   /* no partner tag once a listing is no longer confirmed live */
const EPNOTE="As an eBay Partner, I may be compensated if you make a purchase.";
/* for a slab with no live listing: the lowest price it was last seen listed at. No link, so no eBay tag. */
function lastListed(it){const h=LAST[it.c],ask=h&&h[1].filter(x=>!isBundle(it,x[1])).map(x=>x[0]);if(!ask||!ask.length)return "";
  return `Last seen listed at ${gbp(Math.min(...ask))} on ${new Date(h[0]*1000).toLocaleDateString("en-GB",{day:"numeric",month:"short",year:"numeric"})}<small class="epn">An asking price, not a sale.</small>`}
/* the newest sale of this slab on its own (bundle prices are for several cards) */
const lastSold=it=>(SOLD.get(it.c)||[]).filter(s=>!s.n).sort((a,b)=>b.d.localeCompare(a.d))[0];
const soonEnd=l=>l.a&&l.e&&l.e*1000>Date.now()&&l.e*1000-Date.now()<864e5;
/* listlog.json, written by for_sale.py: {cert: [[time, "l" listed | "p" price changed | "e" no longer found, price, old price]]} */
function histRows(it){const h=HIST[it.c];if(!h||!h.length)return "";
  const d=t=>new Date(t*1000).toLocaleDateString("en-GB",{day:"numeric",month:"short"});
  return `<dt>Listing history</dt><dd><details><summary>${h.length} update${h.length>1?"s":""}</summary>${[...h].reverse().map(([t,k,p,o])=>`<small class="epn">${d(t)}: ${k==="p"?`price changed from ${gbp(o)} to ${gbp(p)}`:k==="e"?`${gbp(p)} listing no longer found`:`seen listed at ${gbp(p)}`}</small>`).join("")}<small class="epn">Asking prices, or the bid for an auction, from our checks. A listing that has gone has not necessarily sold.</small></details></dd>`}
const seenNote=l=>l.u?" (seen earlier, may have sold)":"";
/* recorded eBay UK sales. Plain links: no partner tag on sold listings. */
const soldURL=s=>s.u||`https://www.ebay.co.uk/itm/${encodeURIComponent(s.id)}`;
const day=d=>new Date(d+"T12:00:00Z").toLocaleDateString("en-GB",{day:"numeric",month:"short",year:"numeric"});
const soldHow=s=>s.ty==="buyer"?"Accepted offer, reported by the buyer. Includes buyer protection, not postage":s.ty==="auction"?"Auction":s.ty==="offer"?"Best Offer listing, may have gone for less":s.ty==="paid"?"Best Offer accepted":"Buy It Now";
function soldRows(it){const a=SOLD.get(it.c);return a?`<dt>Sold</dt><dd>${a.map(s=>`${s.n?"Bundle of cards: ":""}${gbp(s.p)} on ${day(s.d)}<small class="epn">${soldHow(s)}. <a href="${esc(soldURL(s))}" target="_blank" rel="noopener noreferrer">View sold listing</a></small>`).join("")}</dd>`:""}
function soldTab(){
  soldStale=$("#v-sales").hidden;if(soldStale)return;
  const w=fold($("#soldq").value).split(/\s+/).filter(Boolean),all=[];
  for(const it of D)for(const s of SOLD.get(it.c)||[])all.push([it,s]);
  const by={new:(a,b)=>b[1].d.localeCompare(a[1].d)||b[0].c-a[0].c,hi:(a,b)=>b[1].p-a[1].p,lo:(a,b)=>a[1].p-b[1].p};
  const g=$("#soldg").value,ty=$("#soldty").value,lot=$("#soldn").value,win=+$("#soldwin").value,from=win?new Date(Date.now()-win*864e5).toISOString().slice(0,10):"";
  const grades=[...new Set(all.map(([it])=>it.g))].sort((a,b)=>gnum(b)-gnum(a));
  $("#soldg").innerHTML='<option value="">Any grade</option>'+grades.map(v=>`<option value="${esc(v)}"${v===g?" selected":""}>${esc(gl(v))}</option>`).join("");
  const kind=s=>s.ty==="auction"?"auction":s.ty?"offer":"now";
  const rows=all.filter(([it,s])=>w.every(t=>it.h.includes(t))&&(!g||it.g===g)&&(!ty||kind(s)===ty)&&(!lot||(lot==="lot")===!!s.n)&&s.d>=from).sort(by[$("#soldsort").value]);
  $("#soldcount").textContent=all.length?(rows.length===all.length?fmt(all.length)+" sales":fmt(rows.length)+" of "+fmt(all.length)+" sales"):"";
  $("#xgrid").innerHTML=rows.map(([it,s])=>`<div class="slab"${ball(it.c)}><button class="open" data-s="${it.c}"><span class="pic">${pic(it)}</span><span class="price">${gbp(s.p)}<small>sold ${day(s.d)}</small>${s.n?"<small>for the whole bundle</small>":""}<small>${soldHow(s)}</small></span><span class="nm">${esc(it.n)}</span><span class="st">ACE ${it.g==="A"?"Authentic":it.g} · ${esc(it.set[0])}</span></button><a class="buy" href="${esc(soldURL(s))}" target="_blank" rel="noopener noreferrer">View sale</a></div>`).join("")||`<p>${all.length?"No sales match.":"No sales recorded yet."}</p>`;
  $("#xgrid").className="cols"+cols;watchBg($("#xgrid"));fitNames($("#xgrid"));
  $("#soldwhen").textContent=SOLDAT?`Checked ${new Date(SOLDAT*1000).toLocaleDateString("en-GB",{day:"numeric",month:"short"})}.`:""}
$("#soldq").addEventListener("input",soldTab);["#soldsort","#soldg","#soldty","#soldwin","#soldn"].forEach(x=>$(x).addEventListener("change",soldTab));
const saleText=l=>(l.n?"Bundle of cards: ":"")+(l.a?`${gbp(l.p)} current bid${l.b?`, or ${gbp(l.b)} Buy It Now`:""}${l.e?`, ends ${when(l.e)}`:""}`:`${gbp(l.p)} Buy It Now`);
/* Sticker album's ball: a spot along the top half of the card's edge, random-looking but the same every visit.
   It hangs at most 3px over the sides, so balls on neighbouring cards never touch, and stays clear of the label. */
const ball=c=>{const h=Math.imul(c,2654435761)>>>0,z=h>>>30,t=(h>>>8&1023)/1023;
  const[x,y]=z<2?[`calc(${t.toFixed(3)} * (100% - 12px) - 3px)`,"-10px"]:[z===2?"-3px":"calc(100% - 15px)",`${(4+t*36).toFixed(1)}%`];
  return ` style="--bx:${x};--by:${y}"`};
const OWNTAG='<span class="own">✓ Owned</span>';
/* "since your last visit": the visit time is fixed for the life of the tab, so a refresh doesn't clear the badges */
let SINCE=0,NEWEST=0,cmp=[],notes={},list=false,curIt=null;
try{const now=Math.floor(Date.now()/1000);let v=sessionStorage.getItem("topBinsSince");
  if(v===null){v=localStorage.getItem("topBinsVisit")||"0";sessionStorage.setItem("topBinsSince",v);localStorage.setItem("topBinsVisit",now)}SINCE=+v;
  notes=JSON.parse(localStorage.getItem("topBinsNotes")||"{}");list=localStorage.getItem("topBinsList")==="1"}catch(e){}
const forYou=it=>SINCE>0&&it.ad>SINCE;
const newTag=it=>forYou(it)?'<span class="new">New for you</span>':it.ad>NEWEST-3*3600?'<span class="new">New</span>':"";
const tile=it=>`<div class="slab"${ball(it.c)}><button class="open" data-c="${it.c}"><span class="pic">${pic(it)}${saleTag(it)}${newTag(it)}${owned.has(it.c)?OWNTAG:""}</span><span class="g${it.g==="10"?" ten":""}">${it.g}<small>${it.g==="A"?"Authentic":esc(gname(it.g))}</small></span>${runTag(it,"#sort")}<span class="nm">${esc(it.n)}</span><span class="st">${esc(it.set[0])}${it.no?" · "+esc(it.no):""}</span><span class="st xt">${it.x&&it.x[1]?esc(it.x[1])+" · ":""}#${it.c}</span></button><button class="hb${favs.has(it.c)?" on":""}" data-fav="${it.c}" aria-label="Save ${esc(it.n)}" aria-pressed="${favs.has(it.c)}">${favs.has(it.c)?"♥":"♡"}</button><button class="cb" data-cmp="${it.c}" aria-label="Compare ${esc(it.n)}" aria-pressed="${cmp.includes(it.c)}">${cmp.includes(it.c)?"✓":"+"}</button></div>`;

function pass(it,skip){
  return (skip==="g"||!F.g.size||F.g.has(it.g))&&(skip==="y"||!F.y||it.set[1]===F.y||(F.y==="none"&&!it.set[1]))&&(skip==="m"||!F.m.size||F.m.has(it.set[2]))
    &&(skip==="k"||!F.k.size||F.k.has(it.set[3]))&&(skip==="t"||!F.t||it.cl.includes(F.t)||F.ta===F.t&&it.p.some(p=>squad(F.t).has(p)))&&(skip==="s"||F.s<0||it.s===F.s)&&(F.p<0||it.p.includes(F.p))&&(!F.fav||favs.has(it.c))&&(!F.own||owned.has(it.c))&&(skip==="lb"||!F.lb.size||F.lb.has(lbOf(it)))&&(!F.nw||forYou(it))&&(!F.nt||!!notes[it.c])&&(skip==="l"||!F.l.size||F.l.has(it.l))&&[...F.pp].every(k=>it.pf.has(k))&&(skip==="mk"||(!F.sale||SALE.has(it.c))&&(!F.sold||SOLD.has(it.c)))&&[...F.sg].every(k=>it.sf.has(k))&&[...F.r].every(k=>it.rf.has(k))&&F.w.every(w=>it.h.includes(w))}
/* subgrade and rare-card filters. Both only know slabs whose cert details are in data.json. */
const SGF=[["all10","All four 10s",s=>s.every(v=>+v===10)],["all9","All 9 or higher",s=>s.every(v=>+v>=9)],
  ...["Surface","Centering","Edges","Corners"].map((n,k)=>["p"+k,n+" 10",s=>+s[k]===10])];
const sgFlags=x=>new Set(x&&x[0].length===4?SGF.filter(f=>f[2](x[0])).map(f=>f[0]):[]);
/* ACE's population at the time we read the cert page: x[2] at this grade, x[3] higher */
const POP=[["top","None graded higher",x=>+x[2]>0&&+x[3]===0],["solo","Only one at this grade or above",x=>+x[2]===1&&+x[3]===0]];
const popFlags=x=>new Set(x&&x[2]?POP.filter(f=>f[2](x)).map(f=>f[0]):[]);
const sgSum=it=>it.x&&it.x[0].length===4?it.x[0].reduce((a,v)=>a+ +v,0):0;
/* shareable club pages: #club-<slug>, with club/<slug>/ (written by clubpages.py) for link previews */
const slug=s=>fold(s).replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"");
let onClub="";
/* careers.json: the clubs each player has played for (careers_build.py) */
let CAREERS={};
fetch("careers.json").then(r=>r.json()).then(j=>{CAREERS=j;squads.clear();if(D.length&&F.t)apply()}).catch(()=>{});
/* past and present: everyone who has a card of their own for this club. F.ta names the club it is on for, so picking another switches it off */
const squads=new Map;
function squad(c){let a=squads.get(c);if(!a){a=new Set;P.forEach((n,i)=>{if(CAREERS[n]&&CAREERS[n].includes(c))a.add(i)});
  /* where the career is not known, go by the clubs on the player's own cards */
  for(const it of D)if(it.p.length===1&&it.cl.includes(c)&&!CAREERS[P[it.p[0]]])a.add(it.p[0]);squads.set(c,a)}return a}
function clubHead(){const h=$("#clubhead"),all=F.t?D.filter(i=>i.cl.includes(F.t)):[];
  /* once the person moves off the club a link opened, drop it from the address */
  if(onClub&&onClub!==slug(F.t)){onClub="";if(location.hash.startsWith("#club-"))history.replaceState(history.state,"",location.pathname)}
  h.hidden=!all.length;if(!all.length)return;
  const sq=squad(F.t),wide=D.filter(i=>i.cl.includes(F.t)||i.p.some(p=>sq.has(p))),on=F.ta===F.t,now=on?wide:all;
  h.innerHTML=`<div><h2>${esc(F.t)}</h2><p>${fmt(now.length)} slabs, ${fmt(now.filter(i=>i.g==="10").length)} at ACE 10</p></div><button type="button" data-shareclub>Share page</button>${wide.length>all.length?`<div class="ta" role="group" aria-label="Which cards"><button type="button" data-ta="" aria-pressed="${!on}">Club cards (${fmt(all.length)})</button><button type="button" data-ta="1" aria-pressed="${on}">Past &amp; present players (${fmt(wide.length)})</button></div>${on?`<p class="tanote">Every card of anyone who has played for ${esc(F.t)}, at any club or country. Career data from Wikipedia and Wikidata, so a few players may be missed.</p>`:""}`:""}`}
async function shareClub(btn){const n=F.t,s=slug(n),base=location.origin+location.pathname.replace(/index\.html$/,""),
  url=D.filter(i=>i.cl.includes(n)).length>=10?base+"club/"+s+"/":base+"#club-"+s;
  try{if(navigator.share)await navigator.share({title:n+" slabs, Top Bins Slabs",url});else{await navigator.clipboard.writeText(url);btn.textContent="Link copied"}}
  catch(e){if(e.name!=="AbortError")prompt("Copy this link",url)}}
/* one-tap picks: each replaces the current filters with one set; tap again to clear */
const PICKS=[["Perfect 10s",()=>F.sg.add("all10"),()=>F.sg.has("all10")],["Gem Mint 10s",()=>F.g.add("10"),()=>F.g.has("10")],
  ["Autographs",()=>F.r.add("auto"),()=>F.r.has("auto")],["1 of 1s",()=>F.r.add("one"),()=>F.r.has("one")],["/25 or rarer",()=>F.r.add("low"),()=>F.r.has("low")],
  ["Relics",()=>F.r.add("relic"),()=>F.r.has("relic")],["Top of the pop",()=>F.pp.add("top"),()=>F.pp.has("top")],["World Cup",()=>F.k.add("World Cup"),()=>F.k.has("World Cup")],
  ["New since your last visit",()=>F.nw=true,()=>F.nw,()=>F.nw||D.some(forYou)]];
const nFilters=()=>F.l.size+F.pp.size+F.nt+F.g.size+F.sg.size+F.r.size+F.lb.size+F.m.size+F.k.size+!!F.y+!!F.t+(F.s>=0)+(F.p>=0)+F.fav+F.own+F.sale+F.sold+F.nw+!!F.q.trim();
const pickOn=i=>nFilters()===1&&PICKS[i][2]();
function paintPicks(){$("#picks").innerHTML=`<button type="button" class="mkimg" data-grid${view.length?"":" disabled"}>Make image</button><button type="button" class="prand" data-rand${view.length?"":" disabled"}>Random</button>`+(SALE.size||F.sale?`<button type="button" data-mk="sale" aria-pressed="${F.sale}">For sale</button>`:"")+(owned.size||F.own?`<button type="button" data-owned aria-pressed="${F.own}">✓ Owned (${owned.size})</button><button type="button" data-cab>🏆 My cabinet</button>`:"")+(nFilters()||$("#sort").value!=="add"?'<button type="button" data-viewlink>Copy link to this view</button>':"")+(F.p>=0?`<button type="button" data-tl="${esc(slug(P[F.p]))}">📅 Career timeline</button>`:"")+PICKS.map((k,i)=>k[3]&&!k[3]()?"":`<button type="button" data-pick="${i}" aria-pressed="${pickOn(i)}">${k[0]}</button>`).join("")}
/* up to nine of what is on screen, named after the filters in use */
function gridImage(){const items=view.filter(i=>i.ph).slice(0,60),labels=[...document.querySelectorAll("#act [data-off]")].map(b=>b.textContent.replace(" ✕",""));
  if(items.length)shareImage.grid(items,labels.join(" · ")||(F.q.trim()?`“${F.q.trim()}”`:["add","new"].includes($("#sort").value)?"Latest slabs":"Football slabs"))}
const yr=it=>parseInt(it.set[1])||0;
const soldDay=it=>(lastSold(it)||{d:""}).d;
const popAt=it=>it.x&&+it.x[2]||1e9;
const SORT={low:(a,b)=>a.pr-b.pr||gnum(b.g)-gnum(a.g)||b.c-a.c,add:(a,b)=>b.ad-a.ad||b.c-a.c,new:(a,b)=>b.c-a.c,old:(a,b)=>a.c-b.c,gh:(a,b)=>gnum(b.g)-gnum(a.g)||b.c-a.c,gl:(a,b)=>(gnum(a.g)||99)-(gnum(b.g)||99)||b.c-a.c,
  yn:(a,b)=>yr(b)-yr(a)||b.c-a.c,yo:(a,b)=>(yr(a)||9999)-(yr(b)||9999)||b.c-a.c,name:(a,b)=>a.n.localeCompare(b.n)||b.c-a.c,
  pop:(a,b)=>popAt(a)-popAt(b)||gnum(b.g)-gnum(a.g)||b.c-a.c,
  sold:(a,b)=>soldDay(b).localeCompare(soldDay(a))||b.c-a.c,
  sub:(a,b)=>sgSum(b)-sgSum(a)||gnum(b.g)-gnum(a.g)||b.c-a.c};
function apply(){
  F.w=fold(F.q).split(/\s+/).filter(Boolean);
  view=D.filter(it=>pass(it)).sort(SORT[$("#sort").value]);shown=0;$("#grid").innerHTML="";more();
  $("#count").classList.toggle("all",view.length===D.length);
  $("#count").textContent=view.length===D.length?fmt(D.length)+" slabs":fmt(view.length)+" of "+fmt(D.length)+" slabs";
  $("#empty").hidden=view.length>0;
  /* searched a cert number we don't have: offer to submit that number */
  const miss=!view.length&&(/^\s*#?\s*(\d{6,7})\s*$/.exec(F.q||"")||[])[1],offer=miss&&!D.some(x=>x.c===+miss);
  $("#empty b").textContent=offer?`We don’t have #${miss} yet.`:"No slabs match.";
  $("#empty p").textContent=offer?"If it’s an ACE football card, send it and we’ll check it.":"Try fewer filters or a shorter search.";
  const sb=$("#esub");sb.hidden=!offer;sb.textContent=`Submit #${miss}`;sb.dataset.cert=miss||"";
  const a=[];
  if(F.p>=0)a.push(["p",P[F.p]]);if(F.s>=0)a.push(["s",SETS[F.s][0]]);
  F.sg.forEach(k=>a.push(["sg:"+k,SGF.find(f=>f[0]===k)[1]]));
  F.r.forEach(k=>a.push(["r:"+k,RARE.find(f=>f[0]===k)[1]]));
  F.pp.forEach(k=>a.push(["pp:"+k,POP.find(f=>f[0]===k)[1]]));F.l.forEach(k=>a.push(["l:"+k,k]));if(F.nt)a.push(["nt","Has my note"]);
  F.g.forEach(g=>a.push(["g:"+g,"ACE "+g]));F.lb.forEach(k=>a.push(["lb:"+k,"Label: "+lbName(k)]));F.k.forEach(k=>a.push(["k:"+k,k||"Other"]));F.m.forEach(k=>a.push(["m:"+k,k]));
  if(F.nw)a.push(["nw","New since your last visit"]);if(F.sale)a.push(["sale","For sale"]);if(F.sold)a.push(["sold","Sold before"]);if(F.own)a.push(["own","Owned"]);if(F.t)a.push(["t",F.ta===F.t?F.t+" players":F.t]);if(F.y)a.push(["y",F.y==="none"?"No season":F.y]);
  $("#act").innerHTML=a.map(([k,l])=>`<button type="button" data-off="${esc(k)}">${esc(l)} ✕</button>`).join("")+(a.length>1?'<button type="button" data-clear>Clear all</button>':"");
  $("#fbtn").textContent="Filters"+(a.length?" ("+a.length+")":"");
  $("#fav").setAttribute("aria-pressed",F.fav);$("#fav").textContent=favs.size?"♥ "+favs.size:"♡";
  clubHead();paintPicks();filters()}
function more(){
  if(shown>=view.length)return;
  const t=document.createElement("template");t.innerHTML=view.slice(shown,shown+48).map(tile).join("");shown+=48;watchBg(t.content);const added=[...t.content.children];$("#grid").append(t.content);added.forEach(fitNames)}
const cnt=(skip,f)=>{const m=new Map;for(const it of D)if(pass(it,skip))for(const k of[f(it)].flat())m.set(k,(m.get(k)||0)+1);return m};
function filters(){
  /* on a phone they sit in a drawer: nothing to build until it is opened */
  if(phone.matches&&!$("#filters").classList.contains("on"))return;
  const chips=(key,f,keys,lab)=>{const m=cnt(key,f);return `<div class="chips">${keys.filter(k=>m.get(k)||F[key].has(k)).map(k=>`<button type="button" class="chip" data-t="${key}" data-k="${esc(k)}" aria-pressed="${F[key].has(k)}">${esc(lab(k))}<i>${fmt(m.get(k)||0)}</i></button>`).join("")}</div>`};
  const uniq=f=>[...new Set(D.map(f))];
  const drop=(id,key,f,lab,sort)=>{const m=cnt(key,f);const ks=[...m.keys()].filter(Boolean).sort(sort||((a,b)=>m.get(b)-m.get(a)));return `<select id="${id}" aria-label="${lab}"><option value="">${lab}</option>${ks.map(k=>`<option value="${esc(k)}"${F[key]===k?" selected":""}>${esc(k)} (${fmt(m.get(k))})</option>`).join("")}${key==="y"&&m.get("")?`<option value="none"${F.y==="none"?" selected":""}>No season given (${m.get("")})</option>`:""}</select>`};
  const some=(key,list,flags)=>{const m=cnt("",i=>[...i[flags]]);return `<div class="chips">${list.filter(f=>m.get(f[0])||F[key].has(f[0])).map(f=>`<button type="button" class="chip" data-t="${key}" data-k="${f[0]}" aria-pressed="${F[key].has(f[0])}">${f[1]}<i>${fmt(m.get(f[0])||0)}</i></button>`).join("")||'<span class="hint">None in this selection.</span>'}</div>`};
  const known=D.filter(i=>i.x).length,partial=known<D.length?`<p class="hint">Covers the ${fmt(known)} of ${fmt(D.length)} slabs whose ACE details are in so far.</p>`:"";
  const top=$("#filters").scrollTop;
  const setDrop=()=>{const m=cnt("s",i=>i.s);if(F.s>=0&&!m.has(F.s))m.set(F.s,0);return `<select id="fs" aria-label="Set"><option value="">Any set</option>${[...m.keys()].sort((a,b)=>SETS[a][0].localeCompare(SETS[b][0])).map(k=>`<option value="${k}"${F.s===k?" selected":""}>${esc(SETS[k][0])} (${fmt(m.get(k))})</option>`).join("")}</select>`};
  const mineChips=()=>{const c=[["fav","♥ Saved",favs.size],["own","✓ Owned",owned.size],["nt","Has my note",Object.keys(notes).length]].filter(([k,,n])=>n||F[k]).map(([k,l,n])=>`<button type="button" class="chip" data-mk="${k}" aria-pressed="${F[k]}">${l}<i>${fmt(n)}</i></button>`).join("");
    return c?`<section><h3>Mine</h3><div class="chips">${c}</div></section>`:""};
  const market=()=>{const m=cnt("mk",i=>[SALE.has(i.c)&&"sale",SOLD.has(i.c)&&"sold"]);
    const c=[["sale","For sale"],["sold","Sold before"]].filter(([k])=>m.get(k)||F[k]).map(([k,l])=>`<button type="button" class="chip" data-mk="${k}" aria-pressed="${F[k]}">${l}<i>${fmt(m.get(k)||0)}</i></button>`).join("");
    return c?`<section><h3>eBay</h3><div class="chips">${c}</div></section>`:""};
  $("#filters").innerHTML=`${$("#act").innerHTML?'<button type="button" class="fclear" data-clear>Clear all filters</button>':""}<section><h3>Grade</h3>${chips("g",i=>i.g,uniq(i=>i.g).sort((a,b)=>gnum(b)-gnum(a)),k=>k==="A"?"Authentic":"ACE "+k)}</section>
  ${market()}<section><h3>Rare cards</h3>${some("r",RARE,"rf")}${partial}</section>
  <section><h3>ACE population</h3>${some("pp",POP,"pf")}<p class="hint">As ACE showed it when we read each cert, so it may have changed.</p></section>
  <section><h3>Subgrades</h3>${some("sg",SGF,"sf")}${partial}</section>
  <section><h3>ACE label type</h3>${chips("lb",lbOf,uniq(lbOf).sort((a,b)=>(a==="?")-(b==="?")||a.localeCompare(b)),lbName)}</section>
  <section><h3>Competition</h3>${chips("k",i=>i.set[3],[...cnt("",i=>i.set[3])].sort((a,b)=>!a[0]-!b[0]||b[1]-a[1]).map(x=>x[0]),k=>k||"Other")}</section>
  <section><h3>Card maker</h3>${chips("m",i=>i.set[2],["Topps","Panini","Futera","Leaf","Upper Deck","Other"],k=>k)}</section>
  <section><h3>Season</h3>${drop("fy","y",i=>i.set[1],"Any season",(a,b)=>b.localeCompare(a))}</section>
  <section><h3>Set</h3>${setDrop()}</section>
  <section><h3>Language</h3>${chips("l",i=>i.l,[...cnt("",i=>i.l)].sort((a,b)=>b[1]-a[1]).map(x=>x[0]),k=>k)}</section>
  ${mineChips()}<section><h3>Club or country</h3>${drop("ft","t",i=>i.cl,"Any club",(a,b)=>a.localeCompare(b))}</section>
  <button type="button" class="fdone">Show ${fmt(view.length)} slabs</button>`;$("#filters").scrollTop=top}
function reset(){F.l.clear();F.pp.clear();F.nt=false;F.g.clear();F.sg.clear();F.r.clear();F.m.clear();F.k.clear();F.lb.clear();F.y=F.t=F.ta="";F.s=F.p=-1;F.fav=F.own=F.sale=F.sold=F.nw=false;F.q=$("#q").value=""}

/* the label on the slab, as ACE records it */
const LB={Ace:"ACE label","?":"Not known"},lbName=k=>LB[k]||k,lbOf=it=>it.x&&it.x[4]||"?";
const PARTS=["Surface","Centering","Edges","Corners"];
const subs=it=>it.x&&it.x[0].length?`<div class="subs">${it.x[0].map((v,k)=>`<div${v==="10"?' class="ten"':""}><b>${esc(v)}</b>${PARTS[k]}</div>`).join("")}</div>`
  :`<p class="note nosub">${it.x?"ACE’s cert page shows no subgrades for this slab.":`Subgrades: not added here yet. They are on the <a href="https://acegrading.com/cert/${it.c}" target="_blank" rel="noopener noreferrer">ACE cert page</a>.`}</p>`;
history.scrollRestoration="manual";
/* phones: keep only search, Filters and saved in the sticky bar; sort and size sit above it */
const phone=matchMedia("(max-width:860px)");
function place(){const t=$("#tools"),bar=$(".bar .wrap");
  if(phone.matches)t.prepend($("#sort"),$("#size"));else{bar.insertBefore($("#sort"),$("#fbtn"));bar.insertBefore($("#size"),$("#fav"))}}
phone.addEventListener("change",()=>{place();if(D.length)filters()});place();
/* easter eggs: little notes on particular slabs, only seen when the slab is opened */
const EGGS={1659564:"The first football card the creator of this site ever owned."};
const thumbs=(title,note,rows)=>rows.length?`<div class="more-slabs"><h4>${title}</h4>${note?`<p class="note">${note}</p>`:""}<div class="strip">${rows.map(x=>`<button type="button" data-peek="${x.c}"><span class="pic">${pic(x)}</span><b>${x.g==="A"?"Auth":x.g}</b><small>${esc(title[0]==="O"?(x.x&&x.x[1]||"#"+x.c):x.n)}</small></button>`).join("")}</div></div>`:"";
/* cert numbers either side of this one with hardly a gap were probably sent to ACE together */
function sameSubmission(it){const by=new Map(D.map(x=>[x.c,x])),out=[];
  for(const step of[-1,1]){let gap=0;for(let c=it.c+step;gap<3&&out.length<(step<0?6:12);c+=step){const x=by.get(c);if(x){out.push(x);gap=0}else gap++}}
  return out.sort((a,b)=>a.c-b.c)}
function peek(c){const i=view.findIndex(x=>x.c===c);if(i>=0)detail(i);else detail(-1,D.find(x=>x.c===c))}
function detail(i,off){
  const it=off||(typeof i==="number"&&i>=0?view[i]:null);if(!it)return;cur=off?-1:i;curIt=it;
  const S=it.set,same=D.filter(x=>x.s===it.s&&it.no&&x.no===it.no&&x.p.join()===it.p.join());
  const by={};same.forEach(x=>by[x.g]=(by[x.g]||0)+1);
  const q=encodeURIComponent([it.n.replace(/[\/&]/g," "),S[0],it.no,"ACE",it.g==="A"?"":it.g].filter(Boolean).join(" ").replace(/\s+/g," "));
  const d=$("#lb");
  d.innerHTML=`<div class="ctl"><button data-go="-1" aria-label="Previous slab"${i>0?"":" disabled"}>‹</button><button data-go="1" aria-label="Next slab"${i>=0&&i<view.length-1?"":" disabled"}>›</button><span>${i<0?"":fmt(i+1)+" of "+fmt(view.length)}</span><button data-x>Close</button></div>
  <div class="lb"><div class="pic">${pic(it).replace('loading="lazy"',"")}</div><div>
  <div class="g${it.g==="10"?" ten":""}">${it.g}<small>${esc(gname(it.g))}</small></div><h2 class="who">${it.p.length===1?face(P[it.p[0]]):""}${esc(it.n)}</h2>${it.x&&it.x[1]?`<p class="ver">${esc(it.x[1])}</p>`:""}${EGGS[it.c]?`<p class="egg">🥚 ${EGGS[it.c]}</p>`:""}${it.c===189812?'<p class="egg">The earliest ACE football cert we have found. There may be earlier ones.</p>':""}
  ${subs(it)}<dl><dt>Set</dt><dd><button class="lnk" data-set="${it.s}">${esc(S[0])}</button></dd>${it.no?`<dt>Card no.</dt><dd>${esc(it.no)}</dd>`:""}${S[1]?`<dt>Season</dt><dd>${esc(S[1])}</dd>`:""}${it.cl.length?`<dt>${it.src===1?"Set club":"Likely club"}</dt><dd>${it.cl.map(c=>`<button class="lnk" data-club="${esc(c)}">${esc(c)}</button>`).join(", ")}</dd>`:""}<dt>Language</dt><dd>${esc(it.l)}</dd><dt>Cert</dt><dd>${it.c}</dd>${lbOf(it)!=="?"?`<dt>Label</dt><dd>${esc(lbName(lbOf(it)))}</dd>`:""}${it.x&&it.x[2]?`<dt>ACE pop</dt><dd>${it.x[2]} at this grade, ${it.x[3]} higher (Dec 2026)</dd>`:""}
  <dt>${it.p.length>1?"Players":"More from"}</dt><dd>${it.p.map(p=>`<button class="lnk" data-p="${p}">${esc(P[p])}</button>`).join(", ")}</dd><dt>Price</dt><dd>${(SALE.get(it.c)||[]).map(l=>`<a href="${esc(ebayURL(l))}" target="_blank" rel="sponsored noopener noreferrer">${saleText(l)} on eBay${seenNote(l)}</a>`).join("<br>")+(SALE.has(it.c)?`<small class="epn">${EPNOTE}</small>`:"")||lastListed(it)||"Not listed that we know of"}</dd>${soldRows(it)}${histRows(it)}</dl>
  <div class="acts"><a class="main" href="https://acegrading.com/cert/${it.c}" target="_blank" rel="noopener noreferrer">ACE cert page</a><a href="https://www.ebay.co.uk/sch/i.html?_nkw=${q}" target="_blank" rel="noopener noreferrer">For sale on eBay UK</a><a href="https://www.ebay.co.uk/sch/i.html?_nkw=${q}&LH_Sold=1&LH_Complete=1" target="_blank" rel="noopener noreferrer">Sold on eBay UK</a><button data-fav="${it.c}">${favs.has(it.c)?"♥ Saved":"♡ Save"}</button><button data-own="${it.c}" aria-pressed="${owned.has(it.c)}">${owned.has(it.c)?"✓ Owned":"I own this"}</button><button data-share="${it.c}">Share link</button><button data-img>Make image</button>${(()=>{const n=it.no?new Set((cards().get(cardKey(it))||[]).map(version)).size:0;return n>1?`<button data-rb="${it.c}">🌈 Rainbow (${n})</button>`:""})()}${it.no&&setMap().get(slug(S[0]))?.nos.size>=9?`<button data-bd="${esc(slug(S[0]))}">Set binder</button>`:""}${it.p.map(p=>`<button data-tl="${esc(slug(P[p]))}">📅 ${it.p.length>1?esc(P[p]):"Career"} timeline</button>`).join("")}<button data-cmp="${it.c}" aria-pressed="${cmp.includes(it.c)}">${cmp.includes(it.c)?"✓ Comparing":"+ Compare"}</button></div>
  <label class="mynote">Private note<textarea data-note="${it.c}" rows="2" maxlength="500" placeholder="Only you see this. Kept on this device.">${esc(notes[it.c]||"")}</textarea></label>
  ${thumbs("Other slabs of this card","Same set, card number and player. Parallels can differ.",same.filter(x=>x!==it).sort((a,b)=>gnum(b.g)-gnum(a.g)).slice(0,12))}${thumbs("Likely same submission","A guess from neighbouring cert numbers, not a fact.",sameSubmission(it))}
  <p class="note">Grading your own card? ACE code <button type="button" class="afcode">LUCAS5</button> gives 5% off (affiliate code, I earn a commission).</p>
  ${same.length>1?`<p class="note">Slabs we found with this name and card number: ${Object.keys(by).sort((a,b)=>gnum(b)-gnum(a)).map(g=>`${by[g]} × ${g==="A"?"Authentic":"ACE "+g}`).join(", ")}. This can mix different parallels, and it is not ACE’s population count.</p>`:""}</div></div>`;
  const ph=d.querySelector(".lb .pic");if(it.ph){ph.classList.add("can");ph.insertAdjacentHTML("beforeend",'<button type="button" class="zbtn" data-zoom aria-label="Zoom photo">⤢ Zoom</button><button type="button" class="zbtn flip" aria-pressed="false">Show back</button>');ph.onclick=()=>openZoom(it,ph.dataset.side);
    /* the back photo is linked straight from ACE too; only fetched when asked for */
    const img=ph.querySelector("img"),flip=ph.querySelector(".flip");
    if(!img)flip.remove();else flip.onclick=e=>{e.stopPropagation();
      if(ph.dataset.side){delete ph.dataset.side;img.onerror=()=>slabFallback(img,it.c);img.src=`${ACE}${it.c}/${it.c}_front.webp`;img.alt=`${it.n} slab`;flip.textContent="Show back"}
      else{ph.dataset.side="back";img.onerror=()=>{flip.click();flip.textContent="No back photo";flip.disabled=true};img.src=`${ACE}${it.c}/${it.c}_back.webp`;img.alt=`${it.n} slab, back`;flip.textContent="Show front"}
      flip.setAttribute("aria-pressed",!!ph.dataset.side)}}
  watchBg(d);d.querySelectorAll("[data-bg]").forEach(x=>x.style.backgroundImage=`url(${x.dataset.bg})`);
  if(!d.open){d.showModal();history.pushState({lb:1},"")}d.scrollTop=0}
/* the phone's Back button closes the slab or the filters instead of leaving the site */
$("#lb").addEventListener("close",()=>{if(history.state&&history.state.lb)history.back()});
addEventListener("popstate",()=>{if($("#zoom").open&&!(history.state&&history.state.z))$("#zoom").close();if($("#lb").open&&!(history.state&&history.state.lb))$("#lb").close();if(!(history.state&&history.state.f))$("#filters").classList.remove("on")});
/* full-screen photo: pinch or double-tap to zoom, drag to move */
function openZoom(it,side){
  const z=$("#zoom");if(z.open)return;
  z.innerHTML=`<img src="${ACE}${it.c}/${it.c}_${side||"front"}.webp" alt="${esc(it.n)} slab${side?", back":""}, zoomed" draggable="false"><button type="button" class="zclose">Close</button><div class="zpm"><button type="button" data-z="-1" aria-label="Zoom out">−</button><button type="button" data-z="1" aria-label="Zoom in">+</button></div>`;
  const img=z.firstChild;img.onerror=()=>{img.onerror=null;if(!side)img.src=`thumbs/${it.c}.webp`};
  let s=1,x=0,y=0,moved=false,last=0;const pts=new Map;
  const paint=()=>{const mx=(s-1)*img.clientWidth/2,my=(s-1)*img.clientHeight/2;x=Math.max(-mx,Math.min(mx,x));y=Math.max(-my,Math.min(my,y));img.style.transform=`translate(${x}px,${y}px) scale(${s})`};
  /* zoom to k keeping the screen point px,py still */
  const to=(k,px,py)=>{k=Math.max(1,Math.min(5,k));const cx=px-z.clientWidth/2,cy=py-z.clientHeight/2;x=cx-(cx-x)*k/s;y=cy-(cy-y)*k/s;s=k;paint()};
  const mid=()=>{const[a,b]=[...pts.values()];return[(a.x+b.x)/2,(a.y+b.y)/2,Math.hypot(a.x-b.x,a.y-b.y)]};
  img.onpointerdown=e=>{img.setPointerCapture(e.pointerId);pts.set(e.pointerId,{x:e.clientX,y:e.clientY});if(pts.size===1)moved=false};
  img.onpointermove=e=>{const p=pts.get(e.pointerId);if(!p)return;const before=pts.size===2?mid():null,dx=e.clientX-p.x,dy=e.clientY-p.y;p.x=e.clientX;p.y=e.clientY;
    if(Math.abs(dx)+Math.abs(dy)>2)moved=true;
    if(before){const n=mid();to(s*n[2]/before[2],n[0],n[1]);x+=n[0]-before[0];y+=n[1]-before[1];paint();moved=true}else if(s>1){x+=dx;y+=dy;paint()}};
  img.onpointerup=e=>{pts.delete(e.pointerId);if(moved||pts.size)return;const t=Date.now();if(t-last<320){to(s>1?1:2.8,e.clientX,e.clientY);last=0}else last=t};
  img.onpointercancel=e=>pts.delete(e.pointerId);
  z.onwheel=e=>{e.preventDefault();to(s*(e.deltaY<0?1.2:1/1.2),e.clientX,e.clientY)};
  z.querySelector(".zclose").onclick=()=>z.close();
  z.querySelectorAll("[data-z]").forEach(b=>b.onclick=()=>to(b.dataset.z>0?s*1.5:s/1.5,z.clientWidth/2,z.clientHeight/2));
  z.showModal();history.pushState({lb:1,z:1},"")}
$("#zoom").addEventListener("close",()=>{if(history.state&&history.state.z)history.back()});
{let x=null,y=0;const v=$("#v-binders");
v.addEventListener("touchstart",e=>{x=e.touches.length===1&&e.target.closest(".binder")?e.touches[0].clientX:null;if(x!==null)y=e.touches[0].clientY},{passive:true});
v.addEventListener("touchend",e=>{if(x===null)return;const dx=e.changedTouches[0].clientX-x,dy=e.changedTouches[0].clientY-y;x=null;
  if(Math.abs(dx)>60&&Math.abs(dx)>1.6*Math.abs(dy)){page+=dx<0?1:-1;binder(binderAt)}},{passive:true})}
$("#lb").addEventListener("close",()=>{const h=location.hash.slice(1);if(D.length&&!$("#v-binders").hidden&&binderAt&&h.startsWith("binder-"))binder(binderAt);if(D.length&&!$("#v-cabinet").hidden&&h==="cabinet")cabinet()});
/* swipe left or right anywhere on the slab page to move between slabs */
{let x=null,y=0;const d=$("#lb");
d.addEventListener("touchstart",e=>{x=e.touches.length===1&&!e.target.closest(".strip,textarea,input,select")&&(!window.visualViewport||visualViewport.scale<1.05)?e.touches[0].clientX:null;if(x!==null)y=e.touches[0].clientY},{passive:true});
d.addEventListener("touchmove",e=>{if(e.touches.length>1)x=null},{passive:true});
d.addEventListener("touchend",e=>{if(x===null)return;const dx=e.changedTouches[0].clientX-x,dy=e.changedTouches[0].clientY-y;x=null;
  if(Math.abs(dx)>70&&Math.abs(dx)>1.8*Math.abs(dy)){const b=d.querySelector(`[data-go="${dx<0?1:-1}"]`);if(b&&!b.disabled)b.click()}},{passive:true})}
async function share(c,btn){const it=D.find(x=>x.c===c),url=location.origin+location.pathname+"#cert-"+c,title=`${it.n}, ACE ${it.g}`;
  try{if(navigator.share)await navigator.share({title,url});else{await navigator.clipboard.writeText(url);btn.textContent="Link copied"}}
  catch(e){if(e.name!=="AbortError")prompt("Copy this link",url)}}

function lists(){
  const pc=new Map,sc=new Map;
  for(const it of D){for(const p of it.p){const x=pc.get(p)||[0,0];x[0]++;if(it.g==="10")x[1]++;pc.set(p,x)}const y=sc.get(it.s)||[0,0];y[0]++;if(it.g==="10")y[1]++;sc.set(it.s,y)}
  const badge=n=>BADGES[n]?`<img class="badge" src="badges/${BADGES[n]}.png" alt="" loading="lazy" width="44" height="44">`
    :`<span class="badge" aria-hidden="true">${esc(n.split(/\s+/).map(w=>w[0]).filter(c=>c!=="&").slice(0,2).join(""))}</span>`;
  const mk=(box,inp,map,name,attr)=>{const all=[...map].map(([k,v])=>[k,v,name(k),fold(name(k))]).sort((a,b)=>b[1][0]-a[1][0]||a[2].localeCompare(b[2]));let lim=60;
    const draw=()=>{const w=fold(inp.value).split(/\s+/).filter(Boolean),r=all.filter(x=>w.every(t=>x[3].includes(t)));
      box.innerHTML=r.slice(0,lim).map(([k,v,n])=>`<button type="button" data-${attr}="${k}"${attr==="p"||attr==="club"?' class="who"':""}>${attr==="p"?face(n):attr==="club"?badge(n):""}<b>${esc(n)}</b><small>${v[1]?fmt(v[1])+" at ACE 10":"None at ACE 10"}</small><i>${fmt(v[0])}</i></button>`).join("")+(r.length>lim?`<button type="button" class="more">Show more (${fmt(r.length-lim)} left)</button>`:"")||"<p>No match.</p>"};
    inp.oninput=()=>{lim=60;draw()};box.addEventListener("click",e=>{if(e.target.closest(".more")){lim+=120;draw()}});draw();return all};
  const ap=mk($("#plist"),$("#pq"),pc,k=>P[k],"p");mk($("#slist"),$("#sq"),sc,k=>SETS[k][0],"set");
  const cc=new Map;for(const it of D)for(const c of it.cl){const x=cc.get(c)||[0,0];x[0]++;if(it.g==="10")x[1]++;cc.set(c,x)}mk($("#clist"),$("#cq"),cc,k=>k,"club");
  const tally=f=>{const m=new Map;for(const it of D){const k=f(it);m.set(k,(m.get(k)||0)+1)}return[...m]};
  const tally2=()=>[...cnt("",i=>i.cl)].sort((a,b)=>b[1]-a[1]);
  const bars=(h,rows,attr,pics)=>{const mx=Math.max(...rows.map(r=>r[2]));return `<div><h3>${h}</h3>${rows.map(([k,l,n])=>`<button type="button" class="row" ${attr(k)}><span>${pics?face(l):""}${esc(l)}</span><span><span style="width:${n/mx*100}%"></span></span><em>${fmt(n)}</em></button>`).join("")}</div>`};
  const jump=t=>k=>`data-j="${t}" data-k="${esc(k)}"`;
  $("#stats").innerHTML=bars("Grades",tally(i=>i.g).sort((a,b)=>gnum(b[0])-gnum(a[0])).map(([k,n])=>[k,k==="A"?"Authentic":"ACE "+k,n]),jump("g"))
   +bars("Most graded players",ap.slice(0,12).map(x=>[x[0],x[2],x[1][0]]),k=>`data-p="${k}"`,true)
   +bars("Competitions",tally(i=>i.set[3]).sort((a,b)=>!a[0]-!b[0]||b[1]-a[1]).map(([k,n])=>[k,k||"Other",n]),jump("k"))
   +bars("Clubs",tally2().slice(0,12).map(([k,n])=>[k,k,n]),k=>`data-club="${esc(k)}"`)
   +bars("Busiest seasons",tally(i=>i.set[1]).filter(x=>x[0]).sort((a,b)=>b[1]-a[1]).slice(0,12).map(([k,n])=>[k,k,n]),jump("y"));
  const tens=D.filter(i=>i.g==="10").length;
  $("#tot").innerHTML=`<b>${fmt(D.length)}</b> slabs, <b>${fmt(tens)}</b> at ACE 10, <b>${fmt(SETS.length)}</b> sets`;
  const nc=D.filter(i=>i.cl.length).length;$("#nclub").textContent=fmt(nc);
  const ph=D.filter(i=>i.ph).length;
  $("#scope").textContent=`${fmt(D.length)} football slabs found by scanning ACE certs and eBay listings. ${fmt(ph)} have a front photo. American football and Sidemen cards are left out.`}

/* the For sale tab: one tile per live listing, showing our slab photo and eBay's asking price */
/* For sale filters: one-tap buttons plus a Refine panel. A slab can have more than one listing, so rows are [slab, listing]. */
const S={max:0,min:0,type:"",g:"",t:"",p:"",y:"",k:"",m:"",soon:false,was:false,saved:false,r:new Set()};
const SPRICE=[10,25,50,100];
const SDROP=[["p","Any player",it=>it.p.map(i=>P[i])],["t","Any club",it=>it.cl],["g","Any grade",it=>it.g],["y","Any season",it=>it.set[1]],["k","Any competition",it=>it.set[3]],["m","Any card maker",it=>it.set[2]]];
const gl=g=>g==="A"?"Authentic":"ACE "+g;
const sword=()=>fold($("#saleq").value).split(/\s+/).filter(Boolean);
function spass([it,l],w,skip){
  return (skip==="price"||(!S.max&&!S.min)||(!l.n&&(!S.max||l.p<=S.max)&&l.p>=S.min))&&(skip==="type"||!S.type||(S.type==="auction"?!!l.a:!l.a||!!l.b))
    &&(skip==="soon"||!S.soon||soonEnd(l))&&(skip==="was"||!S.was||SOLD.has(it.c))&&(skip==="saved"||!S.saved||favs.has(it.c))
    &&SDROP.every(([k,,f])=>skip===k||!S[k]||[f(it)].flat().includes(S[k]))&&[...S.r].every(k=>it.rf.has(k))&&w.every(t=>it.h.includes(t))}
/* For sale and Sold are built when first looked at, not while the gallery is loading */
let saleStale=true,soldStale=true,saleCards=[],saleShown=0;
function moreSale(){if(saleShown>=saleCards.length)return;
  const t=document.createElement("template");t.innerHTML=saleCards.slice(saleShown,saleShown+60).map(saleTile).join("");saleShown+=60;
  watchBg(t.content);const added=[...t.content.children];$("#sgrid").append(t.content);added.forEach(fitNames)}
new IntersectionObserver(es=>es[0].isIntersecting&&moreSale(),{rootMargin:"1200px"}).observe($("#send"));
const saleTile=({x:[it,l],more})=>`<div class="slab"${ball(it.c)}><button class="open" data-s="${it.c}"><span class="pic">${pic(it)}</span><span class="kind${l.a?" bid":""}">${l.a?"Auction":"Buy It Now"}${l.n?" · Bundle":""}</span><span class="price">${gbp(l.p)}${l.a?"<small>current bid</small>":""}${l.n?"<small>for the whole bundle</small>":""}${l.a&&l.b?`<small>or ${gbp(l.b)} now</small>`:""}${l.a&&l.e?`<small>ends ${when(l.e)}</small>`:""}${lastSold(it)?`<small>last sold ${gbp(lastSold(it).p)}</small>`:""}${more?`<small>+${more} more listing${more>1?"s":""}</small>`:""}</span>${l.u?"<span class=\"st\">Seen earlier, may have sold</span>":""}${runTag(it,"#ssort")}<span class="nm">${esc(it.n)}</span><span class="st">ACE ${it.g==="A"?"Authentic":it.g} · ${esc(it.set[0])}</span></button><a class="buy" href="${esc(ebayURL(l))}" target="_blank" rel="sponsored noopener noreferrer">View on eBay</a></div>`;
function saleTab(){
  saleStale=$("#v-sale").hidden;if(saleStale)return;
  const sort=$("#ssort").value,w=sword(),all=[];
  for(const it of D)for(const l of SALE.get(it.c)||[])all.push([it,l]);
  const end=l=>l.a&&l.e||Infinity;
  const by={end:(a,b)=>end(a[1])-end(b[1])||a[1].p-b[1].p,low:(a,b)=>a[0].pr-b[0].pr||a[1].p-b[1].p,add:(a,b)=>b[0].ad-a[0].ad||b[0].c-a[0].c,new:(a,b)=>b[0].c-a[0].c,lo:(a,b)=>a[1].p-b[1].p,hi:(a,b)=>b[1].p-a[1].p,gh:(a,b)=>gnum(b[0].g)-gnum(a[0].g)||a[1].p-b[1].p,name:(a,b)=>a[0].n.localeCompare(b[0].n)||a[1].p-b[1].p};
  const rows=all.filter(x=>spass(x,w)).sort(by[sort]);
  /* one-tap buttons: hidden when nothing would match them */
  const some=(skip,f)=>all.some(x=>spass(x,w,skip)&&f(x));
  const btn=(k,lab,on,show)=>on||show?`<button type="button" data-sp="${k}" aria-pressed="${on}">${lab}</button>`:"";
  $("#spicks").innerHTML=SPRICE.map(n=>btn("max:"+n,"Under £"+n,S.max===n&&!S.min,some("price",x=>x[1].p<=n))).join("")
    +btn("min:100","£100+",S.min===100&&!S.max,some("price",x=>x[1].p>=100))+btn("saved","♥ Saved",S.saved,some("saved",x=>favs.has(x[0].c)))
    +btn("ten","ACE 10",S.g==="10",some("g",x=>x[0].g==="10"))
    +btn("type:now","Buy It Now",S.type==="now",some("type",x=>!x[1].a||x[1].b))+btn("type:auction","Auctions",S.type==="auction",some("type",x=>x[1].a))
    +btn("soon","Ending soon",S.soon,some("soon",x=>soonEnd(x[1])))+btn("was","Sold before",S.was,some("was",x=>SOLD.has(x[0].c)))
    +[["auto","Autographs"],["num","Numbered"],["low","/25 or rarer"],["relic","Relics"]].map(([k,lab])=>btn("r:"+k,lab,S.r.has(k),rows.some(x=>x[0].rf.has(k)))).join("");
  const drop=([k,lab,f])=>{const m=new Map;for(const x of all)if(spass(x,w,k))for(const v of[f(x[0])].flat())if(v)m.set(v,(m.get(v)||0)+1);
    if(S[k]&&!m.has(S[k]))m.set(S[k],0);
    const keys=[...m.keys()].sort(k==="g"?(a,b)=>gnum(b)-gnum(a):k==="y"?(a,b)=>b.localeCompare(a):(a,b)=>a.localeCompare(b));
    return `<select data-sd="${k}" aria-label="${lab}"><option value="">${lab}</option>${keys.map(v=>`<option value="${esc(v)}"${S[k]===v?" selected":""}>${esc(k==="g"?gl(v):v)} (${m.get(v)})</option>`).join("")}</select>`};
  const num=(k,lab)=>`<label>${lab}<input data-sn="${k}" type="number" inputmode="decimal" min="0" placeholder="£" value="${S[k]||""}"></label>`;
  /* leave the price boxes alone while someone is typing in them */
  if(!(document.activeElement&&document.activeElement.dataset.sn))$("#sref").innerHTML=SDROP.map(drop).join("")+num("min","Price from")+num("max","Price to");
  const a=[];
  if(S.min||S.max)a.push(["price",S.min&&S.max?`${gbp(S.min)} to ${gbp(S.max)}`:S.max?"Up to "+gbp(S.max):"From "+gbp(S.min)]);
  if(S.type)a.push(["type",S.type==="auction"?"Auctions":"Buy It Now"]);
  for(const[k]of SDROP)if(S[k])a.push([k,k==="g"?gl(S[k]):S[k]]);
  if(S.saved)a.push(["saved","Saved"]);if(S.soon)a.push(["soon","Ending soon"]);if(S.was)a.push(["was","Sold before"]);
  S.r.forEach(k=>a.push(["r:"+k,RARE.find(f=>f[0]===k)[1]]));
  $("#sact").innerHTML=a.map(([k,l])=>`<button type="button" data-soff="${k}">${esc(l)} ✕</button>`).join("")+(a.length>1?'<button type="button" data-sclear>Clear all</button>':"");
  $("#srefbtn").textContent="Refine"+(a.length?" ("+a.length+")":"");
  $("#scount").textContent=all.length?(rows.length===all.length?fmt(all.length)+" listings":fmt(rows.length)+" of "+fmt(all.length)+" listings"):"";
  /* one tile per slab: the first listing in the chosen order, the rest counted (all are on the slab's page) */
  const cards=new Map;for(const x of rows){const k=x[0].c+(x[1].n?"b":"");cards.has(k)?cards.get(k).more++:cards.set(k,{x,more:0})}
  saleCards=[...cards.values()];saleShown=0;$("#sgrid").innerHTML=saleCards.length?"":`<p>${all.length?"No listings match.":"No listings pulled in yet. Check back soon."}</p>`;
  $("#sgrid").className="cols"+cols;moreSale();
  $("#swhen").textContent=SALEAT?`Checked ${new Date(SALEAT*1000).toLocaleString("en-GB",{day:"numeric",month:"short",hour:"numeric",minute:"2-digit"})}.`:""}
const sreset=()=>{S.min=S.max=0;S.type=S.g=S.t=S.p=S.y=S.k=S.m="";S.soon=S.was=S.saved=false;S.r.clear()};
$("#saleq").addEventListener("input",saleTab);$("#ssort").addEventListener("change",saleTab);
$("#v-sale").addEventListener("change",e=>{const d=e.target.dataset;if(d.sd){S[d.sd]=e.target.value;saleTab()}});
$("#v-sale").addEventListener("input",e=>{const k=e.target.dataset.sn;if(k){S[k]=Math.max(0,+e.target.value||0);saleTab()}});
$("#v-sale").addEventListener("click",e=>{const t=e.target.closest("button");if(!t)return;const d=t.dataset;
  if(t.id==="srefbtn"){const p=$("#sref");p.hidden=!p.hidden;t.setAttribute("aria-expanded",!p.hidden);return}
  if(d.sp){const[k,v]=d.sp.split(":");
    if(k==="max"){const on=S.max===+v&&!S.min;S.min=0;S.max=on?0:+v}else if(k==="ten")S.g=S.g==="10"?"":"10";
    else if(k==="min"){const on=S.min===+v&&!S.max;S.max=0;S.min=on?0:+v}
    else if(k==="saved")S.saved=!S.saved;else if(k==="type")S.type=S.type===v?"":v;else if(k==="soon"||k==="was")S[k]=!S[k];else S.r.has(v)?S.r.delete(v):S.r.add(v)}
  else if(d.soff){const[k,v]=d.soff.split(":");if(k==="price")S.min=S.max=0;else if(k==="r")S.r.delete(v);else if(k==="soon"||k==="was"||k==="saved")S[k]=false;else S[k]=""}
  else if("sclear" in d)sreset();else return;
  saleTab()});
/* tap the affiliate code to copy it */
document.addEventListener("click",async e=>{const b=e.target.closest(".afcode");if(!b||b.classList.contains("done"))return;
  try{await navigator.clipboard.writeText("LUCAS5")}catch(x){return}
  b.style.minWidth=b.offsetWidth+"px";b.classList.add("done");b.textContent="Copied";setTimeout(()=>{b.textContent="LUCAS5";b.classList.remove("done")},1600)});
function go(v,push){
  document.querySelectorAll(".view").forEach(x=>x.hidden=x.id!=="v-"+v);
  document.querySelectorAll("#nav button").forEach(b=>b.dataset.v===(["stats","about","rainbows","binders","cabinet"].includes(v)?"sets":v==="sales"?"sale":v==="player"?"players":v)?b.setAttribute("aria-current","page"):b.removeAttribute("aria-current"));
  if(push&&location.hash.slice(1)!==v)location.hash=v;scrollTo(0,0);
  if(v==="sale"&&saleStale&&D.length)saleTab();if(v==="sales"&&soldStale&&D.length)soldTab()}
/* a refresh keeps the searches, filters and sorting (for this tab only) */
const BOXES=["#q","#sort","#saleq","#ssort","#soldq","#soldsort","#soldg","#soldty","#soldwin","#soldn"];
function keepView(){if(!D.length)return;   /* players and sets are saved by name: their numbers move when the data is rebuilt */
  const f={l:[...F.l],pp:[...F.pp],nt:F.nt,lb:[...F.lb],g:[...F.g],m:[...F.m],k:[...F.k],sg:[...F.sg],r:[...F.r],y:F.y,t:F.t,ta:F.ta,fav:F.fav,own:F.own,sale:F.sale,sold:F.sold,set:F.s>=0?SETS[F.s][0]:"",player:F.p>=0?P[F.p]:""};
  try{sessionStorage.setItem("topBinsView",JSON.stringify({f,s:{...S,r:[...S.r]},box:BOXES.map(b=>$(b).value)}))}catch(e){}}
function restoreView(){let v;try{v=JSON.parse(sessionStorage.getItem("topBinsView"))}catch(e){}if(!v)return;
  const{f,s,box}=v;
  for(const k of["g","m","k","sg","r","lb","l","pp"])F[k]=new Set(f[k]);F.nt=!!f.nt;
  F.y=f.y;F.t=f.t;F.ta=f.ta||"";F.fav=f.fav;F.own=f.own;F.sale=!!f.sale;F.sold=!!f.sold;F.s=SETS.findIndex(x=>x[0]===f.set);F.p=P.indexOf(f.player);
  Object.assign(S,s,{r:new Set(s.r)});
  BOXES.forEach((b,i)=>{const el=$(b),old=el.value;if(b==="#soldg"&&box[i])el.add(new Option(box[i],box[i]));el.value=box[i];if(el.tagName==="SELECT"&&!el.value)el.value=old});
  F.q=$("#q").value}
addEventListener("pagehide",keepView);
document.addEventListener("visibilitychange",()=>{if(document.visibilityState==="hidden")keepView()});
/* ---- Rainbows, binders and the cabinet (under More) ---- */
const version=it=>it.x&&it.x[1]||"Base";
const cardKey=it=>it.no?it.s+"|"+it.no.toUpperCase()+"|"+it.p.join():"";
let CARDS=null;
const cards=()=>{if(!CARDS){CARDS=new Map;for(const it of D){const k=cardKey(it);if(!k)continue;const a=CARDS.get(k);a?a.push(it):CARDS.set(k,[it])}}return CARDS};
const versions=list=>{const m=new Map;for(const it of list){const v=version(it),a=m.get(v);a?a.push(it):m.set(v,[it])}
  for(const a of m.values())a.sort((a,b)=>gnum(b.g)-gnum(a.g)||b.c-a.c);
  /* unnumbered first, then the print run getting smaller, down to the 1/1s */
  return[...m].sort((a,b)=>b[1][0].pr-a[1][0].pr||a[0].localeCompare(b[0]))};
const gradeText=g=>g==="A"?"Authentic":"ACE "+g;
const searchList=(box,rows,row,hint)=>{let lim=60;const inp=box.querySelector("input"),out=box.querySelector(".list");
  const draw=()=>{const w=fold(inp.value).split(/\s+/).filter(Boolean),r=rows.filter(x=>w.every(t=>x.h.includes(t)));
    out.innerHTML=r.slice(0,lim).map(row).join("")+(r.length>lim?`<button type="button" class="more">Show more (${fmt(r.length-lim)} left)</button>`:"")||`<p>${hint}</p>`};
  inp.oninput=()=>{lim=60;draw()};out.onclick=e=>{if(e.target.closest(".more")){lim+=120;draw()}};draw()};
function rainbowList(){
  const rows=[...cards().values()].map(a=>({a,n:new Set(a.map(version)).size})).filter(x=>x.n>1).sort((a,b)=>b.n-a.n||b.a.length-a.a.length);
  for(const x of rows){const it=x.a[0];x.h=fold(`${it.n} ${it.set[0]} ${it.no}`)}
  const box=$("#rbox");box.innerHTML=`<h2>Rainbows</h2><p class="sub">Every version of one card that we have found. There may be versions nobody has graded, or that we haven’t found yet.</p><input type="search" placeholder="Player, set or card number" aria-label="Find a card" autocomplete="off"><div class="list"></div>`;
  searchList(box,rows,x=>{const it=x.a[0];return `<button type="button" data-rb="${it.c}"><b>${esc(it.n)}</b><small>${esc(it.set[0])} · ${esc(it.no)}</small><i>${x.n}</i></button>`},"No card matches.")}
function rainbow(it){
  const list=cards().get(cardKey(it))||[it],vs=versions(list);
  $("#rbox").innerHTML=`<p><button type="button" class="lnk" data-v="rainbows">‹ All rainbows</button></p><h2>${esc(it.n)}</h2><p class="sub">${esc(it.set[0])}, card ${esc(it.no||"not numbered")}. <b>${vs.length} version${vs.length>1?"s":""} found</b> in ${list.length} slab${list.length>1?"s":""}. Swipe along.</p><div class="bow"></div><div class="rbrow">${vs.map(([v,a])=>`<button type="button" data-open="${a[0].c}"><span class="pic">${pic(a[0])}</span><b>${esc(v)}</b><span>${gradeText(a[0].g)}${a.length>1?` · ${a.length} slabs`:""}${a.some(x=>owned.has(x.c))?" · ✓ yours":""}</span></button>`).join("")}</div><p><button type="button" class="sub-btn" data-link="rainbow-${it.c}">Share this rainbow</button></p>`;
  watchBg($("#rbox"))}
let SETMAP=null;
const setMap=()=>{if(!SETMAP){SETMAP=new Map;for(const it of D){if(!it.no)continue;const k=slug(it.set[0]);let s=SETMAP.get(k);
  if(!s)SETMAP.set(k,s={k,name:it.set[0],nos:new Map});const n=it.no.toUpperCase(),a=s.nos.get(n);a?a.push(it):s.nos.set(n,[it])}}return SETMAP};
function binderList(){
  const rows=[...setMap().values()].filter(s=>s.nos.size>=9).sort((a,b)=>b.nos.size-a.nos.size).map(s=>({...s,h:fold(s.name)}));
  const box=$("#bbox");box.innerHTML=`<h2>Binders</h2><p class="sub">A set laid out in pockets by card number, so you can see the gaps.</p><input type="search" placeholder="Find a set" aria-label="Find a set" autocomplete="off"><div class="list"></div>`;
  searchList(box,rows,s=>`<button type="button" data-bd="${esc(s.k)}"><b>${esc(s.name)}</b><small>${[...s.nos.values()].filter(a=>a.some(x=>owned.has(x.c))).length||"None"} of yours</small><i>${fmt(s.nos.size)}</i></button>`,"No set matches.")}
/* numbered sets get a pocket for every number up to the highest found; lettered codes can only be listed */
function pockets(s){
  const keys=[...s.nos.keys()].sort((a,b)=>a.localeCompare(b,"en",{numeric:true})),nums=keys.filter(k=>/^\d{1,4}$/.test(k));
  const max=Math.max(0,...nums.map(Number));
  if(nums.length<20&&nums.length<keys.length/2||!nums.length||max>1200||nums.length<max*.05)return{slots:keys,gaps:false};
  const byNum=new Map(nums.map(k=>[+k,k]));
  return{slots:[...Array.from({length:max},(_,i)=>byNum.get(i+1)||String(i+1)),...keys.filter(k=>!/^\d{1,4}$/.test(k))],gaps:true}}
let binderAt="",page=0,mineOnly=false;
function binder(k){
  const s=setMap().get(k);if(!s){binderList();return}
  const fresh=binderAt!==k;if(fresh){binderAt=k;page=0;mineOnly=false}
  const{slots:all,gaps}=pockets(s),has=n=>(s.nos.get(n)||[]).some(x=>owned.has(x.c)),mine=all.filter(has).length,slots=mineOnly?all.filter(has):all,pages=Math.max(1,Math.ceil(slots.length/9));
  const onPage=i=>slots.slice(i*9,i*9+9).filter(n=>s.nos.has(n)).length;
  if(fresh)while(page<pages-1&&!onPage(page))page++;page=Math.max(0,Math.min(page,pages-1));
  const best=n=>{let a=s.nos.get(n)||[];if(mineOnly)a=a.filter(x=>owned.has(x.c));
    return[...a].sort((a,b)=>owned.has(b.c)-owned.has(a.c)||gnum(b.g)-gnum(a.g)||b.c-a.c)};
  $("#bbox").innerHTML=`<p><button type="button" class="lnk" data-v="binders">‹ All binders</button></p><h2>${esc(s.name)}</h2><p class="sub">${gaps?`<b>${fmt(s.nos.size)} card numbers found</b> graded. Empty pockets are numbers we haven’t found, and the set may go higher.${all.some(n=>!/^\d{1,4}$/.test(n))?" Lettered cards come after the numbers.":""}`:`<b>${fmt(s.nos.size)} cards found</b> graded. We can’t tell which numbers are missing from this set, so there are no empty pockets.`}</p>
  <div class="bmine"><button type="button" class="sub-btn" data-mine aria-pressed="${mineOnly}"${mine||mineOnly?"":" disabled"}>Only mine (${mine})</button></div>
  <div class="binder">${slots.slice(page*9,page*9+9).map(n=>{const a=best(n),it=a[0];return it?`<button type="button" class="pocket got" data-open="${it.c}" aria-label="${esc(it.n)}, card ${esc(n)}"><span class="pic">${pic(it)}</span><small>${esc(n)}${a.length>1?` ×${a.length}`:""}${owned.has(it.c)?" ✓":""}</small></button>`:`<div class="pocket"><b>#${esc(n)}</b></div>`}).join("")||"<p>None yet.</p>"}</div>
  <div class="bturn"><button type="button" data-pg="-1"${page?"":" disabled"} aria-label="Previous page">‹</button><select data-bpage aria-label="Go to page">${Array.from({length:pages},(_,i)=>`<option value="${i}"${i===page?" selected":""}>${i+1} of ${pages}, ${onPage(i)?onPage(i)+" found":"empty"}</option>`).join("")}</select><button type="button" data-pg="1"${page<pages-1?"":" disabled"} aria-label="Next page">›</button></div>
  <p><button type="button" class="sub-btn" data-link="binder-${esc(k)}">Share this binder</button></p>`;
  watchBg($("#bbox"))}
function cabinet(ids){
  const shared=!!ids,by=new Map(D.map(x=>[x.c,x]));
  const items=(ids||[...owned]).map(c=>by.get(+c)).filter(Boolean).sort((a,b)=>a.pr-b.pr||gnum(b.g)-gnum(a.g)||b.c-a.c).slice(0,30);
  const shelves=[];for(let i=0;i<items.length;i+=3)shelves.push(items.slice(i,i+3));
  $("#cbox").innerHTML=`<h2>${shared?"A shared cabinet":"Trophy cabinet"}</h2><p class="sub">${shared?"Slabs picked by whoever sent you this link. Ownership isn’t checked.":items.length?`Your rarest and highest graded slabs${owned.size>30?", the top 30":""}.`:"Open a slab and tap “I own this” to put it on your shelves."}</p>
  ${items.length?`<div class="cab">${shelves.map(row=>`<div class="shelf">${row.map(it=>`<button type="button" data-open="${it.c}"><span class="pic">${pic(it)}</span><b>${esc(it.n)}</b><span>${it.pr<1e9?(it.pr===1?"1 of 1 · ":"/"+it.pr+" · "):""}${gradeText(it.g)}</span></button>`).join("")}</div>`).join("")}</div>`:""}
  <p>${shared?'<button type="button" class="sub-btn" data-v="cabinet">See my cabinet</button>':items.length?`<button type="button" class="sub-btn" data-link="cabinet-${items.map(x=>x.c).join("-")}">Share my cabinet</button>`:'<button type="button" class="sub-btn" data-v="gallery">Go to the gallery</button>'}</p>`;
  watchBg($("#cbox"))}
/* one player's slabs season by season */
function timeline(slugged){
  const i=P.findIndex(n=>slug(n)===slugged);if(i<0){go("players");return}
  const mine=D.filter(it=>it.p.includes(i)),by=new Map;
  for(const it of mine){const k=it.set[1]||"";const a=by.get(k);a?a.push(it):by.set(k,[it])}
  const seasons=[...by].sort((a,b)=>!a[0]-!b[0]||parseInt(a[0])-parseInt(b[0])||a[0].localeCompare(b[0]));
  $("#tbox").innerHTML=`<p><button type="button" class="lnk" data-v="players">‹ All players</button></p><h2 class="who">${face(P[i])}${esc(P[i])}</h2><p class="sub">${fmt(mine.length)} slab${mine.length>1?"s":""} found, season by season. A season is the one on the set, so throwback cards show the year they were made. Clubs are worked out, so a few may be wrong.</p>
  <ol class="tl">${seasons.map(([s,a])=>{const best=[...a].sort((x,y)=>x.pr-y.pr||gnum(y.g)-gnum(x.g)||y.c-x.c);
    /* clubs from single-player cards only: a shared card carries the other player's club too */
    const n=new Map;for(const it of a)if(it.p.length===1)for(const c of it.cl)n.set(c,(n.get(c)||0)+1);
    return `<li><h3>${esc(s||"No season given")}<small>${fmt(a.length)} slab${a.length>1?"s":""}</small></h3>${n.size?`<p class="clubs">${[...n].sort((x,y)=>y[1]-x[1]).map(([c])=>`${BADGES[c]?`<img class="badge" src="badges/${BADGES[c]}.png" alt="" width="24" height="24" loading="lazy">`:""}${esc(c)}`).join(" · ")}</p>`:""}
    <div class="strip">${best.slice(0,8).map(x=>`<button type="button" data-open="${x.c}"><span class="pic">${pic(x)}</span><b>${x.g==="A"?"Auth":x.g}</b><small>${esc(x.x&&x.x[1]||x.set[0])}</small></button>`).join("")}</div>${a.length>8?`<button type="button" class="lnk" data-season="${i}|${esc(s)}">See all ${fmt(a.length)}</button>`:""}</li>`}).join("")}</ol>
  <p><button type="button" class="sub-btn" data-link="player-${slugged}">Share this timeline</button></p>`;
  watchBg($("#tbox"))}
async function shareLink(hash,btn){const url=location.origin+location.pathname+"#"+hash;
  try{if(navigator.share)await navigator.share({title:"Top Bins Slabs",url});else{await navigator.clipboard.writeText(url);btn.textContent="Link copied"}}
  catch(e){if(e.name!=="AbortError")prompt("Copy this link",url)}}
/* go to one of these pages, closing the slab first if it is open */
function visit(hash){if($("#lb").open){if(history.state&&history.state.lb)history.replaceState(null,"");$("#lb").close()}
  if(location.hash.slice(1)===hash)route();else location.hash=hash}
function collectRoute(h){
  let m;
  if(h==="rainbows"){go("rainbows");rainbowList()}
  else if(m=/^rainbow-(\d+)$/.exec(h)){go("rainbows");const it=D.find(x=>x.c===+m[1]);it?rainbow(it):rainbowList()}
  else if(h==="binders"){go("binders");binderList()}
  else if(h.startsWith("binder-")){go("binders");binder(h.slice(7))}
  else if(h==="cabinet"){go("cabinet");cabinet()}
  else if(m=/^cabinet-([\d-]+)$/.exec(h)){go("cabinet");cabinet(m[1].split("-"))}
  else if(h.startsWith("player-")){go("player");timeline(h.slice(7))}
  else return false;
  return true}

const VIEWS=["gallery","sale","sales","clubs","players","sets","stats","about"];
function route(){const h=location.hash.slice(1),m=/^cert-(\d+)$/.exec(h);
  if(collectRoute(h))return;
  if(m){history.replaceState(null,"",location.pathname);go("gallery");let i=view.findIndex(x=>x.c===+m[1]);if(i<0){reset();apply();i=view.findIndex(x=>x.c===+m[1])}if(i>=0)detail(i)}else if(h.startsWith("view=")){history.replaceState(null,"",location.pathname);go("gallery");openView(h.slice(5))}else if(h.startsWith("club-")){const c=D.flatMap(x=>x.cl).find(c=>slug(c)===h.slice(5));go("gallery");if(c){onClub="";const ta=F.ta;reset();F.t=c;if(ta===c)F.ta=c;apply();onClub=h.slice(5)}}
  else go(VIEWS.includes(h)?h:"gallery")}
function setCols(){document.documentElement.style.setProperty("--cols",cols);$("#grid").className="cols"+cols+(list?" rows":"");$("#listbtn").setAttribute("aria-pressed",list);fitNames(document);$('[data-size="1"]').disabled=cols===1;$('[data-size="-1"]').disabled=cols===4}
const pick=fn=>{reset();fn();if(history.state&&history.state.lb)history.replaceState(null,"");$("#lb").close();go("gallery",1);apply()};

/* compare up to four slabs side by side */
function compare(c){const at=cmp.indexOf(c);if(at>=0)cmp.splice(at,1);else if(cmp.length<4)cmp.push(c);else{alert("You can compare four at once. Take one off first.");return}paintCmp()}
function paintCmp(){document.querySelectorAll("[data-cmp]").forEach(b=>{const on=cmp.includes(+b.dataset.cmp);b.setAttribute("aria-pressed",on);b.textContent=b.classList.contains("cb")?(on?"✓":"+"):(on?"✓ Comparing":"+ Compare")});
  const bar=$("#cmpbar");bar.hidden=!cmp.length;bar.innerHTML=`<button type="button" data-cmpgo${cmp.length<2?" disabled":""}>${cmp.length<2?"Pick one more to compare":`Compare ${cmp.length} slabs`}</button><button type="button" data-cmpclear>Clear</button>`}
function showCompare(){const rows=cmp.map(c=>D.find(x=>x.c===c)).filter(Boolean);if(rows.length<2)return;
  const line=(k,v)=>`<p><small>${k}</small>${v||"–"}</p>`,d=$("#cmp");
  d.innerHTML=`<div class="ctl"><button type="button" data-cmpclear>Clear</button><button type="button" data-cmpx>Close</button></div><div class="cmpgrid" style="--n:${rows.length}">${rows.map(it=>`<div><div class="pic">${pic(it).replace('loading="lazy"',"")}</div><h3>${esc(it.n)}</h3>${line("Grade",it.g==="A"?"Authentic":"ACE "+it.g)}${line("Subgrades",it.x&&it.x[0].length?it.x[0].map((v,k)=>PARTS[k]+" "+esc(v)).join("<br>"):"")}${line("Version",it.x&&esc(it.x[1]))}${line("Set",esc(it.set[0]))}${line("Card no.",esc(it.no))}${line("At this grade",it.x&&+it.x[2]?esc(it.x[2]):"")}${line("Graded higher",it.x&&+it.x[2]?esc(it.x[3]):"")}${line("Cert",it.c)}</div>`).join("")}</div>`;
  watchBg(d);d.showModal();history.pushState({...history.state,cm:1},"")}
$("#cmp").addEventListener("close",()=>{if(history.state&&history.state.cm)history.back()});
addEventListener("popstate",()=>{if($("#cmp").open&&!(history.state&&history.state.cm))$("#cmp").close()});
document.addEventListener("input",e=>{const c=e.target.dataset&&e.target.dataset.note;if(!c)return;
  if(e.target.value.trim())notes[c]=e.target.value;else delete notes[c];try{localStorage.setItem("topBinsNotes",JSON.stringify(notes))}catch(x){}});
/* a link that reopens the gallery with the same search, filters and order */
async function copyView(btn){const f={};for(const k of["g","m","k","sg","r","lb","l","pp"])if(F[k].size)f[k]=[...F[k]];
  for(const k of["y","t","ta","fav","own","sale","sold"])if(F[k]&&k!=="fav"&&k!=="own")f[k]=F[k];
  if(F.s>=0)f.set=SETS[F.s][0];if(F.p>=0)f.player=P[F.p];if(F.q.trim())f.q=F.q.trim();if($("#sort").value!=="add")f.sort=$("#sort").value;
  const url=location.origin+location.pathname+"#view="+encodeURIComponent(JSON.stringify(f));
  try{await navigator.clipboard.writeText(url);btn.textContent="Link copied"}catch(e){prompt("Copy this link",url)}}
function openView(text){let f;try{f=JSON.parse(decodeURIComponent(text))}catch(e){return}if(!f)return;reset();
  const list=k=>Array.isArray(f[k])?f[k].map(String):[],str=k=>typeof f[k]==="string"?f[k]:"";
  F.g=new Set(list("g"));F.l=new Set(list("l"));F.pp=new Set(list("pp").filter(k=>POP.some(x=>x[0]===k)));F.lb=new Set(list("lb"));F.m=new Set(list("m"));F.k=new Set(list("k"));F.sg=new Set(list("sg").filter(k=>SGF.some(x=>x[0]===k)));F.r=new Set(list("r").filter(k=>RARE.some(x=>x[0]===k)));
  F.y=str("y");F.t=str("t");F.ta=str("ta");F.sale=!!f.sale;F.sold=!!f.sold;F.s=SETS.findIndex(x=>x[0]===f.set);F.p=P.indexOf(f.player);F.q=$("#q").value=str("q");
  const el=$("#sort"),old=el.value;el.value=str("sort")||"add";if(!el.value)el.value=old;apply()}

/* what account.js syncs when someone is signed in */
const changed=()=>window.topBins.changed&&window.topBins.changed();
function paintOwned(c){document.querySelectorAll(`#grid .open[data-c="${c}"] .pic`).forEach(p=>{const tag=p.querySelector(".own");if(owned.has(c)&&!tag)p.insertAdjacentHTML("beforeend",OWNTAG);else if(!owned.has(c)&&tag)tag.remove()})}
/* certs sent in from here, and what became of them. Each is {c: cert, t: when, g: tag}. The tag is the same
   scrambled account id the Yu-Gi-Oh! gallery uses (or a random one for this device); the scanner publishes
   the result under it in mine.json. */
let sent=[],mine={},deviceTag="",fresh=new Set();   /* fresh: added to the site since this page was opened */
try{sent=JSON.parse(localStorage.getItem("topBinsSent")||"[]");deviceTag=localStorage.getItem("topBinsTag")||"";
  if(!deviceTag){deviceTag=[...crypto.getRandomValues(new Uint8Array(8))].map(x=>x.toString(16).padStart(2,"0")).join("");localStorage.setItem("topBinsTag",deviceTag)}}catch(e){}
function addSent(list){const m=new Map(sent.map(x=>[x.c,x]));for(const x of list)if(!m.has(x.c)||m.get(x.c).t<x.t)m.set(x.c,x);
  sent=[...m.values()].sort((a,b)=>b.t-a.t).slice(0,200);try{localStorage.setItem("topBinsSent",JSON.stringify(sent))}catch(e){}}
const BYCERT=()=>new Map(D.map(x=>[x.c,x]));
function sentState(x,have){
  if(have.has(x.c))return["ok","Slab found"];
  if(fresh.has(x.c))return["ok","Slab found"];
  const r=(mine[x.g]||[]).find(r=>+r[0]===x.c),s=r&&r[1];
  if(s==="s")return["","It’s a Yu-Gi-Oh! slab, not football"];
  if(s==="x")return["","No slab at that number"];
  if(s==="o")return Date.now()-x.t<3*36e5?["","Checked. If it’s football it appears shortly"]:["","Checked, but not added. It may not be a football card"];
  return["","Waiting to be checked"]}
function paintSent(){const have=BYCERT();
  const rows=sent.slice(0,30).map(x=>{const it=have.get(x.c),[k,label]=sentState(x,have);
    return `<li>${it?`<button type="button" class="lnk" data-sentc="${x.c}">${esc(it.n)} (${x.c})</button>`:fresh.has(x.c)?`<button type="button" class="lnk" data-fresh="${x.c}">#${x.c}: tap to see it</button>`:`<b>#${x.c}</b>`}<small${k?' class="ok"':""}>${label}</small></li>`}).join("");
  const n=sent.filter(x=>have.has(x.c)||fresh.has(x.c)).length;
  document.querySelectorAll("[data-sent]").forEach(el=>el.innerHTML=sent.length?`<h4>Certs you sent in</h4><p class="note">${sent.length} sent, ${n} in the gallery. Results can take a while.</p><ul>${rows}</ul>`:"")}
function showSent(){paintSent();if(!sent.length)return;
  const have=BYCERT();
  if(sent.some(x=>!have.has(x.c)))fetch("data.json",{cache:"no-store"}).then(r=>r.json()).then(j=>{const all=new Set(j.items.map(i=>i[0]));fresh=new Set(sent.filter(x=>all.has(x.c)&&!have.has(x.c)).map(x=>x.c));paintSent()}).catch(()=>{});
  fetch("https://lucas-ygo.github.io/ace-ygo-gallery/mine.json?t="+Date.now(),{cache:"no-store"}).then(r=>r.ok?r.json():{}).then(j=>{mine=j;paintSent()}).catch(()=>{})}
window.topBins={
  showSent,
  get:()=>({fav:[...favs],own:[...owned],look:localStorage.getItem("topBinsTheme")||"",sent:sent.map(x=>`${x.c}|${x.t}|${x.g}`)}),
  /* apply what came from another device, without reporting it back as a change */
  set(v){addSent((v.sent||[]).map(s=>{const[c,t,g]=String(s).split("|");return{c:+c,t:+t,g}}).filter(x=>x.c&&x.t));
    const fav=new Set(v.fav),own=new Set(v.own),diff=(a,b)=>a.size!==b.size||[...a].some(x=>!b.has(x));
    const moved=diff(fav,favs)||diff(own,owned);favs=fav;owned=own;
    try{localStorage.setItem("topBinsSaved",JSON.stringify([...favs]));localStorage.setItem("topBinsOwned",JSON.stringify([...owned]));if(v.look)localStorage.setItem("topBinsTheme",v.look)}catch(e){}
    if(v.look&&BARS[v.look]&&v.look!==document.documentElement.dataset.theme)setLook(v.look);
    if(!moved||!D.length)return;
    if(F.fav||F.own){apply();return}
    document.querySelectorAll("[data-fav]").forEach(b=>{const on=favs.has(+b.dataset.fav);if(b.classList.contains("hb")){b.classList.toggle("on",on);b.textContent=on?"♥":"♡";b.setAttribute("aria-pressed",on)}else b.textContent=on?"♥ Saved":"♡ Save"});
    document.querySelectorAll("#grid .open").forEach(b=>paintOwned(+b.dataset.c));
    document.querySelectorAll("#lb [data-own]").forEach(b=>{const on=owned.has(+b.dataset.own);b.textContent=on?"✓ Owned":"I own this";b.setAttribute("aria-pressed",on)});
    $("#fav").textContent=favs.size?"♥ "+favs.size:"♡";paintPicks()}};
const BARS={sticker:"#1746a2",teletext:"#0000d8",backpage:"#c8102e"};
const openLooks=on=>{$("#looks").hidden=!on;$("#lookbtn").setAttribute("aria-expanded",on)};
/* the strip above the gallery that teletext and back page add */
function flair(k){const now=new Date;$("#flair").innerHTML=k==="teletext"?`<span>P302 <i>TOP BINS</i></span><span>${now.toLocaleDateString("en-GB",{weekday:"short",day:"numeric",month:"short"}).replace(",","")} <b>${now.toLocaleTimeString("en-GB",{hour:"2-digit",minute:"2-digit"})}</b></span>`:k==="backpage"?'<span class="kick">Transfer deadline of the slabs</span><h2>Ten out of ten!</h2><p>The latest football slabs land in the gallery. Full pictures inside.</p>':""}
function setLook(k){if(!BARS[k])k="sticker";document.documentElement.dataset.theme=k;flair(k);const src=k==="sticker"?"icon-sticker.svg?v=2":"icon.svg";
  $(".brand img").src=src;$('link[rel="icon"]').href=src;$('meta[name="theme-color"]').content=BARS[k];
  document.querySelectorAll("[data-look]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.look===k))}
setLook(document.documentElement.dataset.theme);
document.addEventListener("click",e=>{
  if(!e.target.closest(".look"))openLooks(false);
  const t=e.target.closest("button");if(!t){if(e.target.id==="lb")$("#lb").close();return}const d=t.dataset;
  if(d.v)go(d.v,1);
  else if(d.fav){const c=+d.fav;favs.has(c)?favs.delete(c):favs.add(c);const on=favs.has(c);try{localStorage.setItem("topBinsSaved",JSON.stringify([...favs]))}catch(x){}
    document.querySelectorAll(`[data-fav="${c}"]`).forEach(b=>{if(b.classList.contains("hb")){b.classList.toggle("on",on);b.textContent=on?"♥":"♡";b.setAttribute("aria-pressed",on)}else b.textContent=on?"♥ Saved":"♡ Save"});
    $("#fav").textContent=favs.size?"♥ "+favs.size:"♡";changed()}
  else if(d.own){const c=+d.own;owned.has(c)?owned.delete(c):owned.add(c);try{localStorage.setItem("topBinsOwned",JSON.stringify([...owned]))}catch(x){}
    t.textContent=owned.has(c)?"✓ Owned":"I own this";t.setAttribute("aria-pressed",owned.has(c));paintOwned(c);paintPicks();changed()}
  else if("owned" in d){F.own=!F.own;apply()}
  else if(d.mk){F[d.mk]=!F[d.mk];apply()}
  else if(d.c){detail(view.findIndex(x=>x.c===+d.c))}
  else if(d.s){reset();apply();detail(view.findIndex(x=>x.c===+d.s))}
  else if(d.fresh){location.hash="cert-"+d.fresh;location.reload()}
  else if(d.sentc){const c=+d.sentc,was=$("#submit").open;$("#submit").close();$("#acctd").close();
    setTimeout(()=>{reset();apply();detail(view.findIndex(x=>x.c===c))},was?150:0)}
  else if(d.go)detail(cur+ +d.go);
  else if(d.share)share(+d.share,t);
  else if("grid" in d)gridImage();
  else if("img" in d){if(curIt)shareImage.slab(curIt)}
  else if(d.peek)peek(+d.peek);
  else if(d.open)detail(-1,D.find(x=>x.c===+d.open));
  else if(d.rb)visit("rainbow-"+d.rb);
  else if(d.bd)visit("binder-"+d.bd);
  else if(d.tl)visit("player-"+d.tl);
  else if(d.season){const[p,s]=d.season.split("|");pick(()=>{F.p=+p;F.y=s||"none"})}
  else if(d.pg){page+=+d.pg;binder(binderAt)}
  else if("mine" in d){mineOnly=!mineOnly;page=0;binder(binderAt)}
  else if(d.link)shareLink(d.link,t);
  else if("cab" in d)visit("cabinet");
  else if(d.cmp)compare(+d.cmp);
  else if("cmpgo" in d)showCompare();
  else if("cmpclear" in d){cmp=[];paintCmp();$("#cmp").close()}
  else if("cmpx" in d)$("#cmp").close();
  else if("viewlink" in d)copyView(t);
  else if(t.id==="listbtn"){list=!list;try{localStorage.setItem("topBinsList",list?"1":"0")}catch(x){}setCols()}
  else if(d.pick){const on=pickOn(+d.pick);reset();if(!on)PICKS[+d.pick][1]();apply()}
  else if("shareclub" in d)shareClub(t);
  else if("ta" in d){F.ta=d.ta?F.t:"";apply()}
  else if(t.id==="rand"||"rand" in d){if(view.length)detail(Math.floor(Math.random()*view.length))}
  else if(t.id==="top")scrollTo({top:0,behavior:"smooth"});
  else if("x" in d)$("#lb").close();
  else if(d.set)pick(()=>F.s=+d.set);
  else if(d.club)pick(()=>F.t=d.club);
  else if(d.p)pick(()=>F.p=+d.p);
  else if(d.j)pick(()=>d.j==="y"?F.y=d.k:F[d.j].add(d.k));
  else if(d.t){F[d.t].has(d.k)?F[d.t].delete(d.k):F[d.t].add(d.k);apply()}
  else if(d.off){const[k,...r]=d.off.split(":"),v=r.join(":");if(k==="p"||k==="s")F[k]=-1;else if(k==="t"||k==="y")F[k]="";else if(k==="own")F.own=false;else if(k==="nt")F.nt=false;else if(k==="sale"||k==="sold"||k==="nw")F[k]=false;else F[k].delete(v);apply()}
  else if("clear" in d){reset();apply()}
  else if(t.id==="fbtn"){$("#filters").classList.add("on");filters();history.pushState({f:1},"")}
  else if(t.classList.contains("fdone")){$("#filters").classList.remove("on");if(history.state&&history.state.f)history.back();$(".bar").scrollIntoView()}
  else if(t.id==="fav"){F.fav=!F.fav;apply()}
  else if(d.size){cols=Math.min(4,Math.max(1,cols-d.size));try{localStorage.setItem("topBinsCols",cols)}catch(x){}setCols()}
  else if(t.id==="lookbtn")openLooks($("#looks").hidden);
  else if(d.look){setLook(d.look);openLooks(false);try{localStorage.setItem("topBinsTheme",d.look)}catch(x){}changed()}});
document.addEventListener("change",e=>{if("bpage" in e.target.dataset){page=+e.target.value;binder(binderAt)}if(e.target.id==="fy"){F.y=e.target.value;apply()}if(e.target.id==="ft"){F.t=e.target.value;apply()}if(e.target.id==="sort")apply();if(e.target.id==="fs"){F.s=e.target.value===""?-1:+e.target.value;apply()}});
let tm;$("#q").addEventListener("input",e=>{clearTimeout(tm);tm=setTimeout(()=>{F.q=e.target.value;apply()},160)});
document.addEventListener("keydown",e=>{if($("#lb").open&&!$("#zoom").open&&(e.key==="ArrowLeft"||e.key==="ArrowRight")){const b=$(`[data-go="${e.key==="ArrowLeft"?-1:1}"]`);if(b&&!b.disabled)b.click()}});
addEventListener("hashchange",()=>D.length&&route());
$("#q").addEventListener("keydown",e=>{if(e.key==="Enter")e.target.blur()});
addEventListener("scroll",()=>$("#top").hidden=scrollY<1500||$("#v-gallery").hidden,{passive:true});

Promise.all([fetch("data.json").then(r=>{if(!r.ok)throw 0;return r.json()}),
  fetch("faces.json").then(r=>r.ok?r.json():{}).catch(()=>({})),
  fetch("listings.json",{cache:"no-cache"}).then(r=>r.ok?r.json():{}).catch(()=>({})),
  fetch("badges.json",{cache:"no-cache"}).then(r=>r.ok?r.json():{}).catch(()=>({})),
  fetch("heads.json",{cache:"no-cache"}).then(r=>r.ok?r.json():{}).catch(()=>({})),
  fetch("scan.json",{cache:"no-cache"}).then(r=>r.ok?r.json():{}).catch(()=>({})),
  fetch("lastlisted.json",{cache:"no-cache"}).then(r=>r.ok?r.json():{}).catch(()=>({})),
  fetch("sales.json",{cache:"no-cache"}).then(r=>r.ok?r.json():{}).catch(()=>({})),
  fetch("listlog.json",{cache:"no-cache"}).then(r=>r.ok?r.json():{}).catch(()=>({}))]).then(([j,f,s,b,h,sc,ll,so,lg])=>{HIST=lg;LAST=ll;SOLDAT=so.t||0;for(const x of so.a||[])if(x.c&&x.p&&x.d)SOLD.set(x.c,[...SOLD.get(x.c)||[],x]);HEADS=h;BADGES=b;FACES=f;SALEAT=s.t||0;for(const l of s.a||[])if(l.c&&l.p&&!(l.a&&l.e&&l.e*1000<Date.now()))SALE.set(l.c,[...SALE.get(l.c)||[],l]);
  SETS=j.sets;P=j.players;let n=0;
  D=j.items.map(([c,nm,s,no,l,g,p,ph,cl,src,x,ad])=>({x,ad:ad||0,sf:sgFlags(x),pf:popFlags(x),rf:rareFlags(x),pr:printRun(x),c,cl,src,n:nm,s,set:SETS[s],no,l,g,p,ph,si:ph?n++:-1,h:fold([nm,p.map(x=>P[x]).join(" "),SETS[s][0],no,c,cl.join(" "),x?x[1]:""].join(" "))}));
  for(const it of D)for(const l of[...SALE.get(it.c)||[],...SOLD.get(it.c)||[]])l.n=isBundle(it,l.t||"");
  $("#stamp").textContent="Data from the scan of "+j.built+".";
  $("#updated").textContent="Updated "+j.built.replace(/ \d{4}$/,"");
  const live=[...SALE.values()].reduce((a,l)=>a+l.length,0);if(live)document.querySelectorAll('.market [data-v="sale"]').forEach(b=>b.textContent=`For sale (${fmt(live)})`);
  NEWEST=D.reduce((m,x)=>Math.max(m,x.ad),0);setCols();lists();scanBar(sc);restoreView();saleTab();soldTab();$('nav [data-v="sale"]').hidden=!SALE.size&&!SOLD.size;document.querySelectorAll('.market [data-v="sales"]').forEach(b=>b.hidden=!SOLD.size);apply();route();
  new IntersectionObserver(es=>es[0].isIntersecting&&more(),{rootMargin:"1200px"}).observe($("#end"));
}).catch(()=>{$("#tot").textContent="The slab list did not load. Refresh the page to try again."});
/* keeps a copy of the site for when there is no signal (sw.js) */
if("serviceWorker" in navigator&&location.protocol==="https:")navigator.serviceWorker.register("sw.js").catch(()=>{});
/* "Get the app": only for people who haven't installed it. Android browsers say when they can install it;
   iPhones have no such prompt, so they get the two steps instead. */
{const btn=$("#install"),app=matchMedia("(display-mode: standalone)").matches||navigator.standalone;
  const ios=/iphone|ipad|ipod/i.test(navigator.userAgent)||(/macintosh/i.test(navigator.userAgent)&&navigator.maxTouchPoints>1);
  let offer=null;
  if(!app){if(ios)btn.hidden=false;
    addEventListener("beforeinstallprompt",e=>{e.preventDefault();offer=e;btn.hidden=false});
    addEventListener("appinstalled",()=>btn.hidden=true)}
  btn.addEventListener("click",async()=>{if(!offer){$("#ioshow").showModal();return}
    offer.prompt();await offer.userChoice;offer=null;btn.hidden=true})}   /* the browser only lets us ask once per visit */
/* Submit a cert: the number goes to the same ntfy inbox the Yu-Gi-Oh! gallery uses, so the scanner reads it
   and the daily update adds it if it turns out to be football. */
const LEADS="ygo-slab-leads-de80f655be";
const sendLead=(c,h=["https://ntfy.envs.net","https://ntfy.mzte.de"])=>h.length?fetch(h[0]+"/"+LEADS,{method:"POST",body:c}).then(r=>{if(!r.ok)throw 0}).catch(()=>sendLead(c,h.slice(1))):Promise.reject();
{const d=$("#submit"),inp=$("#certin"),msg=$("#certmsg"),btn=$("#certform .main");
document.addEventListener("click",e=>{const sb=e.target.closest("[data-submit]");if(sb){msg.textContent="";inp.value=sb.dataset.cert||"";d.showModal();showSent();history.pushState({...history.state,sc:1},"")}else if(e.target===d||e.target.closest("[data-unsubmit]"))d.close()});
d.addEventListener("close",()=>{if(history.state&&history.state.sc)history.back()});
addEventListener("popstate",()=>{if(d.open&&!(history.state&&history.state.sc))d.close()});
$("#certform").addEventListener("submit",e=>{e.preventDefault();const v=inp.value.replace(/\D/g,"");
  if(!/^\d{6,7}$/.test(v)){msg.textContent="That should be a 6 or 7-digit cert number.";return}
  if(D.some(x=>x.c===+v)){msg.textContent="We already have that one. Search its number to see it.";return}
  btn.disabled=true;msg.textContent="Sending…";
  const tag=window.topBins.tag||deviceTag;
  sendLead(tag?`${v} |  | u:${tag}`:v).then(()=>{addSent([{c:+v,t:Date.now(),g:tag}]);changed();paintSent();inp.value="";msg.textContent=`Thanks! ${v} is queued. If it’s a football card it usually appears within 15 minutes, when our scanner is awake.`},
    ()=>msg.textContent="Couldn’t send. Please try again later.").finally(()=>btn.disabled=false)})}
/* an installed app or an old tab can stay open for days: reload when the site has moved on.
   Bump the ?v= numbers in index.html whenever app.js, share.js or style.css change. */
const VER=document.querySelector('script[src^="app.js"]').getAttribute("src");
document.addEventListener("visibilitychange",()=>{if(document.visibilityState!=="visible")return;
  fetch("index.html",{cache:"no-store"}).then(r=>r.ok?r.text():"").then(h=>{if(h.includes('src="app.js')&&!h.includes(`src="${VER}"`))location.reload()}).catch(()=>{})});
}
