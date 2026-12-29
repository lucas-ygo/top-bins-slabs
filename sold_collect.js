// Collects SOLD ACE football listings from eBay UK's public search pages. Run it in a browser tab that is on
// www.ebay.co.uk. It reads logged out (no cookies sent), 4 pages, one every 20 s, and stops if eBay asks for
// sign-in, refuses or shows a challenge: leave it then, do not sign in and do not try to get round it.
// Once a day at most. When window.__done is 1: window.__F holds the rows for sold.py, window.__S what happened.
window.__F = []; window.__S = []; window.__done = 0;
(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms)), all = {};
  const parse = h => [...new DOMParser().parseFromString(h, "text/html").querySelectorAll("li.s-card, li.s-item")].map(e => {
    const a = e.querySelector('a[href*="/itm/"]'), m = a && a.getAttribute("href").match(/\/itm\/(\d{11,13})/);
    const text = e.textContent, sold = text.match(/Sold\s+(\d{1,2})\s+([A-Z][a-z]{2})[a-z]*\s+(\d{4})/);
    if (!m || !sold) return null;                       // only rows eBay itself marks as sold, with a date
    const t = (e.querySelector(".s-card__title, .s-item__title") || {}).textContent || "";
    const pr = ((e.querySelector(".s-card__price, .s-item__price") || {}).textContent || "").trim();
    const img = e.querySelector("img.s-card__image, .s-item__image img, img");
    const month = "JanFebMarAprMayJunJulAugSepOctNovDec".indexOf(sold[2]) / 3 + 1;
    return { id: m[1], t: t.replace(/Opens in a new window or tab|New listing/gi, "").trim(), pr,
      d: `${sold[3]}-${String(month).padStart(2, "0")}-${sold[1].padStart(2, "0")}`,
      ty: /\d+\s*bids?\b/.test(text) ? "auction" : /best offer/i.test(text) ? "offer" : "fixed",
      img: img && (img.getAttribute("src") || img.getAttribute("data-src")) };
  }).filter(Boolean);
  for (const q of ["ACE 10 topps", "ACE 10 panini", "ACE 9 topps", "ACE graded football card"]) {
    const r = await fetch("/sch/i.html?_nkw=" + encodeURIComponent(q) + "&_sacat=261328&_ipg=240&LH_Sold=1&LH_Complete=1&_sop=13", { credentials: "omit" });
    const h = await r.text(), rows = parse(h), signin = /signin\.ebay/.test(r.url);
    window.__S.push([q, r.status, rows.length, signin ? "SIGN-IN ASKED" : ""]);
    if (signin || r.status !== 200 || /captcha|Pardon Our Interruption|verify yourself/i.test(h.slice(0, 4000))) { window.__S.push("STOP"); break; }
    rows.forEach(x => (all[x.id] = x));
    await sleep(20000);
  }
  const kept = Object.values(all).filter(x => /\bACE\b/i.test(x.t) && !/\b(PSA|BGS|CGC|SGC|TAG)\b/.test(x.t) && /^£[\d,.]+$/.test(x.pr) &&
    !/pokemon|yu-?gi|one piece|lorcana|\bf1\b|formula|wwe|marvel|disney|star wars|\bnfl\b|\bnba\b|basketball|darts|ufc|baseball|slab ?guard|stand|protector/i.test(x.t));
  window.__S.push({ seen: Object.keys(all).length, kept: kept.length });
  window.__F = kept.map(x => ({ id: x.id, t: x.t, p: parseFloat(x.pr.replace(/[£,]/g, "")), d: x.d, ty: x.ty, img: x.img }));
  window.__done = 1;
})();
