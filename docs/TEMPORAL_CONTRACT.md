# The TrackedListing → corpus row contract

**Status: PROPOSAL. Nothing here is implemented.**
Written to be argued with before any code moves, because every defect this
project has paid for was a boundary that was crossed before it was described.

Run 11 is frozen at `UNJUDGEABLE — missing_temporal_axis`. The reason is not
that the benchmark is too strict; it is that a corpus promoted from ONE
snapshot has no time in it, and `rows_from_corpus` says so honestly by
setting `first_seen_ordinal=0` on every row. W0 has held the missing axis
since the beginning and has never been connected to W1.

This document is that connection, and only that. It does not propose a
model, a metric, or a number.

---

## 0. What each side already is

```
W0  TrackingState { tracking_id -> TrackedListing }
        first_observed_at : date          ← when WE first saw it
        observed_appearance : bool        ← did we WATCH it appear
        observations : [Observation]      ← present / absent / unknown, per day
        source_listing_ids : [str]        ← the repost chain, one physical car
        last_signals : FetchOutcome       ← what it looked like most recently

W1  Row
        cluster_id : str                  ← one physical car
        first_seen_ordinal : int          ← the split key
        asking_price_toman : float        ← the target. AN ASKING PRICE.
```

The two types were designed for each other and were never joined. The join
is not a function call; it is four decisions, below, and each one can be got
wrong in a way that produces a clean-looking number.

---

## 1. The unit of a row

**Proposed: one corpus row per TrackedListing, carrying the FIRST observed
asking price.**

A car relisted three times at three prices is one car, not three
observations. Publishing three rows would weight the corpus toward
long-lived, repeatedly-reposted cars — which are precisely the overpriced
ones — and `cluster_temporal_split` would keep them together without ever
reporting that it had done so.

Between the first ask and the last ask, the first is the observation of the
market. **A reduced price is conditioned on the car not having sold**, which
is a selection effect and not an independent draw from the price
distribution W1 estimates.

The alternative — the last observed ask — answers a different and genuinely
interesting question: *what do sellers end up asking after the market has
refused them?* That is a second corpus with a second name, never a flag on
this one. Per D55, a flag would let one number be produced under either
meaning and quoted under whichever suits.

    row.asking_price_toman  := first observed ask
    row.cluster_id          := tracking_id      (NOT listing_id)
    row.listing_id          := source_listing_ids[0]

### 1a. This requires a change to `TrackedListing`

`TrackedListing` keeps `last_signals` and does not keep the first. The first
ask is recoverable from the `appeared` event, but the **evidence that ask was
eligible** — `price_status`, `price_kind`, `product_class`, `condition_source`
— is not. It exists only in the `FetchOutcome` that has since been
overwritten.

    + first_signals : ??? | None             set once at appearance, never
                                             overwritten

Without it, eligibility for a row would be judged on evidence from a
different day than the price it publishes — which is D51 in a new place.

### 1b. Whole `FetchOutcome`, or a projection? — answered by derivation

The field list was not guessed. `scripts/derive_projection.py` reads it out
of the AST of every function that consumes one; full output in
`docs/PROJECTION_DERIVATION.txt`.

```
    FetchOutcome                       25 fields
    A  the corpus chain needs          20     eligibility · features ·
                                              Row · listing_from_record
    B  repost matching needs           10     what last_signals is FOR
    C  neither                          3     status · http_status ·
                                              payload_sha
    A ∩ B   8      A \ B  12      B \ A   2
```

**So "minimal projection" is not an argument about size.** A projection for
the corpus drops five of twenty-five fields. Anyone expecting a lean
five-field record — including the version of this document that proposed
one — was wrong about the shape of the problem.

The argument that survives is different and stronger, and the derivation is
what produced it:

**The two slots have different jobs and only eight fields in common.**
`last_signals` exists for exactly one caller — `_best_repost_match`, checked,
nothing else reads it — and wants identity signals: phashes, fingerprint,
colour, province. `first_signals` would exist for the corpus and wants
provenance: price kind, price status, product class, condition source. Twelve
fields matter to one and not the other. Storing one fat type in both slots is
one contract standing in for two, and it is why the question felt unanswerable
by inspection.

