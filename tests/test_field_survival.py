"""A field the parser fills must reach the corpus, or be named here as lost.

    Run: PYTHONPATH=. python3 tests/test_field_survival.py

WHY THIS SUITE EXISTS

Every other ingest test stops at the parsed object. `parse_detail_page`
returns a `CarListing` with a body condition on it, the assertion passes, and
the run is green — while the thing that actually reaches an estimator is four
transformations further down:

    CarListing            what the parser built
      → FetchOutcome      what a snapshot is made of
      → JSON on disk      what survives the process exiting
      → promote_record    what a published corpus row contains
      → CarListing        what a consumer reads back

Three fields were dropped at the first arrow — `body_condition`,
`document_issue`, `seller_type` — and nothing failed. `first_run.py`'s
inventory reads the live objects, so it printed a healthy condition
distribution; the snapshot it wrote in the same breath contained none of it.
A corpus promoted from that snapshot carries `condition: "unknown"` on every
row, which `ranking.risk_from_condition` prices at 0.35 — a constant, which
cancels out of `value = estimate − asking − risk` and silently removes the
risk term from the product.

The defect is not that a field was forgotten. It is that a boundary existed
which no test crossed, so forgetting was free. This suite crosses it, in
both directions: the fields that must survive are asserted end to end, and
the fields that do NOT survive are enumerated with a reason, so the set is
maintained deliberately instead of discovered on a corpus.

The chain runs through the real serializer and real JSON on disk rather than
passing dataclasses along. A field that survives in memory and is dropped by
`write_snapshot` is the same outage to a reader, and would pass a test built
out of objects.
"""

import json
import os
import tempfile
from dataclasses import fields
from datetime import date
from pathlib import Path

os.environ.setdefault("NURBALA_SELLER_SALT", "test-salt")

import sys                                                       # noqa: E402
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from nurbala.corpus_reader import listing_from_record                # noqa: E402
from nurbala.ingest.divar_car import CarListing, parse_listing       # noqa: E402
from nurbala.tracking import (                                       # noqa: E402
    FetchOutcome, Snapshot, write_snapshot,
)
from promote_corpus import promote_record                         # noqa: E402

FAILS: list[str] = []


def check(name, cond, detail=""):
    if cond:
        print(f"  ✓ {name}")
    else:
        print(f"  ✗ {name}  {detail}")
        FAILS.append(name)


# ---------------------------------------------------------------------------
# The chain, run for real
# ---------------------------------------------------------------------------

def through_the_chain(listing: CarListing):
    """(snapshot record, published row, listing read back, refusal).

    Every step is the production one. In particular the snapshot is written
    and re-read as a file: a field that a dataclass carries and the
    serializer drops is exactly the failure this suite is about.
    """
    outcome = listing.to_fetch_outcome("bama", "test-salt")
    snap = Snapshot("survival", date(2026, 9, 8), [outcome])
    with tempfile.TemporaryDirectory() as d:
        p = write_snapshot(Path(d), snap)
        payload = json.loads(p.read_text(encoding="utf-8"))
    rec = payload["outcomes"][0]
    row, why = promote_record(rec)
    back = listing_from_record(row) if row else None
    return rec, row, back, why


def a_listing(**over) -> CarListing:
    """A complete, plausible parse. Overridable field by field."""
    base = dict(
        listing_id="ki4vo2q1", url="https://bama.ir/car/detail-ki4vo2q1",
        title="پراید ۱۳۱", description="",
        asking_price_toman=850_000_000,
        make="پراید", model="131", trim="SE",
        year_jalali=1398, mileage_km=43_000,
        gearbox="دنده‌ای", fuel="بنزینی", color="سفید",
        body_condition="minor_paint", condition_source="field",
        document_issue=False, city="تهران", province_source="stated",
        product_class="vehicle", product_class_source="canonical_name",
        price_kind="cash", price_kind_source="no_contrary_evidence",
        seller_raw=None, image_urls=(),
        price_status="usable", price_provenance="jsonld",
        mileage_status="plausible", seller_type="dealer",
        price_currency_raw="IRR", location_raw="رباط کریم، تهران",
        listed_at="2026-10-28T18:20:42.930075+03:30",
        source_prices={"price": 1_308_050_000, "final_price": 1_334_800_000},
    )
    base.update(over)
    return CarListing(**base)


