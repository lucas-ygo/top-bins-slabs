/* A copy of the site for when there is no signal. Always the network first, so nobody is left on an old version;
   the copy is only used when the network fails. Card photos come from ACE and are not copied. */
const BOX="topbins-1";
self.addEventListener("install",()=>self.skipWaiting());
self.addEventListener("activate",e=>e.waitUntil(self.clients.claim()));
self.addEventListener("fetch",e=>{const r=e.request,u=new URL(r.url);
  if(r.method!=="GET"||u.origin!==location.origin||u.pathname.includes("/thumbs/"))return;
  e.respondWith(fetch(r).then(res=>{
    if(res.ok&&res.status===200){const copy=res.clone();e.waitUntil(caches.open(BOX).then(async c=>{
      /* one copy of each file: drop the one kept under an older ?v= number */
      await c.delete(u.origin+u.pathname,{ignoreSearch:true});await c.put(r,copy)}).catch(()=>{}))}
    return res},async err=>{const c=await caches.open(BOX),
      hit=await c.match(r)||await c.match(r,{ignoreSearch:true})||(r.mode==="navigate"?await c.match("./",{ignoreSearch:true})||await c.match("index.html",{ignoreSearch:true}):null);
      if(hit)return hit;throw err}))});