**And `FetchOutcome` is mutable.** It is a plain `@dataclass`, and
`apply_snapshot` assigns `existing.last_signals = outcome` — a reference to
an object the snapshot still owns. A slot whose entire contract is *set once,
never overwritten* cannot be a mutable object held by reference; that makes
the invariant a comment. A `@dataclass(frozen=True)` projection makes it a
type error.

**One field acquisition can never supply.** `observed_at` — which
observation this is — is W0's own knowledge and appears nowhere in
`FetchOutcome`. That is the clean reason the projection is a W0-owned type
rather than an acquisition type borrowed.

So the choice is three-way, not two, and the middle one is the worst:

| | | |
|---|---|---|
| **(a)** whole `FetchOutcome` in both slots | no new work | W0 state grows with every acquisition field, forever |
| **(b)** projection for `first_signals` only | answers this question | two representations of one idea inside one dataclass — the inconsistency is permanent |
| **(c)** a named projection for each slot | each slot states its own contract; both frozen | changes working repost-matching code |

**Proposed: (c).** Note that (a) is the status quo only for `last_signals`;
the coupling this section worries about already exists and §1a as first
written would have doubled it rather than created it.

### 1c. The field list must be generated, not written down

Whichever option is taken, the list cannot be maintained by hand.

`first_run.py`'s FIELD SURVIVAL table audits thirteen named fields and
printed **"✓ every value the parse found reaches the published row"** on the
same run in which three fields parsed at 100% were dropped at this exact
boundary. The check was honest about what it knew and silent about the rest,
which is the worst possible combination.

The derivation found them, and the snapshot confirms it — 0 of 76 records
carry any of the three:

```
    fuel                 parsed 100%,  absent from the snapshot schema
    gearbox              parsed 100%,  absent from the snapshot schema
    price_currency_raw   parsed 100%,  absent from the snapshot schema
```

`listing_from_record` reads all three off a corpus row. They have been `None`
on every row ever published and always would be, because `FetchOutcome` has
nowhere to put them in between. That is D51 in three more places.

Two separate questions follow, and neither is settled here:

1. Should `FetchOutcome` carry them? `gearbox` in particular is not a
   cosmetic field — manual versus automatic is a first-order price term, and
   it is being parsed and thrown away on every listing.
2. Should `corpus_reader` stop reading what cannot arrive? A read that is
   structurally `None` looks like a source limitation (D26, D53) and is not
   one. That conflation is precisely what D54 forbids.

`scripts/derive_projection.py` exits non-zero when any consumer reads a name
nothing can supply, so this class of defect reports itself from now on.

---

## 2. The ordinal is DERIVED, never stored

**A corpus row must not carry `first_seen_ordinal`.**

An ordinal is relative to an origin. The same listing in a different corpus
gets a different ordinal, and two stored corpora are then **incomparable
while looking comparable** — the exact failure mode of a number that travels
without its question.

    row carries        first_seen_on : date
    corpus carries     tracking_began_on : date
    the split derives  ordinal = (first_seen_on - tracking_began_on).days

Derived from the corpus constant, not from `min()` over the rows in hand.
Otherwise filtering the corpus (Prides only) shifts the origin and moves the
printed `cutoff_ordinal`, and a printed number that changes with a filter is
a number someone will eventually quote.

Under this rule `ordinal = 0` means *the day tracking began*, in every corpus
of the series, forever.

---

## 3. Left truncation is safe in exactly one direction

`observed_appearance=False` means the listing already existed when tracking
began. Its true first-appearance is **at or before** what we recorded, so
`first_observed_at` is an **upper bound** on the truth.

The temporal split orders clusters by first-seen and calls the late ones the
future. For a left-truncated cluster the recorded date can only be too late,
never too early. Therefore:

| placement | left-truncated cluster | consequence |
|---|---|---|
| **train** | always sound | true first-seen is even earlier, still the past |
| **test**  | **never sound** | it may in truth predate the training cars |

    INVARIANT — a left-truncated cluster is eligible for TRAIN and is never
    placed in TEST.

This is not a preference and not conservatism. It is provable from what
`observed_appearance` means, and it must be mechanical in
`cluster_temporal_split` rather than a paragraph anyone can be in a hurry
past.

### 3a. The guard the invariant needs