# ---------------------------------------------------------------------------
print("\nthe spine — what an appraisal cannot be computed without")
# ---------------------------------------------------------------------------

rec, row, back, why = through_the_chain(a_listing())
check("the chain completes without a refusal", row is not None, str(why))

SPINE = [("listing_id", "bama:ki4vo2q1"), ("make", "پراید"),
         ("model", "131"), ("trim", "SE"), ("year_jalali", 1398),
         ("mileage_km", 43_000), ("asking_price_toman", 850_000_000)]
for key, want in SPINE:
    check(f"{key} survives to the published row",
          row.get(key) == want, f"got {row.get(key)!r}, wanted {want!r}")

check("province is the renamed city, not a dropped one",
      row.get("province") == "تهران", str(row.get("province")))


def _psources(listing):
    rec_, row_, back_, _ = through_the_chain(listing)
    return (rec_.get("province_source"), (row_ or {}).get("province_source"),
            getattr(back_, "province_source", None))


check("where the province came from crosses with it: snapshot, row, reader",
      _psources(a_listing()) == ("stated",) * 3, str(_psources(a_listing())))
check("  one given by its city stays `city` all the way, never `stated`",
      _psources(a_listing(province_source="city")) == ("city",) * 3,
      str(_psources(a_listing(province_source="city"))))
check("  one recorded with no source is `stated` — the only kind there was",
      _psources(a_listing(province_source=None)) == ("stated",) * 3,
      str(_psources(a_listing(province_source=None))))
check("  and no province has no source",
      _psources(a_listing(city=None, province_source=None)) == ("none",) * 3,
      str(_psources(a_listing(city=None, province_source=None))))

# ---------------------------------------------------------------------------
print("\ncondition — the field that was lost, and its provenance with it")
# ---------------------------------------------------------------------------

check("the snapshot record carries the condition at all",
      rec.get("condition_source") == "field"
      and rec.get("body_condition") == "minor_paint",
      f"{rec.get('body_condition')!r} / {rec.get('condition_source')!r}")
check("  it reaches the published row",
      row.get("condition") == "minor_paint", str(row.get("condition")))
check("  it says the source published it, because the source did",
      row.get("condition_source") == "field", str(row.get("condition_source")))
check("  and a consumer reading the corpus back sees the same value",
      back.body_condition == "minor_paint", str(back.body_condition))

desc_row = through_the_chain(
    a_listing(body_condition="replaced_part", condition_source="description"))[1]
check("a condition mined from prose stays labelled as prose",
      desc_row.get("condition_source") == "description",
      "labelling it 'field' would assert the site published a spec row it "
      "never published")
check("  and the value itself is not weakened by that",
      desc_row.get("condition") == "replaced_part")

# The negative. This is the state the whole pipeline used to produce for
# every row, so it must be reachable — and reachable ONLY from real absence.
none_rec, none_row, none_back, _ = through_the_chain(
    a_listing(body_condition="unknown", condition_source="none"))
check("looked for and not found stays unknown, sourced to nothing",
      none_row.get("condition") == "unknown"
      and none_row.get("condition_source") == "none",
      str(none_row))
check("  and unknown is not published as an observed field",
      none_row.get("condition_source") != "field")

# ---------------------------------------------------------------------------
print("\ndocument_issue — where False and absent are different facts")
# ---------------------------------------------------------------------------

check("False survives; it is a finding, not an empty value",
      row.get("document_issue") is False, repr(row.get("document_issue")))
check("  True survives too",
      through_the_chain(a_listing(document_issue=True))[1]
      .get("document_issue") is True)
check("  and a consumer reads False back as False, not as None",
      back.document_issue is False, repr(back.document_issue))

absent = through_the_chain(a_listing(document_issue=None))[1]
check("absent stays absent rather than becoming a clean bill of paperwork",
      "document_issue" not in absent, str(absent.get("document_issue")))

# ---------------------------------------------------------------------------
print("\nseller type — D26 survives promotion, in both directions")
# ---------------------------------------------------------------------------

check("a dealer badge reaches the row", row.get("seller_type") == "dealer")
check("  and dealer_badge agrees with it", row.get("dealer_badge") is True)

