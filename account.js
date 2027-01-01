/* Optional Google sign-in: keeps saved slabs, owned slabs, the look and your picture the same on every device.
   It uses the same Firebase project as the Yu-Gi-Oh! gallery, but its own collection, topbins/<user id>,
   so the two sites' data never mix. Nothing is loaded from Google until someone taps the account button
   (or has signed in here before). The key below is a public web key: access is limited by Firestore rules. */
"use strict";
{
const btn=document.querySelector("#acct"),dlg=document.querySelector("#acctd"),ICON=btn.innerHTML;
const CFG={apiKey:"AIzaSyC92so7oQUI_6ISRMd0UfpQbpP3xjzi7eI",authDomain:"ace-ygo-gallery.firebaseapp.com",projectId:"ace-ygo-gallery",appId:"1:940936261046:web:025643708f624597bf2517"};
const SDK="https://www.gstatic.com/firebasejs/13.1.0/",MAX=5000;
const ls=(k,v)=>{try{if(v===undefined)return localStorage.getItem(k);v===null?localStorage.removeItem(k):localStorage.setItem(k,v)}catch(e){}return null};
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let fb=null,user=null,unsub=null,first=true,tmr=0,busy=false,error="",edits=0;
const ref=()=>fb.fs.doc(fb.db,"topbins",user.uid);
const nums=a=>Array.isArray(a)?a.map(Number).filter(Number.isInteger):[];

/* your own picture, if you have uploaded one: a small square JPEG kept with the rest of your data. Only you see it. */
const okPic=s=>typeof s==="string"&&/^data:image\/jpeg;base64,[A-Za-z0-9+\/=]+$/.test(s)?s:"";
const picture=()=>user?okPic(ls("topBinsPic"))||user.photoURL||"":"";
const img=src=>`<img alt="" referrerpolicy="no-referrer" src="${esc(src)}">`;

function paint(){btn.classList.toggle("on",!!user);
  btn.innerHTML=picture()?img(picture()):ICON;
  const t=user?"Your account: signed in as "+(user.email||user.displayName||"you"):"Sign in with Google";btn.title=t;btn.setAttribute("aria-label",t)}

function push(){clearTimeout(tmr);tmr=setTimeout(()=>{if(!user||first)return;const v=window.topBins.get(),n=edits;
  const doc={fav:v.fav.slice(0,MAX),own:v.own.slice(0,MAX),look:v.look,updated:Date.now()},to=ref(),pic=okPic(ls("topBinsPic"));
  if(pic)doc.pic=pic;
  /* if the database rules do not allow the sent-certs list yet, save the rest without it */
  fb.fs.setDoc(to,{...doc,sub:v.sent.slice(0,200)}).catch(e=>{if(e.code!=="permission-denied")throw e;return fb.fs.setDoc(to,doc)})
    .then(()=>{error="";if(n===edits)ls("topBinsUnsent",null)},fail)},600)}

function fail(){error="Your slabs are saved on this device, but syncing is not working right now.";if(dlg.open)open()}

function listen(){const uid=user.uid;first=true;
  unsub=fb.fs.onSnapshot(ref(),snap=>{
    /* an empty offline copy is not the real cloud data: never merge or overwrite until the server has answered */
    if(first&&snap.metadata.fromCache)return;
    /* while a change made here is still on its way up, don't let an older cloud copy undo it */
    if(!first&&(snap.metadata.hasPendingWrites||ls("topBinsUnsent")==="1"))return;
    const d=snap.exists()?snap.data():null,here=window.topBins.get();
    const there={fav:nums(d&&d.fav),own:nums(d&&d.own),look:d&&d.look||"",sent:d&&Array.isArray(d.sub)?d.sub:[]};
    if(first){first=false;error="";
      /* first time for this account here, or changes not yet sent: keep everything from both sides */
      const merge=ls("topBinsSynced")!==uid||ls("topBinsUnsent")==="1"||!d;
      /* the picture is one thing, not a list: the cloud's wins unless one chosen here has not been sent yet */
      if(!(ls("topBinsSynced")===uid&&ls("topBinsUnsent")==="1"))setPic(d&&d.pic);
      if(merge){window.topBins.set({fav:[...new Set([...there.fav,...here.fav])],own:[...new Set([...there.own,...here.own])],look:there.look||here.look,sent:there.sent});edits++;ls("topBinsUnsent","1");push()}
      else window.topBins.set(there);
      ls("topBinsSynced",uid);return}
    if(d){window.topBins.set(there);setPic(d.pic)}},fail)}

function setPic(p){p=okPic(p);if(p===(ls("topBinsPic")||""))return;ls("topBinsPic",p||null);paint();if(dlg.open)open()}
/* Choosing which part of a photo to use: drag it about and zoom, then the square in view is shrunk and saved
   (redrawing it also drops the location data phones add). */
const VIEW=520,OUT=192;
let crop=null;
function endCrop(){if(crop){URL.revokeObjectURL(crop.url);crop=null}}
async function startCrop(file){const url=URL.createObjectURL(file),im=new Image();
  try{im.src=url;await im.decode()}catch(e){URL.revokeObjectURL(url);throw e}
  endCrop();if(!user||!dlg.open){URL.revokeObjectURL(url);return}
  dlg.innerHTML=`<div class="acctbox"><h3>Position your picture</h3><p>Drag to move it. Pinch or use the slider to zoom.</p>
    <div class="cropbox"><canvas width="${VIEW}" height="${VIEW}" tabindex="0" aria-label="Your photo. Drag, or use the arrow keys, to move it."></canvas></div>
    <label class="zoomer">Zoom<input type="range" min="1" max="5" step="0.01" value="1"></label>
    <div class="acts"><button type="button" data-a="use">Save picture</button><button type="button" data-a="back">Cancel</button></div></div>`;
  const cv=dlg.querySelector("canvas"),range=dlg.querySelector("[type=range]"),w=im.naturalWidth,h=im.naturalHeight;
  /* k: zoom. x,y: how far the photo's middle is from the middle of the square, in canvas pixels */
  const c=crop={url,im,k:1,x:0,y:0,cv};
  const draw=()=>{const s=VIEW/Math.min(w,h)*c.k,mx=(w*s-VIEW)/2,my=(h*s-VIEW)/2;
    c.x=Math.max(-mx,Math.min(mx,c.x));c.y=Math.max(-my,Math.min(my,c.y));
    const g=cv.getContext("2d");g.fillStyle="#fff";g.fillRect(0,0,VIEW,VIEW);g.drawImage(im,(VIEW-w*s)/2+c.x,(VIEW-h*s)/2+c.y,w*s,h*s)};
  /* zoom to k keeping the point px,py (from the middle of the square) still */
  const zoom=(k,px=0,py=0)=>{k=Math.max(1,Math.min(5,k));c.x=px-(px-c.x)*k/c.k;c.y=py-(py-c.y)*k/c.k;c.k=k;range.value=k;draw()};
  const pts=new Map,at=e=>{const r=cv.getBoundingClientRect(),f=VIEW/r.width;return{x:(e.clientX-r.left)*f-VIEW/2,y:(e.clientY-r.top)*f-VIEW/2}};
  const mid=()=>{const[a,b]=[...pts.values()];return{x:(a.x+b.x)/2,y:(a.y+b.y)/2,d:Math.hypot(a.x-b.x,a.y-b.y)||1}};
  cv.onpointerdown=e=>{cv.setPointerCapture(e.pointerId);pts.set(e.pointerId,at(e))};
  cv.onpointermove=e=>{const p=pts.get(e.pointerId);if(!p)return;const was=pts.size===2?mid():null,n=at(e);pts.set(e.pointerId,n);
    if(was){const now=mid();c.x+=now.x-was.x;c.y+=now.y-was.y;zoom(c.k*now.d/was.d,now.x,now.y)}else if(pts.size===1){c.x+=n.x-p.x;c.y+=n.y-p.y;draw()}};
  cv.onpointerup=cv.onpointercancel=e=>pts.delete(e.pointerId);
  cv.onwheel=e=>{e.preventDefault();const p=at(e);zoom(c.k*(e.deltaY<0?1.1:1/1.1),p.x,p.y)};
  cv.onkeydown=e=>{const m={ArrowLeft:[-20,0],ArrowRight:[20,0],ArrowUp:[0,-20],ArrowDown:[0,20]}[e.key];if(!m)return;e.preventDefault();c.x+=m[0];c.y+=m[1];draw()};
  range.oninput=()=>zoom(+range.value);
  draw()}
function cropped(){const c=document.createElement("canvas");c.width=c.height=OUT;
  c.getContext("2d").drawImage(crop.cv,0,0,OUT,OUT);return c.toDataURL("image/jpeg",.85)}
function choose(p){ls("topBinsPic",p||null);error="";edits++;ls("topBinsUnsent","1");push();paint();open()}

/* a private page link, shown on this device only for one sign-in (matched by a scrambled copy of the address) */
const MINE="37bcdbb786aa59d7210e6f0320ebb46c803b698fe697ebec18d16ce56d812229",link=document.querySelector("#mine");
link.hidden=ls("topBinsMine")!=="1";
async function mine(u){const b=u&&u.email?await crypto.subtle.digest("SHA-256",new TextEncoder().encode(u.email.toLowerCase())):null;
  const ok=!!b&&[...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,"0")).join("")===MINE;
  ls("topBinsMine",ok?"1":null);link.hidden=!ok}

