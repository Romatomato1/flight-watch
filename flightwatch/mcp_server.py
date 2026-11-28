"""MCP server so Claude can query/manage the watcher:  python -m flightwatch.mcp_server"""
from __future__ import annotations

import time

try:
    from mcp.server.mcpserver import MCPServer as _Server  # mcp 2.x
except ImportError:
    from mcp.server.fastmcp import FastMCP as _Server  # mcp 1.x

from . import api, checker, config, store

mcp = _Server("flightwatch")


def _slim(f: dict) -> dict:
    return {k: f[k] for k in ("dest", "city", "country", "price", "depart", "return", "days", "stops", "airline", "google")
            if k in f} | ({"reasons": f["reasons"]} if f.get("reasons") else {})


@mcp.tool()
def cheap_destinations(max_price: int | None = None, scope: str = "all", month: str | None = None,
                       limit: int = 25) -> list[dict]:
    """Cheapest flights from the home airport (default SEA) to every destination, cheapest first.

    max_price: only fares at or under this price (USD).
    scope: "all", "domestic" (US) or "international".
    month: "YYYY-MM" to only include departures in that month.
    """
    cfg = config.load()
    fares = api.fetch_fares(cfg)
    if scope == "domestic":
        fares = [f for f in fares if f["country_code"] == "US"]
    elif scope == "international":
        fares = [f for f in fares if f["country_code"] != "US"]
    if month:
        fares = [f for f in fares if f["depart"].startswith(month)]
    if max_price:
        fares = [f for f in fares if f["price"] <= max_price]
    return [_slim(f) for f in fares[:limit]]


@mcp.tool()
def check_now() -> dict:
    """Run a full monitoring pass now (records history, sends desktop alerts for new deals). Returns the deals."""
    res = checker.run()
    return {"destinations_scanned": len(res["fares"]), "report": res["report"],
            "deals": [_slim(d) | {"new": d["new"]} for d in res["deals"]]}


@mcp.tool()
def price_history(destination: str, days: int = 90) -> list[dict]:
    """Observed cheapest fares for one destination code (e.g. HNL, TYO, LON) over time."""
    return [{"checked": time.strftime("%Y-%m-%d %H:%M", time.localtime(r["ts"])), "price": r["price"],
             "depart": r["depart"], "return": r["ret"]} for r in store.history(store.connect(), destination, days)]


@mcp.tool()
def get_settings() -> dict:
    """Current watcher settings: watchlist targets, price thresholds, trip length, stops."""
    cfg = config.load()
    return {k: v for k, v in cfg.items() if k != "token"} | {"token_set": bool(cfg["token"])}


@mcp.tool()
def update_settings(watch_add: dict[str, int] | None = None, watch_remove: list[str] | None = None,
                    exclude_add: list[str] | None = None, max_price_domestic: int | None = None,
                    max_price_international: int | None = None, min_trip_days: int | None = None,
                    max_trip_days: int | None = None, max_stops: int | None = None,
                    months_ahead: int | None = None) -> dict:
    """Change watcher settings. watch_add maps destination code -> target price, e.g. {"HNL": 300}."""
    cfg = config.load()
    for k, v in (watch_add or {}).items():
        cfg["watch"][k.upper()] = int(v)
    for k in watch_remove or []:
        cfg["watch"].pop(k.upper(), None)
    cfg["exclude"] = sorted(set(cfg["exclude"]) | {c.upper() for c in exclude_add or []})
    for key, val in dict(max_price_domestic=max_price_domestic, max_price_international=max_price_international,
                         min_trip_days=min_trip_days, max_trip_days=max_trip_days, max_stops=max_stops,
                         months_ahead=months_ahead).items():
        if val is not None:
            cfg[key] = val
    config.save(cfg)
    return get_settings()


if __name__ == "__main__":
    mcp.run()