priv = through_the_chain(a_listing(seller_type="private"))[1]
check("a private seller reaches the row", priv.get("seller_type") == "private")
check("  and does not raise the badge", priv.get("dealer_badge") is False)

unk_row, unk_back = through_the_chain(a_listing(seller_type="unknown"))[1:3]
check("NO BADGE IS NOT A PRIVATE SELLER (D26)",
      unk_row.get("seller_type") == "unknown",
      "the absence of a business badge is not evidence of its opposite")
check("  and the consumer reads unknown, never private",
      unk_back.seller_type == "unknown", unk_back.seller_type)

# ---------------------------------------------------------------------------
print("\nthe location line — to the snapshot, never to the corpus")
# ---------------------------------------------------------------------------
# Kept so a run's province reads can be audited against the lines they came
# from (a district named like a province is read as that province), and
# stopped there: the snapshot stays on the machine that ran it, and a
# published row may not carry the line (`corpus.FORBIDDEN_KEYS`).
_lrec, _lrow = through_the_chain(a_listing())[:2]
check("the line reaches the snapshot record, verbatim",
      _lrec.get("location_raw") == "رباط کریم، تهران",
      repr(_lrec.get("location_raw")))
check("  and the published row does not carry it",
      _lrow is not None and "location_raw" not in _lrow,
      "no row" if _lrow is None else str(sorted(_lrow)))

# ---------------------------------------------------------------------------
print("\nthe census — every field, crossing or named as lost")
# ---------------------------------------------------------------------------

# What `to_fetch_outcome` is expected to do with each CarListing field.
# `None` means the field deliberately does not cross, and the string beside
# it is why. This table is the point of the suite: a field that starts or
# stops crossing fails here until someone decides which it should be.
CROSSES = {
    "listing_id": "listing_id",
    "asking_price_toman": "asking_price_toman",
    "make": "make", "model": "model", "trim": "trim",
    "year_jalali": "year_jalali", "mileage_km": "mileage_km",
    "color": "color",
    "city": "province",                    # renamed, not dropped
    "province_source": "province_source",  # and how it was known, beside it
    "location_raw": "location_raw",        # to the snapshot, and no further
    "listed_at": "listed_at",              # the same: an audit, never published
    "source_prices": "source_prices",      # the same: the source's own fields
    "seller_raw": "seller_fingerprint",    # salted on the way out (D-privacy)
    "body_condition": "body_condition",
    "condition_source": "condition_source",
    "document_issue": "document_issue",
    "seller_type": "seller_type",
    "product_class": "product_class",
    "product_class_source": "product_class_source",
    "price_kind": "price_kind",
    "price_kind_source": "price_kind_source",
    "source_url": "source_url",
    "url": "source_url",            # the fallback when a source publishes none
    "price_status": "price_status",
    "mileage_status": "mileage_status",
    # Moved up from LOST_AND_NOT_YET_DECIDED, where gearbox was filed as
    # "no consumer reads it from a corpus yet". A consumer did:
    # `listing_from_record` has read all three since it was written, and no
    # FetchOutcome field could supply them. The declaration below was honest
    # about the intent and wrong about the fact, which is why the suite stayed
    # green over a boundary that was dropping values.
    "gearbox": "gearbox",
    "fuel": "fuel",
    "price_currency_raw": "price_currency_raw",
}

LOST_ON_PURPOSE = {
    "title": "seller-authored prose — the corpus contract forbids publishing it",
    "description": "the same, and the values derived from it cross instead",
    "image_urls": "addresses again; `image_phashes` is the derived form",
}

LOST_AND_NOT_YET_DECIDED = {
    "price_raw": "the price string as printed, before parsing (D20). Nothing "
                 "reads it from a corpus — checked, not assumed, which is "
                 "the distinction gearbox failed",
    "price_displayed_toman": "as price_raw: the cross-check input, where the "
                             "OUTCOME (price_status) is what crosses",
    "price_provenance": "which extraction path produced the price. No gate "
                        "reads it, so it stays here — unlike price_status, "
                        "which one does",
    "mileage_note": "the reason text behind mileage_status; the status "
                    "crosses, the prose explaining it does not",
}

declared = set(CROSSES) | set(LOST_ON_PURPOSE) | set(LOST_AND_NOT_YET_DECIDED)
actual = {f.name for f in fields(CarListing)}
check("every CarListing field is accounted for in this table",
      declared == actual,
      f"undeclared: {sorted(actual - declared)}  "
      f"stale: {sorted(declared - actual)}")