The proof above assumes left truncation implies `first_observed_at ==
tracking_began_on`. That holds because `apply_snapshot` sets
`observed_appearance = not is_first`, and `is_first` is true only for the
first fold. But `is_first` is a **caller-supplied flag**: restart tracking
from an empty state on day 50 and every listing is left-truncated at day 50,
where train-placement is no longer sound.

    ASSERTED AT PROJECTION TIME, not assumed:
        first_seen_left_truncated  ⟹  first_seen_on == tracking_began_on

A violation is a broken projection, not awkward data. It raises.

### 3b. What this does to the corpus composition, said out loud

> **CORRECTED by measurement — see §10.** This section originally predicted
> that train would over-represent *long-lived* listings by length-biased
> sampling. That is backwards for this collector. Discovery reads the first
> page of each pinned category and those pages are recency-ordered, so the
> observable window is the **newest** ~76 listings and the corpus is biased
> toward *fresh* arrivals, which it can see, and away from long-lived
> listings, which it mostly cannot. The paragraph is kept as written, with
> this note, because the prediction was wrong in a direction that mattered.

Day 1 contributes a block of left-truncated rows, all at ordinal 0, all in
train. Later days contribute genuinely-observed appearances, and the test set
is drawn only from those.

So train and test are not samples of one population. Train over-represents
long-lived listings by length-biased sampling — a cross-section of a market
over-represents slow-moving cars in proportion to how long they sit. Test is
fresh arrivals.

That is arguably the honest deployment condition: you appraise fresh
listings. But it must be **reported, not discovered**. `distribution_shift()`
already exists for this, and:

    a severe shift between a truncation-heavy train and a fresh test set
    downgrades the verdict to UNJUDGEABLE, never to REJECTED.

Under D54 and the `ReasonKind` split, that is `EVIDENCE_MISSING`: the corpus
could not answer. It is not a measured failure of the estimator, and calling
it one would retire a model for a fault in the sampling.

---

## 4. Straddling becomes structurally impossible — say so

`cluster_temporal_split` drops clusters where `lo < cutoff <= hi`, computed
over the `first_seen_ordinal` of a cluster's rows.

Under this projection **every row of a cluster shares one first-seen**,
because first-seen is a property of the car and not of the observation. So
`lo == hi` always, and `dropped_straddling` is **structurally 0**.

A check that can only ever report 0 is a check nobody can trust, and a green
line that cannot go red is worse than no line. So:

    the invariant is declared:  all rows of a cluster share first_seen_on
    the split ASSERTS it;       a violation raises rather than drops
    the report states that straddling is impossible here, not that it was 0

Dropping a straddling cluster is an answer about awkward data. Here it would
be hiding a broken projection — the same distinction as D54, one level down.

---

## 5. What a row must never carry

Everything W0 knows that is conditioned on the listing's fate:

| field | why it is forbidden as a feature |
|---|---|
| `status` (active/absent) | disappeared ≠ sold — tracking invariant 1. A model that learns "cars that vanish are worth X" has learned about our crawler. |
| `observed_span_days` | conditioned on not having sold; and structurally ~0 for the fresh listing being appraised |
| `repost_count` | same, and **always 0 in deployment** — train/serve skew wearing the costume of a signal |
| `price_changes` | the outcome leaking into the predictor of its own first term |
| `first_seen_on` / the ordinal | the split key. A model that reads its own split key is scoring itself. |

These join `DIAGNOSTIC_ONLY_FIELDS` and are enforced by `assert_not_features`
at fit time, not promised here. A type error at a boundary is a boundary; a
table in a design document is a hope.

They remain fully available to W0's own reporting and to the ranking layer's
risk terms. Forbidden as *predictors of price*, not forbidden.

---

## 6. Comparability across days: the salt

`seller_fingerprint` is the corpus's only seller-independence signal (D53
records that Run 11 has none at all). A fingerprint is a salted hash, so:

    INVARIANT — NURBALA_SELLER_SALT is constant for the life of a tracking
    series. A rotated salt makes day 12 incomparable with day 11 in a way
    that is invisible: every seller simply appears to be new.

The corpus publishes `salt_id = sha256(salt)[:8]` in its provenance block —
enough to prove two corpora share a salt, never enough to reveal one. Merging
two corpora with different `salt_id` values is refused rather than warned
about.

---

## 7. The proposed corpus row

Added to `caro.corpus/1`, all optional so existing artifacts stay valid and a
reader can tell a tracked corpus from an untracked one by their absence:

```
    tracking_id                str    the physical car (→ Row.cluster_id)
    source_listing_ids         [str]  the repost chain that produced it
    first_seen_on              date   OUR first sighting, never the ad's date
    first_seen_left_truncated  bool   true ⟹ first_seen_on is an UPPER BOUND
```

corpus-level provenance:

```
    tracking_began_on          date   the origin every ordinal is relative to
    snapshot_ids               [str]  every snapshot folded in, in order
    salt_id                    str    sha256(seller salt)[:8]
```

`first_seen_left_truncated`, not `first_seen_left_censored`. The project's
existing vocabulary already gives `censored` a meaning — right censoring, a
listing still active when we last looked — and `duration_stats` reports
`n_excluded_left_truncated` today. One word, one meaning.

---

## 8. What this does NOT unlock

Stating it here so no one has to infer it from silence:

- **No time-on-market claim.** `duration_stats` still needs ≥30 observed
  disappearances and still refuses below that.
- **No sale, ever.** No field named `sold`, `days_to_sale`, or `age`.
- **No retroactive rescue of Run 11.** Run 11 remains
  `UNJUDGEABLE — missing_temporal_axis`. A corpus built under this contract
  is a NEW corpus with a new run id and a new sha256. Any change that made
  Run 11 judgeable would be the forbidden move.
- **No benchmark until the axis is real.** Two snapshots on one day is one
  day. The gate will keep answering UNJUDGEABLE until several distinct
  `first_seen_on` values exist, and that answer is correct.

---

## 9. The prerequisite that is not code

All three existing snapshots are dated `2026-09-10`. `first_observed_at` is a
`date`. Building this projection today would produce a flat axis — the same
flat axis as Run 11, more expensively made and hidden under one more layer of
abstraction.

The projection is worth nothing until the collection runs on more than one
day, with:

- the same sampling pin (`--categories`, `--makes`, `--seed`), so day-to-day
  differences are the market and not the sampler;
- a stable `NURBALA_SELLER_SALT` (§6);
- `is_first=True` on exactly one fold, ever (§3a).

Design first, then the clock, then — only then — implementation.

---

## 10. What the same-day replicate measured, and what it broke

> **UNDER REVISION — see `docs/NETWORK_OBSERVATION_2026-09-11.md`.**
> A browser session with the network log open found that bama publishes
> each listing's posting date in the page. If that holds up, this
> section's conclusion — *the prerequisite is not a clock, it is a
> collector* — is wrong about the benchmark axis: the axis would be a
> parser field, not a collector architecture. No decision is taken
> here; the observation is recorded separately and this banner exists
> so nobody builds on a conclusion that is being checked.

Two runs of the identical pin (`pride,quick,tiba · seed 0 · limit 90 ·
digest a07d10`) on 2026-09-10, roughly 58 minutes apart. Full output in
`docs/REPLICATE_2026-09-10.txt`; reproduce with
`scripts/replicate_check.py`.

```
    ok records        76  and  76
    drawn by both     66        87% of the first
    churn           13.2%       symmetric difference, identical pin

    price identical   64        of the 66 both runs drew
    price changed      0
    every one of 11 car fields                    0 changed
```

### The good half

**The parser is reproducible.** Zero field values moved across 66 listings
that both runs drew. Any difference between two runs of this collector is
the SAMPLE, never the extraction. That is worth having and it was not
previously known.

### The half that breaks §3

**13.2% of the sample turned over in under an hour with an identical pin.**
The pin fixes the *procedure*, not the sample: discovery reads page 1 of each
pinned category, those pages are recency-ordered, and new arrivals push older
listings off them.

`observed_appearance` is defined as *we watched it appear*. Under this
collector it can only mean *we drew it for the first time*, and the
measurement says those differ by about 13% per run. So:

    a listing "new to the draw" may have existed all along, unseen,
    and `observed_appearance=True` would be FALSE for it about as often
    as the churn rate.

Then **every** row is left-truncated, not just day 1's — and §3's rule
("left-truncated is never placed in test") empties the test set. The
contract, applied to this collector, refuses to produce a split at all.

That is the rule working, not failing. But it means §9's prerequisite was
too small.

### The prerequisite is not a clock — it is a collector

Checked, not assumed: **no script in this repository calls `apply_snapshot`.**
`TrackingState` is constructed in `nurbala/agents.py` and in tests, and nowhere
else. W0's differ has never run on real data. There is no road on the far
side of this boundary yet.

