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
/* cut the middle square out of the chosen photo and shrink it (this also drops the location data phones add) */
async function shrink(file){const url=URL.createObjectURL(file),im=new Image();
  try{im.src=url;await im.decode();
    const s=Math.min(im.naturalWidth,im.naturalHeight),c=document.createElement("canvas");c.width=c.height=192;
    const g=c.getContext("2d");g.fillStyle="#fff";g.fillRect(0,0,192,192);
    g.drawImage(im,(im.naturalWidth-s)/2,(im.naturalHeight-s)/2,s,s,0,0,192,192);
    return c.toDataURL("image/jpeg",.82)}
  finally{URL.revokeObjectURL(url)}}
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

function open(){const v=window.topBins.get();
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
  if(a==="wipe"){if(!confirm("Delete your saved slabs, owned slabs and picture from your account and sign out? This device keeps its copy."))return;
    unsub&&unsub();unsub=null;clearTimeout(tmr);
    try{await fb.fs.deleteDoc(ref())}catch(x){alert("Couldn't delete it. Please try again.");listen();return}
    ls("topBinsSynced",null);ls("topBinsUnsent",null)}
  dlg.close();try{await fb.au.signOut(fb.auth)}catch(x){}});

dlg.addEventListener("change",async e=>{if(!e.target.matches("[data-pic]"))return;const f=e.target.files[0];if(!f)return;
  try{const p=await shrink(f);if(user)choose(p)}catch(x){alert("Couldn't read that picture. Try a JPG or PNG photo.")}});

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
