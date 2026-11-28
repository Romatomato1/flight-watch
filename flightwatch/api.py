"""Travelpayouts (Aviasales) Data API client + place-name lookup. Stdlib only.

Prices come from Aviasales' cache of real searches made in roughly the last 48h, so
they're good for spotting deals, but confirm the fare on the booking site before you trust it.
"""
from __future__ import annotations

import gzip
import json
import random
import time
import urllib.parse
import urllib.request
from datetime import date, datetime

from . import config

BASE = "https://api.travelpayouts.com"
UA = "flightwatch/1.0"


class ApiError(RuntimeError):
    pass


def _get(url: str, token: str | None = None, timeout: int = 30):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    if token:
        req.add_header("X-Access-Token", token)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            if r.headers.get("Content-Encoding") == "gzip":
                raw = gzip.decompress(raw)
    except urllib.error.HTTPError as e:
        if e.code == 401:
            raise ApiError("Travelpayouts rejected the token (401). Run: python -m flightwatch set-token <TOKEN>") from e
        raise ApiError(f"HTTP {e.code} from {url.split('?')[0]}") from e
    return json.loads(raw)


def months(n: int) -> list[str]:
    y, m = date.today().year, date.today().month
    out = []
    for i in range(n):
        yy, mm = divmod(m - 1 + i, 12)
        out.append(f"{y + yy}-{mm + 1:02d}")
    return out


def _prices_for_month(cfg: dict, month: str, unique: bool) -> list[dict]:
    params = {
        "origin": cfg["origin"],
        "departure_at": month,
        "currency": cfg["currency"],
        "sorting": "price",
        "unique": "true" if unique else "false",
        "one_way": "true" if cfg["trip"] == "one_way" else "false",
        "direct": "true" if cfg["max_stops"] == 0 else "false",
        "limit": 1000,
        "page": 1,
    }
    url = f"{BASE}/aviasales/v3/prices_for_dates?{urllib.parse.urlencode(params)}"
    data = _get(url, cfg["token"])
    if not data.get("success", True):
        raise ApiError(str(data.get("error") or data))
    return data.get("data") or []


def _trip_days(f: dict) -> int | None:
    if not f.get("return_at"):
        return None
    d1 = datetime.fromisoformat(f["departure_at"][:10])
    d2 = datetime.fromisoformat(f["return_at"][:10])
    return (d2 - d1).days


def fetch_fares(cfg: dict, demo: bool = False) -> list[dict]:
    """Cheapest acceptable fare per destination across the scan window."""
    raw: list[dict] = []
    if demo:
        raw = _demo_rows(cfg)
    else:
        if not cfg["token"]:
            raise ApiError("No Travelpayouts token yet. Get one free at travelpayouts.com, then: python -m flightwatch set-token <TOKEN>")
        for m in months(cfg["months_ahead"]):
            for unique in (True, False):
                raw.extend(_prices_for_month(cfg, m, unique))
                time.sleep(0.3)

    best: dict[str, dict] = {}
    for f in raw:
        dest = (f.get("destination") or "").upper()
        if not dest or dest == cfg["origin"] or dest in cfg["exclude"]:
            continue
        if f.get("transfers", 0) > cfg["max_stops"] or f.get("return_transfers", 0) > cfg["max_stops"]:
            continue
        if cfg["trip"] == "round_trip":
            days = _trip_days(f)
            if days is None or not (cfg["min_trip_days"] <= days <= cfg["max_trip_days"]):
                continue
        if dest not in best or f["price"] < best[dest]["price"]:
            best[dest] = f
    return [_normalize(cfg, f) for f in sorted(best.values(), key=lambda x: x["price"])]


def _normalize(cfg: dict, f: dict) -> dict:
    dest = f["destination"].upper()
    place = places().get(dest, {})
    dep = f["departure_at"][:10]
    ret = (f.get("return_at") or "")[:10]
    q = f"Flights from {cfg['origin']} to {dest} on {dep}" + (f" through {ret}" if ret else " one way")
    return {
        "dest": dest,
        "city": place.get("city", dest),
        "country": place.get("country", ""),
        "country_code": place.get("country_code", ""),
        "price": round(float(f["price"])),
        "depart": dep,
        "return": ret,
        "days": _trip_days(f),
        "airline": f.get("airline", ""),
        "stops": max(f.get("transfers", 0), f.get("return_transfers", 0)),
        "link": "https://www.aviasales.com" + f["link"] if f.get("link") else "",
        "google": "https://www.google.com/travel/flights?q=" + urllib.parse.quote(q),
    }


# ---------- place names (cached; public endpoints need no token) ----------
_PLACES: dict | None = None


def places() -> dict:
    global _PLACES
    if _PLACES is not None:
        return _PLACES
    cache = config.CACHE_DIR / "places.json"
    if cache.exists() and time.time() - cache.stat().st_mtime < 30 * 86400:
        _PLACES = json.loads(cache.read_text(encoding="utf-8"))
        return _PLACES
    try:
        countries = {c["code"]: c.get("name_translations", {}).get("en") or c["name"]
                     for c in _get(f"{BASE}/data/en/countries.json")}
        out = {}
        for c in _get(f"{BASE}/data/en/cities.json"):
            out[c["code"]] = {"city": c.get("name_translations", {}).get("en") or c.get("name") or c["code"],
                              "country_code": c.get("country_code", ""),
                              "country": countries.get(c.get("country_code", ""), "")}
        config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(out), encoding="utf-8")
        _PLACES = out
    except Exception:
        _PLACES = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    return _PLACES


# ---------- demo data, so the pipeline can be exercised without a token ----------
def _demo_rows(cfg: dict) -> list[dict]:
    rnd = random.Random()
    base = {"LAX": 140, "SFO": 120, "LAS": 110, "PHX": 150, "DEN": 170, "HNL": 380, "OGG": 420,
            "ANC": 260, "NYC": 290, "CHI": 230, "MEX": 340, "CUN": 420, "SJD": 390, "YVR": 160,
            "TYO": 780, "SEL": 820, "LON": 720, "PAR": 760, "REK": 520, "BKK": 950, "DUB": 680}
    rows = []
    today = date.today()
    for dest, p in base.items():
        dep = today.toordinal() + rnd.randint(14, 150)
        length = rnd.randint(3, 10)
        price = p * rnd.uniform(0.55, 1.2)
        rows.append({"origin": cfg["origin"], "destination": dest, "price": price,
                     "airline": rnd.choice(["AS", "DL", "UA", "WN"]), "transfers": rnd.choice([0, 0, 1]),
                     "return_transfers": rnd.choice([0, 1]),
                     "departure_at": date.fromordinal(dep).isoformat() + "T08:00:00-08:00",
                     "return_at": date.fromordinal(dep + length).isoformat() + "T18:00:00-08:00",
                     "link": f"/search/{cfg['origin']}0101{dest}1"})
    return rows
