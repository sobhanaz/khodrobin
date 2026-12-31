"""
Divar car-listing adapter.

Adapted from the Divar collection approach in SorinFlow
(Tecso-Dev/SorinFlow-DaTA-mAmager, MIT) — that project scrapes property
listings; this one scrapes cars. Two things carried over, and three
deliberately did not.

CARRIED OVER
    · Playwright, kept for a page that needs JavaScript. The category page
      does not: measured 2026-10-26, a plain HTTP GET of /s/tehran/car returns
      the listings in the bytes (nurbala/ingest/divar_page.py), so a run uses
      `http_fetcher` and no browser. This docstring said the opposite until
      then, from an assumption that had not been measured.
    · Persian numeral, separator and amount-word normalisation, which is the
      genuinely reusable half of any Iranian marketplace scraper.
    · Heavy-tailed jittered delays between requests.

DELIBERATELY LEFT BEHIND
    · **Contact reveal.** The source project reveals and stores advertiser
      phone numbers. Nurbala's ingest contract says no adapter may emit a
      personal identifier, and `seller_fingerprint` is a salted hash for
      deduplication only. Porting contact extraction would make that
      contract a lie, and a corpus of phone numbers is a liability in a
      public repository whatever the licence says.
    · **Account rotation and session replay.** The source rotates logged-in
      Divar accounts to spread reveal budgets and avoid blocking. That is
      evasion, and `nurbala/ingest/base.py` states that Nurbala builds none: if a
      source blocks us, we stop and record it. Rotating accounts to keep
      going is precisely the behaviour that rule forbids.
    · **OTP handling.** Follows from the above — nothing here authenticates,
      so nothing here needs to solve a login challenge.

The cost of leaving those behind is real: no contact details, lower ceiling
on volume, and we stop when Divar says stop. That is the correct trade for a
system whose entire pitch is that it does not overclaim.

FIELD MAPPING
Property fields do not transfer at all. Area, rooms, floor and rent/deposit
are replaced by make, model, trim, year, mileage, gearbox, fuel and — the
field that actually decides a used car's value — body condition, which on
Divar lives in free text rather than in any structured field.
"""

from __future__ import annotations

import random
import re
import time
from dataclasses import dataclass, field
from datetime import date
from typing import Callable, Iterable, Iterator

from nurbala.ingest.base import salted_fingerprint
from nurbala.ingest.models import MAKE_MODEL as MODEL_TABLE, names
from nurbala.ingest.persian import (
    normalize, parse_mileage_km, parse_price, parse_year_jalali,
)
from nurbala.ingest.quality import classify_price_kind, classify_product
# Defined beside the gate that raises it, and imported here so that every
# `from nurbala.ingest.divar_car import RobotsViolation` goes on working.
from nurbala.ingest.robots import RobotsGate, RobotsViolation
from nurbala.tracking import FetchOutcome, FetchStatus, classify_http

# The one origin every url below is on, and whose robots.txt the adapter reads.
DIVAR_ORIGIN = "https://divar.ir"

# Divar's car categories. Kept as data so a new one is a line, not a patch.
#
# `car` is the one that answers: 200 and 24 listings on 2026-10-26. The `light`
# slug this table held answered 404 on the same day, so the first live request
# this adapter ever made would have stopped at "page 1 failed" — which is what
# the probe (scripts/page_probe.py) is for, and why it was run before any
# parser was written.
CATEGORIES = {
    "car": "https://divar.ir/s/{city}/car",
}

USER_AGENT = ("Nurbala-research/0.3 (used-car price research; "
              "contact: https://github.com/sobhanaz/nurbala/issues)")

# Politeness. These are floors, not targets.
DELAY_MIN_S = 2.0
DELAY_MAX_S = 5.0
MAX_CONSECUTIVE_FAILURES = 3


# ---------------------------------------------------------------------------
# Car field extraction — the domain half, which shares nothing with property
# ---------------------------------------------------------------------------

# The models read by name: one table with the search's, since 2026-11-02
# (nurbala/ingest/models.py). The listing parser tries them in its order.
MAKE_MODEL = MODEL_TABLE

TRIM_CUES = ("تیپ 2", "تیپ 3", "تیپ 5", "تیپ 6", "SD", "ELX", "LX", "TU5",
             "XU7", "پانوراما", "پلاس", "plus", "اتوماتیک", "دنده ای")

GEARBOX = {"automatic": ("اتوماتیک", "اتومات", "گیربکس اتومات"),
           "manual": ("دنده ای", "دنده‌ای", "معمولی", "مکانیکی")}