full = a_listing(seller_raw="نمایشگاه پارس")
out = full.to_fetch_outcome("bama", "test-salt")
for src, dst in CROSSES.items():
    want = getattr(full, src)
    got = getattr(out, dst, "<<missing>>")
    if src == "seller_raw":
        check("seller_raw crosses only as a salted fingerprint",
              got not in (None, "", want) and want not in str(got),
              "the raw value must not appear in a snapshot")
        continue
    if src == "listing_id":
        check("listing_id crosses with its source prefixed",
              got == f"bama:{want}", got)
        continue
    if src in ("source_url", "url"):
        # Two fields, one destination, and which one wins is the point: the
        # source's own canonical address when it publishes one, the address
        # actually requested when it does not. Neither is constructed.
        continue
    check(f"{src} crosses to FetchOutcome.{dst}", got == want,
          f"got {got!r}, wanted {want!r}")

canonical = full.to_fetch_outcome("bama", "test-salt")
check("with no canonical url published, the requested address is carried",
      canonical.source_url == full.url, str(canonical.source_url))
with_canon = a_listing(seller_raw="x",
                       source_url="https://bama.ir/car/detail-ki4vo2q1-pride-131-se-1398"
                       ).to_fetch_outcome("bama", "test-salt")
check("  and the source's own canonical url wins when there is one",
      with_canon.source_url.endswith("-pride-131-se-1398"),
      str(with_canon.source_url))
_canon_row = through_the_chain(
    a_listing(source_url="https://bama.ir/car/detail-ki4vo2q1-pride-131-se-1398"))[1]
check("  it reaches the published row as source_url",
      _canon_row.get("source_url", "").endswith("-pride-131-se-1398"),
      str(_canon_row.get("source_url")))
check("  and no bare `url` key is published, since nothing guarantees one",
      "url" not in _canon_row, str(sorted(_canon_row)))

outcome_fields = {f.name for f in fields(FetchOutcome)}
check("no FetchOutcome field is filled by nothing",
      outcome_fields - set(CROSSES.values())
      == {"status", "http_status", "image_phashes", "payload_sha"},
      str(sorted(outcome_fields - set(CROSSES.values()))))

# ---------------------------------------------------------------------------
print("\nREGRESSION — the shape the defect actually had")
# ---------------------------------------------------------------------------

# A FetchOutcome built the way it was built before this was fixed: the spine
# only. Promotion must still produce a row — the corpus is not broken by an
# adapter that records less — but it must produce an HONEST one.
old_shape = FetchOutcome(
    listing_id="bama:x1", status=next(iter(type(out.status))),
    asking_price_toman=850_000_000, make="پراید", model="131",
    year_jalali=1398, mileage_km=43_000)
old_snap = Snapshot("old", date(2026, 9, 8), [old_shape])
with tempfile.TemporaryDirectory() as d:
    old_rec = json.loads(
        write_snapshot(Path(d), old_snap).read_text(encoding="utf-8")
    )["outcomes"][0]
old_row, _ = promote_record(old_rec)

check("an outcome with no condition still promotes",
      old_row is not None)
check("  and every such row is unknown — the defect, reproduced",
      old_row.get("condition") == "unknown",
      "100% of a corpus promoted from that snapshot, which is a constant "
      "risk term and no ranking signal at all")
check("  sourced to nothing, so the corpus does not claim it was observed",
      old_row.get("condition_source") == "none")
check("  and it carries no seller type, rather than a private one",
      old_row.get("seller_type") is None and old_row.get("dealer_badge") is False)

_pre = {k: v for k, v in old_rec.items() if k != "province_source"}
_pre["province"] = "تهران"
check("a snapshot from before province_source existed publishes `stated`",
      (promote_record(_pre)[0] or {}).get("province_source") == "stated",
      str((promote_record(_pre)[0] or {}).get("province_source")))

check("today's snapshot of the same car does NOT produce that",
      row.get("condition") != "unknown",
      "if this ever fails, the boundary has regressed and every downstream "
      "risk number is a redaction artefact again")

# ---------------------------------------------------------------------------
print("\nthe parser's own two paths, end to end")
# ---------------------------------------------------------------------------

