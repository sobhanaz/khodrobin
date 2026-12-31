"""A model's page, as Torob gives a product one: every listing, cheapest first,
the range of asking prices, and those prices in every published run.

    GET /api/models                       one summary per make and model
    GET /api/model?make=Saipa&model=Pride that model: its listings, by year, by run

What a figure here is, and what it is not. Every number is an ASKING price a
listing stated, and every count says how many stand behind it. There is no
estimate and no statement about the market (D36): «the middle asking price of
the Prides in run16 was N» is something the corpus shows; «Prides got dearer»
is something it cannot. So a middle is given only where three priced listings
or more stand behind it, a run with fewer gives its count and no middle, and
the page draws no line through a point that is not there.

A run is a run of one source, and its points are that source's. A source none
of whose runs holds the model gives no point: a site that never listed a
Pride is not a run in which the Prides were zero. The page draws each
source's runs as their own line and joins no two sources.

«Priced» is the listing gate's own reading of a price (nurbala.ingest.quality): a
status that is not unusable and a kind that is cash. A listing with no such
price is still a listing of the model and is shown, after the priced ones.
Only vehicles are models' listings: an assignment (حواله) carries a make, a
model and a price, and is not a car.

Where the served corpus came from the catalog (NURBALA_CATALOG_URL), a model's
runs are read from it: every run, and that model's listings in each, by an
index — not every corpus in memory, which was 20.5 s and 508 MB on a cold
process at ten daily runs of 10,000 (docs/SERVICES.md). The listings go
through the reader's own mapping and the same loop below reads both, so the
history is the same either way; the contract suite holds it to that.
"""

from __future__ import annotations

from functools import lru_cache
from statistics import median

from fastapi import APIRouter, Query, Response

from nurbala.catalog import AS_PUBLISHED, CatalogError, match_key
from nurbala.ingest.quality import UNUSABLE_PRICE
from webapp.api import corpus as corpus_mod
from webapp.api.schemas import (
    Fault, HistoryPoint, ModelResponse, ModelsResponse, ModelSummary, YearPoint,
)

router = APIRouter()

MIN_MIDDLE = 3
MAX_NAME = 60
_UNUSABLE = frozenset(s.value for s in UNUSABLE_PRICE)


def _key(make, model) -> tuple[str, str]:
    return (match_key(make), match_key(model))


def _of(x, want: tuple[str, str]) -> bool:
    """x is a listing of the model asked for; a make left out matches any."""
    got = _key(getattr(x, "make", None), getattr(x, "model", None))
    return got == want or (not want[0] and got[1] == want[1])


def priced(x) -> int | None:
    """The asking price if the gate would take it as one, else None."""
    p = getattr(x, "asking_price_toman", None)
    status = getattr(x, "price_status", None)
    kind = getattr(x, "price_kind", None)
    if p is None or p <= 0:
        return None
    if status in _UNUSABLE or (status is not None and getattr(status, "value", status) in _UNUSABLE):
        return None
    if kind not in (None, "cash"):
        return None
    return int(p)


def _vehicles(c) -> list:
    """The served corpus's listings that are cars; its appraisal rows where it
    has no listings (a synthetic corpus), which are cars by construction."""
    if c.listings:
        return [x for x in c.listings if getattr(x, "product_class", "vehicle") == "vehicle"]
    out = []
    for r in c.rows:
        parts = (r.model_key.split("|") + ["", "", ""])[:3] if "|" in r.model_key else ["", r.model_key, ""]
        out.append(type("RowListing", (), {
            "listing_id": r.listing_id, "url": "", "make": parts[0] or None,
            "model": parts[1] or None, "trim": parts[2] or None,
            "year_jalali": r.year_jalali, "mileage_km": r.mileage_km,
            "asking_price_toman": r.asking_price_toman, "gearbox": None, "fuel": None,
            "color": None, "body_condition": None, "city": None,
            "province_source": None, "seller_type": None, "product_class": "vehicle",
            "price_status": None, "price_kind": None, "mileage_status": None})())
    return out


def _middle(values: list[int]) -> int | None:
    return int(median(values)) if len(values) >= MIN_MIDDLE else None


def summarise(make, model, xs: list) -> ModelSummary:
    prices = sorted(p for p in (priced(x) for x in xs) if p is not None)
    years = [x.year_jalali for x in xs if getattr(x, "year_jalali", None)]
    return ModelSummary(
        make=make or None, model=model, listings=len(xs), priced=len(prices),
        price_min=prices[0] if prices else None, price_median=_middle(prices),
        price_max=prices[-1] if prices else None,
        year_min=min(years) if years else None, year_max=max(years) if years else None)


def _groups(xs: list) -> dict[tuple[str, str], list]:
    out: dict[tuple[str, str], list] = {}
    for x in xs:
        mk, md = _key(getattr(x, "make", None), getattr(x, "model", None))
        if md:
            out.setdefault((mk, md), []).append(x)
    return out