FUEL = {"dual": ("دوگانه سوز", "دوگانه", "cng", "گازسوز"),
        "hybrid": ("هیبرید", "هیبریدی"),
        "ev": ("برقی", "الکتریکی"),
        "petrol": ("بنزینی", "بنزین")}

COLORS = ("سفید", "مشکی", "نقره ای", "خاکستری", "نوک مدادی", "آبی", "قرمز",
          "سبز", "بژ", "قهوه ای", "نقرآبی", "زرد", "بادمجانی", "سربی")

# Body condition. This is the field that decides a used car's value and the
# one no marketplace filter exposes, because it lives in prose. Ordered most
# to least severe — the first match wins, so a listing that says both
# «تصادفی» and «بدون رنگ» is classified by the worse claim.
BODY_CONDITION: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("accident", ("تصادفی", "چپ کرده", "شاسی خورده", "شاسی تعویض",
                  "سگدست", "اتاق تعویض")),
    ("replaced_part", ("تعویض شده", "تعویضی", "درب تعویض", "گلگیر تعویض",
                       "کاپوت تعویض", "صندوق تعویض")),
    ("multi_paint", ("دور رنگ", "دوررنگ", "کامل رنگ", "تمام رنگ",
                     "چند لکه رنگ", "چندلکه رنگ")),
    ("minor_paint", ("لکه رنگ", "خط و خش", "خط وخش", "صافکاری",
                     "در حد خط و خش", "رودری رنگ")),
    ("intact", ("بدون رنگ", "بی رنگ", "فول بدون رنگ", "بدون خط و خش",
                "سالم و بدون رنگ")),
)

# A cue does not count where it is part of a longer cue of a milder label:
# «بدون خط و خش» is intact, not the «خط و خش» in it. For each label, the
# milder cues to take out of the text before it is tried.
_MILDER_HOLDING = tuple(
    tuple(normalize(m) for _, milder in BODY_CONDITION[i + 1:] for m in milder
          if any(normalize(c) in normalize(m) for c in cues))
    for i, (_, cues) in enumerate(BODY_CONDITION))

DOC_ISSUE_CUES = ("در گرو", "وکالتی", "سند در رهن", "سند نداره", "کارخانه ای")


def extract_make_model(text: str) -> tuple[str | None, str | None]:
    s = normalize(text)
    for (make, model), aliases in MAKE_MODEL.items():
        if any(names(s, normalize(a)) for a in aliases):
            return make, model
    return None, None


def extract_trim(text: str) -> str | None:
    s = normalize(text)
    hits = [t for t in TRIM_CUES if normalize(t) in s]
    return " ".join(hits[:2]) if hits else None


def _first_match(text: str, table: dict[str, tuple[str, ...]]) -> str | None:
    s = normalize(text)
    for key, cues in table.items():
        if any(normalize(c) in s for c in cues):
            return key
    return None


def extract_gearbox(text: str) -> str | None:
    return _first_match(text, GEARBOX)


def extract_fuel(text: str) -> str | None:
    return _first_match(text, FUEL)


def extract_color(text: str) -> str | None:
    s = normalize(text)
    for c in COLORS:
        if normalize(c) in s:
            return c
    return None


def extract_body_condition(text: str) -> str:
    """Severity-ordered, so the worst disclosed claim wins.

    A listing whose title says «بدون رنگ» and whose body says «گلگیر تعویض»
    is a replaced-part car. Taking the title at face value is exactly the
    mistake a filter makes and a buyer regrets.
    """
    s = normalize(text)
    for (label, cues), holding in zip(BODY_CONDITION, _MILDER_HOLDING):
        t = s
        for m in holding:
            t = t.replace(m, " ")
        if any(normalize(c) in t for c in cues):
            return label
    return "unknown"


def has_document_issue(text: str) -> bool | None:
    s = normalize(text)
    if any(normalize(c) in s for c in DOC_ISSUE_CUES):
        return True
    if re.search(r"(سند آزاد|سند تک برگ|سند دست اول)", s):
        return False
    return None