divar = parse_listing("d1", "https://divar.ir/v/d1", "پراید ۱۳۱",
                      "گلگیر تعویض شده، سند آزاد",
                      price_text="۸۵۰,۰۰۰,۰۰۰ تومان",
                      mileage_text="۴۳,۰۰۰ کیلومتر")
check("divar's prose parse fills a condition",
      divar.body_condition == "replaced_part", divar.body_condition)
check("  and labels it as prose, since divar publishes no spec row",
      divar.condition_source == "description", divar.condition_source)
d_row = through_the_chain(divar)[1]
check("  and it arrives in the corpus with that label intact",
      d_row.get("condition") == "replaced_part"
      and d_row.get("condition_source") == "description", str(d_row))

quiet = parse_listing("d2", "https://divar.ir/v/d2", "پراید", "خوش‌رنگ")
check("a listing that discloses nothing gets no source",
      quiet.body_condition == "unknown" and quiet.condition_source == "none",
      f"{quiet.body_condition} / {quiet.condition_source}")

# ---------------------------------------------------------------------------
print("\nthe run report — and the false positive it produced on run 6")
# ---------------------------------------------------------------------------
#
# A snapshot holds one record per FETCH. Pages that returned 200 and parsed to
# nothing still yield a FetchOutcome: a listing_id, a status, and no fields.
# The first version of `survival()` divided the parsed column by the number of
# LISTINGS and the snapshot column by the number of RECORDS, so on run 6 —
# 18 parsed, 21 records — every field read as though it had lost a sixth of
# its values. Seven fields were reported as SILENT LOSS and none had lost
# anything: each pair was n/18 against n/21 with the same n.
#
# Manufacturing a finding is the failure this project exists to refuse, so the
# shape that produced it is a fixture now.

from first_run import survival                                   # noqa: E402
from nurbala.tracking import FetchStatus                            # noqa: E402

_parsed = [a_listing(listing_id=f"p{i}") for i in range(18)]
_outcomes = [x.to_fetch_outcome("bama", "test-salt") for x in _parsed]
# The three that fetched 200 and parsed to nothing.
_outcomes += [FetchOutcome(listing_id=f"bama:dead{i}",
                           status=FetchStatus.UNKNOWN, http_status=200)
              for i in range(3)]

with tempfile.TemporaryDirectory() as _d:
    _p = write_snapshot(Path(_d), Snapshot("run6shape", date(2026, 9, 10),
                                           _outcomes))
    _report = "\n".join(survival(_parsed, _p))

check("18 parsed against 21 records reports NO loss",
      "SILENT LOSS" not in _report,
      "\n" + _report)
check("  and every column reads 100%, because nothing was lost",
      _report.count("100%") >= 8 * 3, "\n" + _report)
check("  the unparsed records are named rather than averaged in",
      "3 snapshot record(s) belong to fetches that parsed to nothing"
      in _report, "\n" + _report)
check("  and the header states one denominator",
      "18 parsed · 18 matched in the snapshot · 18 published" in _report,
      "\n" + _report)


def _row(report: str, label: str) -> list[str] | None:
    """The report's row for one field, split into its cells."""
    return next((ln.split() for ln in report.splitlines()
                 if ln.split()[:1] == [label]), None)


check("the report audits province, parsed as `city`, at all three stages",
      _row(_report, "province") == ["province", "100%", "100%", "100%", "0"],
      str(_row(_report, "province")))
check("  and the location line to the snapshot, where it stops by decision",
      _row(_report, "location_raw")
      == ["location_raw", "100%", "100%", "—", "0"],
      str(_row(_report, "location_raw")))
check("  and the time the source says a listing was created, to the snapshot and no further: an "
      "audit, never published (the owner's decision, 2026-10-30)",
      _row(_report, "listed_at") == ["listed_at", "100%", "100%", "—", "0"],
      str(_row(_report, "listed_at")))
check("  and the source's own price fields, to the snapshot and no further (the owner's choice, 2026-10-30)",
      _row(_report, "source_prices") == ["source_prices", "100%", "100%", "—", "0"],
      str(_row(_report, "source_prices")))

