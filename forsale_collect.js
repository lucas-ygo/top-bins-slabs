// Collects ACE football listings from eBay UK's public search pages. Run it in a browser tab that is on
// www.ebay.co.uk. It reads logged out (no cookies sent), one page every 20 s (about 25 minutes in all), and stops
// if eBay refuses or shows a challenge: leave it then, do not try to get round it. Once a day at most.
// When window.__done is 1: window.__F holds the rows for for_sale.py, window.__S what eBay reported per search.
window.__L = {}; window.__S = []; window.__done = 0;
(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const parse = h => [...new DOMParser().parseFromString(h, "text/html").querySelectorAll("li.s-card, li.s-item")].map(e => {
    const a = e.querySelector('a[href*="/itm/"]'), m = a && a.getAttribute("href").match(/\/itm\/(\d{11,13})/);
    if (!m) return null;
    const t = (e.querySelector(".s-card__title, .s-item__title") || {}).textContent || "";
    const pr = ((e.querySelector(".s-card__price, .s-item__price") || {}).textContent || "").trim();
    const img = e.querySelector("img.s-card__image, .s-item__image img, img");
    const all = e.textContent, a = /\d+\s*bids?\b/.test(all) ? 1 : 0;
    const row = { id: m[1], t: t.replace(/Opens in a new window or tab|New listing/gi, "").trim(), pr, a,
      img: img && (img.getAttribute("src") || img.getAttribute("data-src")) };
    const left = all.match(/((?:\d+d\s*)?(?:\d+h\s*)?(?:\d+m\s*)?(?:\d+s\s*)?)left/);
    if (a && left && /\d/.test(left[1])) {
      const n = u => +((left[1].match(new RegExp("(\\d+)" + u)) || [])[1] || 0);
      row.e = Math.round(Date.now() / 1000) + n("d") * 86400 + n("h") * 3600 + n("m") * 60 + n("s");
    }
    const bin = a && all.match(/£([\d,]+\.\d\d)\s*Buy (?:it|It) now/i);
    if (bin) row.b = parseFloat(bin[1].replace(/,/g, ""));
    return row;
  }).filter(Boolean);
  // [search, how many result pages, extra URL parameters]
  const searches = [];
  for (const q of ["ACE 10 topps", "ACE 10 panini", "ACE 9 topps", "ACE 9 panini"]) searches.push([q, 4, "&_sop=10"], [q, 2, "&LH_Auction=1&_sop=1"]);
  for (const q of ["ACE graded football card", "ACE grading football", "ACE 10 football", "ACE 9 football"]) searches.push([q, 2, "&_sop=10"], [q, 1, "&LH_BIN=1&_sop=15"]);
  for (const q of ["ACE 8 topps", "ACE 8 panini", "ACE 10 premier league", "ACE 10 champions league", "ACE 10 futera", "ACE 10 match attax",
    "messi ACE 10", "ronaldo ACE 10", "mbappe ACE 10", "yamal ACE 10", "haaland ACE 10", "bellingham ACE 10", "salah ACE 10", "saka ACE 10", "palmer ACE 10"])
    searches.push([q, 1, "&_sop=10"]);
  stop: for (const [q, pages, extra] of searches) {
    for (let page = 1; page <= pages; page++) {
      const r = await fetch("/sch/i.html?_nkw=" + encodeURIComponent(q) + "&_sacat=261328&_ipg=240&_pgn=" + page + extra, { credentials: "omit" });
      const h = await r.text(), rows = parse(h);
      const total = (h.match(/srp-controls__count-heading[^>]*>(?:<[^>]+>)*([\d,]+\+?)/) || [])[1] || "?";
      window.__S.push([q + extra, page, r.status, rows.length, total]);
      if (r.status !== 200 || /captcha|Pardon Our Interruption|verify yourself/i.test(h.slice(0, 4000))) { window.__S.push("STOP"); break stop; }
      rows.forEach(x => (window.__L[x.id] = x));
      await sleep(20000);
      if (rows.length < 200) break;
    }
  }
  const all = Object.values(window.__L);
  const ace = all.filter(x => /\bACE\b/i.test(x.t) && !/\b(PSA|BGS|CGC|SGC|TAG)\b/.test(x.t));
  const kept = ace.filter(x => /^£/.test(x.pr) &&
    !/pokemon|yu-?gi|one piece|lorcana|\bf1\b|formula|wwe|marvel|disney|star wars|\bnfl\b|\bnba\b|basketball|darts|ufc|baseball|slab ?guard|stand|protector/i.test(x.t));
  window.__S.push({ seen: all.length, notAce: all.length - ace.length, otherSportOrJunk: ace.length - kept.length, kept: kept.length });
  window.__F = kept.map(x => ({ id: x.id, t: x.t, p: parseFloat(x.pr.replace(/[£,]/g, "")), a: x.a, e: x.e, b: x.b, img: x.img }));
  window.__done = 1;
})();
