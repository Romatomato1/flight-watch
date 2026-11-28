"""Config + paths. Everything user-specific lives in ~/.flightwatch (outside the repo)."""
from __future__ import annotations

import json
import os
from pathlib import Path

HOME = Path(os.environ.get("FLIGHTWATCH_HOME", Path.home() / ".flightwatch"))
CONFIG_PATH = HOME / "config.json"
CACHE_DIR = HOME / "cache"

DEFAULTS: dict = {
    "token": "",                  # Travelpayouts API token (free: travelpayouts.com -> Profile -> API token)
    "origin": "SEA",
    "currency": "usd",
    "months_ahead": 12,            # how many calendar months of departures to scan
    "trip": "round_trip",         # "round_trip" or "one_way"
    "min_trip_days": 2,           # round trips only
    "max_trip_days": 16,
    "max_stops": 1,               # per direction; 0 = nonstop only
    "max_price_domestic": 180,    # alert when a US destination is at/under this
    "max_price_international": 450,
    "drop_pct": 25,               # alert when a fare is this % under its own recent median
    "watch": {"HNL": 300, "TYO": 650, "MEX": 300},  # CITY code (TYO, LON, NYC...) -> target price
    "exclude": [],                # destination codes you never want alerts for
    "realert_days": 10,           # re-alert same destination after this many days even if not cheaper
    "ntfy_topic": "",             # optional: push to your phone via ntfy.sh (pick an unguessable topic)
}


def load() -> dict:
    HOME.mkdir(parents=True, exist_ok=True)
    cfg = dict(DEFAULTS)
    if CONFIG_PATH.exists():
        cfg.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
    else:
        save(cfg)
    if os.environ.get("TRAVELPAYOUTS_TOKEN"):
        cfg["token"] = os.environ["TRAVELPAYOUTS_TOKEN"]
    if os.environ.get("NTFY_TOPIC"):
        cfg["ntfy_topic"] = os.environ["NTFY_TOPIC"]
    cfg["origin"] = cfg["origin"].upper()
    cfg["watch"] = {k.upper(): v for k, v in cfg.get("watch", {}).items()}
    cfg["exclude"] = [c.upper() for c in cfg.get("exclude", [])]
    return cfg


def save(cfg: dict) -> None:
    HOME.mkdir(parents=True, exist_ok=True)
    cfg = dict(cfg)
    if os.environ.get("TRAVELPAYOUTS_TOKEN") and cfg.get("token") == os.environ["TRAVELPAYOUTS_TOKEN"]:
        cfg["token"] = ""  # token came from the environment (e.g. a CI secret); never write it to disk
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