# Divar's shape: a seller the parse holds raw, which only its salted hash
# may leave. Bama's listings have none (`seller_raw=None`), so the fixture
# above cannot show the row doing anything.
_sellers = [a_listing(listing_id=f"s{i}", seller_raw="۰۹۱۲۳۴۵۶۷۸۹")
            for i in range(3)]
with tempfile.TemporaryDirectory() as _d:
    _p = write_snapshot(Path(_d), Snapshot(
        "seller", date(2026, 10, 11),
        [x.to_fetch_outcome("divar", "test-salt") for x in _sellers]))
    _sreport = "\n".join(survival(_sellers, _p))
check("  and a seller crosses as its fingerprint: raw at the parse, hashed "
      "after",
      _row(_sreport, "seller_fp") == ["seller_fp", "100%", "100%", "100%", "0"],
      str(_row(_sreport, "seller_fp")))

# The positive control, in the same shape: a real loss must still be caught
# with the unparsed records present, or the fix would have bought silence.
with tempfile.TemporaryDirectory() as _d:
    _p = write_snapshot(Path(_d), Snapshot("run6loss", date(2026, 9, 10),
                                           _outcomes))
    _raw = json.loads(_p.read_text(encoding="utf-8"))
    for _o in _raw["outcomes"]:
        _o["body_condition"] = None                # the D51 boundary, restored
    _p.write_text(json.dumps(_raw, ensure_ascii=False), encoding="utf-8")
    _lossy = "\n".join(survival(_parsed, _p))

check("a genuine loss is still caught with unparsed records present",
      "SILENT LOSS" in _lossy and "condition" in _lossy, "\n" + _lossy)
check("  and it is counted per listing, not as a difference of two rates",
      "18 of 18 parsed value(s) do not reach a published row" in _lossy,
      "\n" + _lossy)

# A parsed listing with no record at all is the strongest loss there is, and
# it used to disappear into the same average.
with tempfile.TemporaryDirectory() as _d:
    _p = write_snapshot(Path(_d), Snapshot("missing", date(2026, 9, 10),
                                           _outcomes[:15] + _outcomes[18:]))
    _gap = "\n".join(survival(_parsed, _p))
check("a parsed listing with no snapshot record is reported as such",
      "3 parsed listing(s) have NO snapshot record" in _gap, "\n" + _gap)

# ---------------------------------------------------------------------------
print("\nELIGIBILITY SURVIVES THE ARTIFACT — the property the corpus exists for")
# ---------------------------------------------------------------------------
#
# Every assertion above tracks a FIELD. This one tracks the DECISION the
# fields are for, and it is the one that was false for the life of the
# project: no row read back from a published corpus had ever been
# appraisal-eligible. `to_fetch_outcome` did not carry `price_status` or
# `mileage_status`, `corpus_reader` set both to None, and `eligibility` fails
# closed on None — correctly, and on a value a boundary had dropped rather
# than one the source withheld.
#
# Nothing failed. Run 3 and Run 5 produced their numbers by re-parsing rebuilt
# pages, so the artifact path was never the thing under test. A corpus that
# cannot admit a single row to W1 is not a corpus; it is a file.

from nurbala.ingest.quality import eligibility                       # noqa: E402

_src = a_listing(price_status="display_confirmed",
                 mileage_status="plausible")
_ok_parsed, _why_parsed = eligibility(_src)
check("the parsed listing is appraisal-eligible to begin with",
      _ok_parsed, str(_why_parsed))

_rec, _row, _back, _ = through_the_chain(_src)
check("  its price provenance reaches the snapshot",
      _rec.get("price_status") == "display_confirmed", str(_rec.get("price_status")))
check("  and the published row",
      _row.get("price_status") == "display_confirmed", str(_row.get("price_status")))
check("  its mileage provenance too",
      _row.get("mileage_status") == "plausible", str(_row.get("mileage_status")))

_ok_back, _why_back = eligibility(_back)
check("THE SAME ROW, READ BACK FROM THE CORPUS, IS STILL ELIGIBLE",
      _ok_back, str(_why_back))
check("  and the two verdicts agree, which is the whole property",
      _ok_parsed == _ok_back,
      "a corpus that refuses what the parse admitted cannot feed W1, and one "
      "that admits what the parse refused is worse")

