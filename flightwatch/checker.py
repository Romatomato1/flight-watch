"""One monitoring pass: fetch -> record -> find deals -> notify -> write report."""
from __future__ import annotations

import time

from . import api, config, notify, report, store


def classify(cfg: dict, db, fare: dict) -> list[str]:
    reasons = []
    dest, price = fare["dest"], fare["price"]
    if dest in cfg["watch"] and price <= cfg["watch"][dest]:
        reasons.append(f"watch target ${cfg['watch'][dest]}")
    domestic = fare["country_code"] == "US"
    limit = cfg["max_price_domestic"] if domestic else cfg["max_price_international"]
    if price <= limit:
        reasons.append(f"under ${limit} {'domestic' if domestic else 'intl'}")
    med, n = store.recent_median(db, dest, before=int(time.time()) - 1)
    if med and n >= 3 and price <= med * (1 - cfg["drop_pct"] / 100):
        reasons.append(f"{round(100 * (1 - price / med))}% below its usual ${round(med)}")
    return reasons


def should_alert(cfg: dict, db, fare: dict) -> bool:
    prev = store.last_alert(db, fare["dest"])
    if not prev:
        return True
    cheaper = fare["price"] <= prev["price"] * 0.95
    stale = time.time() - prev["ts"] > cfg["realert_days"] * 86400
    return cheaper or stale


def run(demo: bool = False, quiet: bool = False) -> dict:
    cfg = config.load()
    db = store.connect(demo)
    try:
        fares = api.fetch_fares(cfg, demo=demo)
    except Exception as e:
        store.log_run(db, 0, 0, str(e))
        if not quiet:
            notify.toast("Flight Watch: check failed", str(e)[:200])
        raise

    deals = []
    for f in fares:
        f["prev"] = store.last_price(db, f["dest"])
        reasons = classify(cfg, db, f)       # compare against history *before* this run is recorded
        if reasons:
            f["reasons"] = reasons
            f["new"] = should_alert(cfg, db, f)
            deals.append(f)
    store.record(db, fares)
    for f in fares:
        f["trend"] = store.daily_lows(db, f["dest"])
        f["low30"] = min(f["trend"]) if f["trend"] else f["price"]

    new = [d for d in deals if d["new"]]
    for d in new:
        store.mark_alerted(db, d["dest"], d["price"])
    store.log_run(db, len(fares), len(new))

    path = report.write(cfg, fares, deals, demo=demo)
    if new and not quiet:
        top = new[:4]
        body = "\n".join(f"{d['city']} ${d['price']} ({d['depart'][5:]})" for d in top)
        if len(new) > 4:
            body += f"\n+{len(new) - 4} more"
        title = f"✈ {len(new)} cheap flight{'s' if len(new) > 1 else ''} from {cfg['origin']}"
        notify.toast(title, body, open_path=path)
        notify.ntfy(cfg, title, body)
    return {"fares": fares, "deals": deals, "new": new, "report": str(path)}
