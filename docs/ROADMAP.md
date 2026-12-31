# Roadmap — everything left, in order

What is left until the end of the project, kept current. Each item says what
is true now, where it was recorded, who does it, what has to come first, and
what closes it. An open item goes into code only after it has been measured:
the predictions are written first, the measurement is run, the owner decides
on it, and the change goes in, in its own commit
([WORKING_AGREEMENT](WORKING_AGREEMENT.md)).

Last revised 2026-11-25.

Who does what ([WORKING_AGREEMENT](WORKING_AGREEMENT.md), «Who works on it»):

- **The owner** starts every live request to a source, on the owner's own
  machine; makes every choice of technology, of a rule about Persian, and of
  product; and decides what is sent where.
- **Sobhan** builds the platform track below and proposes; each of its
  phases is an issue in [Tecso-Dev/caro](https://github.com/Tecso-Dev/caro/issues),
  under the epic #2 there. nurbala is on the owner's account alone since
  2026-11-21, the owner's choice (D120): the open ones are made again in this
  repository's Issues before the owner deletes `Tecso-Dev/caro`
  ([LEAVING_TECSO](LEAVING_TECSO.md)).
- **The deploy holder** owns the Vercel project and makes every change there
  (D78) until phase 6 of the platform track retires it.
- **A session** measures, builds what the owner has chosen, commits under the
  owner's name, lands the work by a pull request it merges once CI is green,
  and writes the D-entry after CI on `main` and the site are read.

## Where it stands against the brief

The brief asks for: **crawl offers → normalize messy data → rank by user
intent → explain the best choice**.

| Requirement | State |
|---|---|
| crawl offers | ⚠️ **two sources published.** Four `BamaAdapter` runs — run11 (2026-09-10), run13 (2026-10-06), run14 (2026-10-11) and run16 (2026-10-15), 76, 74, 77 and 73 listings — and one of Khodro45's, run17 (2026-10-30), 492 listings; the API serves run17 by default since 2026-11-02, and served run16 until then. `DivarCarAdapter` has its robots gate, its pause and its stop on a block, and its category-page extraction (`nurbala/ingest/divar_page.py`), written offline on 2026-10-26 from what the probe printed (a JSON-LD list of 24 vehicles, and the 24 cards beside it); it has read the owner's saved copy of that page twice, on 2026-10-26 and 2026-10-29 (24 of 24 listings; D86), and its live path has never run. Sheypoor and Khodro45 have adapters since 2026-10-29, and both have run live since 2026-10-30 on the owner's machine — Khodro45 every day (TEMPORAL_CONTRACT §11); none of Sheypoor's runs is published. `scripts/page_probe.py` was the first step for all three. |
| normalize messy data | ✅ **built.** Persian numerals and amount words, toman and rial, mileage, Jalali and Gregorian years, make/model aliases, trim, gearbox, fuel, colour, body condition from free text, and the province. |
| rank by user intent | ⚠️ **built, not served on real data.** `nurbala/ranking.py` parses Persian intent, filters, relaxes and scores. No estimator has cleared the acceptance gate on a real corpus (D43), so the site shows evidence, not a ranking. |
| explain the best choice | ✅ **built.** |
| deployed | ⚠️ **at `b9f9090`, not at `main`.** https://caro-rho.vercel.app — one Vercel project of two services (D64) — served `b9f9090`, #42's merge, when CI read it on 2026-11-20 (D110, D118); it is built from `Tecso-Dev/caro`, to which nothing is pushed since the owner's choice of 2026-11-21 (D119), so no merge since reaches it ([DELIVERY](DELIVERY.md)); see «Deploying» below. |

## The order of work

Two tracks, side by side. **The evidence track** is the owner's, and is what
Nurbala is for: more real data, read honestly, and an estimator that earns the
right to rank. **The platform track** is the 2026 plan,
[REARCHITECTURE](REARCHITECTURE.md), accepted on 2026-11-02 with its
review's amendments: it changes what is under the decision core — where it
runs, how a collection is scheduled, how an answer is served and watched —
and nothing on the decision path. Neither waits on the other, except where
an item says so.

### Now

- **Phase 0's four account steps,** carried to an issue of their own when
  the owner closed phase 0 on 2026-11-03 (D99): `main` protected and the
  two environments; the error reports' DSN set for the API and the site;
  `caro.noxioai.com` behind Cloudflare; UptimeRobot alerting to Telegram.
  The owner, every step written down in [PHASE0_SETUP](PHASE0_SETUP.md).
  Every merge since D84 has its entry, D85 to D106 and D109 to D148, and
  the owner's two decisions after phase 7 theirs, D107 and D108.
- **Phases 1 to 7 built, merged and closed** on 2026-11-07 (this
  repository's pull requests #18 to #23 and #25; #24, the repository's side
  of Vercel's retirement, waits as a draft): phase 5 on its conditions
  (D104), the others by the owner's choice (D100 to D103, D105, D106), their
  steps carried to `Tecso-Dev/caro` #12. What is left is the owner's, every step written down in [PHASE1_SETUP](PHASE1_SETUP.md),
  [PHASE2_SETUP](PHASE2_SETUP.md), [PHASE3_SETUP](PHASE3_SETUP.md),
  [PHASE4_SETUP](PHASE4_SETUP.md), [PHASE6_SETUP](PHASE6_SETUP.md) and
  [PHASE7_SETUP](PHASE7_SETUP.md): the server at Hetzner, staging, the first
  release, the switch from Vercel, an SMS account with its template, the R2
  bucket, the alerts' bot, the worker on the owner's machine, the cache
  rule, the purge's token, Turnstile's widget, the Vercel project deleted by
  its holder, and the Grafana Cloud stack with the collector, the dashboard
  and the alerts. D56 is kept (D107), and one server serves without
  Kubernetes (D108), both the owner's decisions of 2026-11-10.
- **The owner's steps, as scripts**, the owner's choice of 2026-11-10, each
  run with the owner's own token and nothing else: `deploy/bootstrap.sh`
  for the server's side of phase 1, `deploy/set-env.sh` for every setting
  the steps name, `scripts/cloudflare_setup.py` for Cloudflare's
  (the origin certificate, staging's name, the cache rule, Turnstile and
  the switch), and `scripts/grafana_setup.py` for the dashboard, the alerts
  and Telegram. Each step's document says what to run, then the same by
  hand. Merged in #28 (D109). None has yet run against the owner's
  accounts.
- **Nothing pushed to `Tecso-Dev/caro`** since 2026-11-21, the owner's
  choice, for good (D119): the work is pushed to `sahandmusanezhad/caro` alone, and
  the images workflow's job `deliver` is gone ([DELIVERY](DELIVERY.md)). Its
  `main` stays at `b9f9090`, #42's merge, the last commit it was given, on
  2026-11-20. Before, the owner brought it to the merges with
  `tecso-release.sh`: from `1940296` to `7ee3256`, #25's merge, on
  2026-11-07 (D100), to `2f345dd` the same day (D107), and to `4273047`,
  #28's merge, on 2026-11-18 (D109); then CI did, by the owner's deploy key,
  from `7585632`, #32's merge, on 2026-11-19 (D110), to `b9f9090`. Left, the
  owner's: [LEAVING_TECSO](LEAVING_TECSO.md)'s five steps, the owner's
  choice of the same day that nurbala is on the owner's account alone (D120) --
  Issues on here, a check that this repository is not deleted with it, a
  full copy, its open issues made here (`scripts/move_issues.py`), and
  `Tecso-Dev/caro` deleted, its deploy key with it, then the secret taken
  out of this repository. Then a session moves the issue numbers the
  documents cite to their new ones here.
- **Khodro45 every day** on the owner's machine, 60 pages a run since
  2026-11-02, with a replicate (TEMPORAL_CONTRACT §11).

### The evidence track

1. **A first live run of `DivarCarAdapter`** (the product gaps, item 1). The
   owner, on the owner's machine, after the review it names. The probe is
   done, the extraction is written and has read the saved first page twice,
   and the owner has probed `?page=2` (D86); what is left is reading the two
   saved pages together (`first_run.py --page <page 1> <page 2>`), which says
   whether page 2 adds listings, and then the run. The run's plan and its
   predictions are written: [RUN_PLAN_DIVAR_FIRST](RUN_PLAN_DIVAR_FIRST.md).
2. **A larger real corpus, and collection over time** (the product gaps, item
   1). The owner runs it; a session writes the run's plan and predictions and
   reads what comes back. Khodro45's daily runs are the first of it; the
   catalog (platform phase 2) is where a month of them is read without every
   corpus in memory.
3. **Sheypoor** (the product gaps, item 1). Its adapter is built and has run
   live on the owner's machine since 2026-10-30; none of its runs is
   published. The plan and its predictions:
   [RUN_PLAN_KHODRO45_SHEYPOOR](RUN_PLAN_KHODRO45_SHEYPOOR.md).
4. **The parser's open topics** (the parser). None is queued. The floor's
   topics were closed on 2026-11-18. On 2026-11-19 a model's name became a
   word of its own in both readers (D112), and the five ways Khodro45 writes
   an assembled model's name were measured and left as they are: in run17 no
   model is under two of them. The models a buyer can name: since 2026-11-02 the search
   and the listing parser read one table (`nurbala/ingest/models.py`), so IKCO's
   Samand, Tara and Runna are read — 281 of run17's 492 listings were of a
   model a query can name, from 217. On 2026-11-26, the owner's choice on a
   measurement (M2kc, D132), 100 of the 104 other models run17 holds have Persian
   and Latin names, a Latin name is read in capitals too, and Khodro45 reads
   every model but the thirteen by its English titles: 471 of the 492 (96%).
   On 2026-11-27, the owner's choice on a measurement (B3, D133): the four whose
   model two makes write, «Prime» and «S5», are named by make and model
   (492 of the 492); a make named where no model is is read, each of
   run17's 45 («هایما زیر ۲ میلیارد»); «آ» is read as «ا» («اریزو»); and the
   hundred's names were reviewed («جنسیس» with its make only, «ری را»,
   «هایما x7», «سیتروین»). Left: «کیا» and «سهند» are words too and are read
   as makes («کیا دارن ماشین میفروشن»); and a Divar page whose brand is
   Genesis is left to the table. The same day, the owner's choice on a
   measurement (G2, D134): «ایران خودرو» reads IKCO, Peugeot and Reera (210 of
   run17's listings, from 104), and «سایپا» Saipa, Atlas and Sahand (81,
   from 75); a filter's make is the corpus's make. The same day, the owner's
   choice on a measurement (N3, D135): the site draws every make and model of
   run17 by a Persian name written for the page («هایما · اس ۷», not «Haima ·
   S7»), and each label, typed back as a query, names its model again but
   Farda's T5 («فردا موتورز T5»). On 2026-11-28, the owner's choice on a
   measurement (L1, D136): a name that holds another model's names its own
   model alone («ام وی ام x22 پرو» the X22 Pro, not the X22s too), and both
   are read where each is named in a place of its own. The same day, the
   owner's choice on a measurement (K1, D137): a make named beside a model it is
   not of is listed under «نفهمیدیم» («سوناتا یا کیا» lists «کیا»), not read;
   «جک» in «پراید با جک و زاپاس» is listed too. On 2026-11-29, the owner's
   choice on a measurement (Y2, D138): a budget's cue is read at a word's start, and
   «تا» and «زیر» as words of their own, so «یه سوناتا زیر 3 میلیارد» lists
   nothing where it listed «یه سونا », and «سوناتا 3 میلیارد» says the price
   was taken for the ceiling. The same day, the owner's choice on a
   measurement (W2, D139): a name counts in what is not understood only as a word of
   its own, as the parser reads it, so «گرند ویتارا زیر 5 میلیارد» lists «گرند
   ویتارا» where it listed nothing, «تارا» standing inside it, and «پراید در
   تهرانپارس» lists «در تهرانپارس», not «در تهران»; and a query is read in 4
   ms, from 78. The same day, the owner's choice on a measurement (R1, D140): a
   make's name is refused by a place's words alone («شهر», «آباد», «تهران»),
   not by «تندر», so «رنو تندر پارس» reads Renault and shows its 7 listings
   of run17, not all 492, and «کیا شهر», a town, still reads no Kia. On
   2026-12-01, the owner's choice on a measurement (H2, D141): «سهند» and «کیا», and
   the models «تارا», «دنا», «رانا», «ساینا» and «شاهین», people's names too,
   are no car's right after «برای» or a title, so «یه ماشین برای سهند زیر 2
   میلیارد» shows the 163 listings under 2 billion, not Sahand's 2, and lists
   the sentence as not understood. The same day, the owner's choice on a
   measurement (Q1, D142): «کیا» right before a verb of a short list, in the third
   person plural, is «who» and no make, so «کیا دارن ماشین میفروشن» shows the
   492 listings, not the 8 Kias, and lists the sentence as not understood.
   The same day, the owner's choice on a measurement (T1, D143): a name right after
   «تهران» is read, «پارس» alone refused there, the place «تهران پارس», so «در
   تهران تیبا میخوام» reads the Tiba and shows run17's Tibas in Tehran, none,
   not its 126 listings of Tehran, and «در تهران پژو میخوام» reads Peugeot.
   The same day, the owner's choice on a measurement (Z2, D144): «دژ» after a
   model's or a make's name refuses it, as «شهر» and «آباد» do, so «ماشین در
   شاهین دژ», a town, shows run17's 492 listings, not its 14 Shahins, and lists
   the sentence as not understood, and the listing parser reads a Dena «ساکن
   شاهین دژ» as a Dena. On 2026-12-03, the owner's choice on a measurement
   (S1, D145): «سهند» right after a place's cue word, or after «شهرک», «شهر» or «شهر
   جدید», is the town near Tabriz and no make, so «ماشین در سهند» shows
   run17's 492 listings, not Sahand's 2, and lists the sentence as not
   understood. The same day, the owner's choice on a measurement (X1, D146): the
   place reader blanks a make's name where the make reader reads one, as it
   blanks a model's, so «تو پژو چی داری» lists nothing, not «تو پژو چی», and
   «در مرند پژو میخوام» lists «در مرند», not «در مرند پژو». The same day, the
   owner's choice on a measurement (E2, D147): a model's or a make's name right
   after a negation («غیر از», «بجز», «جز», «نه» …) or right before one
   («نباشه», «نمیخوام» …), and each name joined to it by « و », « یا » or «،»,
   is not read and is listed as not understood, so «ماشین غیر از پراید زیر 2
   میلیارد» shows run17's 163 listings under 2 billion, not its one Pride.
   The same day, the owner's choice on a measurement (C1, D148): a name, a number
   or a make's name inside a longer name a negation stands beside is negated
   with it, so «هر ماشینی غیر از پژو 206» shows the 492 listings, not the 32
   206s, and «پژو 206 نمیخوام» no longer the 105 Peugeots. Next, by the
   owner's choice of the same day: the name excluded left out of the
   listings shown, the panel saying so («بجز: پراید»). Offered on
   2026-11-02, on 2026-11-26, on 2026-11-29, twice on 2026-12-01 and three
   times on 2026-12-03 and not chosen: a short unread name listed as
   unread; offered three times on 2026-11-29, twice on 2026-12-01 and three
   times on 2026-12-03 and not chosen: «جک», a word, not listed beside a
   model; offered twice on 2026-11-29 and twice on 2026-12-01 and not
   chosen: a label for Farda's T5 on the site that, typed back as a query,
   names it;
   offered twice on 2026-12-01 and three times on 2026-12-03 and not chosen:
   «کیا» as «who» at the start of a clause that a verb ends («کیا تو تهران
   تیبا میفروشن»).
   A session measures and builds; the owner decides each.
5. **An estimator that clears the gate on real data** (the product gaps, item
   2). A session, on the corpus of item 2. It is what reopens the ranked
   path's two items (the parser, items 1 and 2), compare's gated branch, and
   the calibration of the confidence policy (the product gaps, item 6).
6. **The product additions** (the product gaps, items 3 to 5): accident
   damage from listing photos, and the listings sellers post, built in five
   of six steps ([SELLER_LISTINGS](SELLER_LISTINGS.md)); what is left of them
   is the owner's — the SMS provider, the Postgres driver in production, and
   the store's address and secret — and is platform phase 2.
   The filter, as on Divar, the owner's request of 2026-11-25 — built (D129): a
   make and its model, the model year between two years, the price between
   two amounts, the mileage between two readings, a province; the order the
   reader chooses, «ارزان نسبت به بازار» first (the price against the middle
   asking price of its make, model and year in the collection, as a model's
   page gives it, three priced or more), «ارزان‌ترین» or «کم‌کارکردترین»; and
   as many listings as they ask, up to a hundred. It stands beside the
   sentence on the search page, where the panel's end of a constraint
   replaces the sentence's, and alone on `/filter`; the address carries it. A
   listing with no value for a filter is held apart and says which, as for
   a sentence's constraint. Left: «روز» was the model year by the owner's
   choice, since no published listing carries the day it was posted — that
   waits on the daily series (the product gaps, item 1, «Longitudinal
   collection»); and on run17 225
   of the 482 priced listings (47%) have a middle of their make, model and
   year to be ordered by, the rest coming after them.
7. **The demo** (the end). The last.

### The platform track

Each phase is one issue in `Tecso-Dev/caro` — the issue numbers below are
that repository's, until its open issues are made again here and the
numbers they get here replace them ([LEAVING_TECSO](LEAVING_TECSO.md)) — and a phase starts when the one before it is closed, and never before the owner has made the decisions it
names. Durations are for two people part-time.

0. **Foundation and governance** (issue #3; a week; both). **Closed** on
   2026-11-03 by the owner's choice (D99), with its four account steps
   carried to an issue of their own. Done: the working
   agreement for two people; the plan accepted and merged; CODEOWNERS;
   error reports from the API and from the site, off until a DSN is set,
   with no personal data in an event -- the site's go through the API's
   `/api/report` and its scrubber; the operator's test report; the site
   check; and the reachability probe, run by the owner from Iran on
   2026-11-02 with no VPN -- Hetzner reached 0 times in 15, Cloudflare,
   Vercel, GitHub, its registry and Neon every time -- after which the owner
   chose Hetzner reached only through Cloudflare, Postgres beside the API
   (REARCHITECTURE, phase 0). Carried, all of it in the owner's accounts and
   every step written down in [PHASE0_SETUP](PHASE0_SETUP.md): branch
   protection on `main` and the `staging` and `production` environments;
   Sentry's DSN set for the API and the site; `caro.noxioai.com` proxied
   through Cloudflare (WAF, a first rate limit on `/api/*`, `/api/*` not
   cached until phase 4); UptimeRobot on `/api/health` and `/`, alerting to
   Telegram. **Waits on the owner:** the accounts and the DNS.
1. **Containers and environments** (issue #4; one to two weeks; Sobhan, a
   session). **Closed** on 2026-11-07 by the owner's choice (D100), its
   steps carried to `Tecso-Dev/caro` #12. **Built** (this repository's pull request #18): one image for
   the API and the workers, a role per command, and one for the site;
   `compose.yml` for a laptop (the site, the API, Postgres) and, for the
   server, `compose.vps.yml` per environment and `compose.edge.yml`, one
   nginx answering Cloudflare only; the images to GHCR, `:staging` on every
   merge into `main` and `:production` on a tag, pulled by the server every
   minute. The site moves to the server with the API, not after it
   (REARCHITECTURE, phase 1, «As built»). Left, every step in
   [PHASE1_SETUP](PHASE1_SETUP.md): the server, its certificate and its
   settings, the images made public, staging, the first release tag, and the
   switch of `caro.noxioai.com` from Vercel to the server. Reopens D64.
2. **The data layer and the seller listings** (issue #5; about two weeks;
   Sobhan, two decisions of the owner's). **Closed** on 2026-11-07 by the
   owner's choice (D101), its steps carried to #12. Done: the listings read model, as
   the catalog (this repository's pull request #10), and the seller store's
   suite on a real Postgres in CI. **Built** (this repository's pull request
   #19): Kavenegar behind the login's provider interface; the seller store
   in each environment's Postgres, switched on by its env file; the 50 MB
   bound for a corpus, in DATA_CONTRACT and in promotion; the projection
   into the catalog at every deploy and production served from it, which
   phase 1 built. The per-model summaries wait for phase 7's measurement
   (REARCHITECTURE, phase 2, «As built»). Left, every step in
   [PHASE2_SETUP](PHASE2_SETUP.md): an SMS account and its template, and the
   seller listings switched on in staging, tried on the owner's own number,
   then in production. **Waits on the owner:** the provider's account.
3. **The queue and the collection worker** (issue #6; about two weeks; both).
   **Closed** on 2026-11-07 by the owner's choice (D102), its steps carried
   to #12. The queue in Postgres — SERVICES.md's `jobs` table, taken with
   `FOR UPDATE SKIP LOCKED` — and a worker of the same package that runs
   `first_run.collect` as a job, writes its transcript and snapshot, and holds
   one lock per source; the daily Khodro45 run on its pin; promotion still a
   reviewed pull request; alerts for a run that did not come, stopped on a
   block or a robots.txt answering 5xx, or counted far from its usual range.
   The worker runs on the owner's machine until the owner decides that a VPS
   the owner controls counts as that machine. Reopens D47 (no queue) and the
   working agreement's live-request rule. **Built** (this repository's pull
   request #20): the queue, beside the worker, in Postgres or a laptop's
   SQLite; the worker, a role of the image, running first_run with the
   owner's own arguments each day; the bucket, R2 by S3's protocol; the
   records, posted to the server through Cloudflare; the alerts, said by the
   server to Telegram; `compose.worker.yml`. Left, every step in
   [PHASE3_SETUP](PHASE3_SETUP.md): the bucket, the worker's token and the
   bot on the server, the worker on the owner's machine, and seven days of
   runs. **Waits on the owner:** the R2 bucket and the bot.
4. **The edge** (issue #7; about a week; Sobhan). **Closed** on 2026-11-07
   by the owner's choice (D103), its steps carried to #12. `ETag` carrying the corpus
   digest on the three pure reads, cached at the edge and purged on
   promotion, keyed as D47 requires; rate limits tuned from what phases 0 to
   3 saw; Turnstile on the seller login and the contact form, on our own
   site only; a k6 baseline on `/api/search` with its p95 target written
   down. Reopens D47 (no cache), at the edge only. **Built** (this
   repository's pull request #21): the three answers say the edge may keep
   them, five minutes, by an ETag with the served corpus's digest, and
   health names that digest; the purge after a deploy that changed the
   runs; Turnstile on the code request and the contact form, off without
   its keys; the baseline and its target ([PERF](PERF.md)); the site
   check's `edge` line. Left, every step in [PHASE4_SETUP](PHASE4_SETUP.md):
   the cache rule, the purge's token, Turnstile's widget, and the baseline
   on the server. The limits stay the one process's until traffic says what
   to tune them to.
5. **The design system and the panels, in Next.js** (issue #10; one to two
   weeks; Sobhan). **Closed** on its conditions (D104). Tokens that start from the site's palette and evolve,
   with `tests/test_palette.py`'s contrast checks; the operator and seller
   panels brought into it; Playwright end-to-end on the key routes, in CI.
   **Built** (this repository's pull request #22): the system written down
   ([DESIGN_SYSTEM](DESIGN_SYSTEM.md)) and every component held to its
   tokens; the operator's panel at `/admin` -- the inbox, the review queue,
   the listings reports took down, the corpus served -- where it was the
   inbox alone; the key routes and the seller listings walked in a browser
   in CI's `e2e` job. Nothing is left in the owner's accounts: the phase
   closes on its merge.
6. **The site in its own image, Vercel retired** (issue #8; about a week;
   Sobhan, reviewed by the owner). **Closed** on 2026-11-07 by the owner's
   choice (D105), the site still on Vercel, its steps carried to #12. The
   site's standalone build beside the API
   behind nginx, through Cloudflare, every suite run against the same code.
   Reopens D64 for the site. **Built** (this repository's pull request #23):
   the image and its place behind nginx, phase 1's; both images walked in a
   browser before either is pushed, every key route and the seller
   listings; the read after each deploy failing unless Cloudflare served the
   environment and Vercel did not; the repository's side of the retirement
   in a draft pull request, `phase6-vercel-gone`, to merge once the project
   is deleted. Left, every step in [PHASE6_SETUP](PHASE6_SETUP.md): the site
   served from the server, a week of it, and the Vercel project deleted by
   its holder.
7. **Observability, scale, and the D56 review** (issue #9; about two weeks;
   both). **Closed** on 2026-11-07 by the owner's choice (D106), its steps
   carried to #12; D56 kept (D107) and no Kubernetes (D108) on 2026-11-10.
   OpenTelemetry to Grafana, dashboards and SLOs, the full alert
   catalogue; k6 at ten times the target; D56's three conditions measured,
   and then a written decision on Go for the collector, on any boundary
   inside the decision core, and on Kubernetes — whether one VPS still holds
   ten times the target — each its own D-entry. **Built** (this repository's
   pull request #25): `/metrics` and Alloy writing it to Grafana Cloud; the
   SLOs and the whole alert catalogue ([SLO](SLO.md)), the new alerts tested
   in CI; the dashboard; a hundred users held in the sandbox; the hot path
   timed and its largest part of Nurbala's own made a tenth of its cost; D56's
   stages measured, none a bottleneck ([D56_REVIEW](D56_REVIEW.md)). Left,
   every step in [PHASE7_SETUP](PHASE7_SETUP.md): the stack, the collector
   on the server, the dashboard and the alerts loaded, the hundred users on
   the server, and D56's first two conditions from the owner's data.

## The parser — open, recorded

1. **The ranked path's red lines — blocked by a real estimator** (D43, D66).
   `_passes` in `nurbala/ranking.py` has no rule for `manual` or `repaint` and
   lets an unknown through all four; the evidence path judges all four and
   holds an unknown apart (`webapp/api/constraints.py`). Measured on
   SYNTHETIC and left as it is: its rows carry none of the fields the
   evidence rules read, and swapping `_passes` alone sends an unknown into
   budget and odometer relaxation and an empty shortlist (D66). It reopens
   when all three hold: an estimator clears the acceptance gate on a real
   corpus; the rows real ranking scores carry the evidence the four rules
   read; and the measurement is run again — met, broken and unknown, the
   shortlist, the relaxation ladder, and the comparison with price-sort. No
   commit makes the ranked path evidence-aware before then.

2. **The ranked path's province — blocked with the first** (D43, D82). A
   query that names a province is a constraint on the evidence path
   (`webapp/api/constraints.py`). `_passes` has no rule for it, because an
   appraisal `Row` carries no province, so wherever the ranking is served a
   spec that names one is not narrowed. Today that is the SYNTHETIC corpus
   alone, where the intent panel lists «استان» as understood and the
   shortlist is the one without it. It is left as it is, as the red lines
   are, and pinned: `tests/test_ranking.py` turns red the day a `Row`
   carries a province or `_passes` reads one, and `tests/test_api_contract.py`
   section 18 the day a published corpus is ranked. It reopens with the
   first item: an estimator clears the gate on a real corpus, the rows
   ranking scores carry a province, and what an unknown province does there
   — held apart, as on the evidence path, or let through — is measured and
   decided before it is written.

3. **Reading the place a buyer writes — what is not covered** (D82). The
   reader takes a full province name or a province's capital (below), with
   a locative («در», «توی», «ساکن», «استان») or without, and declines what
   is not a place the car should be in: a negation before or after the name
   («غیر از تهران», «تهران نباشه»), a nearness («نزدیک», «اطراف»), a plate
   («پلاک»), «خراسان» or «آذربایجان» alone, which begin several names, and
   «خلیج فارس», which holds one. What it declines stays under «نفهمیدیم».
   It was built and checked on constructed phrasings: no log of what buyers
   write exists, so how they write a place is not measured. Known, and left:
   - A province's name inside a longer name that is not a place is read as
     the province, with the assumption shown: «یزد خودرو», «گیلان خودرو»; so
     is a capital's since 2026-11-25. «خلیج فارس» is not (D83), and since
     2026-11-25, the owner's choice on a measurement (K2, D130), neither are the
     companies' names the owner chose: «کرمان موتور», «کرمان خودرو», and
     Iran Khodro with four of its plants', «ایران خودرو تبریز», «… مازندران»,
     «… کرمانشاه» and «… خراسان», written with a space or as one word. Each
     is declined whole and listed under «نفهمیدیم»: of 12 such names 12 read
     no province where 2 did, and of 4 beside a place 4 read the place alone
     where none did; none of the suites' 1,296 queries changed. Left: a
     place before «موتور» or «خودرو» that are no company's reads no province
     («پراید کرمان موتور سالم», Kerman and an engine in good order), pinned
     by a test; and the names not chosen read as their provinces, as the
     first sentence says. «خلیجفارس» with no space is not matched at all,
     and «خلیجِ فارس» typed with a kasra is read as the province, since a
     diacritic is not stripped.
   - A province's capital is read as its province since 2026-11-25, the
     owner's choice on a measurement (P1, D128): the eighteen whose name is not
     their province's, `OTHER_CAPITALS`, the table the listing parser reads
     (D93), read wherever a province's name is read and declined wherever
     one is. The page always says which province it took a capital for
     («مشهد» را استان خراسان رضوی گرفتیم), after a locative too, where a
     province's own name says nothing. Measured before it was built, the
     predictions locked, every one held: after «در», 20 of their 20
     spellings are read; with nothing before them, 6 of 6; two joined by
     «یا», 2 of 2; after a negation, a nearness or a plate, 6 of 6 are
     declined; and none of 5 words that only hold a capital's letters
     («مشهدی», «درشت») is read. Of the 1,253 queries the suites handed the
     parser, 96 name a capital, and the provinces changed on 69 of them and
     on no other. Known, and left, pinned by a test: a distance from a
     capital is read as its province («پراید تا ۵۰ کیلومتر فاصله از کرج» as
     Alborz), as a distance from a province's own name is.
   - Any other city is not read (D74): «کاشان», «دزفول», «بندر انزلی». In a
     clause that names a model a city was dropped without a word, because
     such a clause is taken as understood whole: of 350 phrasings of 35
     cities, 10 were listed under «نفهمیدیم» and 340 dropped (D83). A cue
     the reader already knows («در», «توی», «ساکن», «اطراف», «نزدیک به»,
     «غیر از», «پلاک» …) is now listed with the one or two words after it,
     past «شهر» and «استان»: «در کاشان», «ساکن در شهر بندر انزلی», and
     «پلاک ملی در کاشان» as two, «پلاک ملی» and «در کاشان». So is one after
     a budget's amount, which the budget clause used to take whole (item 4).
     Nothing is read from it; the page says the city was seen and not used,
     and the province panel and the ranked path are as they were. On the
     prototype it showed the city in 220 of the 350 phrasings, before a
     capital was read. Known, and left, each pinned by a test so that it
     changes on purpose: a city no cue stands before («پراید کاشان»); a
     second one after « و » or «یا», where «یا» is itself taken as the
     second word of «در کاشان یا»; and «نه» and «بدون», which the reader
     knows and this does not, so «پراید نه کاشان» is still dropped, where
     «پراید نه مشهد» lists «نه مشهد». And any word after a cue that is no
     place is listed all the same, unless it is one of the three the
     stoplist holds: «حد», «حال», «بودجه».
   - «تهرانپارس», «پارس‌آباد» and «شاهین‌شهر» add no model since 2026-11-19,
     when a model's name became a word of its own (item 4, D112), and
     «شهریار» sets no commute use since 2026-11-20, when a cue became one too
     (item 4, D118). After a cue «تهرانپارس» still lists «در تهران», the part
     before the alias, which reads as a province: the place reader blanks a
     model's name wherever it stands. It was so before D82.

4. **What the parser drops without a word** (D83). Three ways, found while
   the cities were measured and tried on the real parser. The owner asked
   for all three to be measured before any was touched, with the predictions
   written beforehand, and each is changed only where the measurement showed
   the change clean:
   - A distance cap with no «کارکرد» before it («۲۰۶ زیر ۱۰۰ هزار کیلومتر»)
     was neither read nor listed. It is read now, in four shapes: a cap word,
     a figure and a distance word («زیر ۱۰۰ هزار کیلومتر»); the figure first
     («۱۰۰ هزار کیلومتر یا کمتر»); the distance word first («کیلومتر زیر ۱۰۰
     هزار»); and «زیر ۱۰۰k». «حداکثر» joins the «کارکرد» form. Of 20 caps
     written for it 19 are read, none wrong, and none of the 12 phrases that
     hold a distance and are no odometer, nor of the 8 that give a figure and
     no cap. With neither «هزار» nor «کارکرد» before the figure, it is a cap
     only from 10000 on: «تا ۱۰۰۰ کیلومتر دورتر» is a distance to travel and
     «وانت تا ۱۵۰۰ کیلو» a weight. Known, and left, each pinned by a test so
     that it changes on purpose, each read by nothing and, in a clause that
     names a model, listed by nothing either: a bare figure («پراید ۵۰ هزار
     کیلومتر»); a cap from 1000 to 9999 with no «هزار» and no «کارکرد»
     before it, so «تا ۵۰۰۰ کیلومتر کارکرد» too; «بیشتر از ۵۰ هزار کیلومتر
     نباشه»; and «کیلومتری» («زیر ۱۰۰ هزار کیلومتری»).
   - The budget clause takes everything after its amount up to the next
     «،», so a word after the amount went with it, and
     «پراید تا ۳۰۰ میلیون در مشهد» lost the city. The clause is still taken
     whole, and the budget and the rest of the spec are as they were; what
     stands after the amount is now read as one more clause by the rule of
     item 3, for a cue and no more, cut the way the rest of the query is
     (a year clause taken out, what was acted on blanked). Of 35 cities
     written after a budget, 35 are listed (a capital is read as its province
     instead since 2026-11-25, item 3); none of the 171 queries the
     suites and the measurement hold changes; a colour, a filler, a trim
     or a unit word after the amount lists nothing, as before. Known, and
     left, each pinned by a test so that it changes on purpose: what stands
     between the cue and the amount («قیمت در کاشان ۳۰۰ میلیون») is still
     taken with the clause and dropped; and a second budget in the same
     clause lends its «تا» to the place before it, as «یا» does.
   - A model's number inside an amount or a year added a model nobody wrote:
     «دنا تا ۱۳۱۰ میلیون» added `pride`, «تیبا مدل ۱۴۰۵» added `405`. A number
     is read now only where it stands alone: in the query less its amounts
     of money, and not beside another digit. Of 2901 budgets «تیبا تا N
     میلیون» 54 added a model, and of 26 years «تیبا مدل Y» 1; none does.
     The 45 uses of a number as a model written for the measurement are all
     read, the 18 amounts and years that hold one give the models written,
     and none of the suites' 51 queries, nor of 120 ordinary sentences,
     changes. Known, and left, each pinned by a test so that it changes on
     purpose: a number after «و» that follows a scale word is the amount's
     («تا ۳۰۰ میلیون و ۲۰۶»), as it was for the budget; and a name is matched
     as ever, so «پژو۲۰۶۹» and «پژو 206 میلیون» still read 206.
   - A cue or a model alias was matched inside a longer word: «محدوده» set a
     flexible budget, «بارفروش» a cargo use, «پارس‌آباد» the model `pars`.
     Measured, not changed, and left to the owner, since which letters may
     stand beside a word is a choice about Persian and not a measurement.
     For the cues it changed on 2026-11-20 (D118), the owner's choice on two
     measurements, the predictions locked first each time: a cue is a word
     of its own by the model names' rule, with the adverb's «ا» and the
     spoken copula also allowed after it; «کار », written with a trailing
     space, takes no ending; and «تاکسیرانی», «بارکش», «باربر», «سودآور» and
     «پرسود» are cues of their own. On a fresh set: 9 of 11 words that hold
     a cue and are no use of it cleared, where the old rule cleared 4, and
     10 of 10 true forms and 10 of 10 plain cues read as before; none of the
     suites' 1,107 queries reads differently. «پراید آبی رنگ», a blue Pride,
     is no longer the red line «بی رنگ». Left: «بارها» and «شهریه», an ending
     each; «این بار», a cue that is a word of another meaning; and «کم
     مصرفترین», a cue glued to «ترین».
     For a model's name it changed on 2026-11-19 (D112), when run17 showed what
     the old rule did to the site: three Suzuki Grand Vitaras read as IKCO
     Taras («تارا» inside «ویتارا») and two Renault Pars Tondars as Peugeot
     Parses, the Tara page's highest price a Vitara's 7.575 billion toman. The
     owner chose, on two measurements, a name as a word of its own in both
     readers (`nurbala.ingest.models.names`): no letter before it but a «و» typed
     on; none after it but an ending Persian puts on a noun («ی», «م», «ش»,
     «مو», «ها» …, and the spoken copula «ه» and «ست» since 2026-11-20, the
     owner's choice, D117); and not before «تندر», «شهر» or «آباد», nor after «تهران»
     or «تندر» (that last the same night, D114, measured: 7 of 7 titles and 3
     of 3 queries with the words the other way round, «تندر پارس رنو», where
     the rule had none). Made titles: 8 of 8 Vitaras, 4 of 5 Pars Tondars, 5 of
     5 with «تهرانپارس», 5 of 5 with a place in two words, where the old rule
     was right on none, and 29 of 29 ordinary titles as before; 27 of 27 true
     forms with an ending or a «و» kept, and 9 of 10 words that hold a name and
     are none cleared («پارسال», «پارسیان», «پارسا», «سمندر»). Left: «پارسی» is
     Pars, «ی» being an ending, and «پارسه» and «شاهینه» are models since the
     copula, as they were before the rule; and run17, a published file, keeps
     its five misread rows until a later corpus is promoted.
     On 69 words that hold a cue or an alias and are no use of it, and 33
     true forms that carry a suffix: no letter before it clears 30 of the
     69 and loses none of the 33, but stops reading a name with a prefix
     typed on, «وتیبا»; no letter on either side clears 63 and loses 16 of
     the 33; the same with a list of suffixes, written by hand for it,
     clears 58 and loses 2. On 2026-10-18 the owner chose to leave all three
     (D84).

   Next: each case left in items 3 and 4 is a candidate round of its own,
   and none is queued; the owner picks one, or none.

5. **The budget floor — what is read, and what is left.** A floor is a
   cue («از» or «بالای», and not the end of a word), an amount of money, and
   «به بالا», with nothing between them. A soft word may stand before the
   amount («حدود», «تقریبا»), and after it the unit that «۱ میلیارد و ۲۰۰
   میلیون» leaves and a currency word. A floor and a year are also written
   together («از ۲۰۰ میلیون مدل ۹۸ به بالا»), and then the only «به بالا» is
   the year clause's: the floor is read there too, and the year clause as it
   was. A figure with no scale word is not money, so «از ۳۰۰ به بالا» sets
   no floor and is listed under «نفهمیدیم». A floor's amount is not also the
   ceiling: the budget cues and the lone amount read the query with the
   floor's phrase blanked out, so a floor alone has no ceiling and assumes
   nothing. Two changes, each measured before it was made, in two commits;
   88 rows of `tests/test_ranking.py` pin what is read and what is left, and
   the panel prints what is read under «کف بودجه». They answer two faults
   found while the third change of item 4 was tested, and older than all
   three:
   - The text between «از» or «بالای» and the first «به بالا» went to
     `parse_amount`, which takes a bare number for millions. «از» was matched
     at the end of a word («شیراز», «اهواز», «نیاز») and as the word of «غیر
     از», and «به بالا» is also the tail of a year clause, so «پراید از مدل
     ۹۸ به بالا» set a floor of 98,000,000 and «پراید ساکن شیراز مدل ۱۴۰۱ به
     بالا» one of 1,401,000,000. Of 35 such phrases, five years after seven
     lead-ins, 35 set a floor; none does now. With words between a «از» and
     an amount, the amount that was the budget became the floor: of 128
     phrases written to show it, 128 set a floor, 96 the budget's amount and
     32 an odometer's «۱۰۰ هزار»; none does now. On run16, «پراید از مدل
     ۱۴۰۱ به بالا» matched none of the 53 Pride listings and matches 1, as
     «پراید مدل ۱۴۰۱ به بالا» does.
   - A floor was read as a ceiling too. With no cue clause the first amount
     of money is taken for the ceiling, with the assumption «عدد قیمت را
     سقف بودجه فرض کردیم» printed, and a floor's amount was that amount: of
     144 phrasings of a floor, six forms and six amounts, with no model and
     with three, 144 had it for both and 96 printed the assumption; none
     does now. On run16, «پراید از ۴۰۰ میلیون به بالا» matched none of the
     53 and matches 47 (3 have no price, 3 are below it).

   Of the 16378 queries written for the checks of the last three changes,
   162 differ from the parser before these two, each holding «به بالا» and
   each in the floor alone; none of the 171 queries the suites and the
   measurement hold changes. On 16378, 1553, 572 and 169 queries of the
   measurements and 28923 generated ones, a separate copy of the rule, kept
   outside the repository, returns what the code returns.

   Known, and left, each pinned by a test so that it changes on purpose.
   The old rule took whatever stood between the cue and «به بالا», and read
   some floors right by accident; the tied rule does not. Of 572 phrases
   written for the last measurement the floor changes on 272: on 128 it was
   the budget or an odometer's figure and is none now, and on 144 it was
   right and is no longer read: a word between the cue and the amount
   («از قیمت ۲۰۰ میلیون به بالا», and «بودجه», «مبلغ», «حدودا»; 96); the
   «از» that ends a word («شیراز ۲۰۰ میلیون به بالا»; 24); and the lower end
   of a range with a year clause («از ۲۰۰ تا ۴۰۰ میلیون مدل ۹۸ به بالا»;
   24). In the first two the amount that was the floor is the ceiling now,
   with the assumption printed where no cue clause names it: the meaning
   reversed. In the range the upper end is the ceiling, as it was. The old
   rule had paired 120 of the 144 with a wrong ceiling as well.

   Measured, not changed, and left. «بالای ۴۰۰ میلیون», without «به بالا»,
   sets no floor, and its amount is taken for the ceiling, with the
   assumption printed: the meaning reversed when a floor is meant. Of 456
   phrasings written for the measurement, 144 mean a floor («بالای X»,
   «بالای X باشه», «بالای X، سفید», and three with another requirement
   after it) and 312 a ceiling (thirteen forms of a negation: «بالای X
   نباشه», «نشه», «نره», «نیست», «نمی‌خوام» and the rest). Read as a ceiling
   it is right on 312. Read as a floor wherever it stands, it is right on
   144; a floor except where a negation the province reader already knows
   stands beside it, on 264; a floor only before a list of positive words,
   on 360. No rule reads both kinds right, and the owner chose to leave it
   as it is.

   Other words for a floor — built in part. «حداقل X», «حداقل قیمت X» and the
   suffix «X و بالاتر», «X و بیشتر», «X یا بیشتر» are a floor (`_FLOOR_L`,
   `_FLOOR_T`), tried after the two floors above; a negation right after the
   phrase (thirteen words) leaves it to the ceiling rules. Before, none was:
   of 192 phrasings of eight forms (six amounts, with no model and with three)
   all 192 had the amount for the ceiling, 168 with the note printed and the
   24 written «حداقل بودجه X» with nothing said, as were 12 of 12 written
   «حداقل قیمت X». Measured before it was built, on 1736 inputs and ten rule
   sets: of 954 phrasings with a meant reading it repairs 330 and breaks none
   that was right in the sets that hold its words; the 607 queries the
   suites hand the parser, 56 phrasings with a figure that is not money and
   119 ordinary sentences are read as before. On run16 «پراید حداقل ۴۰۰
   میلیون» matches 47 of the 53 Pride listings where it matched 3. Left, each
   pinned by a test so that it changes on purpose:
   - «حداقل بودجه X» is a ceiling, as it was: the «بودجه» cue takes the
     amount. It may say what the buyer has to spend and not the price asked,
     which is a rule about Persian and the owner's. Reading it too would
     change 66 more of the 954, the ones written to mean a floor, and break
     none; whether buyers mean a floor by it is the question.
   - «بیشتر از X», «بیش از X» and «بالاتر از X» are ceilings, as they were. They
     are the ambiguity of «بالای X». Four rules that read them were measured;
     they break 96, 144, 240 and 324 right readings of negated ceilings, and a
     guard that looks after the phrase sees none of a negation before it
     («نباید بیشتر از ۴۰۰ میلیون باشه»: 0 of 108 kept as a ceiling by the three
     without a whitelist, 36 of 108 by the one with it). The existing year
     form reads «بیشتر از X مدل Y به بالا» as a floor, through its bare «از».
   - «حداقل ۴۰۰ میلیون پول دارم», what the buyer has, is a floor (12 of 12).
     On run16 that shows 47 listings where the ceiling showed 3; that is a
     result of this corpus's prices, 66 of 69 priced listings being at or
     above 400 million, and it reverses on a corpus of cheap cars.
   - A negation outside the thirteen is not seen (0 of 36 made outside the
     list kept as a ceiling), and a number glued to a word, «پراید۴۰۰ میلیون
     و بالاتر», is not read.

   A ceiling read as a floor before a year clause — built. «پراید کمتر از ۴۰۰
   میلیون مدل ۹۸ به بالا» was a floor of 400 million and no ceiling, and nothing
   listed, because `_CUE` is the bare «از», which is the tail of «کمتر از»:
   288 of 288 made phrasings (six comparatives, six amounts, two years, four
   contexts). A floor whose cue a comparative stands right before («کمتر»,
   «پایین‌تر», «ارزان‌تر», «ارزون‌تر») is refused, and the ceiling rules read
   the query as they do for «زیر»: all 288 are a ceiling of the amount with the
   year clause as it was. 0 of the 1,104 other made phrasings change (the plain
   floor with a year clause, «بیشتر از», «بالاتر از», «بیش از», «بالای X به
   بالا», the ceilings that were right, a comparative with no year clause), and
   of 25 ordinary sentences one does, the same fault. Left: «بیشتر از» and
   «بالاتر از» still read the floor (D84); two floors in one query, and a
   floor by word beside one by cue, are not pinned.

   A bare «X به بالا» — built (2026-11-18, the owner's call; D111). «پراید ۴۰۰
   میلیون به بالا», with no «از» or «بالای» before the amount, set no floor,
   and the amount was taken for the ceiling with the assumption printed: the
   meaning reversed, on 120 of 120 made phrasings of five forms («X به بالا»,
   «X تومان به بالا», «حدود X به بالا», «X به‌بالا», «X به بالاتر»; six
   amounts, four contexts). It is a floor now (`_FLOOR_BARE`), tried after
   the floors above: 120 of 120 with nothing printed, and 6 of 6 with a year
   clause after it. A negation right after it leaves it to the ceiling rules,
   as for the other floors (24 of 24). The predictions were written before
   the measurement, and held but for one count: the controls were 132, not
   164. None of the 132 phrasings that had to stay as they were changes, and
   of the 818 queries the suites hand the parser the 6 rows that pinned it as
   left change, each to the floor.

   Found by hand after the measurement, and read as they were: a ceiling's cue
   right before the amount, «تا», «زیر», «حداکثر», or a comparative with or
   without «از». The rule as measured read «تا ۴۰۰ میلیون به بالا نمی‌تونم»,
   whose negation is in no list, as a floor, and «کمتر از ۴۰۰ میلیون به بالا»
   too: the guard it meant for the comparative looked right before the
   amount, where «از» stands. The hazard the round before named, «تا ۴۰۰
   میلیون به بالا نره», is a ceiling after the 13 negations the parser holds
   and after 5 outside them. Of 122,768 queries composed of parts after the
   measurement (eight leads, seven years, 40 budget forms, four separators,
   eleven tails), the 19,240 that change each hold an amount of money with
   «به بالا» or «به بالاتر» right after it. Left, each pinned by a test: a
   negation outside the list («۴۰۰ میلیون به بالا نمی‌تونم» is a floor); a
   figure glued to a word («پراید۴۰۰ میلیون به بالا» is not read); and two
   floors in one query, where the one with a cue is read and the other
   amount is taken for the ceiling.

   Ranges — built (2026-11-18, the owner's call, measured in the round of the
   bare form; D111). «بین ۳۰۰ تا ۴۰۰ میلیون» read no floor: the upper end was the
   ceiling and the lower end was dropped, or the first amount was taken for
   the ceiling with the assumption printed, which after «بین X و Y» and «X الی
   Y» was the lower end where it had a scale word. Right on 0 of 136 made
   phrasings of six forms (six pairs, four contexts). Both ends are read now
   (`_RANGE`, before the floors), on 120 of the 136: «بین X تا Y», «از X تا
   Y», «بین X و Y», «X الی Y», «X-Y», and «X تا Y» where X has its scale word.
   A lower end with no scale word takes the upper's, or a million below a
   billion, so that the upper is above it and no more than ten times it. Left
   as they were, by the owner's choice on the measurement: the 16 «X تا Y»
   with neither «بین» nor «از» and no scale word on X, since «پژو ۲۰۶ تا ۴۰۰
   میلیون» and «تیبا ۱۴۰۰ تا ۲ میلیارد» are written the same way — since
   2026-11-22 an X with a decimal part is let through, a model's number and a
   year having none, unless it stands right after «موتور» or «حجم» (G3, the
   owner's choice on a measurement, D123; item 6) or, since E2 (D125),
   «پیشرانه», «توربو», «سی سی» or «cc», and so is a whole X that
   is neither, as far as its digits say (W3, D124, «A range's whole lower
   end» below); and a range written upside down, «بین ۴۰۰ تا ۳۰۰ میلیون»,
   the ceiling of 300 million it was (8 of 8). The predictions held but for
   two: the controls' count, and
   the upside-down range for the first candidate, which read «بین ۱.۵ تا ۱
   میلیارد» as a floor of 1.5 million on 4 phrasings. The ten-times bound was
   added before the owner was asked, and the candidate put to them holds it.
   None of the 132 controls changes, and of the queries the suites hand the
   parser, the 2 rows that pinned a range as left change, each to both ends.

   Found by hand after the measurement, and read as they were: a range that a
   ceiling's cue stands right before («حداکثر ۳۰۰ میلیون تا ۴۰۰ میلیون») or a
   negation follows at once; and, with neither «بین» nor «از», a dash with a
   space beside it («پژو ۲۰۶ - ۴۰۰ میلیون», read as measured as a floor of
   206 million) and a lower figure that is a model's number («پژو ۲۰۶-۴۰۰
   میلیون», «پراید ۱۳۱ الی ۴۰۰ میلیون»). Of the 122,768 composed queries,
   27,648 change beyond the bare form, and each holds two figures joined by
   «تا», «الی», a dash or «و», the second an amount of money. A phrase after
   « و » that the range's clause used to take with it is listed now, as after
   a floor. Left, each pinned by a test: a lower end written «۱ میلیارد و ۲۰۰
   میلیون»; a year against a price with a bare dash («تیبا ۱۴۰۰-۲ میلیارد» is
   a range from 1.4 billion); «از» and a figure with no «مدل» («تیبا از ۹۵ تا
   ۴۰۰ میلیون» is a range from 95 million); and a figure glued to a word.

   A range's whole lower end — built (2026-11-22, the owner's call on a
   measurement; D124). With neither «بین» nor «از» and no scale word, «۵۰۰ تا ۸۰۰
   میلیون» was a ceiling of 800 million, the 500 dropped: D111's guard held
   back every whole X, and read 0 of 20 made ranges (five pairs, four
   shapes). It holds back now a whole X that may be a year -- two digits
   from 60 to 99, four from 1300 to 1499 or from 1950 to 2030, or one right
   after «سال» -- or a model's number: of three or four digits, one that is
   not a multiple of 50, a price a buyer names being round («پراید ۱۴۱»,
   «پژو ۳۰۱»). What it lets through, the range rule judges as it judges the
   X of «الی»: the table's model numbers and a year after «مدل» are refused,
   and the ten-times bound holds. Measured first, the predictions locked,
   every one held: 20 of 20 made ranges are read; 14 of 16 controls as
   before, where letting every whole X through read 6 and the year guard
   alone 11; and of the 1,184 queries the suites hand the parser, the four
   rows that pinned it changed, each to both ends. A model's number that is
   round or of one digit was read as the lower end («ام وی ام ۵۵۰ تا ۹۰۰
   میلیون» from 550 million, «تیگو ۸ تا ۹ میلیارد» from 8 billion); measured
   the same day, the owner's call, it is held back since then where the
   owner's list gives it to the name right before it (M3, D126): «تیگو» 5, 7, 8;
   «آریزو» 5, 6; «مزدا» 2, 3, 6; «ام وی ام» 110, 315, 530, 550; and since
   2026-11-25, the owner's choice on a second measurement (D127), «هایما» 7, 8 and
   «اس» 3, 5, 7, a series word between a make and its number («جک اس ۵»). The
   list makes no model a query names; of 7 model numbers made for it 6 are a
   ceiling alone, and of 7 prices' ranges after a word 6 are read as before;
   with the two names, 6 of 6 more, and 3 of 5 more ranges. Left, each pinned
   by a test: a model's number after a name the list does not hold is the
   lower end; a listed number meant as a price is held back («مزدا ۲ تا ۳
   میلیارد», «هایما ۷ تا ۸ میلیارد», «اس ۵ تا ۶ میلیارد»); and a lower end that is
   not round, or is also a year, is held back as before, a ceiling alone
   («۳۸۰ تا ۴۲۰ میلیون», «۱۴۰۰ تا ۱۸۰۰ میلیون», «۲۰۰۰ تا ۲۵۰۰ میلیون», «۷۰ تا
   ۹۰ میلیارد»).

   A negated floor — built (2026-10-30). «پراید از ۴۰۰ میلیون به بالا نباشه»
   was read as a floor of 400 million with no ceiling: the meaning reversed,
   on 312 of 312 made phrasings (thirteen negations, six amounts, four
   contexts) and 96 of 96 with «بالای». A rule about Persian, which the owner
   took: the negations `_floor_by_word` already refuses after its phrase are
   refused after the «به بالا» of «از X» and «بالای X» too, and the query
   reads as a ceiling with the assumption printed, on 312 of 312 and 96 of 96;
   0 of the 1,609 other made phrasings change (a positive tail, three
   negations outside the list, the negation after a year clause, and the sets
   of the earlier rounds). Left, each pinned by a test: a negation outside the
   list («نمی‌رسه», «نباید باشه»), a word between the phrase and the negation,
   and a negation after a year clause («از X مدل ۹۸ به بالا نباشه»), where it
   may be the year's.

   Next: none of the floor's topics is left for a round of its own. What is
   left of each is pinned by a test and named above. The phrasings of the
   earlier rounds, this one's among them, were written outside the
   repository; the forms and counts given here are enough to write them
   again.

6. **Decimal marks — what is read, and what is left.** «۱/۵ میلیارد» and
   «۱٫۵ میلیارد» (U+066B) are read as 1.5 billion since 2026-10-29, and were
   read as 5 billion (0 of 20 phrasings each, five amounts and four shapes;
   «.» and «,» were 20 of 20, and are). The decimal part is one or two digits
   after «/» or «٫» with no digit after them, inside an amount with a scale
   word: «۱۱۱/۳۰۰ میلیون» is still 300 million and a date is no amount. «،»
   is read as a decimal mark since 2026-11-22, the owner's choice on a
   measurement (C2, D122): one or two digits on each side of it, and not right
   after «مدل» or «سال», whose number is a year. Measured first, the
   predictions locked, every one held: 20 of 20 true decimals, where today
   read none, and 10 of 10 «،» that separate, as today; of the 1,145 queries
   the suites hand the parser one changed, the row that pinned «۱،۵
   میلیارد» as 5 billion. The five published corpora hold no «،» between
   digits, so the listing parser needs no rule for it. Known, and left, each
   pinned by a test:
   - «۱۰/۱۲ میلیون», two numbers with a slash between and a scale word, is
     10.12 million (read as a range it would be 10 to 12).
   - «،» before three digits is not read: «۱،۵۰۰ میلیون» is 500 million.
     Reading it as thousands too (C3) read all 20 measured right and one
     separator of 10 wrong, «رانا پلاس ۹۹،۹۰۰ میلیون» as 99.9 billion; the
     owner chose the decimal alone.
   - A range whose lower end has a decimal and no scale word of its own was a
     ceiling alone, with every decimal mark: «1.5 تا 2 میلیارد» was a ceiling
     of 2 billion, the 1.5 dropped. Found by hand on 2026-11-22, while «،» was
     built, it was measured the same day, the predictions locked first, every
     one held, and the owner chose G3 (D123): D111's guard lets through an X with a
     decimal part, unless right after «موتور» or «حجم». 20 of 20 made ranges
     are read, where today read none; 10 of 10 controls as before, where
     letting every decimal through read 8; and of the suites' 1,171 queries
     the two rows that pinned it changed. An engine written with another
     word was read as the lower end, «سی سی ۱.۶ تا ۲ میلیارد» and «توربو ۱.۷
     تا ۲ میلیارد» from 1.6 and 1.7 billion; measured the same day, the
     owner's call, «پیشرانه», «توربو», «سی سی» and «cc» are words before an
     engine's size too since then, the last two not right after a number,
     which has said the size already (E2, D125): 9 of 10 made engines are a ceiling
     alone, where today read none, and 4 of 6 prices' ranges after such a
     phrase are read as before. «پژو ۲۰۷ سی سی ۱.۶ تا ۲ میلیارد» was a range
     from 1.6 billion, the model's number before «سی سی» read as a size said;
     since M3 (D126) the same day, one of the table's model numbers before «سی سی»
     or «cc» is no size said (item 5, «A range's whole lower end»). Left:
     «دنا توربو ۱.۵ تا ۲ میلیارد» and «تارا توربو ۲ تا ۳ میلیارد» a ceiling
     alone. «X تا Y» with a
     whole X, D111's guard's cost, was measured next, the owner's call, and
     is read since the same day where X is no year and, of three or four
     digits, round (W3, D124; item 5, «A range's whole lower end»).

## The product gaps

1. **Data.**
   - Divar: a first live run of `DivarCarAdapter`. Review Divar's terms and
     robots directives for the car category first, and record the finding
     whatever it says. Then probe: `scripts/page_probe.py` fetches up to five
     public pages under the same robots gate and pause, keeps them on his
     machine, and prints a skeleton that can be sent back with no digit and,
     with `--no-text`, no text in it. That was done on 2026-10-26 for
     `/s/tehran/car`; the `light` slug the adapter held answered 404, and is
     gone from its table. robots.txt was unchanged (92 bytes, four rules) and
     the page is server-rendered, so no browser is needed: the 24 listings are
     in one JSON-LD list and in the cards. The extraction is written from that
     (`nurbala/ingest/divar_page.py`) and has read the saved page once, by
     `first_run.py --page <the saved file>`, which prints the inventory and, in
     counts, what the parser had to assume. That first read (24 of 24 listings):
     `IRR` and `KMT` on all 24; 22 prices equal to the card's toman figure (the
     node's number is rials), 2 with no displayed price to confirm them; the damage field
     holds four values (intact 18, some-scratches 3, some-paint 2, half-paint 1)
     and is now the body condition; make and model filled on 14, because the
     table is domestic only; three prices under the 10M floor, which the
     eligibility gate did not refuse until now; three years on which the node
     and the title disagree and one odometer on which the node and the card do.
     Still to read: those four (the report lists them as numbers), what the ten
     listings outside the table are called (the report counts the brand and the
     model), and `?page=2`, which has not been asked. Only then the run: one
     city and a handful of pages; volume is not the point. `NURBALA_SELLER_SALT` must be set. Expect to be blocked; the adapter
     stops and says so, and that is the design. Who: the owner. Closes when
     the run's inventory is read and recorded, published or not.
   - Bama: a larger corpus. The four published runs hold 73 to 77 listings
     each, and no estimator has cleared the gate on any of them. The size and
     the spread a run needs are written down before it is collected (D35:
     acquisition and estimator do not change in the same run). Who: the
     owner runs it; a session writes the plan, the predictions and the
     promotion. Closes when a corpus is promoted and its D-entry says what
     it can and cannot judge.
   - Sheypoor and Khodro45: adapters, under the same rules — robots.txt read
     in code, no evasion, no contact details, a business badge the only
     source of a seller's type (D26). The owner probes first
     (`scripts/page_probe.py --source sheypoor --origin … --url …`); the probe's
     pages stay on his machine, and the adapter is built and tested offline
     against them. Two commands a source: the probe on the site's own home
     page and on the car list page he copies out of his browser's address bar
     (the session cannot know either address, and does not ask a site for it),
     then `page_probe.py --survey <the saved list page>`, whose whole output is
     counts, shapes and short categories and can be sent as it is. If the list
     is drawn in the browser and the page comes back empty, the same probe with
     `--render browser`, with `--wait 8` where the rows arrive after the page
     does (Khodro45's auction table is skeletons in the HTML). Sheypoor and
     Khodro45 are both Next.js; the survey reads their data stream. Closes
     when the adapter's suite runs offline and a first small live run has
     been read. The suites run offline (2026-10-29: `nurbala/ingest/khodro45.py`
     and `nurbala/ingest/sheypoor.py`, built against the owner's saved pages);
     the live runs are next.
   - `province` where the market is. run16, the corpus served, carries it
     on all 73 rows: 42 stated, 31 by a city that shares its province's
     name, where run14 had 76 of 77 and run13 34 of 74. Every line of run16
     was read before it was published, and no district named like a
     province stands behind any of its 42 stated rows (D80). The car page
     and the lists — search's tables and compare's evidence rows — draw it,
     with how it was read (D81). The search reads it (D82): «پراید در
     تهران» is a constraint like the budget, so a car in another province
     is left out, one with none is held apart and named, and the panel
     lists «استان: تهران». On run16 that is 18 matches and none apart; on
     run13, 3 matches and 31 cars apart; on run11, which holds no province,
     no match and every Pride apart. The ranked path does not read it (the
     parser, item 2).
   - Longitudinal collection. Time-dependent and unrecoverable: a day not
     collected is gone. A second discovery run is a new sample, not a
     series: on run11's pin, 26 days later, 3 of its 76 listings were drawn
     again (TEMPORAL_CONTRACT.md §10). Khodro45 is different, and the owner
     runs it daily from 2026-10-30: its list is newest first and forty pages
     read the newest quarter of it in order, so a first sighting can stand
     for an arrival -- sixty pages from 2 November, the owner's choice after a
     Saturday brought 287 new listings to a window of 492; §11 of the same document says what that supports and
     what is measured first. The owner decided its three questions on
     2026-10-30: the axis is our first sighting, `created_time` is read as an
     audit only, and the series goes in `caro.corpus/1` as optional fields.
     Who: the owner, on a schedule he sets. Closes when a series is
     collected on one pin and its watch rounds are recorded.

2. **An estimator that clears the gate on real data** (D43). Run the ladder
   in `nurbala/appraisal.py` — `GlobalQuantiles`, `ComparableQuantiles`,
   `LogLinearQuantiles`, and `PartialPoolingQuantiles` — against
   `AcceptanceGate` on a larger real corpus, and report whichever wins; if it
   is the baseline, ship the baseline and say why. Until one clears, nothing
   is ranked on real data, and compare's gated branch stays unmeasurable:
   when it becomes measurable, build the three-state fixture (vehicle,
   assignment, `unknown`) and measure detail, compare alone, compare beside a
   vehicle, and search. Who: a session, on a corpus the owner collected. The
   gate is not edited after its output is seen (D35). Closes when the gate's
   verdict on a real corpus is recorded, whatever it is. One collection can
   also be asked the other question D55 names, with
   `scripts/benchmark_within.py` (protocol `within_collection`, built
   2026-10-30): its verdict is about that collection of one source alone, and
   does not close this item.

3. **Accident damage from listing photos.** Not built. When it is, its output
   is recorded as inferred, not observed, and says «قابل تشخیص نیست» when it
   cannot tell. Who: the owner chooses the model and where it runs; a
   session measures it on photos he provides before anything is shown.
   Closes when its accuracy and its refusals are measured and recorded.

4. **Authenticator-based login.** Built and deployed (D89). The owner
   chose O1 on 2026-10-30 ([ACCOUNTS_AND_PAYMENT](ACCOUNTS_AND_PAYMENT.md),
   «The operator's login»): the admin view opens with `NURBALA_ADMIN_TOKEN` and,
   where `NURBALA_ADMIN_TOTP_SECRET` is set, the six digits of an authenticator
   app, each code accepted once (`webapp/api/totp.py`, RFC 6238; section 21
   of the contract suite). With the token unset it does not open at all; with
   the secret unset the token alone opens, as before; with a secret that is
   not a key, nothing opens. Closes when the deploy holder has set the secret
   and `/api/admin/status`, read from the outside, says its second factor is
   on.

5. **Deploying.** The Vercel project is in another account than the
   owner's, and its holder deployed `main` from `Tecso-Dev/caro` on
   2026-10-14 (D78). A push to `main` deploys: `1ebbf4a` was on the site
   within about three minutes of its push on 2026-10-15 (D80), and
   `4273047` was on the site when it was read on 2026-11-18 (D109). From
   #30, CI pushed each green merge there itself and read the site after
   it, by the owner's deploy key; the first was `7585632`, read on the site
   about a minute after the push on 2026-11-19 (D110), and the last
   `b9f9090`, #42's merge, on 2026-11-20. The owner chose on 2026-11-21 that
   nothing is pushed to `Tecso-Dev/caro` any more (D119, [DELIVERY](DELIVERY.md)):
   the site stays at `b9f9090` until the server serves it. Checked
   there on 2026-10-25 (D84):
   the contact page has its inbox off and links to the repository's Issues
   (`NURBALA_INBOX=off`, D68), and the car page draws the province with how it
   was read. The inbox is off because a function's disk keeps nothing; it
   can be on only where something keeps what is written, which is a choice
   for the owner and steps for the deploy holder.

6. **Calibrate the confidence policy.** The bands are judgement. With real
   data they should be revisited against observed decision quality and
   relabelled — or kept, and described honestly as policy. Who: a session,
   after item 2. Closes when the bands are measured against real decisions
   or recorded as policy.

## Operations

1. **CI's warnings.** Every run carried three: Node 20 is deprecated for
   `actions/checkout@v4` and `actions/setup-node@v4` in the web job and for
   those and `actions/setup-python@v5` in the suites job, and the build warned
   of a custom font at `webapp/web/app/layout.tsx` line 29. None failed a run.
   The owner chose on 2026-10-30 to move the actions and to serve the fonts
   from the site. Both are built, each in a commit of its own: the three
   actions are on v7, their Node 24 releases (`ci.yml` says what their majors
   changed and why none of it touches this workflow), and the fonts are files
   of the site (`webapp/web/public/fonts`), so `next lint` reports nothing.
   **Closed** on 2026-11-18: on `4273047`, #28's merge, every job of both
   workflows on `main` -- `suites`, `web`, `e2e`, `postgres` and `images` --
   was green and carried no warning, read from their annotations. The one
   annotation was `reached`'s notice that no environment is named yet.
2. **After every merge.** CI on `main`, its images read from the outside,
   and the site where one runs `main`: `/about`'s counts, and the queries the
   merge changed. What was read goes into the next D-entry. From 2026-11-19
   to 2026-11-20 the images workflow's job `deliver` read Vercel's site after
   each merge; since nothing is pushed to `Tecso-Dev/caro`, that site runs
   `main` no more, and the job is gone (D119, [DELIVERY](DELIVERY.md)). The next
   read of a site after a merge is the job `reached`'s, once
   `NURBALA_STAGING_URL` names the server's staging.
3. **The dependencies, every week.** `audit.yml`, the owner's choice of
   2026-11-19 (D113): `npm audit` of the site's lockfile, red on an advisory
   rated high or critical, and `pip-audit` of what the API's image installs,
   red on any, since pip-audit gives no rating. It runs every Monday and by
   hand, never on a push or a pull request, so an advisory stops no merge.
   Read by hand on 2026-11-19 before it was built: nothing in what
   the site serves or the API installs, and one moderate advisory in the lint
   tools (minimatch, GHSA-g3hv-75wg-m249), moved past in the lockfile.
4. **The Chromium install, three tries** (D115). On 2026-11-19 Ubuntu's
   mirrors answered 503 for three minutes to the fonts Playwright installs
   with Chromium, and CI's e2e job and the images job failed where a run a
   minute later passed. Both steps now try the install up to three times, a
   minute and then two apart, and still fail on the third failure; DP45 runs
   each step's own lines with an install that fails.
5. **Ubuntu 26.04** (D116). Every job of the three workflows runs on it
   since 2026-11-20, the owner's choice: tried on a pull request, audit.yml
   by hand, and merged once each passed; `deliver` and `reached` passed on it
   at the first merge after.

## The end

The demo is the last item. `docs/DEMO_SCRIPT.md` was written for the
submission and last changed on 2026-10-05; it describes the site as it was
then, and its last screen names `github.com/Tecso-Dev/caro`, which the work
is no longer pushed to. It is brought
up to date with the site as it is, and every number it films is either
re-derived on a clean clone or a committed transcript, as the script itself
requires. Then it is recorded, and sent where the owner decides. The README
is read once more against the tree, and the last round gets its D-entry.

## Requests

Items to add. Each one moves into a list above once it has been measured and
decided.

None now.

## Deliberately not planned

TCO / maintenance-cost estimates. No Iranian maintenance dataset exists, so
every component would be an invented number wearing a confidence label — the
exact fake precision this system exists to avoid. Corpus-derived reliability
signals (engine-replacement rate per model, and similar) are the grounded
substitute.
