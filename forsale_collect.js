// Collects ACE football listings from eBay UK's public search pages. Run it in a browser tab that is on
// www.ebay.co.uk. It reads logged out (no cookies sent), six pages, 20 s apart, and stops if eBay refuses or
// shows a challenge: leave it then, do not try to get round it. Run no more often than the Yu-Gi-Oh! refresh.
// When window.__done is 1, window.__F holds the rows: save [{id,t,p,a,img}] as raw.json for for_sale.py.
window.__L = {}; window.__S = []; window.__done = 0;
(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const parse = h => [...new DOMParser().parseFromString(h, "text/html").querySelectorAll("li.s-card, li.s-item")].map(e => {
    const a = e.querySelector('a[href*="/itm/"]'), m = a && a.getAttribute("href").match(/\/itm\/(\d{11,13})/);
    if (!m) return null;
    const t = (e.querySelector(".s-card__title, .s-item__title") || {}).textContent || "";
    const pr = ((e.querySelector(".s-card__price, .s-item__price") || {}).textContent || "").trim();
    const img = e.querySelector("img.s-card__image, .s-item__image img, img");
    return { id: m[1], t: t.replace(/Opens in a new window or tab|New listing/gi, "").trim(), pr,
      a: /\d+\s*bids?\b/.test(e.textContent) ? 1 : 0, img: img && (img.getAttribute("src") || img.getAttribute("data-src")) };
  }).filter(Boolean);
  for (const q of ["ACE 10 topps", "ACE 10 panini", "ACE 9 topps", "ACE 9 panini", "ACE graded football card", "ACE 8 topps"]) {
    const r = await fetch("/sch/i.html?_nkw=" + encodeURIComponent(q) + "&_sacat=261328&_ipg=240&_sop=10", { credentials: "omit" });
    const h = await r.text(), rows = parse(h);
    window.__S.push([q, r.status, rows.length]);
    if (r.status !== 200 || !rows.length || /captcha|Pardon Our Interruption/i.test(h.slice(0, 4000))) { window.__S.push("STOP"); break; }
    rows.forEach(x => (window.__L[x.id] = x));
    await sleep(20000);
  }
  window.__F = Object.values(window.__L)
    .filter(x => /\bACE\b/i.test(x.t) && !/\b(PSA|BGS|CGC|SGC|TAG)\b/.test(x.t) && /^£/.test(x.pr) &&
      !/pokemon|yu-?gi|one piece|lorcana|\bf1\b|formula|wwe|marvel|disney|star wars|\bnfl\b|\bnba\b|basketball|darts|ufc|baseball|slab ?guard|stand|protector/i.test(x.t))
    .map(x => ({ id: x.id, t: x.t, p: parseFloat(x.pr.replace(/[£,]/g, "")), a: x.a, img: x.img }));
  window.__done = 1;
})();
