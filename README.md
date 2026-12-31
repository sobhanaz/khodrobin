<div align="center">

<img src="docs/art/hero.svg" width="100%" alt="Nurbala: every ad for one used car, side by side, with the evidence shown">

<img src="docs/art/badges.svg" width="100%" alt="Site Next.js, engine Python, search Go, licence MIT">

[What it does](#what) · [How it is built](#built) · [Run it](#run) · [Folders](#folders) · [Where it came from](#origin)

</div>

<div dir="rtl">

**نوربالا** آگهی‌های خودروی کارکرده را از پنج سایت کنار هم می‌گذارد: همین خودرو کجا چند است، هر عدد از کجا آمده، و کجا شواهد برای حرف زدن کم است. نامش همان چراغ آبی داشبورد است که راننده‌ها با آن به هم خبر می‌دهند.

</div>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/art/site-dark.jpg">
  <img src="docs/art/site-light.jpg" width="100%" alt="Nurbala's landing page: ask in Persian, or paste an ad's link to see where its price stands">
</picture>

<img src="docs/art/stats.svg" width="100%" alt="Five marketplaces, the engine's checks, the services' tests and the site's pages, counted from the code">

<a id="what"></a>

## What it does

A used car has no barcode. The same Peugeot is listed on five Iranian sites, in two
currencies and two calendars, at prices that can differ by a factor. Nurbala (نوربالا,
«high beam») puts those ads under one card and says what each number rests on.

| You | Nurbala |
|---|---|
| write one Persian sentence | reads the budget, year, mileage and red lines out of it, and lists what it did **not** understand |
| paste an ad's link | puts every other ad for that car beside it, and says where its price stands |
| know only your budget | shows what is asked for within it |
| follow a car, or save a search | says what moved since, or mails you when the median does |
| open a car's page | shows every offer, the price over time, the questions to ask on the phone, and a short explanation whose every figure was checked |

**What it refuses is part of it.** Fewer than three ads: no median. An instalment, an
assignment («حواله») or a price that cannot be one: shown with a warning and left out
of the medians. And no ranking of cars at all, because no price model has yet passed
its own test on real data. The reasons, with the failed runs, are in
[the engine's document](docs/ENGINE.md).

**How it treats the sites.** Every request asks the site's `robots.txt` first and is
not made where it says no, or cannot be read. No login, no captcha, no rotation. A
seller's phone number is never stored or shown, and a visitor's browser contacts
nobody but this site.

<a id="built"></a>

## How it is built

<img src="docs/art/layers.svg" width="100%" alt="One crawl, one site: the site, the services, one reading of the data, and the crawl">

```
crawl 5 sites ─► raw rows ─┬─► index.json  ─► services/api     one car, every offer
   every 3 h               └─► corpus.json ─► webapp/api       one ad, what it proves
                                                   │
 browser ─► Caddy ─┬─ /api/v1/*   ─► services/api  (Go)
                   ├─ /api/auth/* ─► services/auth (Go, Postgres)
                   ├─ /api/*      ─► webapp/api    (FastAPI, imports nurbala/)
                   └─ the rest    ─► webapp/web    (Next.js)
```

| Part | What it does |
|---|---|
| [`services/crawler`](services/crawler) | reads the five sites, puts units and calendars right, flags contradictions, and writes the two files everything else serves |
| [`services/api`](services/api) | search, price comparison, link lookup and price history, from memory |
| [`nurbala/`](nurbala) + [`webapp/api`](webapp/api) | the evidence engine: models, one ad's file, compare, filter, and what a sentence was read as |
| [`services/ai`](services/ai) | the one place a language model speaks; what it writes is checked on five points before it is shown |
| [`services/auth`](services/auth) | accounts, saved searches, price alerts, newsletter |
| [`webapp/web`](webapp/web) | the site |

Both files come from the same rows, and the engine reads its own again within half a
minute of each crawl. A crawl that fails leaves the last good data being served.

<a id="run"></a>

## Run it

```bash
make up          # the whole site on http://localhost:8088, from the seed crawl
```

Docker is all that needs. To run the tests:

```bash
pip install numpy scipy httpx pytest -r webapp/requirements.txt
(cd webapp/web && npm ci)
make test        # the engine's suites, then the crawler, search, accounts and AI guard
make lint
```

`make help` lists the rest. A push to `main` builds every image, and the server pulls
them ([`deploy.yml`](.github/workflows/deploy.yml)); before that,
[`ci.yml`](.github/workflows/ci.yml) starts the whole stack behind Caddy and walks
every page in a browser, at a desk and on a phone, light and dark.

<a id="folders"></a>

## Folders

<img src="docs/art/folders.svg" width="100%" alt="nurbala the engine, webapp its API and the site, services the crawl, search and accounts, tests, docs">

| | |
|---|---|
| `nurbala/` | the evidence engine; its only hard dependency is numpy |
| `webapp/api`, `webapp/web` | the engine's API, and the site |
| `services/` | `crawler`, `api`, `auth`, `ai` |
| `tests/`, `scripts/` | the engine's suites and its measurements |
| `data/seed`, `data/corpora` | the seed crawl, and the five published runs the engine was measured on |
| `docs/` | [where to start](docs/README.md): the engine, the design record, the two projects' histories |

<a id="origin"></a>

## Where it came from

Nurbala is two projects made one. **KhodroBin** collected five marketplaces and compared
prices. **Caro** asked how much evidence stands behind each number. They now share one
crawl, one vocabulary of cars, one site and one rule: a claim may not outrun its evidence.

MIT, in [LICENSE](LICENSE). Caro's contributors and the code adapted from SorinFlow are
credited in [NOTICE](NOTICE). The pictures here are drawn by
[`tools/readme-art/art.py`](tools/readme-art/art.py) from numbers counted in the code.