@dataclass
class CarListing:
    """One parsed Divar car listing. Deliberately close to `FetchOutcome`."""
    listing_id: str
    url: str
    title: str
    description: str
    asking_price_toman: int | None
    make: str | None
    model: str | None
    trim: str | None
    year_jalali: int | None
    mileage_km: int | None
    gearbox: str | None
    fuel: str | None
    color: str | None
    body_condition: str
    document_issue: bool | None
    city: str | None
    seller_raw: str | None = None      # hashed on the way out, never stored
    image_urls: tuple[str, ...] = ()

    # ---- provenance, so every derived number stays auditable --------------
    # `asking_price_toman` is a *conclusion*: it may have been corrected
    # against the price shown to buyers when the source's currency label
    # disagreed (D20). Keeping the inputs means the conclusion can be
    # re-derived, disputed, or replayed after the rule changes — without
    # them, a corrected price is indistinguishable from a raw one.
    price_raw: str | None = None            # verbatim from the source
    price_currency_raw: str | None = None   # what the source *claimed*
    price_displayed_toman: int | None = None  # what the buyer actually sees
    price_status: str = "absent"            # quality.PriceStatus
    price_provenance: str = "none"          # which path produced the value

    # Present-but-false is a different state from absent, and neither is the
    # same as usable. See nurbala.ingest.quality.
    mileage_status: str = "unknown"         # quality.Validity
    mileage_note: str | None = None

    # Where `body_condition` came from: a spec row the page publishes, the
    # seller's prose, or nowhere. It lived only on the per-page ParseTrace,
    # which is printed and discarded — so a value extracted from a
    # description could not be told apart downstream from one the site
    # actually stated. Promotion labels provenance, and a label it has to
    # guess is a label that eventually says "field" about a guess.
    condition_source: str = "none"          # field | description | none

    # What this record IS. A حواله — an assignment, a claim on a car not yet
    # built — carries a year, a model and a price, and is not a used car at
    # any of them. `unknown` is a third state and never decays to `vehicle`:
    # see quality.classify_product and the gate in quality.eligibility.
    product_class: str = "unknown"          # vehicle | assignment | unknown
    product_class_source: str = "none"      # canonical_name | listing_title | none

    # The canonical address the SOURCE publishes, when it publishes one.
    # `url` above is the address that was requested; they are the same page
    # and only the first is the source's own statement of where it lives.
    source_url: str | None = None

    # What the number MEANS, as opposed to whether it was extracted right.
    # A financing total can be display-confirmed and cross-checked and still
    # not be what anyone is asking for the car. See quality.classify_price_kind.
    price_kind: str = "absent"              # cash | negotiable | financing_total | absent
    price_kind_source: str = "none"

    # dealer | private | unknown — inferred ONLY from a dealership block the
    # page publishes about itself (a trade badge, a showroom address). Never
    # from a phone number, which Nurbala does not read. It is a coarse proxy for
    # sample independence: thirty listings from one dealer are not thirty
    # observations of a market.
    seller_type: str = "unknown"

    # How `city` — the province — was known: `stated` when the page names
    # the province, `city` when a city that shares its province's name gave
    # it (nurbala/ingest/persian.py), `none` with no province. Left at `None`,
    # a province is reported as stated: until the city rule, every province
    # any adapter produced was one its source stated.
    province_source: str | None = None

    # The line the province was read from, as the page renders it — «تهران،
    # آذری». Kept so that a run's province reads can be audited against the
    # lines themselves: a district named like a province is read as that
    # province, stated, and only the line can show it. It crosses to the
    # snapshot and stops there; `corpus.FORBIDDEN_KEYS` refuses it in a
    # published row. None where no line gave a province, and on Divar,
    # whose `city` is a field of its own.
    location_raw: str | None = None

    # When the source says the listing was created, as it wrote it, where it
    # reads as a time (Khodro45's `created_time`; no other source gives one).
    # An audit of our own first sighting and nothing else: diagnostic-only, so
    # never a feature and never a split key (the owner's decision of
    # 2026-10-30, TEMPORAL_CONTRACT §11). Like `location_raw`, it crosses to
    # the snapshot and stops there.
    listed_at: str | None = None

    # The source's own price fields, by name, where they are numbers --
    # Khodro45's `price` and `final_price`. The asking price is one of them,
    # chosen by what the cards show; these say which numbers the source sent,
    # so a price that moved between two runs says whether the source's number
    # moved (the owner's choice, 2026-10-30). Diagnostic-only, to the snapshot
    # and no further.
    source_prices: dict[str, int] | None = None

    def to_fetch_outcome(self, source: str = "divar",
                         salt: str | None = None) -> FetchOutcome:
        return FetchOutcome(
            listing_id=f"{source}:{self.listing_id}",
            status=FetchStatus.OK,
            http_status=200,
            asking_price_toman=self.asking_price_toman,
            make=self.make, model=self.model, trim=self.trim,
            year_jalali=self.year_jalali, color=self.color,
            province=self.city, mileage_km=self.mileage_km,
            province_source=(self.province_source
                             or ("stated" if self.city else "none")),
            # To the snapshot, which stays on the machine that ran it, and no
            # further: promotion does not copy it, and the corpus guard
            # refuses it.
            location_raw=self.location_raw,
            listed_at=self.listed_at,
            source_prices=self.source_prices,
            # Carried because `listing_from_record` reads all three off a
            # published row and nothing could ever supply them. See the block
            # on FetchOutcome for how that was found and what it cost.
            gearbox=self.gearbox, fuel=self.fuel,
            price_currency_raw=self.price_currency_raw,
            # Both halves, or neither. A condition without its provenance is
            # a value promotion has to label by guessing, and it would guess
            # "field" — passing a phrase mined out of ad copy off as
            # something the source stated.
            body_condition=self.body_condition,
            condition_source=self.condition_source,
            document_issue=self.document_issue,
            seller_type=self.seller_type,
            product_class=self.product_class,
            product_class_source=self.product_class_source,
            price_kind=self.price_kind,
            price_kind_source=self.price_kind_source,
            source_url=self.source_url or self.url or None,
            # Whatever eligibility reads must cross. Not the whole provenance
            # set — `price_provenance` and `mileage_note` stay behind because
            # no gate depends on them — but these two decide admission and a
            # gate that cannot see them refuses everything.
            price_status=self.price_status,
            mileage_status=self.mileage_status,
            # The raw seller value dies here. Only the salted hash continues.
            seller_fingerprint=(salted_fingerprint(self.seller_raw, salt)
                                if self.seller_raw else None),
        )


