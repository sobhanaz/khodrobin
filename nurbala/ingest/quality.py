"""
Semantic validation: is this value *meaningful*, not merely *in range*.

The distinction this module exists for. A bound like `0 <= mileage <= 1_000_000`
is syntactic — it asks whether the number could be typed. Semantic validation
asks whether it could be true of this car. The 2026-09-07 Bama corpus contained
three odometer readings that pass every syntactic check and are all false:

    999,990 km on a 1384 Pride     the 999999 placeholder
          1 km on a 1385 Pride     "ask me", typed as a digit
      6,000 km on a 1385 Pride     a 21-year-old car at ~300 km/year

Left unmarked they enter the appraiser as genuine low-mileage cars and drag
the mileage coefficient toward zero. That failure is invisible to any error
metric computed on the same corpus, because the corrupted rows sit in both
halves of the split — the model is consistently wrong and consistently
confident.

Two principles run through everything here.

**Status, not deletion.** A suspicious value is kept, with a label. Dropping
it would destroy the evidence that the source publishes placeholders at all,
which is a fact about the source worth knowing. The appraiser filters on the
label; the inventory reports the rate.

**Suspicious is not impossible.** 1 km on a 21-year-old car is implausible,
not physically impossible — someone may have replaced the odometer.
-5,000 km is impossible. Collapsing the two would either discard real edge
cases or admit corrupt ones, so they stay separate and the caller decides.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, is_dataclass, replace
from enum import Enum
from statistics import median

from nurbala.ingest.persian import normalize

# The Jalali year the plausibility rules are anchored to. Bump it, or pass
# `now` explicitly, rather than letting an old constant silently make every
# recent car look implausible.
CURRENT_JALALI_YEAR = 1405

# Below this sustained annual rate a used car is a placeholder or a typo.
# Genuinely unused cars say «صفر» and are almost always current-model-year,
# which is why the rule only applies from three years old.
MIN_PLAUSIBLE_KM_PER_YEAR = 1_500
MIN_AGE_FOR_RATE_CHECK = 3

# The 999999 family. Sellers reach for a row of nines to mean "very high" or
# "not telling you", and it is the single most common odometer placeholder on
# Iranian marketplaces.
PLACEHOLDER_KM_FLOOR = 900_000

# Beyond any passenger car's service life.
MAX_POSSIBLE_KM = 1_500_000

# Under this, a "price" is a listing fee, a deposit, or a typo — not a car.
MIN_PLAUSIBLE_PRICE_TOMAN = 10_000_000


class Validity(str, Enum):
    """Three-state, plus the absence that is not a failure.

    UNKNOWN is deliberately distinct from SUSPICIOUS: a missing odometer is
    the seller declining to say, which is information about the listing;
    a suspicious one is the seller saying something untrue, which is
    information about the seller. They should never be counted together.
    """
    PLAUSIBLE = "plausible"
    SUSPICIOUS = "suspicious"
    IMPOSSIBLE = "impossible"
    UNKNOWN = "unknown"


class PriceStatus(str, Enum):
    """How much the asking price is worth believing.

    DISPLAY_CONFIRMED is the strong case and the one to prefer: the site's
    structured data and the number rendered to buyers agree, so the currency
    label has been checked rather than trusted. See D20.
    """
    DISPLAY_CONFIRMED = "display_confirmed"
    STRUCTURED_ONLY = "structured_only"
    DISPLAYED_ONLY = "displayed_only"
    LABEL_CORRECTED = "label_corrected"
    AMBIGUOUS = "ambiguous"
    NEGOTIABLE = "negotiable"
    ABSENT = "absent"
    # Read cleanly, and five times its model's middle in the same run or
    # more, or a fifth of it or less (`far_prices` below). However cleanly a
    # number was read, that far from every other listing of its model it is
    # not worth believing. Set over a whole run, by promotion, never by a
    # parser: a parser sees one listing, and a middle is the run's.
    FAR_FROM_MODEL = "far_from_model"


# Prices we will not price against. AMBIGUOUS covers the instalment listing
# whose only visible numbers are a deposit and a monthly payment: neither is a
# cash asking price, and picking one would fabricate a valuation.
UNUSABLE_PRICE = (PriceStatus.AMBIGUOUS, PriceStatus.NEGOTIABLE,
                  PriceStatus.ABSENT, PriceStatus.FAR_FROM_MODEL)


@dataclass(frozen=True)
class Judgement:
    status: Validity
    reason: str | None = None

    @property
    def usable(self) -> bool:
        return self.status is Validity.PLAUSIBLE


def classify_mileage(km: int | None, year_jalali: int | None = None,
                     now: int = CURRENT_JALALI_YEAR) -> Judgement:
    """Odometer plausibility, given the car's age.

    Age is what makes this possible at all: 6,000 km is unremarkable on a
    current-model-year car and absurd on a twenty-year-old one, and no
    check on the number alone can tell those apart.
    """
    if km is None:
        return Judgement(Validity.UNKNOWN, "not stated")
    if km < 0 or km > MAX_POSSIBLE_KM:
        return Judgement(Validity.IMPOSSIBLE, f"{km:,} km is outside any "
                         "passenger car's service life")
    if km >= PLACEHOLDER_KM_FLOOR:
        return Judgement(Validity.SUSPICIOUS,
                         f"{km:,} km is the 999999-style placeholder")
    if year_jalali:
        age = max(0, now - year_jalali)
        if age >= MIN_AGE_FOR_RATE_CHECK and km < MIN_PLAUSIBLE_KM_PER_YEAR * age:
            return Judgement(
                Validity.SUSPICIOUS,
                f"{km:,} km over {age} years is "
                f"{km // max(1, age):,} km/year")
    return Judgement(Validity.PLAUSIBLE)


def classify_price_value(toman: int | None) -> Judgement:
    """Magnitude sanity only. Whether the *unit* is right is a separate
    question, answered by the source's cross-check (see D20) — this cannot
    detect a uniformly tenfold-wrong corpus, and is not meant to."""
    if toman is None:
        return Judgement(Validity.UNKNOWN, "no price")
    if toman <= 0:
        return Judgement(Validity.IMPOSSIBLE, "non-positive price")
    if toman < MIN_PLAUSIBLE_PRICE_TOMAN:
        return Judgement(Validity.SUSPICIOUS,
                         f"{toman:,} toman is below any car's floor")
    return Judgement(Validity.PLAUSIBLE)


# ---------------------------------------------------------------------------
# A price far from its model's middle, in the same run
# ---------------------------------------------------------------------------
# The floor above judges a number alone, and a number can clear it and still
# not be what anyone asks for the car. Khodro45's run of 2026-11-01 held an
# IKCO Samand of 1401 at 247,500,000,000 toman -- the source's own figure, in
# both of its price fields -- 118 times the middle of run17's 31 Samands.
# Whether a price is that far is a fact about a run, not about a listing, so
# it is judged over a run's listings at once.
#
# The owner chose on 2026-11-01, on the five published corpora measured (no
# priced listing at three times its model's middle or more; one at a fifth
# or less, run11's Pride at 65 million): both sides, five times, for a model
# with three priced listings or more; status, not deletion; for runs promoted
# from then on, so that the five already published read as they did.
FAR_PRICE_RATIO = 5
MIN_PRICED_FOR_MIDDLE = 3


@dataclass(frozen=True)
class FarPrice:
    """A price held apart, and what it was held apart against."""
    listing_id: str
    price: int
    middle: float        # the median of its model's priced listings in the run
    priced: int          # how many stood behind that middle, itself among them
    ratio: float         # price / middle


def _field(x, name: str):
    return x.get(name) if isinstance(x, dict) else getattr(x, name, None)


def _value(v):
    return getattr(v, "value", v)


def _price_for_middle(x) -> int | None:
    """The price a model's middle is made of, or None.

    The site's rule for a priced listing (webapp/api/market.py, `priced`) --
    a price above zero, a status the gate does not refuse, a cash or an
    unrecorded kind, a vehicle or an unrecorded class -- and the floor. The
    measurement the owner chose on read the first four; none of the five
    corpora's priced listings is under the floor, so the fifth changes none
    of its numbers.
    """
    p = _field(x, "asking_price_toman")
    if isinstance(p, bool) or not isinstance(p, (int, float)) or p <= 0:
        return None
    if _value(_field(x, "price_status")) in {s.value for s in UNUSABLE_PRICE}:
        return None
    if _value(_field(x, "price_kind")) not in (None, "cash"):
        return None
    if _value(_field(x, "product_class")) not in (None, "vehicle"):
        return None
    if not classify_price_value(int(p)).usable:
        return None
    return int(p)


def _far_by_position(items: list) -> dict[int, FarPrice]:
    groups: dict[tuple[str, str], list[tuple[int, int]]] = {}
    for i, x in enumerate(items):
        p = _price_for_middle(x)
        model = (_field(x, "model") or "").strip()
        if p is None or not model:
            continue
        make = (_field(x, "make") or "").strip()
        groups.setdefault((make, model), []).append((i, p))
    far: dict[int, FarPrice] = {}
    for group in groups.values():
        if len(group) < MIN_PRICED_FOR_MIDDLE:
            continue
        middle = median(p for _i, p in group)
        for i, p in group:
            # Products, not a ratio, so that five times and a fifth are
            # judged exactly at the bound.
            if p >= FAR_PRICE_RATIO * middle or p * FAR_PRICE_RATIO <= middle:
                far[i] = FarPrice(str(_field(items[i], "listing_id")), p,
                                  middle, len(group), p / middle)
    return far


def far_prices(items) -> list[FarPrice]:
    """The priced listings of a run five times their model's middle or more,
    or a fifth of it or less, in the order given.

    A model is its make and model as written. Its middle is the median of its
    priced listings, the one judged among them, and only a model with
    MIN_PRICED_FOR_MIDDLE of them has one. What three cannot tell: of three
    where two are wrong alike, the middle is theirs and the right one is held
    apart.
    """
    items = list(items)
    far = _far_by_position(items)
    return [far[i] for i in sorted(far)]


def hold_apart_far_prices(items) -> tuple[list, list[FarPrice]]:
    """(the items, with each far price's status FAR_FROM_MODEL; the far ones).

    Status, not deletion: the price is kept, the listing is kept, and only
    its status says the number is not believed. The items are copied, never
    changed in place -- a snapshot's records, and a run's listings, stay as
    they were read. Dicts and dataclass listings alike.
    """
    items = list(items)
    far = _far_by_position(items)
    out = []
    for i, x in enumerate(items):
        if i in far:
            status = PriceStatus.FAR_FROM_MODEL.value
            if isinstance(x, dict):
                x = {**x, "price_status": status}
            elif is_dataclass(x):
                x = replace(x, price_status=status)
            else:
                x = copy.copy(x)
                x.price_status = status
        out.append(x)
    return out, [far[i] for i in sorted(far)]


# ---------------------------------------------------------------------------
# Fields that describe the SAMPLE, and must never describe the CAR
# ---------------------------------------------------------------------------
#
# `seller_type` exists so `coverage` can ask whether a comparable set is one
# forecourt's inventory pretending to be a market. That is a question about
# our sampling. It is not a fact about the vehicle.
#
# The failure it guards against is subtle and would look like a result. Feed
# `seller_type` to the estimator and it will find that dealer listings are
# priced differently — they are — and encode that as *fair value depends on
# who is selling*. What the corpus actually establishes is only that this
# sample may be dominated by a particular seller population. The model would
# then quote a lower fair value for a private seller's identical car, and
# every metric would improve, because the correlation is real. It is the
# inference that is wrong.
#
# Worse, the signal is a coarse proxy built from a trade badge (D26), so the
# "effect" it would learn is partly just badge-availability. Diagnostics that
# quietly become features is a standard way a pipeline starts modelling
# itself, so the boundary is enforced rather than documented.
DIAGNOSTIC_ONLY_FIELDS = frozenset({
    "seller_type",
    "price_status", "price_provenance", "price_raw", "price_currency_raw",
    "mileage_status", "mileage_note",
    # when the source says the listing was created: an audit of our first
    # sighting (TEMPORAL_CONTRACT §11), never a predictor and never the split key
    "listed_at",
    # the source's own price fields, kept beside the price taken: an audit
    "source_prices",
})


class DiagnosticLeakedIntoModel(RuntimeError):
    """A sampling diagnostic reached the design matrix."""


def assert_not_features(names) -> None:
    """Raise if a diagnostic is being used as a predictor.

    Called by the estimator on its own column list. A type error at fit time
    is a boundary; a paragraph in a design doc is a hope.
    """
    leaked = sorted(set(map(str, names)) & DIAGNOSTIC_ONLY_FIELDS)
    if leaked:
        raise DiagnosticLeakedIntoModel(
            f"{', '.join(leaked)} describe how this SAMPLE was collected, not "
            "the car. Using them as predictors would encode 'fair value "
            "depends on who is selling' from a correlation that is real and "
            "an inference that is not. They belong to nurbala.ingest.coverage.")


# The floor for "this stratum has too few observations to speak for itself".
# Lives here because two modules need it — stratification's conditional-scope
# check (D30) and the hierarchical estimator's extrapolation flag (D32) — and
# two constants meaning the same thing would drift, surfacing as a confident
# estimate the contract says is out of scope.
MIN_PER_TRIM_FLOOR = 5


# What W1 needs before a listing can inform an estimate. Deliberately narrow:
# these are the terms that appear in the appraisal itself, so a row missing
# any of them cannot contribute a comparable, only noise.
# ---------------------------------------------------------------------------
# What the record IS, as opposed to whether its numbers came out right
# ---------------------------------------------------------------------------
#
# `PriceStatus` answers "can I trust this number was extracted correctly?".
# It cannot answer "is this number an asking price at all?", and a corpus
# needs both. Run 9 made the gap concrete: a listing whose price was
# display-confirmed, cross-checked and perfectly extracted, and which was the
# corpus maximum at 1.83B toman — and which is the TOTAL COST OF A FINANCING
# PLAN, not what anyone is asking for a Pride. Every quality check passed
# because every quality check was about the extraction.
#
# The same run carried two «حواله» listings at 30M and 80M toman. Those are
# assignments — a claim on a car not yet built — and they are not used cars
# at any price. `classify_price_value` let them through because its floor is
# 10M and flat, while `classify_mileage` right above it conditions on age
# precisely because a number alone cannot carry that judgement. Price had the
# same problem inverted and no such conditioning.
#
# Neither field is a threshold and neither is tuned. Both are read off what
# the source publishes, and both keep the evidence that produced them.

# Observed on bama 2026-09-10 in the canonical `name` of two listings:
#
#     «حواله کوییک،  دنده ای S»        price 30M toman, model year 1405
#
# The control is the same field on an ordinary listing: «پراید،  151». So the
# word is a real marker in a site-authored string, not a coincidence in
# seller prose — which is why this reads `name` and never `description`.
#
# ONE cue, because one is what has been observed. This list is not
# market-complete and must not be widened by imagination; a class this gate
# cannot recognise stays `unknown`, which fails closed.
ASSIGNMENT_CUES = ("حواله",)


def classify_product(name: str | None, *, from_canonical: bool
                     ) -> tuple[str, str]:
    """(product_class, product_class_source) from a product NAME.

    `from_canonical` is the difference between reading a string the SOURCE
    authored — bama's schema.org `name` — and a headline the seller wrote.
    On a canonical name, the absence of an assignment cue is evidence: bama
    names assignments «حواله …», so a name without it is a vehicle. On a
    seller's headline the same absence establishes much less, so the reading
    is kept but its provenance is recorded rather than averaged in.

    No name at all is `unknown`. That is not a car and not an assignment —
    it is a record whose class was never determined, and D26's rule applies:
    absence of a marker is not evidence of its opposite.
    """
    if not name or not name.strip():
        return "unknown", "none"
    s = normalize(name)
    if any(normalize(c) in s for c in ASSIGNMENT_CUES):
        return "assignment", "canonical_name" if from_canonical else "listing_title"
    return "vehicle", "canonical_name" if from_canonical else "listing_title"


# The other half of the same gap: a number that was extracted perfectly and
# is not an asking price.
#
# Run 9's corpus MAXIMUM was 1.83B toman on a Pride — measured, not inferred —
# and it is the total cost of a financing plan. `price_status` said
# display_confirmed, the D20 cross-check agreed, and both were right: the
# extraction was correct. What no field could say was that the number is not
# what anyone is asking for the car.
#
# So `price_kind` answers "is this an asking price at all?", which is a
# different question from `price_status`'s "did this number come out right?".
# A financing total can be flawless on the second and useless on the first.

# AND THE SAME GAP AT THE OTHER END, observed 2026-09-15 on run11 —
# recorded, not acted on.
#
# The corpus MINIMUM is 65,000,000 toman: `bama:0hg8shef`, a Pride 131 SE,
# year 1396, 170,000 km. Every provenance field on it is the honest one.
# `price_status` is display_confirmed, so the extraction was checked against
# what buyers see. `price_kind` is cash with source `no_contrary_evidence`,
# which is this module's way of saying nothing on the page contradicted the
# default reading — not that anything confirmed it.
#
# It is not credible as an asking price. The same corpus has a 1389 Pride 131
# SE with 400,000 km at 405M and a Pride median of 625M; a car seven years
# newer with under half the mileage at a sixth of the price is not a bargain,
# it is a different quantity. The year is not a mis-parse either — the source
# URL slug carries 1396.
#
# WHAT MAKES IT WORTH WRITING DOWN RATHER THAN DISMISSING. The eight listings
# returned beside it are internally coherent: across that sample price rises
# with model year and falls with odometer, in order, without exception. So
# this is not a corpus that is noisy everywhere and happens to be noisy here.
# It is one row that does not belong to the pattern the rest of the sample
# shows — which is precisely the row an estimator is most damaged by, because
# it sits at the edge.
#
# WHAT THE DATA CANNOT SETTLE. At least two accounts fit and nothing here
# separates them: the figure is a deposit or instalment rather than the whole
# price, and `classify_price_kind` never saw «جزئیات اقساط» because the block
# was not rendered on the page it was given; or a digit was lost somewhere
# upstream and the real figure was 650M — which lands almost exactly on the
# Pride median, and is the kind of coincidence that argues for a hypothesis
# and proves nothing.
#
# So: an economic anomaly observed in real data, with insufficient evidence
# to attribute it to an extraction fault. No field is changed on the strength
# of it. A rule written to catch one row would be fitted to that row, and
# `price_kind` would start asserting a check that did not happen — which is
# the failure this whole section exists to describe.

# A SECTION HEADING bama renders, not a word in seller prose. «قسط» appears
# in ordinary ad copy («قسطی معاوضه می‌کنم») and would classify honest cash
# listings as financing; the labelled block is the site's own assertion that
# a payment schedule exists. Observed on detail-jy04yagr, 2026-09-10.
PAYMENT_SCHEDULE_CUES = ("جزئیات اقساط",)

# Observed on detail-oyx0bgr5, 2026-09-10: the page carries no cash figure
# at all, which is why the parser already yields no price for it. The marker
# is what distinguishes "the seller will not name a number" from "we failed
# to find one".
NEGOTIABLE_CUES = ("قیمت توافقی", "توافقی")


def classify_price_kind(article_text: str, *, has_price: bool
                        ) -> tuple[str, str]:
    """(price_kind, price_kind_source) from the text BELOW the article anchor.

    Order matters. A page with a payment schedule is a financing listing even
    if it also says «توافقی» somewhere, because the schedule is the stronger,
    site-authored claim.

    `cash` is a DEFAULT READING, not a finding, and its source says so. There
    is no positive marker on bama for "this is a cash price" — the absence of
    the other two is all the evidence there is, and a source string that
    admits that is worth more than one that implies a check happened.

    WHAT THIS DOES NOT DO: it does not verify that the structured price
    equals the plan total. On the observed page that arithmetic holds —
    600M + 150M + 60x18M = 1,830M, and 1.83B is what the corpus recorded —
    but checking it needs the schedule table parsed, which is more machinery
    than one observation justifies. The consequence is stated rather than
    hidden: a cash listing that happens to carry a schedule block would be
    read as financing and excluded. That is the fail-closed direction, and it
    costs a row rather than corrupting an estimate.
    """
    s = normalize(article_text)
    if any(normalize(c) in s for c in PAYMENT_SCHEDULE_CUES):
        return "financing_total", "rendered_payment_schedule"
    if any(normalize(c) in s for c in NEGOTIABLE_CUES):
        return "negotiable", "rendered_negotiable_marker"
    if has_price:
        return "cash", "no_contrary_evidence"
    return "absent", "none"


APPRAISAL_REQUIRED = ("asking_price_toman", "year_jalali", "mileage_km",
                      "model")


def eligibility(listing) -> tuple[bool, list[str]]:
    """(may enter W1, reasons it may not).

    Kept separate from parsing on purpose. A listing that cannot be priced is
    still a real observation — it counts toward supply, toward time-on-market,
    and toward what the source publishes — so it is excluded from the
    estimator, not from the corpus.
    """
    missing: list[str] = []
    for f in APPRAISAL_REQUIRED:
        if getattr(listing, f, None) is None:
            missing.append(f"no {f}")

    # A price that is present and below any car's floor is not an asking
    # price. Divar's first real page (the owner's saved copy, 2026-10-26) had
    # three of 24 below it, and the funnel counted them as able to inform an
    # estimate: `classify_price_value` has existed since D20 and was read only
    # by the report, never by this gate. What those three are is not known
    # from the counts; whatever they are, a number under the floor is not what
    # anyone asks for a car. An absent price is already said above, once.
    pj = classify_price_value(getattr(listing, "asking_price_toman", None))
    if getattr(listing, "asking_price_toman", None) is not None and not pj.usable:
        missing.append(f"price is not an asking price: {pj.reason}")

    # Absence of a provenance field is UNKNOWN, and unknown fails CLOSED.
    #
    # Both reads below are getattr-with-default, which means this function
    # accepts objects that never set the field — and until this was written it
    # let them through, because `None in UNUSABLE_PRICE` is False. Nothing
    # exploits that today: CarListing defaults price_status to "absent", which
    # is already unusable, so the guarantee rested on a dataclass default
    # rather than on this gate. A gate whose correctness depends on every
    # caller remembering a default is not a gate, and D1's rule is the whole
    # reason: a fetch we could not make is not an absence, and a provenance we
    # never recorded is not a clean one.
    ps = getattr(listing, "price_status", None)
    if ps is None:
        missing.append("price provenance unknown — no price_status recorded")
    elif ps in UNUSABLE_PRICE or (isinstance(ps, str)
                                  and ps in {s.value for s in UNUSABLE_PRICE}):
        missing.append(f"price is {ps.value if hasattr(ps, 'value') else ps}")

    # A record whose class was never determined is not a car. `unknown`
    # never decays to `vehicle`: the whole point of the class is that a
    # حواله and a Pride are indistinguishable by year, mileage and price,
    # and the estimator would price the assignment as the cheapest Pride on
    # the market.
    pc = getattr(listing, "product_class", None)
    if pc is None:
        missing.append("product class unknown — no product_class recorded")
    elif pc != "vehicle":
        missing.append(f"product class is {pc}, not a vehicle")

    # A price that is not an asking price is not an asking price, however
    # cleanly it was extracted. `absent` is already covered by the required
    # field above; the two that matter here are a financing total and a
    # seller who will not name a number.
    pk = getattr(listing, "price_kind", None)
    if pk is None:
        missing.append("price kind unknown — no price_kind recorded")
    elif pk != "cash":
        missing.append(f"price is a {pk}, not a cash asking price")

    ms = getattr(listing, "mileage_status", None)
    if ms is None:
        missing.append("mileage provenance unknown — no mileage_status recorded")
    else:
        ms_val = ms.value if hasattr(ms, "value") else ms
        if ms_val in (Validity.SUSPICIOUS.value, Validity.IMPOSSIBLE.value):
            missing.append(f"mileage is {ms_val}")

    return (not missing), missing
