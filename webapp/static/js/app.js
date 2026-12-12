// Shared across all pages. Currently no global behavior needed --
// page-specific logic lives in chat.js / forecast.js.

// ?ticker=XYZ carries the current company between pages (e.g. Stock -> Invest plan).
(function () {
  var t = new URLSearchParams(location.search).get("ticker");
  if (!t) return;
  t = t.trim().toUpperCase().slice(0, 20);
  ["#ticker", "#insTicker", "#inv_ticker", "#tplTicker", "#optionsTicker", "#sim_ticker",
   "#valuationTicker", "#newsTicker", "#tk_ticker", "#en_ticker", "#ex_ticker"].forEach(function (sel) {
    var el = document.querySelector(sel);
    if (el) el.value = t;
  });
})();
