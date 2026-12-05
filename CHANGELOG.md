# Changelog

## Current build

Base: the uploaded `nirman360-index-main` (engine v4.0, scanner, backtest, workflows). The changes below are on top of it. No Telegram code is included.

### Engine (`nirman360_engine.py`)

- **NSE failures are visible.** Each NSE call records its HTTP status or exception name. When P6 or P9 is missing, the report and the Actions log say why. Tokens and full URLs are never logged.
- **P6 date order.** NSE history is sorted oldest → newest before the latest value is taken (`sort_by_date`). If the date column is missing or unparseable, a warning is logged.
- **Raw score coverage.** The raw line says "based on X/100 pillar points", so a raw score built from few pillars is labelled as such.
- **P10 wording.** The event window is 7 calendar days (`EVENT_WINDOW_DAYS = 7`). The label says so.
- **P3 integer math.** The offensive share uses integer arithmetic. The defensive-led test is exact at 30% (3 of 10 sectors counts; 4 of 10 does not).
- **Self-test extended.** Covers the P3 boundary and the P6 date sort. Runs without network: `python nirman360_engine.py --selftest`.

### Workflows (`.github/workflows/`)

- **One concurrency group** (`nirman360-repo-write`) for all three workflows, so they cannot write to the branch at the same time.
- **Root duplicate removed.** A stray `nirman360_daily.yml` at the repo root is deleted. GitHub only reads `.github/workflows/`.
- **Same commit pattern everywhere.** Skip the commit when nothing changed. Otherwise commit, `git pull --rebase origin "$GITHUB_REF_NAME"`, then push to `HEAD:$GITHUB_REF_NAME`. The backtest workflow had no pull/rebase step; it now does.
- **Scanner commit step repaired.** The scanner's commit step in the working copy had a duplicated push and misplaced lines. Rewritten.

### Docs

- **README matches the code.** Scanner caps (2 per sector, P4 excluded above 1 missing input, fundamentals for the top 40), P10 trigger, backtest wording, and the known limits.
- **This CHANGELOG** is new.

## Verification in this build

- All three Python files parse.
- `--selftest` passes.
- Offline end-to-end run (NSE and Yahoo mocked, network blocked, no Telegram): the log header matches the schema; a same-day re-run leaves the row count and streak/shock state unchanged; the next session adds one row; no network call is attempted.
- All workflow YAML files parse.
- `scanner.py` and `backtest.py` are the uploaded code, unchanged. They were not re-run in this build.

## Not verified

- Live NSE and Yahoo behaviour, and the GitHub Actions runs themselves. The build environment could not reach either data source.
- P3 sector tickers `NIFTY_POWER.NS` and `NIFTY_CONSR_DURBL.NS`.

## Open decisions

- **P10 Brent rule.** A ±5% one-day Brent move starts the shock window in both directions. Keep both, or limit it to rises?
- **Two crash-cap definitions.** The engine and the scanner/backtest use different inputs. Kept as is.
- **Backtest survivorship bias.** It is large and cannot be removed without point-in-time Nifty 500 constituents.
- **Old data files.** Existing `data/` and `reports/` files are from the uploaded version. The next scheduled runs regenerate them. If the log schema differs, the old log is archived to `data/nirman360_daily_log_legacy.csv`.