# A number in prose is read as a price or an odometer only where the words
# around it say so. Until 2026-10-29 the fallbacks below were
# `parse_price(blob)` and `parse_mileage_km(blob)`, which take the FIRST number
# in the text, tied to nothing: «پژو 206 تیپ 5» was a price of 206 toman and an
# odometer of 206 km, and «کارکرد ۸۰ هزار» a price of 80,000.
_PRICE_SCALED = re.compile(r"\d+(?:\.\d+)?\s*(?:میلیارد|ملیارد|میلیون|ملیون)")
_PRICE_CURRENCY = re.compile(r"[\d٬،,]+\s*(?:تومان|تومن|ریال)")
_KM_LABELLED = re.compile(
    r"کارکرد\s*[:\-]?\s*[\d٬،,.]+(?:\s*هزار)?"
    r"|[\d٬،,.]+(?:\s*هزار)?\s*(?:کیلومتر|کیلو|km)(?![\w])"
    r"|کیلومتر\s*[:\-]?\s*[\d٬،,.]+(?:\s*هزار)?")


def price_in_prose(text: str) -> int | None:
    """A price from free text: an amount with a scale word, or a long figure
    with a currency word. A bare number, or «هزار» alone, is none."""
    s = normalize(text)
    m = _PRICE_SCALED.search(s)
    if m:
        return parse_price(s[m.start():])
    for m in _PRICE_CURRENCY.finditer(s):
        if sum(c.isdigit() for c in m.group(0)) >= 7:      # digits, not marks
            return parse_price(m.group(0))
    return None


def mileage_in_prose(text: str) -> int | None:
    """An odometer from free text: a figure next to «کارکرد» or «کیلومتر», or
    «صفر کیلومتر». A bare number in a title is none."""
    s = normalize(text)
    if re.search(r"(صفر کیلومتر|کارکرد صفر|صفرکیلومتر)", s):
        return 0
    m = _KM_LABELLED.search(s)
    return parse_mileage_km(m.group(0)) if m else None