# Negative controls. A chain that only ever says yes proves nothing: each
# status is removed from the snapshot on disk, which is exactly the shape the
# defect had, and the refusal must come back.
for _field, _phrase in (("price_status", "price provenance unknown"),
                        ("mileage_status", "mileage provenance unknown")):
    _o = _src.to_fetch_outcome("bama", "test-salt")
    with tempfile.TemporaryDirectory() as _d:
        _p = write_snapshot(Path(_d), Snapshot("neg", date(2026, 9, 8), [_o]))
        _raw = json.loads(_p.read_text(encoding="utf-8"))
        _raw["outcomes"][0][_field] = None          # the boundary, restored
        _p.write_text(json.dumps(_raw, ensure_ascii=False), encoding="utf-8")
        _r, _ = promote_record(json.loads(
            _p.read_text(encoding="utf-8"))["outcomes"][0])
    _b = listing_from_record(_r)
    _o2, _w2 = eligibility(_b)
    check(f"dropping {_field} at the boundary fails CLOSED",
          not _o2, f"still eligible without {_field}")
    check(f"  and says so by name, not by borrowing another reason",
          any(_phrase in w for w in _w2), str(_w2))

# ---------------------------------------------------------------------------
print("\nthe three that had nowhere to land")
# ---------------------------------------------------------------------------
#
# `corpus_reader.listing_from_record` read `gearbox`, `fuel` and
# `price_currency_raw` off a published row from the day it was written. No
# FetchOutcome field carried any of them, so the reads returned None on every
# row ever published — while the run report said all three were parsed at
# 100%. Found by `scripts/derive_projection.py` reading the consumers, then
# confirmed at 0 of 76 on a real snapshot.
#
# The reader looked correct and the writer looked complete. Only crossing the
# boundary shows it, which is what this suite is for.

_rec, _row, _back, _why = through_the_chain(a_listing())
for _f, _want in (("gearbox", "دنده‌ای"), ("fuel", "بنزینی"),
                  ("price_currency_raw", "IRR")):
    check(f"{_f} reaches the snapshot record",
          _rec.get(_f) == _want, f"got {_rec.get(_f)!r}")
    check(f"  and the published row", _row.get(_f) == _want,
          f"got {_row.get(_f)!r}")
    check(f"  and is read back by the consumer that asks for it",
          getattr(_back, _f, None) == _want, f"got {getattr(_back, _f, None)!r}")

check("gearbox is not a decoration — it crosses because it is a price term",
      _back.gearbox == "دنده‌ای", "manual vs automatic moves the asking price")

# ---------------------------------------------------------------------------
print("\nthe survival table cannot go partial again")
# ---------------------------------------------------------------------------
#
# `first_run.SURVIVAL` was hand-written and covered 13 fields while 22 were
# common to the two dataclasses. The nine unaudited ones included the three
# above, and the report still ended with "✓ every value the parse found
# reaches the published row" — honest about what it knew, silent about the
# rest, and quoted as coverage.
#
# A list maintained by hand beside two types that grow is a list that goes
# stale. This derives the expected set from the types themselves, so adding a
# field to both and forgetting the table is a failure here rather than a
# discovery on a corpus months later.

from first_run import SURVIVAL                                    # noqa: E402

# Declared, by name, with the reason. An exclusion is a decision; an omission
# is an accident, and the whole point is to tell them apart.
NOT_AUDITED: set[str] = set()
# Currently empty: every shared field is audited. Kept as an explicit name
# rather than deleted, so the next person to exclude one has to write the
# reason here instead of quietly dropping a row from the table.

_car = {f.name for f in fields(CarListing)}
_fo = {f.name for f in fields(FetchOutcome)}
_shared = _car & _fo
_audited = {attr for _, attr, _, _ in SURVIVAL}
_missing = _shared - _audited - NOT_AUDITED

check("every field shared by CarListing and FetchOutcome is audited",
      not _missing,
      f"unaudited: {sorted(_missing)} — add them to SURVIVAL or declare them "
      f"in NOT_AUDITED with a reason")
check("  and the table audits nothing that does not cross this boundary",
      not (_audited - _car - _fo), f"stray: {sorted(_audited - _car - _fo)}")
check(f"  ({len(_shared)} shared fields, {len(_audited)} rows in the table)",
      len(_audited) >= len(_shared) - len(NOT_AUDITED))