async function load(){if(fb)return fb;
  const [a,au,fs]=await Promise.all(["app","auth","firestore"].map(n=>import(SDK+"firebase-"+n+".js")));
  const app=a.initializeApp(CFG);fb={au,fs,auth:au.getAuth(app),db:fs.getFirestore(app)};
  au.onAuthStateChanged(fb.auth,u=>{user=u;window.topBins.tag="";
    if(u)crypto.subtle.digest("SHA-256",new TextEncoder().encode(u.uid)).then(h=>{window.topBins.tag=[...new Uint8Array(h)].map(x=>x.toString(16).padStart(2,"0")).join("").slice(0,16)});error="";unsub&&unsub();unsub=null;clearTimeout(tmr);paint();mine(u);
    if(u){ls("topBinsAccount","1");listen()}else{ls("topBinsAccount",null);ls("topBinsPic",null)}});
  return fb}

window.topBins.changed=()=>{edits++;ls("topBinsUnsent","1");push()};

/* a change arriving from another device must not wipe the positioning screen */
function open(){if(crop)return;const v=window.topBins.get();
  dlg.innerHTML=`<div class="acctbox"><h3>Your account</h3><p>Signed in as <b>${esc(user.email||"you")}</b>.</p>
    <div class="me">${picture()?img(picture()):ICON}<div class="acts"><label>${okPic(ls("topBinsPic"))?"Change picture":"Upload a picture"}<input type="file" accept="image/*" data-pic></label>${okPic(ls("topBinsPic"))?`<button type="button" data-a="nopic">${user.photoURL?"Use Google picture":"Remove picture"}</button>`:""}</div></div>
    <p>${v.fav.length} saved and ${v.own.length} owned. These and your look follow you to any device where you sign in.</p>
    <p role="status">${esc(error)}</p>
    <div data-sent class="sentlist"></div>
    <div class="acts"><button type="button" data-a="out">Sign out</button><button type="button" data-a="close">Close</button></div>
    <button type="button" class="lnk" data-a="wipe">Delete my synced data</button></div>`;
  if(!dlg.open)dlg.showModal();window.topBins.showSent()}