def parse_listing(listing_id: str, url: str, title: str, description: str,
                  *, price_text: str = "", mileage_text: str = "",
                  year_text: str = "", city: str | None = None,
                  seller_raw: str | None = None,
                  image_urls: Iterable[str] = ()) -> CarListing:
    """Structured fields first, then free text — never the other way round.

    Divar's structured fields are cheap and usually right; the description is
    where the condition lives. Both are searched for make/model because
    sellers frequently put the trim only in the title.
    """
    blob = f"{title} {description}"
    make, model = extract_make_model(blob)
    # Divar publishes no «وضعیت بدنه» spec row, so there is one path here and
    # it is the prose. Saying "description" when nothing was found would
    # claim evidence that does not exist, so an empty result has no source.
    condition = extract_body_condition(blob)
    # Divar publishes no canonical product name; the title is the seller's.
    # Read anyway, and the weaker provenance is recorded rather than hidden.
    pclass, psource = classify_product(title, from_canonical=False)
    price = parse_price(price_text) or price_in_prose(blob)
    pkind, pksource = classify_price_kind(blob, has_price=price is not None)
    return CarListing(
        listing_id=listing_id, url=url, title=title, description=description,
        asking_price_toman=price,
        make=make, model=model, trim=extract_trim(blob),
        year_jalali=parse_year_jalali(year_text) or parse_year_jalali(title),
        mileage_km=(parse_mileage_km(mileage_text)
                    if mileage_text else mileage_in_prose(blob)),
        gearbox=extract_gearbox(blob), fuel=extract_fuel(blob),
        color=extract_color(blob),
        body_condition=condition,
        condition_source="description" if condition != "unknown" else "none",
        product_class=pclass, product_class_source=psource,
        price_kind=pkind, price_kind_source=pksource,
        document_issue=has_document_issue(blob),
        city=city, seller_raw=seller_raw, image_urls=tuple(image_urls),
    )


# ---------------------------------------------------------------------------
# The adapter
# ---------------------------------------------------------------------------

@dataclass
class PolitenessPolicy:
    """Delays and stop conditions, stated rather than tuned in secret.

    Heavy-tailed by design: a fixed sleep is a fingerprint, and a source that
    can identify a bot by its metronome is entitled to block it. This is
    about being a well-behaved client, not about being hard to detect — the
    difference matters, and the stop-on-failure rule below is what keeps it
    honest.
    """
    delay_min_s: float = DELAY_MIN_S
    delay_max_s: float = DELAY_MAX_S
    max_consecutive_failures: int = MAX_CONSECUTIVE_FAILURES
    user_agent: str = USER_AGENT

    def sleep(self, rng: random.Random | None = None) -> float:
        r = rng or random
        d = r.uniform(self.delay_min_s, self.delay_max_s)
        if r.random() < 0.15:                    # occasional longer pause
            d *= r.uniform(1.5, 3.0)
        return d


class SourceBlocked(RuntimeError):
    """Raised when the source stops answering. We stop too."""


@dataclass
class DivarCarAdapter:
    """Collects public car listings. No login, no contact reveal, no rotation.

    `page_fetcher` is injected so the adapter is testable without a browser
    and without the network: pass a callable returning (status_code, html).
    The Playwright implementation lives in `playwright_fetcher` and is only
    imported when actually used.

    `robots_fetcher` reads robots.txt, and it is plain HTTP, never the
    browser: a browser renders a text file as a page, and a page is not a
    policy (nurbala/ingest/robots.py). Without one, robots.txt cannot be read,
    so nothing is requested.
    """
    city: str = "tehran"
    category: str = "car"
    max_pages: int = 5
    name: str = "divar"
    policy: PolitenessPolicy = field(default_factory=PolitenessPolicy)
    salt: str | None = None
    page_fetcher: Callable[[str], tuple[int, str]] | None = None
    parse_page: Callable[[str], list[CarListing]] | None = None
    sleeper: Callable[[float], None] = time.sleep
    robots_fetcher: Callable[[str], tuple[int, str]] | None = None
    robots: RobotsGate = field(init=False, repr=False, compare=False)
    # Why the run ended before `max_pages`, when it did not run out of pages
    # or get blocked: a page that answered and added no listing. None
    # otherwise. A block is not this; it raises SourceBlocked.
    stopped: str | None = field(default=None, init=False, compare=False)

    def __post_init__(self):
        self.robots = RobotsGate(
            DIVAR_ORIGIN, self.robots_fetcher, source=self.name,
            pause=lambda: self.sleeper(self.policy.sleep()))

    def search_url(self, page: int = 1) -> str:
        base = CATEGORIES[self.category].format(city=self.city)
        url = base if page <= 1 else f"{base}?page={page}"
        # Two readings, both required. The 2026-09-07 transcription below
        # is kept beside the live file: a url it refuses is refused even if
        # robots.txt today would allow it, and it is asked first, so such a
        # url never costs a request for robots.txt either.
        assert_allowed(url)
        self.robots.check(url)
        return url

    def fetch_all(self, on: date) -> Iterator[FetchOutcome]:
        if self.page_fetcher is None or self.parse_page is None:
            raise RuntimeError(
                "DivarCarAdapter needs a page_fetcher and parse_page. Use "
                "playwright_fetcher() for live collection, or inject fixtures "
                "in tests. Refusing to guess.")

        consecutive = 0
        for page in range(1, self.max_pages + 1):
            url = self.search_url(page)          # raises on a robots violation
            try:
                status, html = self.page_fetcher(url)
            except Exception:
                status, html = None, ""

            fs = classify_http(status)
            if fs is FetchStatus.OK and html:
                consecutive = 0
                got = self.parse_page(html)
                for listing in got:
                    yield listing.to_fetch_outcome(self.name, self.salt)
                if not got:
                    # The page answered and holds nothing new: the end of the
                    # results, a `?page=` the site ignores (page 1 again), or
                    # a layout the parser no longer reads. All three mean the
                    # next page will add nothing either, and asking for it
                    # would be requests for no data.
                    self.stopped = f"page {page} added no new listing"
                    return
            else:
                consecutive += 1
                # An unresolved page is ignorance about that page, not
                # absence of its listings. Emitting ABSENT here would
                # fabricate disappearances downstream.
                yield FetchOutcome(
                    listing_id=f"__page__:{self.name}:{page}",
                    status=FetchStatus.UNKNOWN, http_status=status)
                if consecutive >= self.policy.max_consecutive_failures:
                    # We stop. We do not rotate, retry harder, or change
                    # identity. A blocked source is a documented gap in
                    # coverage, not a puzzle to solve.
                    raise SourceBlocked(
                        f"{self.name} stopped answering after {consecutive} "
                        f"consecutive failures at page {page}; halting")

            if page < self.max_pages:
                self.sleeper(self.policy.sleep())