# A rename is a crossing the intersection of names cannot see: CarListing's
# `city` lands as FetchOutcome's `province`, its `seller_raw` as
# `seller_fingerprint`. CROSSES above says so field by field, so the table is
# held to CROSSES as well, by where each value lands. run14's own report
# (2026-10-11) printed `province_src` and no `province` at all.
_keys = {key for _, _, key, _ in SURVIVAL}
_lands = {v for v in CROSSES.values() if v}
_unkeyed = _lands - _keys - NOT_AUDITED
check("every field that crosses, renamed or not, is audited where it lands",
      not _unkeyed,
      f"unaudited: {sorted(_unkeyed)} — add them to SURVIVAL or declare them "
      f"in NOT_AUDITED with a reason")

check("nothing is reconstructed: a row with a price but no provenance is refused",
      not eligibility(listing_from_record({
          "listing_id": "x", "asking_price_toman": 700_000_000,
          "year_jalali": 1395, "mileage_km": 90_000, "model": "Pride",
          "product_class": "vehicle", "price_kind": "cash"}))[0],
      "inferring display_confirmed from the presence of a number would "
      "manufacture the provenance the gate exists to check")

# ---------------------------------------------------------------------------
print("\na listing read from a Divar category page crosses the same boundaries")
# ---------------------------------------------------------------------------
#
# divar_page.py builds its listings from a page's JSON-LD list and its cards,
# not from parse_listing alone, and sets fields that path never did: the
# condition from the page's own damage field, a price status from the
# agreement with the card, a province read from the city. Each must arrive in
# the published row as it was set, or be named lost; the page below is made to
# the shape of the real one (the owner's probe, 2026-10-26).
from nurbala.ingest.divar_page import parse_divar_page                # noqa: E402

_ld = [{"@type": "Car", "name": "پراید ۱۳۱ SE", "productionDate": "1395",
        "vehicleModelDate": "1395", "vehicleTransmission": "manual",
        "knownVehicleDamages": "half-paint", "color": "سفید",
        "mileageFromOdometer": {"value": "120000", "unitCode": "KMT"},
        "url": "https://divar.ir/v/pride/AbCd1234",
        "offers": {"price": "4500000000", "priceCurrency": "IRR"},
        "web_info": {"title": "پراید ۱۳۱ SE", "city_persian": "تهران",
                     "district_persian": "پونک"}}]
_card = ('<article class="kt-post-card"><a class="kt-post-card__action" '
         'href="/v/pride/AbCd1234"><h2 class="kt-post-card__title">پراید ۱۳۱ SE</h2>'
         '<div class="kt-post-card__description">۱۲۰٬۰۰۰ کیلومتر</div>'
         '<div class="kt-post-card__description">۴۵۰٬۰۰۰٬۰۰۰ تومان</div></a></article>')
_pg = ('<script type="application/ld+json">' + json.dumps(_ld, ensure_ascii=False)
       + "</script>" + _card)
_dl = parse_divar_page(_pg)[0]
_rec, _row, _back, _why = through_the_chain(_dl)
check("a divar page listing is promoted, not refused",
      _row is not None, str(_why))
check("  its condition, from the field, and where it came from, reach the row",
      _row and _row.get("condition") == "multi_paint"
      and _row.get("condition_source") == "field", str(_row))
check("  its price and how it was confirmed reach the row",
      _row and _row.get("price_status") == "display_confirmed"
      and _row.get("asking_price_toman") == 450_000_000
      and _row.get("price_currency_raw") == "IRR", str(_row))
check("  its odometer and its judgement, and its province and how it was known",
      _row and _row.get("mileage_km") == 120_000
      and _row.get("mileage_status") == "plausible"
      and _row.get("province") == "تهران" and _row.get("province_source") == "city",
      str(_row))
check("  the district line stops at the snapshot and is not in the published row",
      _rec.get("location_raw") == "تهران، پونک"
      and "location_raw" not in (_row or {}) and "پونک" not in json.dumps(_row, ensure_ascii=False))
check("  and what the row says is eligible, as the listing was",
      eligibility(_back)[0] is True and eligibility(_dl)[0] is True, str(eligibility(_back)))

print()
if FAILS:
    print(f"{len(FAILS)} FAILED:")
    for f in FAILS:
        print(f"  - {f}")
    raise SystemExit(1)
print("field survival: every declared field crosses every boundary")