@lru_cache(maxsize=1)
def published_runs() -> tuple:
    """((run_id, collected_on, source, listings), ...) for every corpus in
    data/corpora, by collection date. Read once per process. The source is
    the artifact's own, never guessed from a file name or an address."""
    from nurbala.corpus_reader import CORPORA, load_corpus, rows_from_corpus   # noqa: PLC0415
    out = []
    for path in sorted(CORPORA.glob("*.json")):
        run_id = path.stem
        try:
            artifact = load_corpus(run_id)
            listings, _rows = rows_from_corpus(artifact)
            collected = str(artifact.get("collected_on") or "")
            source = str(artifact["source"])
        except Exception:                       # noqa: BLE001 — a run that does not load is not a point
            continue
        out.append((run_id, collected, source, _cars(listings)))
    out.sort(key=lambda t: (t[1], t[0]))
    return tuple(out)


def _cars(listings) -> tuple:
    return tuple(x for x in listings if getattr(x, "product_class", "vehicle") == "vehicle")


def _runs(c, want: tuple[str, str]) -> tuple:
    """((run_id, collected_on, source, listings), ...) by collection date, for
    the history of the model `want`: from the catalog where the served corpus
    came from one -- every run, each with its listings of that model -- and
    from every file in data/corpora otherwise. Raises CatalogError when the
    catalog does not answer."""
    if c.catalog_url is None:
        return published_runs()
    from nurbala.catalog import open_catalog                                  # noqa: PLC0415
    from nurbala.corpus_reader import listing_from_record                     # noqa: PLC0415
    cat = open_catalog(c.catalog_url)
    if cat is None:
        raise CatalogError("the catalog is no longer named")
    try:
        runs = cat.runs()
        got = cat.model_rows(*want)
    except Exception as e:                      # noqa: BLE001 — a database that stops answering
        raise CatalogError(f"the catalog did not answer ({type(e).__name__})") from None
    finally:
        cat.close()
    by_run: dict[str, list] = {}
    for r in got:
        rec = {"listing_id": r["listing_id"], "make": r["make_key"] or None,
               "model": r["model_key"] or None, **{k: r[k] for k in AS_PUBLISHED}}
        by_run.setdefault(r["run_id"], []).append(listing_from_record(rec))
    return tuple((r["run_id"], r["collected_on"], r["source"], _cars(by_run.get(r["run_id"], ())))
                 for r in runs)


@router.get("/api/models", response_model=ModelsResponse)
def models() -> ModelsResponse:
    from webapp.api.main import _envelope                                    # noqa: PLC0415
    c = corpus_mod.active()
    if c.kind == "UNUSABLE":
        return ModelsResponse(**_envelope(c, served=False).model_dump(), models=[])
    groups = _groups(_vehicles(c))
    out = [summarise(mk, md, xs) for (mk, md), xs in groups.items()]
    out.sort(key=lambda s: (-s.listings, s.make or "", s.model))
    return ModelsResponse(**_envelope(c, served=False).model_dump(), models=out)


@router.get("/api/model", response_model=ModelResponse)
def model(make: str = Query("", max_length=MAX_NAME),
          model: str = Query(..., min_length=1, max_length=MAX_NAME),
          response: Response = None) -> ModelResponse:
    from webapp.api.main import _envelope, _listing_evidence                 # noqa: PLC0415
    c = corpus_mod.active()
    if c.kind == "UNUSABLE":
        return ModelResponse(**_envelope(c, served=False).model_dump())
    want = _key(make, model)
    xs = [x for x in _vehicles(c) if _of(x, want)]
    if not xs:
        if response is not None:
            response.status_code = 404
        return ModelResponse(**_envelope(c, served=False, fault=Fault(
            code="MODEL_NOT_FOUND",
            message=f"no listing of {make!r} {model!r} in the corpus being served ({c.source})",
            fa="این مدل در پیکره‌ای که همین حالا سرو می‌شود آگهی‌ای ندارد.",
            still_available=["models"])).model_dump())

    # the priced cheapest first, then the rest as they were
    xs_sorted = sorted(xs, key=lambda x: (priced(x) is None, priced(x) or 0))
    by_year: dict[int, list[int]] = {}
    for x in xs:
        p = priced(x)
        if p is not None and getattr(x, "year_jalali", None):
            by_year.setdefault(int(x.year_jalali), []).append(p)
    years = [YearPoint(year_jalali=y, priced=len(v), price_median=_middle(v))
             for y, v in sorted(by_year.items())]
    try:
        runs = _runs(c, want)
    except CatalogError as e:
        # The listings are here and their history is not: a page without
        # its history would say the model has none. 503, and the reason.
        if response is not None:
            response.status_code = 503
        return ModelResponse(**_envelope(c, served=False, fault=Fault(
            code="CATALOG_UNAVAILABLE",
            message=f"this model's runs could not be read: {e}",
            fa="تاریخچه‌ی قیمت این مدل از انبار کاتالوگ خوانده نشد. کمی بعد "
               "دوباره امتحان کن.",
            still_available=["models"])).model_dump())
    holding = {source for _run, _on, source, listings in runs
               if any(_of(x, want) for x in listings)}
    history = []
    for run_id, collected, source, listings in runs:
        if source not in holding:
            continue
        prices = [p for p in (priced(x) for x in listings if _of(x, want)) if p is not None]
        history.append(HistoryPoint(run_id=run_id, collected_on=collected, source=source,
                                    priced=len(prices), price_median=_middle(prices)))
    return ModelResponse(
        **_envelope(c, served=False).model_dump(),
        summary=summarise(want[0] or getattr(xs[0], "make", None), want[1], xs),
        offers=[_listing_evidence(x) for x in xs_sorted],
        by_year=years, history=history)
