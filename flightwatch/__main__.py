"""CLI:  python -m flightwatch <command>

  check [--demo] [--quiet]     run one monitoring pass (what the scheduled task runs)
  top [N] [--max PRICE] [--intl|--domestic]   cheapest destinations right now
  watch list | watch add CODE PRICE | watch rm CODE
  history CODE                 price history for one destination
  set-token TOKEN              save your Travelpayouts API token
  config                       print config file path + contents
"""
from __future__ import annotations

import json
import sys
import time
import webbrowser

from . import api, checker, config, store


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]
    cfg = config.load()

    if cmd == "check":
        res = checker.run(demo="--demo" in rest, quiet="--quiet" in rest)
        print(f"{len(res['fares'])} destinations, {len(res['deals'])} deals ({len(res['new'])} new)")
        for d in res["deals"][:15]:
            print(f"  {'*' if d['new'] else ' '} ${d['price']:>5}  {d['city']:<22} {d['depart']}→{d['return'] or '—':<10}  {', '.join(d['reasons'])}")
        print(f"report: {res['report']}")
        if "--open" in rest:
            webbrowser.open(res["report"])
    elif cmd == "top":
        n = next((int(a) for a in rest if a.isdigit()), 20)
        mx = float(rest[rest.index("--max") + 1]) if "--max" in rest else 1e9
        fares = api.fetch_fares(cfg, demo="--demo" in rest)
        if "--intl" in rest:
            fares = [f for f in fares if f["country_code"] != "US"]
        if "--domestic" in rest:
            fares = [f for f in fares if f["country_code"] == "US"]
        for f in [f for f in fares if f["price"] <= mx][:n]:
            print(f"${f['price']:>5}  {f['city']:<22} {f['country']:<16} {f['depart']}→{f['return'] or '—'}  stops:{f['stops']}")
    elif cmd == "watch":
        sub = rest[0] if rest else "list"
        if sub == "add" and len(rest) == 3:
            cfg["watch"][rest[1].upper()] = int(rest[2])
        elif sub == "rm" and len(rest) == 2:
            cfg["watch"].pop(rest[1].upper(), None)
        if sub in ("add", "rm"):
            config.save({k: v for k, v in cfg.items()})
        for code, price in sorted(cfg["watch"].items()):
            print(f"  {code}  ≤ ${price}  {api.places().get(code, {}).get('city', '')}")
    elif cmd == "history" and rest:
        for r in store.history(store.connect(), rest[0]):
            print(f"{time.strftime('%Y-%m-%d %H:%M', time.localtime(r['ts']))}  ${r['price']:>5}  {r['depart']}→{r['ret']}")
    elif cmd == "set-token" and rest:
        cfg["token"] = rest[0].strip()
        config.save(cfg)
        print(f"saved to {config.CONFIG_PATH}")
    elif cmd == "config":
        print(config.CONFIG_PATH)
        print(json.dumps({**cfg, "token": "***" if cfg["token"] else ""}, indent=2))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        if s is not None and hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:
        # pythonw (scheduled task) has no console, so keep a log of failures
        config.HOME.mkdir(parents=True, exist_ok=True)
        with open(config.HOME / "errors.log", "a", encoding="utf-8") as fh:
            fh.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {sys.argv[1:]}  {type(e).__name__}: {e}\n")
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)