And `first_run.py` is a DISCOVERY collector: it fetches whatever the category
pages currently list and never re-fetches a known id. With a page-1 window
and 13% churn per run, consecutive daily snapshots would share close to
nothing, so:

- absence would never be observed — a vanished listing simply stops being
  discovered, which is not a 404 and not `FetchStatus.ABSENT`;
- `apply_snapshot` would see ~76 appearances and no disappearances daily,
  every one of them an artefact of the sampler;
- `assess_integrity` would not catch it, because nothing looks wrong.

**Tracking needs a cohort, not a repeated sample:**

```
    snapshot  =  refetch(known ids)          ← absence becomes real
              ∪  discover(pinned categories) ← arrivals become real
```

Those two halves want different cadences and that is the argument for
separating them: re-fetch is one polite request per tracked listing and
daily is right; discovery must run often enough, or paginate deep enough,
that an arrival is not missed between runs.

None of this is designed here. It is named here so that nobody starts a
daily clock believing it opens the boundary, which is exactly what was
about to happen.

---

## 11. A second source, run daily: Khodro45 (2026-10-30)

> **PROPOSAL; its three decisions were taken by the owner on 2026-10-30**
> (open questions 5 to 7, each as proposed). Built since: the read of
> `created_time` as an audit (2026-10-30), against the field as the owner's
> saved page shows it — it reaches the snapshot as `listed_at`, never the
> corpus, and the Khodro45 report counts the listings by its date, which is
> the arrival rate below read from one run. Still to come: the day-to-day
> measurement, then the series artifact.

The owner chose on 2026-10-30 to run Khodro45 every day. Its collector is not
§10's, and the difference decides whether a daily clock can open the
boundary at all.

**What is different.** Khodro45's list is the site's own API, ordered by
`-created_time` — newest first — and it states its own size: `count` was
1812 on 2026-10-29. The owner's runs read forty pages — the first holds 24
listings and each after it 12, so 492 at most — and got 443 (stopped at page
37 by an HTTP 502) and 492 on 2026-10-30: about the newest quarter of the
list, read in order, not drawn by a sampler. §10's churn came from a sampler drawing from the
recency-ordered first pages of pinned categories. A newest-first list read
to a fixed depth shows, at its top, every listing created since the last run
— as long as one day brings fewer arrivals than the window holds. That is a
condition, and it can be measured.

**The axis it supports.** `first_seen_on` as §7 defines it, OUR first
sighting: the first day a listing id is in our window. For a listing first
seen after day 1 it is within a day of its arrival on the list, while the
window holds a day's arrivals. Day 1's whole window is left-truncated (§3,
§3a): train only. Because the window is the newest quarter of the list, day
1's stock is itself recent, so §3b's correction applies here too: the bias is
toward fresh listings, not long-lived ones. §3b's rule stands either way — a
severe shift between train and test is UNJUDGEABLE, never REJECTED.

**What it does not give.** Absence: what falls off the bottom of the window
is out of view, not gone, and nothing re-fetches a known id — §10's warning
holds unchanged, so no disappearance, time on market or sale is claimed
(§8). Only arrivals are observed.

**Measured before anything is built** — on the owner's machine, with the
script that exists (`scripts/replicate_check.py`), no new code:

1. The same-day floor: the two runs of 2026-10-30. Listings drawn by both,
   and field changes on those (expected: none).
2. Day to day: 2026-10-30 against 2026-10-31. «Only in the second» bounds the
   day's arrivals (and any reordering of the list); «only in the first» is
   what left the window.
3. The window holds a day: arrivals per day well under the 492 the window
   reads — under half, say. If not, more pages, decided before the series
   starts and kept for its whole life (the pin, §9).

**Measured, 2026-10-30 to 2026-11-01.** The same-day floor: two full runs of
the 30th, 3.1 hours apart, drew the same 492 listings, and four prices
moved. Day to day: the run of 1 November against the last of 30 October drew
204 listings in both, 288 only in the first and 288 only in the second; the
«created» line counted 287 listings created on Saturday the 31st and none on
Friday the 30th; and of the fourteen prices that moved, each of the twelve
the report printed moved in both of the site's fields at once
(`source_prices`) -- the site's numbers, not our reading. So a Saturday after a Friday without arrivals brought 287, more
than half of the 492 the window read. The window still held them; the margin
was thin.