def playwright_fetcher(policy: PolitenessPolicy | None = None,
                       wait_ms: int = 1500):
    """Live fetcher. Imported lazily so the package works without Playwright.

    Not needed for the category page: it is server-rendered, so a plain GET
    carries the listings (measured 2026-10-26; see nurbala/ingest/divar_page.py).
    This stays for a page that does need JavaScript to show its content.
    `wait_ms` is how long to wait after the page's DOM is ready for the
    browser to fill it in: 1.5 seconds is enough for a page that only
    hydrates, and not for one that fetches its rows (khodro45's auction page
    shows skeletons until it has them).
    """
    p = policy or PolitenessPolicy()

    def fetch(url: str) -> tuple[int, str]:
        from playwright.sync_api import sync_playwright     # noqa: PLC0415
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            try:
                ctx = browser.new_context(user_agent=p.user_agent,
                                          locale="fa-IR")
                page = ctx.new_page()
                resp = page.goto(url, wait_until="domcontentloaded",
                                 timeout=30_000)
                page.wait_for_timeout(wait_ms)
                return (resp.status if resp else 0), page.content()
            finally:
                browser.close()

    return fetch


# ---------------------------------------------------------------------------
# robots.txt compliance, verified rather than assumed
#
# Fetched from https://divar.ir/robots.txt on 2026-09-07:
#
#     User-agent: *
#     Disallow: /my-divar/*
#     Disallow: /new
#     Disallow: /s/*/*?*q=*
#     Disallow: /adminbot
#
# Two things follow, and the second is the one that would have been easy to
# get wrong:
#
#   · Category browsing (/s/{city}/car) is ALLOWED, as are individual
#     listing pages (/v/...). That is exactly the surface this adapter uses.
#   · Free-text SEARCH urls are DISALLOWED. Any url carrying `q=` is off
#     limits, so "just search for پژو 206" is not available to us — we browse
#     categories and filter locally instead.
#
# No Crawl-delay is published, which is not permission to go fast. The
# politeness floor in PolitenessPolicy stands on its own.
# ---------------------------------------------------------------------------

DIVAR_ROBOTS_CHECKED = "2026-09-07"
DIVAR_DISALLOWED = ("/my-divar/", "/new", "/adminbot")


def assert_allowed(url: str) -> None:
    """Refuse a disallowed url at the call site, not in a code review.

    A rule that lives only in a comment gets violated the first time someone
    adds a feature. This one raises.
    """
    u = url.split("#", 1)[0]
    path = re.sub(r"^https?://[^/]+", "", u)
    if re.search(r"[?&]q=", path):
        raise RobotsViolation(
            f"divar robots.txt disallows search urls (/s/*/*?*q=*): {url}. "
            "Browse the category and filter locally instead.")
    for bad in DIVAR_DISALLOWED:
        if path.startswith(bad):
            raise RobotsViolation(f"divar robots.txt disallows {bad}: {url}")