dlg.addEventListener("click",async e=>{const b=e.target.closest("[data-a]"),a=b?b.dataset.a:e.target===dlg?"close":"";if(!a)return;
  if(a==="close"){dlg.close();return}
  if(a==="nopic"){choose("");return}
  if(a==="back"){endCrop();open();return}
  if(a==="use"){const p=cropped();endCrop();choose(p);return}
  if(a==="wipe"){if(!confirm("Delete your saved slabs, owned slabs and picture from your account and sign out? This device keeps its copy."))return;
    unsub&&unsub();unsub=null;clearTimeout(tmr);
    try{await fb.fs.deleteDoc(ref())}catch(x){alert("Couldn't delete it. Please try again.");listen();return}
    ls("topBinsSynced",null);ls("topBinsUnsent",null)}
  dlg.close();try{await fb.au.signOut(fb.auth)}catch(x){}});

dlg.addEventListener("change",async e=>{if(!e.target.matches("[data-pic]"))return;const f=e.target.files[0];if(!f)return;
  try{await startCrop(f)}catch(x){alert("Couldn't read that picture. Try a JPG or PNG photo.")}});

dlg.addEventListener("close",endCrop);

btn.addEventListener("click",async()=>{if(busy)return;busy=true;
  try{const f=await load();await f.auth.authStateReady();
    if(f.auth.currentUser){user=f.auth.currentUser;open()}
    else await f.au.signInWithPopup(f.auth,new f.au.GoogleAuthProvider())}
  catch(e){const c=e&&e.code||"";
    if(c!=="auth/popup-closed-by-user"&&c!=="auth/cancelled-popup-request")
      alert(c==="auth/popup-blocked"?"Your browser blocked the sign-in window. Allow pop-ups for this site and try again.":"Couldn't sign in. If you opened this inside Instagram or another app, open it in your browser and try again.")}
  finally{busy=false}});
/* signed in here before: restore it quietly */
if(ls("topBinsAccount")==="1")load().catch(()=>{});
}