**The pin, changed once, by the owner, on 2026-11-01:** `--pages 60` from 2
November -- 732 listings at most, about two of the busiest days measured --
and no other change after it. The runs of 30 October and 1 November were
read at 40 pages; a series folded from them says so.

**What a series needs**, as §9: the same pin every day (`--pages 60` from 2
November, no other change), one run a day at about the same hour, each day's snapshot
kept by the owner (snapshots are never committed), and each day's corpus
promoted as its own run — the daily corpora are what the site serves and
what `scripts/benchmark_within.py` reads. The series artifact, folded from
the daily snapshots with §7's fields, is a later build of its own.

**When a temporal benchmark becomes possible.** An estimate, not a promise.
The test side is the latest quarter of cars by first sighting, and no day-1
car may be in it. With W eligible cars on day 1 and A eligible arrivals a
day, the test side holds arrivals only once 0.25·(W + A·d) ≤ A·d, that is
after d ≥ W / (3A) days of arrivals; and the comparison needs 93 a side
(MIN_COMPARABLE_N). For example — the numbers are invented until step 2
above measures A — W = 400 and A = 50 give three days. The comparison may
then say SHIFTED, train being day 1's stock and test the arrivals: that is an
answer about the series, not a fault of the estimator.

**Two axes that are not proposed, and why.**

- *Khodro45's `created_time` as the axis.* The API carries it and the
  adapter never reads it. It would give one snapshot a time axis at once —
  and every price in that snapshot would still be observed on one day, while
  the listings posted long ago and still listed are the ones that did not
  sell: the overpriced and the hard to shift (`cluster_temporal_split`'s
  docstring). Train would be those survivors and test the fresh arrivals, a
  split shifted by construction. §7 also says `first_seen_on` is "OUR first
  sighting, never the ad's date". If the owner wants this question asked, it
  is its own protocol under its own name (D55), not the temporal one.
- *Nothing.* Waiting for a cohort collector (§10) before any daily run would
  leave the arrivals uncounted, and they are what a newest-first window
  observes well.

**One use of `created_time` that is worth having:** as an audit of §3a only.
Read, kept diagnostic-only — never a feature, never the split key — and used
to check a first sighting: a listing first seen on day 5 that was created on
day 1 was missed by our window, so its `first_seen_on` is an upper bound and
it is marked left-truncated. That changes the adapter's «never read» list and
adds a field to the snapshot, so it is the owner's decision (6 below).

---

## Open questions for approval

1. **First ask or last ask** (§1). Proposed: first. The alternative is a
   separate corpus, not a flag.
2. **Which of (a)/(b)/(c) for the signal slots** (§1b). Proposed: (c), a
   named frozen projection per slot, each field list generated from its
   consumers rather than written down (§1c).
2b. **Does `FetchOutcome` gain `gearbox`, `fuel`, `price_currency_raw`?**
   (§1c). Parsed at 100%, dropped at this boundary, read downstream as
   `None` forever. Separate from the contract; it is an acquisition fix.
3. **Left-truncated rows in train** (§3), versus excluding them entirely —
   which is what `duration_stats` already does for W0 statistics. Proposed:
   keep in train, mechanically barred from test, composition reported.
4. **Severe shift ⟹ UNJUDGEABLE** (§3b), not REJECTED.
5. **The axis for a Khodro45 series** (§11). Proposed: our first sighting,
   `first_seen_on`, as §7 defines it. The alternative, the platform's
   `created_time`, would be a protocol of its own, under its own name.
   *Decided by the owner on 2026-10-30: our first sighting.*
6. **Read `created_time` as an audit of left truncation only** (§11).
   Proposed: yes, diagnostic-only. The alternative is to leave it unread, as
   the adapter does today, and accept that a listing our window missed is
   taken for a new one. *Decided by the owner on 2026-10-30: read, as an
   audit only -- never a feature, never the split key.*
7. **The series artifact** (§7, §11): §7's optional fields in
   `caro.corpus/1`, so every existing artifact stays valid (proposed), or a
   new schema version. Either changes DATA_CONTRACT, which does not move
   until the owner says. *Decided by the owner on 2026-10-30: §7's optional
   fields in `caro.corpus/1`. DATA_CONTRACT changes in the commit that
   builds them, not before.*
