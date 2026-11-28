"""Self-contained HTML dashboard (also served as the GitHub Pages site)."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from html import escape
from pathlib import Path

from . import api, config

AIRPORT_NAMES = {"SEA": "Seattle"}


def write(cfg: dict, fares: list[dict], deals: list[dict], demo: bool = False) -> Path:
    path = config.HOME / ("report-demo.html" if demo else "report.html")
    deal_set = {d["dest"]: d for d in deals}
    keep = ("dest", "city", "country", "country_code", "price", "depart", "return", "days", "stops",
            "airline", "link", "google", "prev", "trend", "low30")
    rows = [{k: f.get(k) for k in keep} | {"deal": f["dest"] in deal_set,
                                           "reasons": deal_set.get(f["dest"], {}).get("reasons", [])}
            for f in fares]
    by_dest = {r["dest"]: r for r in rows}
    watch = [{"dest": c, "target": t, "city": (by_dest.get(c) or {}).get("city") or api.places().get(c, {}).get("city", c),
              "price": (by_dest.get(c) or {}).get("price")} for c, t in sorted(cfg["watch"].items())]
    meta = {
        "origin": cfg["origin"],
        "originName": AIRPORT_NAMES.get(cfg["origin"], cfg["origin"]),
        "demo": demo,
        "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "trip": ("Round trip" if cfg["trip"] == "round_trip" else "One way")
                + (f", {cfg['min_trip_days']}–{cfg['max_trip_days']} days" if cfg["trip"] == "round_trip" else ""),
        "stops": "Nonstop only" if cfg["max_stops"] == 0 else f"Up to {cfg['max_stops']} stop each way",
        "rt": cfg["trip"] == "round_trip",
        "months": cfg["months_ahead"],
        "limits": {"domestic": cfg["max_price_domestic"], "intl": cfg["max_price_international"]},
    }
    payload = json.dumps({"rows": rows, "watch": watch, "meta": meta}).replace("<", "\\u003c")
    title = f"{meta['originName']} Flight Deals"
    path.write_text(TEMPLATE.replace("__DATA__", payload).replace("__TITLE__", escape(title)), encoding="utf-8")
    return path


TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>__TITLE__</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@500;700&family=Space+Grotesk:wght@500;700&display=swap">
<style>
/* Layout: departures-board feel. Summary strip, then deal "boarding cards", watchlist, full board table. */
:root{
  --bg:#eef2f6; --surface:#ffffff; --ink:#132030; --muted:#5d6b7c; --line:#d6dde6;
  --accent:#b85c00; --accent-soft:#fbeedd; --good:#1d7a4d; --good-soft:#e1f3ea; --bad:#b3372e;
  --display:"Space Grotesk",system-ui,sans-serif; --body:Inter,system-ui,-apple-system,"Segoe UI",sans-serif;
  --mono:"JetBrains Mono",ui-monospace,Consolas,monospace;
  color-scheme:light;
}
@media (prefers-color-scheme:dark){:root{
  --bg:#0e151e; --surface:#16202b; --ink:#e6edf4; --muted:#8e9cad; --line:#263342;
  --accent:#ffad5a; --accent-soft:#3a2811; --good:#5fd49a; --good-soft:#123326; --bad:#ff8a80; color-scheme:dark}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 var(--body)}
.wrap{max-width:1080px;margin:0 auto;padding-block:28px 48px;
  padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));
  display:grid;gap:28px}
.wrap>*,section>*{min-width:0}
.wrap,section{grid-template-columns:minmax(0,1fr)}
header{display:grid;gap:6px}
.eyebrow{font:600 12px/1 var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--accent)}
h1{font:700 clamp(28px,5vw,40px)/1.1 var(--display);margin:0;text-wrap:balance}
h2{font:700 19px/1.2 var(--display);margin:0}
.meta{color:var(--muted);font-size:14px;display:flex;flex-wrap:wrap;gap:4px 14px}
.demo{background:var(--accent-soft);color:var(--accent);border-radius:8px;padding:10px 14px;font-weight:600}
.strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:1px;background:var(--line);
  border:1px solid var(--line);border-radius:12px;overflow:hidden}
.stat{background:var(--surface);padding:14px 16px;display:grid;gap:2px;min-width:0}
.stat .k{font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.06em}
.stat .v{font:700 24px/1.2 var(--mono)}
.stat .s{font-size:13px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
section{display:grid;gap:12px}
.sechead{display:flex;align-items:baseline;justify-content:space-between;gap:12px;flex-wrap:wrap}
.sechead p{margin:0;color:var(--muted);font-size:13px}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:14px 16px;display:grid;gap:8px;min-width:0}
.card .top{display:flex;justify-content:space-between;align-items:flex-start;gap:8px}
.code{font:700 22px/1 var(--mono);letter-spacing:.04em}
.city{font-size:14px;color:var(--muted);margin-top:4px}
.price{font:700 26px/1 var(--mono);color:var(--accent);text-align:right}
.per{font-size:11px;color:var(--muted);text-align:right;text-transform:uppercase;letter-spacing:.06em}
.delta{font:500 12px/1.4 var(--mono);text-align:right}
.delta.down{color:var(--good)} .delta.up{color:var(--bad)} .delta.flat{color:var(--muted)}
.when{font-size:13px;color:var(--muted)}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip{background:var(--good-soft);color:var(--good);border-radius:999px;padding:2px 9px;font-size:12px;font-weight:500}
.links{display:flex;gap:14px;font-size:13px}
a{color:var(--accent);text-underline-offset:2px} a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
svg.spark{width:100%;height:34px;display:block}
.watch{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:10px}
.w{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:12px 14px;display:grid;gap:6px}
.w .row{display:flex;justify-content:space-between;gap:8px;font-size:14px}
.w .row b{font-family:var(--mono)}
.bar{height:6px;border-radius:3px;background:var(--line);overflow:hidden}
.bar i{display:block;height:100%;background:var(--accent)}
.bar i.hit{background:var(--good)}
.filters{display:flex;flex-wrap:wrap;gap:8px}
input,select{font:inherit;font-size:14px;padding:7px 10px;border:1px solid var(--line);border-radius:8px;background:var(--surface);color:var(--ink);min-width:0}
#q{flex:1 1 200px}
.tablebox{overflow-x:auto;border:1px solid var(--line);border-radius:12px;background:var(--surface)}
table{width:100%;border-collapse:collapse;min-width:640px;font-size:14px}
th,td{text-align:left;padding:9px 12px;border-bottom:1px solid var(--line);white-space:nowrap}
tr:last-child td{border-bottom:0}
th button{all:unset;cursor:pointer;font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.06em}
th button[aria-sort]{color:var(--ink)}
td.num{font-family:var(--mono);text-align:right;font-variant-numeric:tabular-nums} th.num{text-align:right}
td .sub{color:var(--muted);font-size:13px}
tr.isdeal td:first-child{box-shadow:inset 3px 0 var(--good)}
.mono{font-family:var(--mono)}
.notrend{height:34px;display:flex;align-items:center;font-size:12px;color:var(--muted)}
.empty{color:var(--muted);background:var(--surface);border:1px dashed var(--line);border-radius:12px;padding:18px}
footer{color:var(--muted);font-size:13px;max-width:70ch}
@media (prefers-reduced-motion:no-preference){.card,.w{transition:border-color .15s}.card:hover{border-color:var(--accent)}}
</style></head>
<body><div class="wrap">
<header>
  <div class="eyebrow" id="eyebrow"></div>
  <h1 id="h1"></h1>
  <div class="meta" id="meta"></div>
</header>
<div class="demo" id="demo" hidden>Demo data. These fares are made up so the site can be tested. Real prices show up once the Travelpayouts token is added to the repo secrets.</div>
<div class="strip" id="strip"></div>
<section><div class="sechead"><h2>Today's deals</h2><p id="dealnote"></p></div><div class="cards" id="deals"></div></section>
<section><div class="sechead"><h2>Watchlist</h2><p>Target price per destination</p></div><div class="watch" id="watch"></div></section>
<section>
  <div class="sechead"><h2>Every destination</h2><p id="count"></p></div>
  <div class="filters">
    <input id="q" type="search" placeholder="Search city, country or code" aria-label="Search destinations">
    <select id="scope" aria-label="Region"><option value="">Everywhere</option><option value="dom">Domestic (US)</option><option value="intl">International</option></select>
    <input id="max" type="number" inputmode="numeric" placeholder="Max $" aria-label="Maximum price" style="width:110px">
    <select id="mon" aria-label="Departure month"><option value="">Any month</option></select>
  </div>
  <div class="tablebox"><table><thead><tr id="thead"></tr></thead><tbody id="tb"></tbody></table></div>
</section>
<footer>Fares come from Aviasales' cache of searches people made in roughly the last 48 hours, so a fare may already be gone. Check it on Google Flights before you book.</footer>
</div>
<script>
const {rows:R, watch:W, meta:M} = __DATA__;
const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const usd = n => "$" + Math.round(n).toLocaleString("en-US");
const fmtD = d => d ? new Date(d + "T12:00:00").toLocaleDateString("en-US", {month:"short", day:"numeric"}) : "";
const dates = f => f.return ? `${fmtD(f.depart)} – ${fmtD(f.return)} · ${f.days}d` : `${fmtD(f.depart)} one way`;
const stops = n => n ? `${n} stop` : "Nonstop";
const intl = f => f.country_code !== "US";
function delta(f){
  if (f.prev == null) return {cls:"flat", txt:"new"};
  const d = f.price - f.prev;
  if (Math.abs(d) < 1) return {cls:"flat", txt:"no change"};
  return d < 0 ? {cls:"down", txt:`▼ ${usd(-d)}`} : {cls:"up", txt:`▲ ${usd(d)}`};
}
function spark(t){
  if (!t || t.length < 2) return `<div class="notrend">Price trend builds up over the next few days</div>`;
  const lo = Math.min(...t), hi = Math.max(...t), span = hi - lo || 1;
  const pts = t.map((p, i) => [i / (t.length - 1) * 96 + 2, 30 - (p - lo) / span * 26]);
  const line = pts.map(p => p.join(",")).join(" ");
  const last = pts[pts.length - 1];
  return `<svg class="spark" viewBox="0 0 100 34" preserveAspectRatio="none" role="img" aria-label="30-day low ${usd(lo)}, high ${usd(hi)}">
    <polygon points="2,32 ${line} 98,32" fill="var(--accent-soft)"/><polyline points="${line}" fill="none" stroke="var(--accent)" stroke-width="1.5" vector-effect="non-scaling-stroke"/>
    <circle cx="${last[0]}" cy="${last[1]}" r="2.2" fill="var(--accent)"/></svg>`;
}
const links = f => `<span class="links"><a href="${esc(f.google)}" target="_blank" rel="noopener">Google Flights</a>${f.link && f.link.startsWith("https://") ? `<a href="${esc(f.link)}" target="_blank" rel="noopener">Aviasales</a>` : ""}</span>`;

// header
$("#eyebrow").textContent = `${M.origin} · Daily fare check`;
$("#h1").textContent = `Cheap flights from ${M.originName}`;
const upd = new Date(M.updated);
$("#meta").innerHTML = [`Updated ${upd.toLocaleString("en-US",{weekday:"short",month:"short",day:"numeric",hour:"numeric",minute:"2-digit"})}`,
  M.trip, M.stops, `Next ${M.months} months`].map(s => `<span>${esc(s)}</span>`).join("");
$("#demo").hidden = !M.demo;

// summary strip
const best = R[0], bestIntl = R.find(intl), deals = R.filter(f => f.deal), drops = R.filter(f => f.prev != null && f.price < f.prev);
const stat = (k, v, s) => `<div class="stat"><span class="k">${esc(k)}</span><span class="v">${esc(v)}</span><span class="s">${esc(s)}</span></div>`;
$("#strip").innerHTML = [
  best ? stat(M.rt ? "Cheapest round trip" : "Cheapest one way", usd(best.price), `${best.city} · ${fmtD(best.depart)}`) : stat("Cheapest anywhere", "–", "No fares found"),
  bestIntl ? stat("Cheapest international", usd(bestIntl.price), `${bestIntl.city}, ${bestIntl.country}`) : stat("Cheapest international", "–", ""),
  stat("Deals today", deals.length, `US ≤ ${usd(M.limits.domestic)} · Intl ≤ ${usd(M.limits.intl)}`),
  stat("Cheaper than last check", drops.length, `of ${R.length} destinations`),
].join("");

// deals
$("#dealnote").textContent = deals.length ? "Matches your price rules" : "";
$("#deals").innerHTML = deals.length ? deals.map(f => { const d = delta(f); return `
  <article class="card">
    <div class="top"><div><div class="code">${esc(f.dest)}</div><div class="city">${esc(f.city)}${f.country && intl(f) ? ", " + esc(f.country) : ""}</div></div>
      <div><div class="price">${usd(f.price)}</div><div class="per">${M.rt ? "round trip" : "one way"}</div><div class="delta ${d.cls}">${esc(d.txt)}</div></div></div>
    ${spark(f.trend)}
    <div class="when">${esc(dates(f))} · ${esc(stops(f.stops))}${f.airline ? " · " + esc(f.airline) : ""}</div>
    <div class="chips">${f.reasons.map(r => `<span class="chip">${esc(r)}</span>`).join("")}</div>
    ${links(f)}
  </article>`}).join("") : `<div class="empty">No fares match your rules today. The full list is below.</div>`;

// watchlist
$("#watch").innerHTML = W.length ? W.map(w => {
  const hit = w.price != null && w.price <= w.target;
  const pct = w.price == null ? 0 : Math.min(100, w.target / w.price * 100);
  return `<div class="w"><div class="row"><span><b>${esc(w.dest)}</b> ${esc(w.city)}</span><span>target <b>${usd(w.target)}</b></span></div>
    <div class="bar"><i class="${hit ? "hit" : ""}" style="width:${pct}%"></i></div>
    <div class="row"><span class="sub" style="color:var(--muted)">${w.price == null ? "No fare found this check" : hit ? "At or under target" : usd(w.price - w.target) + " above target"}</span><b>${w.price == null ? "–" : usd(w.price)}</b></div></div>`;
}).join("") : `<div class="empty">No watchlist yet. Add one with <span class="mono">python -m flightwatch watch add HNL 300</span>.</div>`;

// table
const cols = [["city","Destination"],["price", M.rt ? "Round trip" : "One way", 1],["chg","Change",1],["low30","30-day low",1],["depart","Dates"],["stops","Stops"],["airline","Airline"],[null,"Book"]];
let sk = "price", sd = 1;
const months = [...new Set(R.map(f => f.depart.slice(0,7)))].sort();
$("#mon").innerHTML += months.map(m => `<option value="${m}">${new Date(m + "-15").toLocaleDateString("en-US",{month:"long",year:"numeric"})}</option>`).join("");
function head(){
  $("#thead").innerHTML = cols.map(([k, l, n]) => `<th class="${n ? "num" : ""}">${k ? `<button data-k="${k}" ${k === sk ? `aria-sort="${sd > 0 ? "ascending" : "descending"}"` : ""}>${l}${k === sk ? (sd > 0 ? " ↑" : " ↓") : ""}</button>` : `<span style="font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.06em">${l}</span>`}</th>`).join("");
  document.querySelectorAll("th button").forEach(b => b.onclick = () => { sd = sk === b.dataset.k ? -sd : 1; sk = b.dataset.k; draw(); });
}
function draw(){
  const q = $("#q").value.trim().toLowerCase(), sc = $("#scope").value, mx = +$("#max").value || Infinity, mo = $("#mon").value;
  const val = f => sk === "chg" ? (f.prev == null ? 0 : f.price - f.prev) : f[sk];
  const list = R.filter(f => (f.city + " " + f.country + " " + f.dest).toLowerCase().includes(q) && f.price <= mx
      && (!sc || (sc === "intl") === intl(f)) && (!mo || f.depart.startsWith(mo)))
    .sort((a, b) => (val(a) > val(b) ? 1 : val(a) < val(b) ? -1 : 0) * sd);
  $("#count").textContent = `${list.length} of ${R.length}`;
  $("#tb").innerHTML = list.map(f => { const d = delta(f); return `<tr class="${f.deal ? "isdeal" : ""}">
    <td><span class="mono">${esc(f.dest)}</span> ${esc(f.city)} <span class="sub">${esc(f.country)}</span></td>
    <td class="num">${usd(f.price)}</td><td class="num"><span class="delta ${d.cls}">${esc(d.txt)}</span></td>
    <td class="num">${usd(f.low30)}</td><td>${esc(dates(f))}</td><td>${esc(stops(f.stops))}</td><td>${esc(f.airline)}</td><td>${links(f)}</td></tr>`}).join("")
    || `<tr><td colspan="8" class="sub">Nothing matches these filters.</td></tr>`;
  head();
}
["#q","#scope","#max","#mon"].forEach(s => $(s).addEventListener("input", draw));
draw();
</script></body></html>"""
