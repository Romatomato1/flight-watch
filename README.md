# flight-watch

Watches for cheap flights out of Seattle (or any airport) to anywhere, and pings you when a deal appears.

- **Data:** [Travelpayouts / Aviasales Data API](https://support.travelpayouts.com/hc/en-us/articles/203956163) (free). Fares come from Aviasales' cache of real searches made in roughly the last 48 hours, so confirm on Google Flights (linked) before you book.
- **Alerts:** a Windows toast (click it to open the report), plus an optional ntfy.sh push to your phone.
- **Deal rules** (all in `~/.flightwatch/config.json`):
  - a watchlist destination at or under its target price
  - any US destination ≤ `max_price_domestic`, any international one ≤ `max_price_international`
  - a fare `drop_pct`% below that destination's own 60-day median (needs a few checks of history first)
  - no repeat alerts unless the fare is ≥5% cheaper or `realert_days` have passed
- **History:** SQLite at `~/.flightwatch/history.db`. Report: `~/.flightwatch/report.html`.

## Daily dashboard
**https://romatomato1.github.io/flight-watch/** is rebuilt every morning (14:00 UTC) by `.github/workflows/daily.yml`.
The workflow runs the checker with `FLIGHTWATCH_HOME=data`, commits `data/history.db` so price trends build up, and deploys the report to Pages.
The site's settings live in `data/config.json`. Secrets: `TRAVELPAYOUTS_TOKEN` (required for real fares; without it the site shows labeled demo data), `NTFY_TOPIC` (optional).

## Local setup
1. Sign up free at travelpayouts.com → Profile → API token.
2. `python -m flightwatch set-token <TOKEN>`
3. `python -m flightwatch check --open`
4. Scheduled task: `powershell -File install-task.ps1` (runs 8:00 + 18:00 and catches up after sleep; `-Remove` deletes it)

## CLI
```
python -m flightwatch check [--demo] [--quiet] [--open]
python -m flightwatch top 20 --max 300 --intl
python -m flightwatch watch add LIS 550 | watch rm LIS | watch list
python -m flightwatch history HNL
python -m flightwatch config
```
Destination codes are city codes: TYO (all Tokyo airports), LON, NYC, PAR, HNL, and so on.

## Claude (MCP)
Registered as the `flightwatch` MCP server. Tools: `cheap_destinations`, `check_now`, `price_history`,
`get_settings`, `update_settings`. Example: "what's under $250 round trip from Seattle in February?"
