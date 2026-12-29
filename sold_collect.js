// Reads the SOLD rows off one eBay UK search results page. Navigate to each URL in SOLD_URLS as a real page
// (fetch() does not return the "Sold <date>" text), then run this whole file on it. Rows add up in
// sessionStorage; the value returned says what this page gave. READ ONLY: never sign in, bid, buy or change
// anything, and stop at a sign-in page, captcha, 403 or challenge: do not try to get round it.
//
// SOLD_URLS (in order, 5 to 10 s apart, at most once a day), each on https://www.ebay.co.uk/sch/i.html with
// &_sacat=261328&LH_Sold=1&LH_Complete=1&_sop=13&_ipg=120 added:
//   ?_nkw=ACE+10+topps   ?_nkw=ACE+10+panini   ?_nkw=ACE+9+topps   ?_nkw=ACE+graded+football+card
//
// Afterwards, save JSON.parse(sessionStorage.tbSold) values as raw.json for sold.py. A row with "boa": 1 was a
// Best Offer that was accepted and its search price is NOT what was paid: open https://www.ebay.co.uk/itm/<id>,
// set "p" to the FIRST pound amount after "SOLD" and add "paid": 1. If the page does not show it, leave the row
// as it is (the site then says it may have gone for less).
(() => {
  if (/signin\.ebay/.test(location.href) || /captcha|Pardon Our Interruption|verify yourself/i.test(document.body.innerText.slice(0, 4000)))
    return "STOP: sign-in or challenge page";
  const all = JSON.parse(sessionStorage.tbSold || "{}");
  let seen = 0, kept = 0;
  for (const e of document.querySelectorAll("li.s-card, li.s-item")) {
    const a = e.querySelector('a[href*="/itm/"]'), m = a && a.getAttribute("href").match(/\/itm\/(\d{11,13})/);
    const text = e.textContent, sold = text.match(/Sold\s+(\d{1,2})\s+([A-Z][a-z]{2})[a-z]*\s+(\d{4})/);
    if (!m || !sold) continue;                          // only rows eBay itself marks as sold, with a date
    seen++;
    const t = ((e.querySelector(".s-card__title, .s-item__title") || {}).textContent || "").replace(/Opens in a new window or tab|New listing/gi, "").trim();
    const pr = ((e.querySelector(".s-card__price, .s-item__price") || {}).textContent || "").trim();
    const img = e.querySelector("img.s-card__image, .s-item__image img, img");
    if (!/\bACE\b/i.test(t) || /\b(PSA|BGS|CGC|SGC|TAG)\b/.test(t) || !/^£[\d,]+(\.\d\d)?$/.test(pr) ||
      /pokemon|yu-?gi|one piece|lorcana|\bf1\b|formula|wwe|marvel|disney|star wars|\bnfl\b|\bnba\b|basketball|darts|ufc|baseball|slab ?guard|stand|protector/i.test(t)) continue;
    const month = "JanFebMarAprMayJunJulAugSepOctNovDec".indexOf(sold[2]) / 3 + 1;
    const row = { id: m[1], t, p: parseFloat(pr.replace(/[£,]/g, "")), d: `${sold[3]}-${String(month).padStart(2, "0")}-${sold[1].padStart(2, "0")}`,
      ty: /\d+\s*bids?\b/.test(text) ? "auction" : /best offer/i.test(text) ? "offer" : "fixed",
      img: img && (img.getAttribute("src") || img.getAttribute("data-src")) };
    if (/best offer accepted/i.test(text)) row.boa = 1;
    if (!(all[row.id] && all[row.id].paid)) all[row.id] = row;
    kept++;
  }
  sessionStorage.tbSold = JSON.stringify(all);
  return { soldOnPage: seen, footballRowsKept: kept, total: Object.keys(all).length };
})();
