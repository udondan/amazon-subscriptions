# AGENTS.md

Guidance for coding agents working in this repository. `CLAUDE.md` is a symlink to this file.

## Rules

Read [CONTRIBUTING.md](CONTRIBUTING.md) first. It applies to agents in full: setup and commands (`mise run lint`,
`mise run test`, a single test with `uv run pytest tests/<file>.py -k <name>`), tests and fixtures, coverage, the rules
for requests to Amazon and for personal data, documentation, and commit types. The points that matter most:

- Run `mise run hooks` before the first commit, and never bypass the git hooks with `--no-verify`.
- The client is strictly read-only. Only read pages go in the allow-list (`READ_ONLY_URLS`, `READ_ONLY_NEXT_URLS` in
  `amazon_subscriptions/pages.py`).
- Never commit, paste or attach real pages. Only anonymized fixtures go in `tests/fixtures/<tld>/`.
- Keep `README.md` in step with every change to the CLI, the JSON output or the library API.

On top of that:

- Never run the CLI against a real Amazon account unless you are asked to. Tests and checks run offline.
- The `de` fixtures were captured on `DE_TODAY` (2026-10-21, `tests/conftest.py`). Dates without a year are resolved
  against it.
- mypy is strict and covers only `amazon_subscriptions/`. ruff's line length is 119.

## Architecture

The package reads Amazon Subscribe & Save pages (English only) and outputs subscriptions and upcoming deliveries as
JSON or text. Login and the session come from the `amazon-auth` dependency.

- `cli.py`: click group, entry point `amazon-subscriptions`. `login`, `logout` and `check-session` are amazon-auth's
  commands, re-exported. The `list` and `upcoming` commands build a `SubscriptionsClient`.
- `pages.py` → `PageLoader`: all HTTP. It checks every URL against the read-only allow-list, paginates the landing
  page's "ACP" widgets with XHR-style POSTs (`_paginate`/`_post_acp`), retries a page once (`_load_page`), detects
  captchas and expired sessions, and writes debug and failed pages.
- `client.py` → `SubscriptionsClient(PageLoader)`. `_load()` runs once per client and caches the result for both
  `get_subscriptions()` and `get_upcoming_deliveries()`. The steps:
  landing `/auto-deliveries` (plus further pages) → subscriptions and delivery cards → one delivery page per card →
  `match_deliveries` (links items to subscriptions by title, quantity and interval) → `apply_delivery_errors` →
  detail sheet of a subscription for each substitute item → `/dp/<ASIN>` product pages if `with_prices`.
- `parse/`: pure functions from HTML to models, with no requests. All CSS selectors are in `parse/selectors.py`.
- `locales/`: texts, date and amount formats of the English pages (`en.py`, built on `base.py`), and the currency per
  site (`SITE_CURRENCIES`). One locale serves every site with English pages. The client refuses an amazon-auth config
  that requests another language.
- `models.py` holds the dataclasses. `serialize.py` turns them into JSON (ISO dates, amounts as decimal strings).
  `text.py` does the plain-text output.

Error model: only the overview (landing page and its further pages) and an expired session are fatal (exit 1). A
delivery or product page that fails twice becomes a `ParseError` in the entry's `parse_errors` and in
`client.errors` (exit 2, partial result). The page is saved to `~/.cache/amazon-subscriptions/failed/`. A captcha is
not retried and stops all further delivery, detail and product requests.
