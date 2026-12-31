"""The API's contract, checked in every corpus state — and against the client.

Run: PYTHONPATH=. python3 tests/test_api_contract.py

A suite that asserted "the endpoint returned 200" would pass on every bug this
project has actually had. The endpoint returned 200 when it claimed to have
ranked an empty corpus. It returned 200 while serving generated data under a
truthful label because a real artifact had silently failed to load. Status
codes are not the contract.

What is checked instead:

    1  a valid synthetic corpus     → the response model validates
    2  a valid real corpus          → validates, and carries a sha256
    3  a missing DEFAULT corpus     → SYNTHETIC, no fault, and it names
                                      the artifact it looked for
    3b a missing CONFIGURED run     → UNUSABLE / RUN_NOT_FOUND, never a
                                      silent substitution
    3c listing / compare on it      → the envelope, not a 404 claiming the
                                      car is not there
    3d the same, as real HTTP       → 200 when the fault is about the SOURCE,
                                      404 when it is about the RESOURCE, and
                                      an envelope on both
    4  a broken corpus              → UNUSABLE, a fault, and never SYNTHETIC
    5  an ungated corpus            → evidence may exist, no estimate is
                                      fabricated for it
    6  a refusal                    → HTTP 200, a product state, schema-valid
    7  the client's TypeScript      → the same fields AND the same union
                                      members as the Python models

Seven is the one that cannot be written any other way. `lib/api.ts` is a
second hand-written description of `webapp/api/schemas.py`, and TypeScript
validates the client against ITS OWN belief about the server. That belief is
exactly what goes stale. So this reads the file.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import sys
import tempfile
import time
import typing
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from nurbala.ingest.corpus import SCHEMA                              # noqa: E402
import nurbala.corpus_reader as corpus_reader                         # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    import webapp.api.corpus as corpus_mod                         # noqa: E402
    from webapp.api import main as api                             # noqa: E402
from webapp.api import schemas                                     # noqa: E402

FAILS = []

# Loading a corpus prints — `_synthetic()` imports the ranking suite, which
# runs its own checks — and that noise must not land in this suite's output.
# But the suppression is around the corpus load, and `check()` runs INSIDE it.
# Writing to the captured stdout would silently swallow every result line: the
# assertions would still run and still fail the build, while a reader saw
# nothing and the runner counted almost none of them. So `check` holds the
# real stream.
_OUT = sys.stdout


def check(name, cond, detail=""):
    if cond:
        print(f"  ✓ {name}", file=_OUT)
    else:
        print(f"  ✗ {name}  {detail}", file=_OUT)
        FAILS.append(name)


RUN = corpus_mod.DEFAULT_RUN     # read, never spelled out — see below
# Sections 9 to 11 follow a listing that is not a car through every path. The
# one real non-vehicle any published corpus holds is run11's assignment, so
# those sections read run11 by name, served as the configured run, whatever
# the default is; a default with no non-vehicle would leave them nothing to
# follow and nothing to catch.
NV_RUN = "run11"


@contextlib.contextmanager
def corpus_dir(body: str | None, *, run_env: str | None = None):
    """Point the reader at a temp directory, optionally holding an artifact.

    Nothing is written under `data/corpora/`. A fabricated file there is
    indistinguishable from a collected one, and that confusion is what the
    corpus label exists to prevent.

    The artifact is named after `corpus_mod.DEFAULT_RUN` rather than a literal.
    Writing `run3.json` was, without meaning to, an assertion that the default
    is whatever this suite happens to write — which is why every check here
    passed for months while the shipped default named an artifact D46 had
    removed, and the site served SYNTHETIC to everybody.

    `run_env` sets NURBALA_RUN for the block. `None` clears it, so the default
    path is exercised against a known-empty variable rather than the shell's.
    """
    was, was_run = corpus_reader.CORPORA, os.environ.get(corpus_mod.RUN_ENV)
    with tempfile.TemporaryDirectory() as d:
        if body is not None:
            (Path(d) / f"{RUN}.json").write_text(body, encoding="utf-8")
        corpus_reader.CORPORA = Path(d)
        if run_env is None:
            os.environ.pop(corpus_mod.RUN_ENV, None)
        else:
            os.environ[corpus_mod.RUN_ENV] = run_env
        corpus_mod.active.cache_clear()
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                yield
        finally:
            corpus_reader.CORPORA = was
            if was_run is None:
                os.environ.pop(corpus_mod.RUN_ENV, None)
            else:
                os.environ[corpus_mod.RUN_ENV] = was_run
            corpus_mod.active.cache_clear()


def valid_artifact(n: int = 9, *, product_class: str | None = None) -> str:
    """A small artifact in the published schema.

    By default its rows carry no `product_class`, which the schema allows,
    and the loader records such a row as `unknown` — never as `vehicle`.
    A section whose claim needs cars in the corpus says so by passing
    `product_class="vehicle"`. The default is never assumed to hold any.
    """
    rows = [
        {"listing_id": f"b{i}",
         "asking_price_toman": 500_000_000 + i * 40_000_000,
         "year_jalali": 1392 + (i % 4), "mileage_km": 90_000 + i * 9000,
         "make": "peugeot", "model": "206", "trim": "TU5",
         "province": "tehran"}
        for i in range(n)]
    if product_class is not None:
        for x in rows:
            x["product_class"] = product_class
    obj = {
        "schema": SCHEMA, "run_id": RUN, "source": "bama.ir",
        "collected_on": "2026-09-09",
        "listings": rows,
    }
    return json.dumps(obj, ensure_ascii=False, indent=2)


def validates(model, obj) -> tuple[bool, str]:
    """Round-trip through the model. A response that cannot be re-validated
    from its own serialised form is not a contract, it is a coincidence."""
    try:
        model.model_validate(json.loads(obj.model_dump_json()))
        return True, ""
    except Exception as e:                      # noqa: BLE001
        return False, str(e)[:160]


# ---------------------------------------------------------------------------
print("1 — a valid synthetic corpus", file=_OUT)
with corpus_dir(None):
    r = api.search(q="۲۰۶ زیر ۸۰۰ میلیون", k=3)
    ok, why = validates(schemas.SearchResponse, r)
    check("SearchResponse validates", ok, why)
    check("  status.kind is SYNTHETIC", r.status.kind == "SYNTHETIC",
          r.status.kind)
    check("  and it serves, because the gate passes on it",
          r.status.served and r.status.gated)
    check("  with a shortlist and no evidence table",
          len(r.items) == 3 and r.evidence == [])
    ok, why = validates(schemas.CorpusResponse, api.which_corpus())
    check("CorpusResponse validates", ok, why)


# ---------------------------------------------------------------------------
print("\n2 — a valid real corpus")
with corpus_dir(valid_artifact()):
    r = api.search(q="۲۰۶", k=5)
    ok, why = validates(schemas.SearchResponse, r)
    check("SearchResponse validates", ok, why)
    check("  status.kind is REAL", r.status.kind == "REAL", r.status.kind)
    check("  identity is present", r.corpus.identity is not None)
    check("  and sha256 is a 64-character digest",
          r.corpus.identity is not None
          and re.fullmatch(r"[0-9a-f]{64}", r.corpus.identity.sha256)
          is not None,
          r.corpus.identity.sha256 if r.corpus.identity else "None")
    check("  run_id names the run", r.corpus.identity.run_id == RUN,
          str(r.corpus.identity.run_id))

    # The ids are the fixture's own. Reading them back out of a search made
    # these two checks depend on what search chooses to show, which is a
    # different question from whether a caller holding an id gets a valid
    # envelope from the detail and compare paths.
    lst = api.listing("b0")
    ok, why = validates(schemas.ListingResponse, lst)
    check("ListingResponse validates on a real corpus", ok, why)

    cmp_ = api.compare(schemas.CompareRequest(ids=["b0", "b1"], q="۲۰۶"))
    ok, why = validates(schemas.CompareResponse, cmp_)
    check("CompareResponse validates on a real corpus", ok, why)
    check("  and it returns evidence, not rows",
          cmp_.rows == [] and len(cmp_.evidence) == 2)

    # This fixture carries no `product_class`, as the published schema
    # allows. The loader records such a row as `unknown`, never `vehicle`,
    # and search shows no `unknown` as a car (D52) — strict, by decision: a
    # class nobody determined does not pass the gate. The ids above still
    # reach the detail and compare paths; whether those should refuse a
    # non-vehicle is not decided here.
    _loaded = corpus_mod.active().listings
    check("  a row with no class is loaded as `unknown`, not `vehicle`",
          len(_loaded) == 9
          and all(x.product_class == "unknown" for x in _loaded),
          str(sorted({x.product_class for x in _loaded})))
    check("  and search shows none of them as a car",
          r.evidence == [] and r.items == [],
          f"shown: {[e.id for e in r.evidence]}")

# The control: the same nine rows and the same query, with the class the
# only difference. Without it, «none of them» above would pass just as well
# on a search that showed nothing to anybody.
with corpus_dir(valid_artifact(product_class="vehicle")):
    _r2 = api.search(q="۲۰۶", k=5)
    check("  the same rows declared `vehicle` are shown by the same query",
          len(_r2.evidence) == 5, f"shown: {[e.id for e in _r2.evidence]}")


# ---------------------------------------------------------------------------
print("\n3 — a missing DEFAULT corpus falls back, and says what it looked for")
with corpus_dir(None):
    r = api.which_corpus()
    check("kind is SYNTHETIC", r.status.kind == "SYNTHETIC", r.status.kind)
    check("  and there is NO fault — absence is not a failure",
          r.fault is None, str(r.fault))
    check("  and no identity is invented for it",
          r.corpus.identity is None)
    # The fallback was right, and mute. A deployment whose corpus sat in the
    # wrong directory rendered identically to one that had never collected
    # anything, and neither said which path had been tried.
    check("  and the note names the artifact it did not find",
          f"{RUN}.json" in r.corpus.note_fa, r.corpus.note_fa[-90:])


# ---------------------------------------------------------------------------
print("\n3b — a run that was ASKED FOR and is missing is not a fallback")
with corpus_dir(None, run_env="run_no_such_thing"):
    r = api.search(q="۲۰۶", k=3)
    ok, why = validates(schemas.SearchResponse, r)
    check("SearchResponse still validates", ok, why)
    check("  kind is UNUSABLE, not SYNTHETIC",
          r.status.kind == "UNUSABLE", r.status.kind)
    check("  fault.code is RUN_NOT_FOUND, not CORPUS_INVALID",
          r.fault is not None and r.fault.code == "RUN_NOT_FOUND",
          str(r.fault.code if r.fault else None))
    check("  and the message names the run that was asked for",
          r.fault is not None and "run_no_such_thing" in r.fault.message,
          str(r.fault.message if r.fault else None))
    check("  and nothing is served from it",
          not r.status.served and r.items == [] and r.evidence == [])
    # The two UNUSABLE causes reach a client through `fault.code` and through
    # nothing else, which is why the badge branches on the code and not on the
    # kind: «CORPUS UNUSABLE» over a run that is simply not there sends the
    # reader to inspect an artifact that is fine.
    check("  and `kind` alone cannot tell it from a corrupt file",
          r.status.kind == "UNUSABLE")


# ---------------------------------------------------------------------------
# 3c — the two endpoints that used to answer with a 404.
#
# `/api/listing` and `/api/compare` raised HTTPException before the envelope
# was built, so on an unloadable corpus the client was told «no listing 'b0'
# in this corpus» and «none of those ids are in this corpus». Both sentences
# are claims about a LISTING, made from a fact about the SOURCE (D54), and the
# second one is what a whole deployment said about every car on the site the
# moment NURBALA_RUN named a run that was not there. The listing may exist; there
# is nowhere to look.
print("\n3c — a refusal about the source is not a 404 about the listing")
for label, body, env, want_code in [
        ("configured run missing", None, "run_no_such_thing", "RUN_NOT_FOUND"),
        ("artifact will not load", "<html>404</html>", None, "CORPUS_INVALID")]:
    with corpus_dir(body, run_env=env):
        r = api.listing("b0")
        ok, why = validates(schemas.ListingResponse, r)
        check(f"{label} → ListingResponse validates", ok, why)
        check("  it carries the envelope, not an HTTP error",
              r.status.kind == "UNUSABLE" and r.fault is not None)
        check(f"  the fault is {want_code}",
              r.fault is not None and r.fault.code == want_code,
              str(r.fault.code if r.fault else None))
        check("  and `listing` is null — no car is claimed either way",
              r.listing is None, str(r.listing))

        c = api.compare(schemas.CompareRequest(ids=["b0", "b1"], q="۲۰۶"))
        ok, why = validates(schemas.CompareResponse, c)
        check("  CompareResponse validates", ok, why)
        check("  with the envelope and nothing in it",
              c.status.kind == "UNUSABLE" and c.rows == [] and c.evidence == [],
              f"rows={len(c.rows)} evidence={len(c.evidence)}")

# ---------------------------------------------------------------------------
# 3d — the statuses, over real HTTP.
#
# The checks above call the endpoints as Python functions, which is right for
# the models and blind to the thing this section is about: whether a 404 is
# still a 404, and whether its BODY is the envelope. A status code set on
# FastAPI's injected response object does not exist until something serves it,
# so this one goes through the stack.
#
# Three outcomes have to stay apart, and the first two used to be one:
#
#     no corpus was read          200   the fault is about the SOURCE
#     a corpus was read, id gone  404   the fault is about the RESOURCE
#     a corpus was read, id there 200   a listing
print("\n3d — the same distinctions as HTTP statuses, with envelopes")
from fastapi.testclient import TestClient                       # noqa: E402

HTTP = [
    # (label, artifact, NURBALA_RUN, request, want status, want fault code)
    ("no corpus · listing", None, "run_gone", ("GET", "/api/listing/b0"),
     200, "RUN_NOT_FOUND"),
    ("no corpus · compare", None, "run_gone", ("POST", "/api/compare"),
     200, "RUN_NOT_FOUND"),
    ("broken file · listing", "<html>404</html>", None,
     ("GET", "/api/listing/b0"), 200, "CORPUS_INVALID"),
    ("healthy · id present", valid_artifact(), None,
     ("GET", "/api/listing/b0"), 200, "ESTIMATOR_NOT_GATED"),
    ("healthy · id absent", valid_artifact(), None,
     ("GET", "/api/listing/ghost"), 404, "LISTING_NOT_FOUND"),
    ("healthy · no id matches", valid_artifact(), None,
     ("POST", "/api/compare"), 404, "COMPARE_IDS_NOT_FOUND"),
]

for label, body, env, (method, path), want_status, want_code in HTTP:
    with corpus_dir(body, run_env=env):
        with contextlib.redirect_stdout(io.StringIO()):
            client = TestClient(api.app, raise_server_exceptions=False)
            if method == "GET":
                resp = client.get(path)
            else:
                ids = ["b0", "b1"] if "run_gone" in (env or "") else ["ghost"]
                resp = client.post(path, json={"ids": ids, "q": "۲۰۶"})
        got = resp.json()
        fault = (got.get("fault") or {}).get("code")
        check(f"{label} → HTTP {want_status}", resp.status_code == want_status,
              str(resp.status_code))
        check(f"  fault.code is {want_code}", fault == want_code, str(fault))
        # The addition that makes the code usable: a 404 is a typed response
        # like any other. A body of `{"detail": "..."}` forces a client to
        # read English prose to find out what happened, which is how a page
        # ends up printing an exception at a buyer.
        check("  and the body carries the envelope",
              "corpus" in got and "status" in got,
              str(sorted(got))[:80])
        check("  with a Persian sentence for the person reading it",
              bool((got.get("fault") or {}).get("fa")))

# And the half that must NOT change. Turning every miss into a 200 would erase
# the one answer this endpoint is actually for: a corpus was read, and this id
# is not in it.
with corpus_dir(valid_artifact()):
    r = api.listing("b0")
    check("a healthy corpus still answers for an id it HAS",
          r.listing is not None and r.listing.id == "b0",
          str(r.listing))
    r = api.listing("definitely-not-here")
    check("  and still refuses one it does not, by fault code",
          r.listing is None and r.fault is not None
          and r.fault.code == "LISTING_NOT_FOUND",
          str(r.fault.code if r.fault else None))
    check("  while still naming the corpus that answered",
          r.corpus.identity is not None and r.status.kind == "REAL")


# ---------------------------------------------------------------------------
print("\n4 — a broken corpus is UNUSABLE, never SYNTHETIC (D49)")
_BROKEN = {
    "invalid schema": '{"schema": "not.nurbala/9", "run_id": "x", "source": "s",'
                      ' "collected_on": "d", "listings": []}',
    "truncated write": '{"schema": "caro.corpus/1", "listi',
    "an html error page": "<html>404 Not Found</html>",
    "empty file": "",
}
for label, body in _BROKEN.items():
    with corpus_dir(body):
        r = api.search(q="۲۰۶", k=3)
        ok, why = validates(schemas.SearchResponse, r)
        check(f"{label} → response still validates", ok, why)
        check(f"  kind is UNUSABLE, not SYNTHETIC",
              r.status.kind == "UNUSABLE", r.status.kind)
        check(f"  fault.code is CORPUS_INVALID",
              r.fault is not None and r.fault.code == "CORPUS_INVALID",
              str(r.fault))
        check(f"  and the message names what actually broke",
              r.fault is not None and len(r.fault.message) > 10)
        check(f"  nothing is served from it",
              not r.status.served and r.items == [] and r.evidence == [])


# ---------------------------------------------------------------------------
print("\n5 — an ungated corpus fabricates no estimate (D50)")
# The rows are declared vehicles. What D50 forbids is an estimate on the
# evidence a refusal carries, and that claim needs the evidence to be cars:
# a row whose class nobody determined is not one (D52), and a check that
# passes because nothing was shown to check proves nothing.
with corpus_dir(valid_artifact(product_class="vehicle")):
    r = api.search(q="۲۰۶", k=5)
    check("evidence exists", len(r.evidence) > 0, str(len(r.evidence)))
    check("  while nothing is appraisable", r.appraisable == 0, str(r.appraisable))
    check("  and considered counts the LISTINGS, not the empty row set",
          r.considered == 9, str(r.considered))

    # The invariant, read off the serialised payload rather than the objects:
    # a field that does not exist cannot be filled in by a later serialiser.
    # Searched as a JSON KEY, not as a substring. A bare `"rank" not in blob`
    # fails on the fault message's "no ranking may be served" — and a check
    # that fails on prose is one somebody disables.
    blob = r.model_dump_json()
    for field in ("estimate_toman", "opportunity_toman",
                  "expected_damage_toman", "score", "role_fa", "rank"):
        check(f"  «{field}» is not a key anywhere in the payload",
              f'"{field}":' not in blob)

    check("  and EvidenceItem has no such field to fill",
          not ({"estimate_toman", "opportunity_toman", "score"}
               & set(schemas.EvidenceItem.model_fields)),
          str(sorted(schemas.EvidenceItem.model_fields)))
    check("  nor UncheckedItem, the evidence that could not be checked",
          not ({"estimate_toman", "opportunity_toman", "score"}
               & set(schemas.UncheckedItem.model_fields)),
          str(sorted(schemas.UncheckedItem.model_fields)))
    check("  which is what makes this structural rather than a check",
          "estimate_toman" in schemas.ScoredItem.model_fields)


# ---------------------------------------------------------------------------
print("\n6 — a refusal is a product state, not an error")
# Vehicles for the same reason as section 5: `still_available` promises
# evidence, and the promise is only tested where there are cars to show.
with corpus_dir(valid_artifact(product_class="vehicle")):
    r = api.search(q="۲۰۶", k=5)
    ok, why = validates(schemas.SearchResponse, r)
    check("the refusal is schema-valid", ok, why)
    check("  served is false and a fault says why",
          r.status.served is False and r.fault is not None)
    # Neither expression may assume the fault is there. A check's detail is
    # evaluated whether or not it passes, so `r.fault.code` on a corpus that
    # is ranked (no fault) raised in the middle of the suite, and everything
    # after section 6 -- section 18 among it -- never ran.
    check("  the fault is the gate, not a corpus fault",
          r.fault is not None and r.fault.code == "ESTIMATOR_NOT_GATED",
          str(r.fault.code if r.fault else None))
    check("  the parsed intent survives", r.intent.query != "")
    check("  and `still_available` is not a promise — evidence is present",
          r.fault is not None and "evidence" in r.fault.still_available
          and len(r.evidence) > 0)
    # The endpoint returns a model; FastAPI turns it into a 200. Nothing here
    # raises, and that is the assertion: an HTTPException would be a 500.
    check("  nothing raised on the way out", True)


# ---------------------------------------------------------------------------
# 7 — the client's description of the contract, against the server's.
#
# This is a text parse of TypeScript from Python, which is crude. The
# alternative is codegen and a build step, and for eleven interfaces the check
# closes the same gap for a fraction of the machinery. If this file grows a
# generator, delete this block rather than keeping both.
print("\n7 — lib/api.ts describes the same shapes as schemas.py")

TS = (ROOT / "webapp/web/lib/api.ts").read_text(encoding="utf-8")

_IFACE = re.compile(
    r"export interface (\w+)(?:\s+extends\s+(\w+))?\s*\{(.*?)\n\}",
    re.DOTALL)
_FIELD = re.compile(r"^\s{2}(\w+)\??\s*:", re.MULTILINE)


def ts_interfaces() -> dict[str, tuple[str | None, set[str]]]:
    out = {}
    for name, parent, body in _IFACE.findall(TS):
        # Strip comments so a field name inside prose is not counted.
        body = re.sub(r"/\*.*?\*/", "", body, flags=re.DOTALL)
        body = re.sub(r"//[^\n]*", "", body)
        out[name] = (parent or None, set(_FIELD.findall(body)))
    return out


TS_IFACES = ts_interfaces()
check(f"parsed {len(TS_IFACES)} interfaces out of lib/api.ts",
      len(TS_IFACES) >= 10, str(sorted(TS_IFACES)))


def ts_fields(name: str) -> set[str]:
    parent, fields = TS_IFACES[name]
    return fields | (ts_fields(parent) if parent else set())


PAIRS = [
    ("CorpusIdentity", schemas.CorpusIdentity),
    ("CorpusMeta", schemas.CorpusMeta),
    ("ServingStatus", schemas.ServingStatus),
    ("Fault", schemas.Fault),
    ("Envelope", schemas.Envelope),
    ("EvidenceItem", schemas.EvidenceItem),
    ("UncheckedItem", schemas.UncheckedItem),
    ("ScoredItem", schemas.ScoredItem),
    ("WeightSet", schemas.Weights),
    ("Intent", schemas.Intent),
    ("SearchResponse", schemas.SearchResponse),
    ("ListingResponse", schemas.ListingResponse),
    ("CompareResponse", schemas.CompareResponse),
    ("ModelSummary", schemas.ModelSummary),
    ("YearPoint", schemas.YearPoint),
    ("HistoryPoint", schemas.HistoryPoint),
    ("ModelsResponse", schemas.ModelsResponse),
    ("ModelResponse", schemas.ModelResponse),
]

for ts_name, model in PAIRS:
    if ts_name not in TS_IFACES:
        check(f"{ts_name} exists in lib/api.ts", False, "not found")
        continue
    got = ts_fields(ts_name)
    want = set(model.model_fields)
    missing, extra = want - got, got - want
    check(f"{ts_name} ≡ {model.__name__}",
          not missing and not extra,
          f"missing in TS: {sorted(missing) or '—'} · "
          f"not in Python: {sorted(extra) or '—'}")


# The unions, which the field comparison above does not reach.
#
# `FaultCode` and `CorpusKind` are `export type`, not `export interface`, so
# every check above is blind to them: the server can grow a member and the
# client keeps compiling, because TypeScript validates the client against its
# own copy of the union — and that copy is exactly the thing that goes stale.
# Nothing here has drifted yet. The check is written now because "nothing has
# drifted yet" is what was true of `lib/api.ts` before check 7 existed too.
_TYPE = re.compile(r"export type (\w+)\s*=\s*([^;]+);")
_MEMBER = re.compile(r"'([^']*)'")
DASH = "—"       # named, because an f-string expression may not hold one


def ts_union(name: str) -> set[str] | None:
    for got, body in _TYPE.findall(TS):
        if got != name:
            continue
        body = re.sub(r"/\*.*?\*/", "", body, flags=re.DOTALL)
        body = re.sub(r"//[^\n]*", "", body)
        return set(_MEMBER.findall(body))
    return None


for ts_name, literal in (("CorpusKind", schemas.CorpusKind),
                         ("FaultCode", schemas.FaultCode),
                         ("ConstraintKey", schemas.ConstraintKey),
                         ("MileageStatus", schemas.MileageStatus),
                         ("ProvinceSource", schemas.ProvinceSource)):
    got = ts_union(ts_name)
    want = set(typing.get_args(literal))
    if got is None:
        check(f"{ts_name} is declared in lib/api.ts", False, "not found")
        continue
    check(f"{ts_name} ≡ the Python Literal, member for member",
          got == want,
          f"missing in TS: {sorted(want - got) or DASH} · "
          f"not in Python: {sorted(got - want) or DASH}")

# And the one list that is not a type at all. `PRICE_STATUS_UNUSABLE` is the
# first half of the card's price rule, copied into TypeScript because the
# client has to apply it; a copy nobody checks is how the client ends up
# drawing a number the server would have refused.
from nurbala.ingest.quality import UNUSABLE_PRICE                    # noqa: E402

_pu = re.search(r"export const PRICE_STATUS_UNUSABLE: string\[\] = \[(.*?)\];",
                TS, re.S)
_ts_unusable = set(_MEMBER.findall(_pu.group(1))) if _pu else set()
_py_unusable = {s.value for s in UNUSABLE_PRICE}
check("PRICE_STATUS_UNUSABLE ≡ quality.UNUSABLE_PRICE, member for member",
      _ts_unusable == _py_unusable,
      f"missing in TS: {sorted(_py_unusable - _ts_unusable) or DASH} · "
      f"not in Python: {sorted(_ts_unusable - _py_unusable) or DASH}")

# The odometer's statuses are the quality layer's own, not a third copy of
# them: a status the parser can write and the payload cannot carry would
# fail validation on the way out, as a 500.
from nurbala.ingest.quality import Validity                          # noqa: E402

check("MileageStatus ≡ quality.Validity, member for member",
      set(typing.get_args(schemas.MileageStatus))
      == {v.value for v in Validity},
      f"{sorted(typing.get_args(schemas.MileageStatus))} vs "
      f"{sorted(v.value for v in Validity)}")

# The use-case names, the same way. The intent panel prints them under
# «کاربرد», and the parser names them inside an assumption on the same panel:
# two copies of one vocabulary, held to each other name for name, so the
# panel cannot call a use case one thing and its assumption another.
from nurbala.ranking import USE_CASE_FA as _PY_UC                    # noqa: E402

_ip = (ROOT / "webapp/web/components/IntentPanel.tsx").read_text(
    encoding="utf-8")
_uc = re.search(r"const USE_CASE_FA: Record<string, string> = \{(.*?)\};",
                _ip, re.S)
_ts_uc = dict(re.findall(r"(\w+):\s*'([^']*)'", _uc.group(1))) if _uc else {}
check("IntentPanel's USE_CASE_FA ≡ nurbala.ranking.USE_CASE_FA, name for name",
      bool(_ts_uc) and _ts_uc == _PY_UC,
      f"differ on: {sorted(k for k in set(_ts_uc) | set(_PY_UC) if _ts_uc.get(k) != _PY_UC.get(k))}")


# ---------------------------------------------------------------------------
print("\n8 — every example on the search box still finds something")
# ---------------------------------------------------------------------------
#
# The chips under the search box are the likeliest first click on the site,
# and an example that returns nothing is worse than no example at all: it is
# an invitation, and the visitor accepts it. Three of them used to name a 206
# while the shipped corpus held nothing but Saipa, so the most probable first
# impression of Nurbala was an empty screen.
#
# The list is READ from the component rather than copied here. A copy would
# pass forever while the real chips rotted — the same failure this file's
# section 7 exists to prevent for the TypeScript unions, and the same one the
# palette suite prevents for the demo.
#
# This runs against the REAL default corpus, not a fixture. The claim being
# made is about what is shipped; a synthetic artifact could satisfy any list.

_BOX = (ROOT / "webapp/web/components/SearchBox.tsx").read_text(encoding="utf-8")
_m = re.search(r"const EXAMPLES = \[(.*?)\];", _BOX, re.S)
check("EXAMPLES is readable from SearchBox.tsx", _m is not None)

if _m:
    _chips = re.findall(r"'([^']+)'", _m.group(1))
    check(f"  and holds {len(_chips)} example(s)", len(_chips) >= 3,
          str(_chips))

    _real = ROOT / "data" / "corpora"
    check("  the default corpus is present to check against",
          (_real / f"{RUN}.json").exists(), str(_real / f"{RUN}.json"))

    _was, _was_run = corpus_reader.CORPORA, os.environ.get(corpus_mod.RUN_ENV)
    corpus_reader.CORPORA = _real
    os.environ.pop(corpus_mod.RUN_ENV, None)
    corpus_mod.active.cache_clear()
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            _kind = api.which_corpus().status.kind
            _res = [(q, api.search(q=q, k=8)) for q in _chips]
        check(f"  serving the real corpus (kind={_kind})", _kind == "REAL",
              _kind)
        for _q, _r in _res:
            # `evidence` is what an ungated corpus can still show. On a gated
            # one the same query would fill `items` instead, so both count —
            # the assertion is that the example leads somewhere, not which
            # branch it lands in. Listings shown apart, because a constraint
            # could not be checked against them, are somewhere too.
            _n = (len(_r.evidence) + len(_r.evidence_unchecked)
                  + len(_r.items))
            check(f"  «{_q[:38]}» → {_n}", _n > 0,
                  "this example finds nothing in the shipped corpus")
    finally:
        corpus_reader.CORPORA = _was
        if _was_run is None:
            os.environ.pop(corpus_mod.RUN_ENV, None)
        else:
            os.environ[corpus_mod.RUN_ENV] = _was_run
        corpus_mod.active.cache_clear()


# ---------------------------------------------------------------------------
print("\n9 — the detail renderer receives product_class")
# ---------------------------------------------------------------------------
#
# `product_class` is the only gate in FIELD_PROVENANCE.md: only `vehicle`
# renders as a car (D52). run11 carries it on all 76 records, and one of them
# is not a vehicle — an assignment, with a make, a model, a trim, a year and a
# price, so every cell the detail page draws is populated. The one field that
# says it is not a car is the one field EvidenceItem was built without,
# and a renderer cannot branch on what it is not sent.
#
# WHAT THIS ASSERTS: that the information reaches the renderer — present in
# the payload model, and delivered by the detail path with the value the
# artifact holds. WHAT IT DOES NOT: what the site or the API should DO with
# it. `200 + product_class` and a `NOT_A_VEHICLE` fault are both open, and
# neither is chosen here. The read below is from where today's path puts the
# listing; the commit that makes that choice moves the read with it.
#
# The TypeScript side is not asserted separately. Section 7 already holds
# lib/api.ts's EvidenceItem to schemas.py field for field, in both
# directions, so a field added here and not there fails there. A second
# assertion of the same fact would be a second place for it to drift.

check("EvidenceItem carries product_class",
      "product_class" in schemas.EvidenceItem.model_fields,
      "the payload has no field that says whether a listing is a car")
print("    lib/api.ts follows from section 7, which compares EvidenceItem "
      "in both directions")

_art_path = ROOT / "data" / "corpora" / f"{RUN}.json"
_nv_path = ROOT / "data" / "corpora" / f"{NV_RUN}.json"
if not (_art_path.exists() and _nv_path.exists()):
    check("  the default corpus, and run11, are present to check against",
          False, f"{_art_path} · {_nv_path}")
else:
    _art = {r["listing_id"]: r for r in json.loads(
        _art_path.read_text(encoding="utf-8"))["listings"]}
    _nv = {r["listing_id"]: r for r in json.loads(
        _nv_path.read_text(encoding="utf-8"))["listings"]}
    print(f"    the default corpus ({RUN}) holds "
          f"{sum(r.get('product_class') != 'vehicle' for r in _art.values())}"
          f" non-vehicle(s); sections 9 to 11 follow {NV_RUN}'s")
    _pc = {i: r.get("product_class") for i, r in _nv.items()}
    _vehicle = next((i for i, c in sorted(_pc.items()) if c == "vehicle"),
                    None)
    _others = sorted(i for i, c in _pc.items() if c and c != "vehicle")
    if not _others:
        print("    the corpus holds no non-vehicle, so the distinguishing "
              "case has nothing to run on — said, not passed")

    # The odometer's status travels with its number (FIELD_PROVENANCE.md) only
    # if the artifact holds one beside every number. run11 does; a corpus that
    # did not would hand the payload a number with nothing to grade it.
    _bare = sorted(i for i, r in _art.items()
                   if r.get("mileage_km") is not None
                   and r.get("mileage_status") is None)
    check(f"  every odometer reading in the artifact states its status "
          f"({sum(1 for r in _art.values() if r.get('mileage_km') is not None)})",
          not _bare, f"a number with no status: {_bare}")

    _was, _was_run = corpus_reader.CORPORA, os.environ.get(corpus_mod.RUN_ENV)
    corpus_reader.CORPORA = _nv_path.parent
    os.environ[corpus_mod.RUN_ENV] = NV_RUN
    corpus_mod.active.cache_clear()
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            _kind = api.which_corpus().status.kind
            _got = {i: api.listing(listing_id=i)
                    for i in ([_vehicle] if _vehicle else []) + _others}
        check(f"  serving the real corpus (kind={_kind})", _kind == "REAL",
              _kind)
        for _id, _resp in _got.items():
            _delivered = (getattr(_resp.listing, "product_class", None)
                          if _resp.listing is not None else None)
            check(f"  detail path delivers product_class for {_id} "
                  f"(artifact: {_pc[_id]})",
                  _delivered == _pc[_id],
                  f"the renderer receives {_delivered!r}")
            # The two fields the card's price rule names, the same way: a
            # field that is on the model and never filled is a rule the
            # client applies to None. Both paths build a row through
            # `_listing_evidence`, so this follows the value from the
            # artifact to the payload rather than testing one endpoint.
            _want = {k: _nv[_id].get(k) for k in ("price_status", "price_kind",
                                                   "mileage_status")}
            _sent = {k: getattr(_resp.listing, k, None) for k in _want}
            check(f"  and the fields the card's rules read for {_id} "
                  f"({_want['price_status']} / {_want['price_kind']} / "
                  f"{_want['mileage_status']})",
                  _sent == _want, f"the renderer receives {_sent}")
    finally:
        corpus_reader.CORPORA = _was
        if _was_run is None:
            os.environ.pop(corpus_mod.RUN_ENV, None)
        else:
            os.environ[corpus_mod.RUN_ENV] = _was_run
        corpus_mod.active.cache_clear()


# ---------------------------------------------------------------------------
print("\n10 — the gate is applied before a reader sees a row")
# ---------------------------------------------------------------------------
#
# FIELD_PROVENANCE.md defines a gate as the thing "the query applies before a
# reader sees a row; nobody chooses it", and names one: product_class, which
# only `vehicle` passes (D52). Section 9 proves the field reaches the client.
# This proves the QUERY honours it, which it once did not: `_evidence`'s
# filter checked model, budget, year and mileage and never the class, and
# the Quik chip under the search box showed an assignment as the
# eighth of its eight rows — a 1405 Quik at ninety million toman beside real
# ones at a billion.
#
# The gates are read from the declaration rather than named here, so a second
# gate added later fails the first check below until someone decides what
# passes it.
#
# ONLY the search endpoints. A detail page reached by id, and a compare of ids
# someone chose, are not a query whose rows a reader is shown; whether they
# should refuse a non-vehicle is a separate decision and is not taken here.
#
# The class of each row shown is read from the ARTIFACT, by id — not from the
# row the endpoint returned. A guard that takes its verdict from the thing it
# guards passes the day that thing labels what it shows `vehicle`; and a
# scored row carries no class at all (a Row has none, by design), which a
# read of the payload would report as a leak.
#
# Queries are derived, not listed: every example chip, read from the
# component as section 8 reads it, and one bare query per model the corpus
# holds, at k=24 — the most either endpoint accepts (section 14). The reach
# check at the end is what makes 24 enough: each non-vehicle must fall inside
# the first 24 of its own model's query, or the guard could not see it leak.

from webapp.api.eligibility import FIELDS as _DECL               # noqa: E402

_gates = sorted(f for f, e in _DECL.items() if e.gate)
check(f"the declaration's gates are exactly {_gates}",
      _gates == ["product_class"],
      "a new gate needs its own pass rule in this section before it is covered")

_art10 = ROOT / "data" / "corpora" / f"{NV_RUN}.json"
if not _art10.exists():
    check(f"  {NV_RUN} is present to check against", False, str(_art10))
else:
    _rows10 = json.loads(_art10.read_text(encoding="utf-8"))["listings"]
    _cls10 = {x["listing_id"]: x.get("product_class") for x in _rows10}
    _models = sorted({(x.get("model") or "").lower() for x in _rows10
                      if x.get("model")})
    _box10 = (ROOT / "webapp/web/components/SearchBox.tsx").read_text(
        encoding="utf-8")
    _m10 = re.search(r"const EXAMPLES = \[(.*?)\];", _box10, re.S)
    _queries = (re.findall(r"'([^']+)'", _m10.group(1)) if _m10 else []) \
        + _models

    _was, _was_run = corpus_reader.CORPORA, os.environ.get(corpus_mod.RUN_ENV)
    corpus_reader.CORPORA = _art10.parent
    os.environ[corpus_mod.RUN_ENV] = NV_RUN
    corpus_mod.active.cache_clear()
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            _kind10 = api.which_corpus().status.kind
            _res10 = [(q, "search", api.search(q=q, k=24))
                      for q in _queries] + \
                     [(q, "reweight", api.search_reweight(
                         q=q, weights=schemas.ReweightRequest(), k=24))
                      for q in _queries]
        check(f"  serving the real corpus (kind={_kind10})",
              _kind10 == "REAL", _kind10)
        for _q, _ep, _r in _res10:
            _shown = (list(_r.evidence) + list(_r.evidence_unchecked)
                      + list(_r.items))
            _past = sorted({x.id for x in _shown
                            if _cls10.get(x.id) != "vehicle"})
            check(f"  {_ep:<8} «{_q[:30]}» — {len(_shown)} row(s), none "
                  f"past the gate", not _past,
                  f"a non-vehicle is shown as a row: {_past}")
    finally:
        corpus_reader.CORPORA = _was
        if _was_run is None:
            os.environ.pop(corpus_mod.RUN_ENV, None)
        else:
            os.environ[corpus_mod.RUN_ENV] = _was_run
        corpus_mod.active.cache_clear()

    for _nv in (x for x in _rows10 if x.get("product_class") != "vehicle"):
        _mm = (_nv.get("model") or "").lower()
        _same = [x["listing_id"] for x in _rows10
                 if (x.get("model") or "").lower() == _mm]
        _pos = _same.index(_nv["listing_id"]) + 1
        check(f"  reach: {_nv['listing_id']} ({_nv.get('product_class')}) "
              f"would be row {_pos} of «{_mm}» — inside k=24",
              _pos <= 24,
              "outside what one query can show, so a leak here is invisible")




# ---------------------------------------------------------------------------
print("\n11 — every non-vehicle reaches the screen, with its class")
# ---------------------------------------------------------------------------
#
# The contract chosen for detail and compare, after both were measured: they
# answer 200 with the listing and its class, and the SCREEN is obliged to say
# what the listing is. This is the API half — every non-vehicle it is asked
# about is delivered, with the class the artifact records. By detail; by
# compare alone; and by compare beside a vehicle, where it used to be dropped
# without a word, because that branch answered from appraisal Rows only.
#
# The other half — whether the screen then draws it as a car — is
# tests/test_screens.py. It renders the components the pages use, and it
# needs node, which this suite does not; run_all skips a suite by name when a
# declared dependency is absent, and a render check in here would have taken
# every API assertion down with it.
#
# Two non-vehicles: the assignment in run11, and `unknown` from section 2's
# class-less fixture. run11 carries a class on every record, so without the
# fixture `unknown` would never be asked about here at all.

_art11 = ROOT / "data" / "corpora" / f"{NV_RUN}.json"
_cls11 = {x["listing_id"]: x.get("product_class") for x in json.loads(
    _art11.read_text(encoding="utf-8"))["listings"]}
_nvs = sorted(i for i, c in _cls11.items() if c != "vehicle")
check(f"{NV_RUN} holds {len(_nvs)} non-vehicle(s) to follow",
      len(_nvs) > 0, "nothing to run on — said, not passed")

_was, _was_run = corpus_reader.CORPORA, os.environ.get(corpus_mod.RUN_ENV)
corpus_reader.CORPORA = _art11.parent
os.environ[corpus_mod.RUN_ENV] = NV_RUN
corpus_mod.active.cache_clear()
try:
    with contextlib.redirect_stdout(io.StringIO()):
        # A vehicle that is also an appraisal Row: beside one, compare used
        # to take the branch that dropped everything else.
        _veh = next(r.listing_id for r in corpus_mod.active().rows)
        _detail = [(_i, _cls11[_i], api.listing(_i)) for _i in _nvs]
        _asked = [((_i,), api.compare(schemas.CompareRequest(
                      ids=[_i], q="خودرو"))) for _i in _nvs]
        _asked += [((_i, _veh), api.compare(schemas.CompareRequest(
                       ids=[_i, _veh], q="خودرو"))) for _i in _nvs]
finally:
    corpus_reader.CORPORA = _was
    if _was_run is None:
        os.environ.pop(corpus_mod.RUN_ENV, None)
    else:
        os.environ[corpus_mod.RUN_ENV] = _was_run
    corpus_mod.active.cache_clear()

with corpus_dir(valid_artifact()):
    _detail.append(("b0", "unknown", api.listing("b0")))
    _asked.append((("b0",), api.compare(schemas.CompareRequest(
        ids=["b0"], q="۲۰۶"))))
_want11 = {**_cls11, "b0": "unknown"}

for _i, _c, _d in _detail:
    _got = _d.listing.product_class if _d.listing is not None else None
    check(f"  detail delivers {_i} with its class ({_c})", _got == _c,
          f"the screen receives "
          f"{'no listing' if _d.listing is None else repr(_got)}")
for _ids, _r in _asked:
    _sent = {x.id: x.product_class for x in list(_r.evidence) + list(_r.rows)}
    check(f"  compare {' + '.join(_ids)} delivers every id it was asked "
          f"about, the non-vehicle with its class",
          set(_ids) <= set(_sent)
          and all(_sent[_i] == _want11[_i] for _i in _ids
                  if _want11[_i] != "vehicle"),
          f"sent {_sent}")


# ---------------------------------------------------------------------------
print("\n12 — the contact inbox keeps a message, or refuses it and says where")
# ---------------------------------------------------------------------------
# A deployment whose disk does not keep what is written — a serverless
# function — would take a message, return a reference and lose the file. So
# the inbox can be switched off (NURBALA_INBOX=off), and a write that fails
# anyway is refused the same way. Measured over HTTP on a temporary inbox,
# never on data/inbox/.
from webapp.api import contact as contact_mod                      # noqa: E402

# Where it sends people is the address the owner decides. D68 named the
# Issues of Tecso-Dev/caro, where the code lived then; on 2026-11-21 the owner
# chose this repository's, on the owner's account, where nurbala is alone since
# (docs/LEAVING_TECSO.md). Every other check here holds the status and the
# 503s to ELSEWHERE, which is to say to itself, so pointing it at another
# repository turned nothing red. This holds it to that address.
check("ELSEWHERE is sahandmusanezhad/caro's Issues, the owner's choice of 2026-11-21 in place of D68's",
      contact_mod.ELSEWHERE == "https://github.com/sahandmusanezhad/caro/issues",
      contact_mod.ELSEWHERE)

_kept = (contact_mod.INBOX, contact_mod.MESSAGES, os.environ.get("NURBALA_INBOX"))
_MSG = {"name": "آزمون", "email": "test@example.com",
        "subject": "آزمون", "body": "یک پیام آزمایشی برای صندوق."}


def _lines(p: Path) -> list[str]:
    return p.read_text(encoding="utf-8").splitlines() if p.exists() else []


with tempfile.TemporaryDirectory() as _d:
    contact_mod.INBOX = Path(_d) / "inbox"
    contact_mod.MESSAGES = contact_mod.INBOX / "messages.jsonl"
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            _client = TestClient(api.app, raise_server_exceptions=False)

        os.environ.pop("NURBALA_INBOX", None)
        _st = _client.get("/api/contact/status").json()
        check("with NURBALA_INBOX unset the inbox says it is open",
              _st.get("open") is True, f"{_st}")
        _r = _client.post("/api/contact", json=_MSG)
        _ref = _r.json().get("ref") if _r.status_code == 200 else None
        check("  a message is kept, and its reference names the line written",
              bool(_ref) and any(f'"ref": "{_ref}"' in ln
                                 for ln in _lines(contact_mod.MESSAGES)),
              f"HTTP {_r.status_code}, "
              f"{len(_lines(contact_mod.MESSAGES))} line(s) written")

        os.environ["NURBALA_INBOX"] = "off"
        _st = _client.get("/api/contact/status").json()
        check("with NURBALA_INBOX=off it says it is closed, and where to go",
              _st.get("open") is False
              and _st.get("elsewhere") == contact_mod.ELSEWHERE, f"{_st}")
        _before = len(_lines(contact_mod.MESSAGES))
        _r = _client.post("/api/contact", json=_MSG)
        check("  a message is refused with 503, naming that place",
              _r.status_code == 503
              and contact_mod.ELSEWHERE in str(_r.json().get("detail", "")),
              f"HTTP {_r.status_code}: {_r.text[:120]}")
        check("  and nothing is written",
              len(_lines(contact_mod.MESSAGES)) == _before,
              f"{len(_lines(contact_mod.MESSAGES))} line(s), was {_before}")

        # Open, on a disk that cannot be written: the inbox's parent is a
        # file, so creating the directory fails as a read-only one does.
        os.environ.pop("NURBALA_INBOX", None)
        _blocker = Path(_d) / "not-a-directory"
        _blocker.write_text("x", encoding="utf-8")
        contact_mod.INBOX = _blocker / "inbox"
        contact_mod.MESSAGES = contact_mod.INBOX / "messages.jsonl"
        _r = _client.post("/api/contact", json=_MSG)
        check("an open inbox that cannot write refuses with 503, not 500, "
              "and hands out no reference",
              _r.status_code == 503 and "ref" not in _r.json()
              and contact_mod.ELSEWHERE in str(_r.json().get("detail", "")),
              f"HTTP {_r.status_code}: {_r.text[:120]}")
    finally:
        contact_mod.INBOX, contact_mod.MESSAGES = _kept[0], _kept[1]
        if _kept[2] is None:
            os.environ.pop("NURBALA_INBOX", None)
        else:
            os.environ["NURBALA_INBOX"] = _kept[2]


# ---------------------------------------------------------------------------
print("\n13 — a match is a listing every stated constraint was checked against")
# ---------------------------------------------------------------------------
#
# `_evidence` used to run a comparison only when the listing carried the
# value, so a listing with no price passed «زیر ۳۰۰ میلیون» and one with no
# odometer passed «کم‌کارکرد» (D60, D61). `webapp/api/constraints.py` gives a
# constraint three answers — met, broken, unknown — and a listing is a match
# only when every constraint the buyer stated is met; one that breaks none and
# lacks a value for some is shown apart, naming it.
#
# First the rule, on listings built here, so that every branch is reached
# whether or not the shipped corpus holds a case for it. Then every example
# chip on the shipped corpus, with each listing's values read from the
# ARTIFACT by id rather than from the payload, for the reason section 10
# gives: a guard that takes its verdict from what it guards passes the day
# the payload agrees with itself.

from types import SimpleNamespace                                   # noqa: E402

from nurbala.ranking import IntentSpec                                 # noqa: E402
from webapp.api import constraints                                  # noqa: E402


def _L(price=500_000_000, *, status="display_confirmed", kind="cash",
       year=1398, km=100_000, ms="plausible", cond="intact", docs=False,
       gearbox="automatic", trim=None, city=None, source=None):
    # `city` is what the reader calls the corpus's `province`; `source` is
    # `province_source`, which the judge does not read.
    return SimpleNamespace(asking_price_toman=price, price_status=status,
                           price_kind=kind, year_jalali=year, mileage_km=km,
                           mileage_status=ms, body_condition=cond,
                           document_issue=docs, gearbox=gearbox, trim=trim,
                           city=city, province_source=source)


def _u(x, spec):
    return constraints.unchecked(constraints.judge(x, spec))


_BUDGET = IntentSpec(raw_query="t", budget_max_toman=600_000_000)
_STATED = IntentSpec(raw_query="t", budget_max_toman=600_000_000,
                     year_min=1395, max_mileage_km=150_000)

check("a price inside the budget is a match", _u(_L(), _BUDGET) == [])
check("  above it, the listing is left out",
      _u(_L(700_000_000), _BUDGET) is None)
check("  no price at all: not a match, and «budget» is named",
      _u(_L(None, status="absent", kind="negotiable"), _BUDGET) == ["budget"])
check("  a cash figure with no status recorded is still checked",
      _u(_L(status=None), _BUDGET) == []
      and _u(_L(700_000_000, status=None), _BUDGET) is None)
check("  a financing total under the budget is not inside it",
      _u(_L(300_000_000, kind="financing_total"), _BUDGET) == ["budget"])
check("  nor a figure whose status is unusable",
      _u(_L(300_000_000, status="ambiguous"), _BUDGET) == ["budget"])
check("  a floor is checked the same way",
      _u(_L(None), IntentSpec(raw_query="t", budget_min_toman=1)) == ["budget"]
      and _u(_L(), IntentSpec(raw_query="t",
                              budget_min_toman=600_000_000)) is None)
check("no year and no odometer: both named, in the order judged",
      _u(_L(year=None, km=None, ms="unknown"), _STATED) == ["year", "mileage"])
check("  one broken constraint leaves a listing out, whatever else is unknown",
      _u(_L(None, km=400_000), _STATED) is None)

# The odometer, in the four grades of nurbala.ingest.quality.Validity (D22). Only
# `plausible` lets the number decide; the other three are unknown to the
# constraint and keep their own name on the listing. D21's own examples are
# the cases: the filter before this compared every number alike, and got them
# wrong in both directions.
_KM = IntentSpec(raw_query="t", max_mileage_km=120_000)
check("odometer plausible: 100,000 meets «کم‌کارکرد», 200,000 breaks it",
      _u(_L(km=100_000), _KM) == [] and _u(_L(km=200_000), _KM) is None)
check("  unknown, no number: unknown",
      _u(_L(km=None, ms="unknown"), _KM) == ["mileage"])
check("  suspicious, 1 km on a 1385 car: unknown — it no longer meets the cap",
      _u(_L(km=1, year=1385, ms="suspicious"), _KM) == ["mileage"])
check("  suspicious, the 999,990 placeholder: unknown — nor breaks it",
      _u(_L(km=999_990, ms="suspicious"), _KM) == ["mileage"])
check("  impossible, −5,000 or 2,000,000: unknown, whichever side",
      _u(_L(km=-5_000, ms="impossible"), _KM) == ["mileage"]
      and _u(_L(km=2_000_000, ms="impossible"), _KM) == ["mileage"])
check("  a number whose status was never recorded is not trusted",
      _u(_L(km=90_000, ms=None), _KM) == ["mileage"])
check("  a constraint the buyer did not state is not judged at all",
      constraints.judge(_L(None, year=None, km=None),
                        IntentSpec(raw_query="t")) == {})

# The red lines. Each from the one field that answers it; silence is unknown.
from nurbala.ranking import DEAL_BREAKER_CUES                          # noqa: E402


def _red(line, **kw):
    return _u(_L(**kw), IntentSpec(raw_query="t", deal_breakers=(line,)))


check("every red line the parser can record has a rule",
      set(constraints.RED_LINES) == set(DEAL_BREAKER_CUES),
      f"no rule: {sorted(set(DEAL_BREAKER_CUES) - set(constraints.RED_LINES))}")
check("  and every name a listing can be unchecked on is one the client knows",
      set(typing.get_args(schemas.ConstraintKey))
      == {"budget", "year", "mileage", "province"}
      | set(constraints.RED_LINES),
      str(sorted(typing.get_args(schemas.ConstraintKey))))
check("«تصادفی نباشه»: an accident is left out, a stated body is a match, "
      "silence is named",
      _red("accident", cond="accident") is None
      and _red("accident", cond="multi_paint") == []
      and _red("accident", cond="unknown") == ["accident"]
      and _red("accident", cond=None) == ["accident"])
check("«سند آزاد»: a document issue is left out, none stated is named",
      _red("unclear_documents", docs=True) is None
      and _red("unclear_documents", docs=False) == []
      and _red("unclear_documents", docs=None) == ["unclear_documents"])
check("«اتومات»: a manual gearbox is left out, an unrecorded one is named",
      _red("manual", gearbox="manual") is None
      and _red("manual", gearbox="automatic") == []
      and _red("manual", gearbox=None) == ["manual"])
check("  with none recorded, a trim word that IS the gearbox answers it",
      _red("manual", gearbox=None, trim="manual") is None
      and _red("manual", gearbox=None, trim="Automatic") == [])
check("  and nothing else in a trim does — an artefact stays unknown",
      _red("manual", gearbox=None, trim="manualr") == ["manual"]
      and _red("manual", gearbox=None, trim="gx lmt") == ["manual"]
      and _red("manual", gearbox="automatic", trim="manual") == [])
check("«بدون رنگ»: only `intact` meets it, every rung above breaks it",
      _red("repaint", cond="intact") == []
      and all(_red("repaint", cond=c) is None for c in
              ("minor_paint", "multi_paint", "replaced_part", "accident"))
      and _red("repaint", cond="unknown") == ["repaint"])
check("  a red line with no rule is not met, it is unknown",
      constraints.judge(_L(), IntentSpec(raw_query="t",
                                         deal_breakers=("no_such_rule",)))
      == {"no_such_rule": "unknown"})


# A province the buyer names. From the one field that answers it; several are
# any-of; a province known from the city's name meets it as a stated one does
# (the table beside the answer says which, D81); and silence is unknown, never
# met.
_PROV = IntentSpec(raw_query="t", provinces=("تهران",))
_PROV2 = IntentSpec(raw_query="t", provinces=("تهران", "اصفهان"))
check("«در تهران»: a listing in Tehran meets it, one elsewhere is left out, "
      "one with no province is named",
      _u(_L(city="تهران"), _PROV) == []
      and _u(_L(city="اصفهان"), _PROV) is None
      and _u(_L(city=None), _PROV) == ["province"])
check("  an empty string is no province",
      _u(_L(city=""), _PROV) == ["province"])
check("  several named are any-of: either meets it, a third is left out",
      _u(_L(city="تهران"), _PROV2) == []
      and _u(_L(city="اصفهان"), _PROV2) == []
      and _u(_L(city="یزد"), _PROV2) is None
      and _u(_L(city=None), _PROV2) == ["province"])
check("  a province known from the city's name meets it as a stated one does",
      _u(_L(city="تهران", source="city"), _PROV) == []
      and _u(_L(city="تهران", source="stated"), _PROV) == []
      and _u(_L(city="اصفهان", source="city"), _PROV) is None)
check("  it is judged when stated and not otherwise",
      constraints.judge(_L(city="تهران"), IntentSpec(raw_query="t")) == {}
      and constraints.judge(_L(city="تهران"), _PROV) == {"province": "met"})
check("  beside the other constraints it is named in the order judged: "
      "after the odometer, before the red lines",
      _u(_L(None, status="absent", kind="negotiable", year=None, city=None,
            cond=None),
         IntentSpec(raw_query="t", budget_max_toman=600_000_000,
                    year_min=1395, provinces=("تهران",),
                    deal_breakers=("accident",)))
      == ["budget", "year", "province", "accident"])
check("  and one broken constraint leaves a listing out, a province or not",
      _u(_L(city=None, km=400_000),
         IntentSpec(raw_query="t", max_mileage_km=150_000,
                    provinces=("تهران",))) is None
      and _u(_L(city="اصفهان", km=None, ms="unknown"),
             IntentSpec(raw_query="t", max_mileage_km=150_000,
                        provinces=("تهران",))) is None)
check("IntentSpec states no province unless one is stated, and the payload "
      "says so",
      IntentSpec(raw_query="t").provinces == ()
      and api._intent(IntentSpec(raw_query="t")).provinces == [])
check("  and carries the provinces stated, in the order stated",
      api._intent(IntentSpec(raw_query="t",
                             provinces=("اصفهان", "تهران"))).provinces
      == ["اصفهان", "تهران"])


# The red lines read off the artifact's own field names, so that the rule is
# stated here a second time rather than borrowed from the code it checks.
_RED13 = {   # line: (field, values that break it, values that meet it)
    "accident": ("condition", {"accident"},
                 {"intact", "minor_paint", "multi_paint", "replaced_part"}),
    "unclear_documents": ("document_issue", {True}, {False}),
    "manual": ("gearbox", {"manual"}, {"automatic"}),
    "repaint": ("condition",
                {"minor_paint", "multi_paint", "replaced_part", "accident"},
                {"intact"}),
}


def _gear13(rec: dict):
    """The gearbox the artifact records, or else a trim word that is one."""
    if rec.get("gearbox") in ("manual", "automatic"):
        return rec["gearbox"]
    words = set((rec.get("trim") or "").lower().split()) & {"manual",
                                                            "automatic"}
    return words.pop() if len(words) == 1 else None


def _red13(rec: dict, line: str):
    field, breaks, meets = _RED13[line]
    return _gear13(rec) if line == "manual" else rec.get(field)


def _value_missing(rec: dict, i) -> list[str]:
    """What the artifact holds no value for, among the constraints `i` states
    — in judge order. A price counts only as the card would draw it."""
    out = []
    if i.budget_max_toman is not None or i.budget_min_toman is not None:
        drawn = ((rec.get("price_kind") or "absent") == "cash"
                 and rec.get("price_status") not in _py_unusable)
        if rec.get("asking_price_toman") is None or not drawn:
            out.append("budget")
    if i.year_min is not None and rec.get("year_jalali") is None:
        out.append("year")
    if i.max_mileage_km is not None and (
            rec.get("mileage_km") is None
            or rec.get("mileage_status") != "plausible"):
        out.append("mileage")
    if i.provinces and not rec.get("province"):
        out.append("province")
    for line in i.deal_breakers:
        _, breaks, meets = _RED13[line]
        if _red13(rec, line) not in breaks | meets:
            out.append(line)
    return out


def _value_breaks(rec: dict, i) -> bool:
    p, y, m = (rec.get("asking_price_toman"), rec.get("year_jalali"),
               rec.get("mileage_km"))
    return ((p is not None and "budget" not in _value_missing(rec, i)
             and ((i.budget_max_toman is not None and p > i.budget_max_toman)
                  or (i.budget_min_toman is not None
                      and p < i.budget_min_toman)))
            or (i.year_min is not None and y is not None and y < i.year_min)
            or (i.max_mileage_km is not None and m is not None
                and rec.get("mileage_status") == "plausible"
                and m > i.max_mileage_km)
            or (bool(i.provinces) and bool(rec.get("province"))
                and rec["province"] not in i.provinces)
            or any(_red13(rec, line) in _RED13[line][1]
                   for line in i.deal_breakers))


_art13 = ROOT / "data" / "corpora" / f"{RUN}.json"
_rec13 = {x["listing_id"]: x for x in json.loads(
    _art13.read_text(encoding="utf-8"))["listings"]}
_box13 = (ROOT / "webapp/web/components/SearchBox.tsx").read_text(
    encoding="utf-8")
_m13 = re.search(r"const EXAMPLES = \[(.*?)\];", _box13, re.S)
_chips13 = re.findall(r"'([^']+)'", _m13.group(1)) if _m13 else []
_K13 = 8                                     # what the results page asks for

_was, _was_run = corpus_reader.CORPORA, os.environ.get(corpus_mod.RUN_ENV)
corpus_reader.CORPORA = _art13.parent
os.environ.pop(corpus_mod.RUN_ENV, None)
corpus_mod.active.cache_clear()
try:
    with contextlib.redirect_stdout(io.StringIO()):
        _res13 = [(q, api.search(q=q, k=_K13)) for q in _chips13]
finally:
    corpus_reader.CORPORA = _was
    if _was_run is None:
        os.environ.pop(corpus_mod.RUN_ENV, None)
    else:
        os.environ[corpus_mod.RUN_ENV] = _was_run
    corpus_mod.active.cache_clear()

def _judge13(_q, _r, _rec, _where=""):
    _i = _r.intent
    _bad = [x.id for x in _r.evidence if _value_missing(_rec[x.id], _i)]
    check(f"  «{_q[:30]}»{_where} — {len(_r.evidence)} match(es), each checked "
          f"against every constraint stated", not _bad,
          f"a match with a value missing: {_bad}")
    _wrong = [(x.id, x.unchecked) for x in _r.evidence_unchecked
              if not x.unchecked
              or x.unchecked != _value_missing(_rec[x.id], _i)]
    check(f"    {len(_r.evidence_unchecked)} shown apart, each naming what "
          f"its listing lacks", not _wrong, f"named wrongly: {_wrong}")
    _broke = [x.id for x in list(_r.evidence) + list(_r.evidence_unchecked)
              if _value_breaks(_rec[x.id], _i)]
    check("    nothing shown breaks a constraint stated", not _broke,
          f"shown, and breaking one: {_broke}")
    # The totals, counted in the artifact: every vehicle of the model asked
    # for that breaks nothing, split by whether a value is missing. Checked
    # against the payload's own lists alone, a total that reported only the
    # rows shown would agree with itself.
    _cand = [rec for rec in _rec.values()
             if rec.get("product_class") == "vehicle"
             and (not _i.models
                  or (rec.get("model") or "").lower() in _i.models)
             and not _value_breaks(rec, _i)]
    _want_m = sum(1 for rec in _cand if not _value_missing(rec, _i))
    _want_a = len(_cand) - _want_m
    check(f"    the totals count every one ({_r.evidence_total} matched, "
          f"{_r.evidence_unchecked_total} apart), the lists the first "
          f"{_K13} of each",
          (_r.evidence_total, _r.evidence_unchecked_total)
          == (_want_m, _want_a)
          and len(_r.evidence) == min(_want_m, _K13)
          and len(_r.evidence_unchecked) == min(_want_a, _K13),
          f"the artifact holds {_want_m} matched and {_want_a} apart")


for _q, _r in _res13:
    _judge13(_q, _r, _rec13)

_apart13 = sum(len(r.evidence_unchecked) for _, r in _res13)
check(f"  the examples reach the case: {_apart13} listing(s) shown apart",
      _apart13 > 0,
      "nothing was shown apart, so the checks above cannot see the rule "
      "— said, not passed")

# The province. None of the chips states one, so nothing above reaches what
# `judge` does with it (D82): met when the listing is in a province the buyer
# named, unknown when it holds none, broken when it is in another. The
# published corpora hold the field in different amounts — none of the cars, a
# third of them, all but one, every one — which is the reason to read all of
# them: a rule run only on the default corpus would go on passing the day it
# counted a missing province as a match, because the default has no car
# without one. Each car's province is read from the ARTIFACT by id, and the
# totals are counted there, as they are for the chips.
from nurbala.ingest.persian import PROVINCES, PROVINCE_SPELLINGS       # noqa: E402

_CORP13 = ROOT / "data" / "corpora"


@contextlib.contextmanager
def _published(run):
    """The API serving one published corpus, whatever the default is."""
    was, was_run = corpus_reader.CORPORA, os.environ.get(corpus_mod.RUN_ENV)
    corpus_reader.CORPORA = _CORP13
    os.environ[corpus_mod.RUN_ENV] = run
    corpus_mod.active.cache_clear()
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            yield
    finally:
        corpus_reader.CORPORA = was
        if was_run is None:
            os.environ.pop(corpus_mod.RUN_ENV, None)
        else:
            os.environ[corpus_mod.RUN_ENV] = was_run
        corpus_mod.active.cache_clear()


# What a buyer can type after «در»: the thirty-one names, and each spelling
# that is not one of them with the province it means. Asked with no model and
# with each of the three the corpora hold most of.
_NAMES13 = [(p, p) for p in PROVINCES] + list(PROVINCE_SPELLINGS.items())
_MODELS13 = (("", None), ("پراید ", "pride"), ("تیبا ", "tiba"),
             ("کوییک ", "quik"))
_PROVQ13 = ("پراید در تهران", "در تهران یا اصفهان",
            "پراید زیر ۶۰۰ میلیون در تهران")
_shape13: dict[str, str] = {}
_cells13 = {"met": 0, "unknown": 0, "broken": 0}
_both13: list[str] = []         # a match AND a car apart, on «پراید در تهران»
_two13: list[str] = []          # a car apart on the price AND the province
# «خلیج فارس» holds the name of a province and is not one. Asked of every
# corpus beside «پراید» alone: the same cars, no province stated, the phrase
# in view. A corpus of a source that lists no Pride gives two empty answers,
# which show nothing about the Gulf, so the row asks for Prides on at least
# the four Bama runs, not on every run -- a second source's corpus is not a
# failure of this row.
_GULFQ13 = "پراید خلیج فارس"
_gulfn13: list[str] = []        # runs where «پراید» alone finds something
_gulfoff13: list[str] = []      # runs where the Gulf changes the answer
_gulfhid13: list[str] = []      # runs where it is not left in view

for _run13 in sorted(p.stem for p in _CORP13.glob("*.json")):
    _recs13 = {x["listing_id"]: x for x in json.loads(
        (_CORP13 / f"{_run13}.json").read_text(encoding="utf-8"))["listings"]}
    _veh13 = [x for x in _recs13.values() if x.get("product_class") == "vehicle"]
    _held13 = sum(1 for x in _veh13 if x.get("province"))
    _shape13[_run13] = ("none" if not _held13 else
                        "all" if _held13 == len(_veh13) else "some")
    _off13, _n13 = [], 0
    with _published(_run13):
        for _typed13, _canon13 in _NAMES13:
            for _pre13, _model13 in _MODELS13:
                _q13 = f"{_pre13}در {_typed13}"
                _got13 = api.search(q=_q13, k=_K13)
                _pool13 = [x for x in _veh13 if _model13 is None
                           or (x.get("model") or "").lower() == _model13]
                _met13 = sum(1 for x in _pool13
                             if x.get("province") == _canon13)
                _unk13 = sum(1 for x in _pool13 if not x.get("province"))
                _cells13["met"] += _met13
                _cells13["unknown"] += _unk13
                _cells13["broken"] += len(_pool13) - _met13 - _unk13
                _n13 += 1
                if (_got13.evidence_total, _got13.evidence_unchecked_total) \
                        != (_met13, _unk13):
                    _off13.append((_q13, (_got13.evidence_total,
                                          _got13.evidence_unchecked_total),
                                   (_met13, _unk13)))
        _ans13 = {q: api.search(q=q, k=_K13) for q in _PROVQ13}
        _gulf13 = api.search(q=_GULFQ13, k=_K13)
        _plain13 = api.search(q="پراید", k=_K13)
    if _plain13.evidence_total + _plain13.evidence_unchecked_total:
        _gulfn13.append(_run13)
    if (_gulf13.intent.provinces
            or [x.id for x in _gulf13.evidence] != [x.id for x in _plain13.evidence]
            or (_gulf13.evidence_total, _gulf13.evidence_unchecked_total)
            != (_plain13.evidence_total, _plain13.evidence_unchecked_total)):
        _gulfoff13.append(_run13)
    if "خلیج فارس" not in _gulf13.intent.unparsed:
        _gulfhid13.append(_run13)
    check(f"  {_run13} ({_held13} of {len(_veh13)} cars carry a province): "
          f"«در X» for {len(_NAMES13)} names × {len(_MODELS13)} models, "
          f"{_n13} answers, each (matched, apart) the count the artifact gives",
          not _off13, f"differs on {_off13[:3]}")
    for _q13, _r13 in _ans13.items():
        _judge13(_q13, _r13, _recs13, f" · {_run13}")
    _first13, _last13 = _ans13[_PROVQ13[0]], _ans13[_PROVQ13[-1]]
    if _first13.evidence_total and _first13.evidence_unchecked_total:
        _both13.append(_run13)
    if any(tuple(x.unchecked) == ("budget", "province")
           for x in _last13.evidence_unchecked):
        _two13.append(_run13)

check("  the corpora hold the field none, some and all of the way, and each "
      "is read: " + ", ".join(f"{k} {v}" for k, v in _shape13.items()),
      set(_shape13.values()) == {"none", "some", "all"},
      "a way is missing, so a rule's branch is never run on a whole corpus — "
      "said, not passed")
check(f"  and the rule's three answers are all reached ({_cells13['met']} met, "
      f"{_cells13['unknown']} unknown, {_cells13['broken']} broken — a car "
      f"counted once in each answer it is part of)",
      all(_cells13.values()), str(_cells13))
check(f"  «{_PROVQ13[0]}» draws a match and a car shown apart together, on "
      f"{', '.join(_both13) or 'no corpus'}", bool(_both13),
      "no corpus gives both, so the table that tells them apart is never "
      "drawn from a real answer — said, not passed")
check("  a car with neither a price nor a province is shown apart naming "
      f"both, the price first, on {', '.join(_two13) or 'no corpus'}",
      bool(_two13), "the order the constraints are judged in is not reached "
      "on a real car — said, not passed")
check(f"  «{_GULFQ13}» is not the province فارس: on {', '.join(_gulfn13)}, where «پراید» "
      "finds something, it gives the answer «پراید» gives, and on every run the intent states "
      "no province",
      len(_gulfn13) >= 4 and not _gulfoff13,
      f"differs on {_gulfoff13}; «پراید» finds something on {_gulfn13} of "
      f"{list(_shape13)} — at least four are needed, and a corpus where it finds "
      "nothing cannot show it")
check("  and the phrase is left in view under «نفهمیدیم», on each",
      not _gulfhid13, f"not listed on {_gulfhid13}")


# ---------------------------------------------------------------------------
print("\n14 — reweight and the filter bound k as search does")
# ---------------------------------------------------------------------------
# D60 recorded that `/api/search` caps k at 24 and `/api/search/reweight` took
# any k. Measured on run11 with «پراید», 56 matches: reweight answered k=0
# with 200 and an empty table, k=-1 with 200 and every match but the last —
# a Python slice, silently — and k=1000 with all 56. Search answered 422 to
# each. Over HTTP, because the bound is FastAPI's and exists only there.
with corpus_dir(valid_artifact(product_class="vehicle")):
    with contextlib.redirect_stdout(io.StringIO()):
        _c14 = TestClient(api.app, raise_server_exceptions=False)
    # The bound was 24 until 2026-11-25, when the owner asked that a reader
    # choose how many listings to see: 100 since, for the filter too (§34).
    for _k, _want in ((0, 422), (-1, 422), (101, 422), (1, 200), (100, 200)):
        _s = _c14.get("/api/search", params={"q": "۲۰۶", "k": _k}).status_code
        _w = _c14.post("/api/search/reweight", params={"q": "۲۰۶", "k": _k},
                       json={}).status_code
        _f = _c14.get("/api/filter", params={"k": _k}).status_code
        check(f"k={_k}: search {_s}, reweight {_w}, filter {_f} — all {_want}",
              _s == _want and _w == _want and _f == _want)


# ---------------------------------------------------------------------------
print("\n15 — an odometer's four grades, through search")
# ---------------------------------------------------------------------------
# Section 13 holds the rule on objects built for it; this sends the same
# cases through the API, from an artifact written to a temporary directory —
# never data/corpora/, for the reason `corpus_dir` gives. run11 holds no
# suspicious or impossible reading, so without this no endpoint would ever be
# seen to carry one. It is a test of the contract, not a measurement: it says
# what the API does with each grade, and nothing about how often a corpus
# holds one.
#
# Each row: id, odometer, grade (None: the record states none), year, and
# where «۲۰۶ کم‌کارکرد» — a cap of 120,000 — must put it, with what the
# filter before this did with it.
_ODO = [
    ("o_ok", 100_000, "plausible", 1398, "match", "match"),
    ("o_hi", 200_000, "plausible", 1398, "out", "out"),
    ("o_none", None, "unknown", 1398, "apart", "apart"),
    ("o_low", 1, "suspicious", 1385, "apart", "match"),
    ("o_ph", 999_990, "suspicious", 1398, "apart", "out"),
    ("o_neg", -5_000, "impossible", 1398, "apart", "match"),
    ("o_huge", 2_000_000, "impossible", 1398, "apart", "out"),
    ("o_bare", 90_000, None, 1398, "apart", "match"),
]


def _odometer_artifact() -> str:
    rows = []
    for i, km, ms, year, *_ in _ODO:
        r = {"listing_id": i, "product_class": "vehicle",
             "asking_price_toman": 500_000_000, "price_kind": "cash",
             "price_status": "display_confirmed", "year_jalali": year,
             "make": "peugeot", "model": "206", "trim": "TU5"}
        if km is not None:
            r["mileage_km"] = km
        if ms is not None:
            r["mileage_status"] = ms
        rows.append(r)
    return json.dumps({"schema": SCHEMA, "run_id": RUN, "source": "bama.ir",
                       "collected_on": "2026-10-05", "listings": rows},
                      ensure_ascii=False)


with corpus_dir(_odometer_artifact()):
    _r15 = api.search(q="۲۰۶ کم‌کارکرد", k=24)
check("the query states the cap it is about",
      _r15.intent.max_mileage_km == 120_000, str(_r15.intent.max_mileage_km))
_where = {x.id: "match" for x in _r15.evidence}
_where.update({x.id: "apart" for x in _r15.evidence_unchecked})
_sent15 = {x.id: x for x in list(_r15.evidence) + list(_r15.evidence_unchecked)}
for _i, _km, _ms, _y, _want, _was in _ODO:
    _got = _where.get(_i, "out")
    check(f"  {_i}: {_km} km, {_ms or 'no grade'} → {_want}"
          + (f" (the filter before: {_was})" if _was != _want else ""),
          _got == _want, f"got {_got}")
    if _got == "apart":
        _x = _sent15[_i]
        check(f"    named «mileage», with its number and grade kept",
              _x.unchecked == ["mileage"] and _x.mileage_km == _km
              and _x.mileage_status == _ms,
              f"{_x.unchecked} {_x.mileage_km} {_x.mileage_status}")


# ---------------------------------------------------------------------------
print("\n16 — every corpus is built without the test suite")
# ---------------------------------------------------------------------------
# The site built SYNTHETIC by importing tests/test_ranking.py, which ran every
# check in it and ended in SystemExit when one was red; under uvicorn every
# request that needed a corpus then answered a bare 500 (measured on
# 2026-10-06). It is built by nurbala.synthetic now. Two checks keep the suite
# out: read, no module under webapp/ imports from tests/; run, each state is
# built in a fresh process, where nothing else has loaded a test module, and
# that process says what it imported. The artifact the invalid and real states
# are handed is named after DEFAULT_RUN, as everywhere else in this suite:
# spelled «run11.json», the probe could only pass while run11 was the default.
import ast as _ast                                                 # noqa: E402
import subprocess as _sp                                           # noqa: E402

_py16 = sorted(set((ROOT / "webapp").glob("*.py"))
               | set((ROOT / "webapp" / "api").rglob("*.py")))
_from_tests = []
for _p in _py16:
    for _n in _ast.walk(_ast.parse(_p.read_text(encoding="utf-8"))):
        _mods = ([a.name for a in _n.names] if isinstance(_n, _ast.Import)
                 else [_n.module or ""] if isinstance(_n, _ast.ImportFrom)
                 else [])
        if any(m == "tests" or m.startswith("tests.") for m in _mods):
            _from_tests.append(f"{_p.relative_to(ROOT)}:{_n.lineno}")
check(f"none of the {len(_py16)} modules under webapp/ imports from tests/",
      len(_py16) > 0 and not _from_tests,
      str(_from_tests) if _from_tests else "found no module to read")

_PROBE16 = r"""
import json, os, shutil, sys, tempfile
from pathlib import Path
root, mode, run = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
sys.path.insert(0, str(root))
os.environ.pop("NURBALA_RUN", None)
import nurbala.corpus_reader as cr
tmp = Path(tempfile.mkdtemp())
if mode == "run99":
    os.environ["NURBALA_RUN"] = "run99"
elif mode == "invalid":
    (tmp / f"{run}.json").write_text("{ not a corpus", encoding="utf-8")
elif mode == "real":
    shutil.copy(root / "data" / "corpora" / f"{run}.json", tmp / f"{run}.json")
cr.CORPORA = tmp
import webapp.api.corpus as C
c = C.active()
print(json.dumps({"kind": c.kind, "fault": c.fault_code, "source": c.source,
                  "tests": sorted(m for m in sys.modules
                                  if m == "tests" or m.startswith("tests.")),
                  "synthetic": "nurbala.synthetic" in sys.modules}))
"""
_states16 = {}
for _mode, _want in (("absent", "SYNTHETIC"), ("run99", "UNUSABLE"),
                     ("invalid", "UNUSABLE"), ("real", "REAL")):
    _r = _sp.run([sys.executable, "-c", _PROBE16, str(ROOT), _mode, RUN],
                 capture_output=True, text=True, timeout=300,
                 env={**os.environ, "PYTHONPATH": str(ROOT)})
    try:
        _states16[_mode] = json.loads(_r.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        _states16[_mode] = {"error": (_r.stderr.strip().splitlines()
                                      or ["no output"])[-1][:160]}
    check(f"{_mode}: built as {_want}, with no test module loaded",
          _states16[_mode].get("kind") == _want
          and _states16[_mode].get("tests") == [], str(_states16[_mode]))
_s16 = _states16.get("absent", {})
check("  SYNTHETIC is built by nurbala.synthetic, and its source says so",
      _s16.get("synthetic") is True
      and _s16.get("source") == "nurbala/synthetic.py", str(_s16))
# REAL and the two UNUSABLE states rank nothing, and a request on them runs
# the parser alone. They build no synthetic corpus to borrow one from.
for _mode in ("run99", "invalid", "real"):
    check(f"  {_mode}: no synthetic corpus is built for it",
          _states16.get(_mode, {}).get("synthetic") is False,
          str(_states16.get(_mode)))


# ---------------------------------------------------------------------------
print("\n17 — a listing says how its province was read")
# ---------------------------------------------------------------------------
# `province_source` is a closed set in the payload, and nothing upstream of
# the reader closes it: promotion writes three values, and the reader derives
# one of them for a row published before the field existed. A value outside
# the set would fail validation on the way out, as a 500 on the page that
# asked. So every published corpus is read here, as the site would read it.
_PS = set(typing.get_args(schemas.ProvinceSource))
_ps_seen = {}
for _cp in sorted((ROOT / "data" / "corpora").glob("*.json")):
    _ps_seen[_cp.stem] = {x.province_source for x in
                          corpus_reader.listings_from_corpus(
                              json.loads(_cp.read_text(encoding="utf-8")))}
_ps_bad = {k: sorted(v - _PS) for k, v in _ps_seen.items() if v - _PS}
check(f"every published corpus gives a source the payload can carry "
      f"({', '.join(sorted(_ps_seen))})",
      bool(_ps_seen) and not _ps_bad, str(_ps_bad or "found no corpus"))

# And the detail path delivers both, as the reader holds them, for every
# listing the served corpus has — the vehicles and the one that is not.
_was, _was_run = corpus_reader.CORPORA, os.environ.get(corpus_mod.RUN_ENV)
corpus_reader.CORPORA = ROOT / "data" / "corpora"
os.environ.pop(corpus_mod.RUN_ENV, None)
corpus_mod.active.cache_clear()
try:
    with contextlib.redirect_stdout(io.StringIO()):
        _held17 = list(corpus_mod.active().listings)
        _sent17 = {x.listing_id: api.listing(listing_id=x.listing_id)
                   for x in _held17}
finally:
    corpus_reader.CORPORA = _was
    if _was_run is None:
        os.environ.pop(corpus_mod.RUN_ENV, None)
    else:
        os.environ[corpus_mod.RUN_ENV] = _was_run
    corpus_mod.active.cache_clear()
_off17 = [x.listing_id for x in _held17
          if _sent17[x.listing_id].listing is None
          or (_sent17[x.listing_id].listing.province,
              _sent17[x.listing_id].listing.province_source)
          != (x.city, x.province_source)]
check(f"the detail path delivers the province and how it was read, for all "
      f"{len(_held17)} listings of {RUN}",
      bool(_held17) and not _off17, f"differs on {_off17[:5]}")
_city17 = sum(1 for x in _held17 if x.province_source == "city")
check(f"  and {RUN} holds provinces read from a city's name ({_city17}), "
      f"so the two are told apart on real rows",
      _city17 > 0, "none to tell apart — said, not passed")


# ---------------------------------------------------------------------------
print("\n18 — the ranked path reads no province, and no published corpus is ranked")
# ---------------------------------------------------------------------------
# D82 left it so. `_passes` in nurbala/ranking.py compares no province, because an
# appraisal Row carries none (pinned in test_ranking). Where the ranking IS
# served — the SYNTHETIC corpus, which the gate passes — a buyer who writes
# «در تهران» is shown «استان: تهران» as understood and the shortlist the
# sentence without it gives. On the published corpora the ranking is not
# served at all (D43) and the province is judged on the evidence path alone
# (section 13). So the gap is reachable by exactly one change: a published
# corpus that is ranked. The second check turns red the day that happens, and
# says what to decide first.
with corpus_dir(None):
    _q18 = "۲۰۶ زیر ۸۰۰ میلیون"
    _plain18 = api.search(q=_q18, k=6)
    _named18 = api.search(q=f"{_q18} در تهران", k=6)
check("on the corpus the ranking is served on, a province is listed as "
      "understood and does not narrow the shortlist",
      _named18.status.served and _named18.status.gated
      and _named18.intent.provinces == ["تهران"]
      and _plain18.intent.provinces == []
      and len(_named18.items) > 0
      and [i.id for i in _named18.items] == [i.id for i in _plain18.items]
      and (_named18.candidates, _named18.relaxed, _named18.relaxation_fa)
      == (_plain18.candidates, _plain18.relaxed, _plain18.relaxation_fa),
      f"served with {[i.id for i in _named18.items]}, without "
      f"{[i.id for i in _plain18.items]}")

_ranked18, _read18 = [], []
for _run18 in sorted(p.stem for p in _CORP13.glob("*.json")):
    with _published(_run18):
        _got18 = api.search(q="پراید در تهران", k=_K13)
    _read18.append(_run18)
    if _got18.status.gated or _got18.status.served or _got18.items:
        _ranked18.append(_run18)
check(f"no published corpus is ranked ({', '.join(_read18)}), so none of "
      f"their answers goes through `retrieve`",
      bool(_read18) and not _ranked18,
      f"{_ranked18} would be ranked: its shortlist comes from `retrieve`, "
      "which reads no province, while the panel lists «استان» as understood. "
      "Decide that first — docs/ROADMAP.md, «The ranked path's province»")

# ---------------------------------------------------------------------------
print("\n19 — the API's headers, its input bounds, its rate limits and its CORS")
# ---------------------------------------------------------------------------
# Predictions SEC-1..SEC-6 (2026-10-30, locked before the code). Over HTTP, on
# a temporary inbox, with each limiter cleared before and after.
from webapp.api import security as sec_mod                         # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    _c19 = TestClient(api.app, raise_server_exceptions=False)
_h = _c19.get("/api/health").headers
check("SEC-1: every response says nosniff, no framing, no referrer, and a policy that allows nothing",
      _h.get("x-content-type-options") == "nosniff" and _h.get("x-frame-options") == "DENY"
      and _h.get("referrer-policy") == "no-referrer"
      and _h.get("content-security-policy") == "default-src 'none'; frame-ancestors 'none'", str(dict(_h)))
check("  and the admin endpoints are not to be stored",
      _c19.get("/api/admin/status").headers.get("cache-control") == "no-store"
      and "cache-control" not in _c19.get("/api/health").headers)
_long = "پ" * 501
_r1 = _c19.get("/api/search", params={"q": _long})
_r1b = _c19.get("/api/search", params={"q": "پ" * 500})
_r2 = _c19.get("/api/listing/" + "a" * 121)
_r3 = _c19.post("/api/compare", json={"ids": [f"bama:x{i}" for i in range(13)]})
_r4 = _c19.post("/api/compare", json={"ids": ["a" * 121]})
_r5 = _c19.post("/api/search/reweight", params={"q": _long}, json={})
check("SEC-2: a question over 500 characters, an id over 120, thirteen ids to compare, an id of 121 "
      "in a compare and a reweight's question over 500 are refused (422); 500 characters are read",
      [r.status_code for r in (_r1, _r2, _r3, _r4, _r5)] == [422] * 5 and _r1b.status_code == 200,
      str([r.status_code for r in (_r1, _r1b, _r2, _r3, _r4, _r5)]))

_kept19 = (contact_mod.INBOX, contact_mod.MESSAGES, os.environ.get("NURBALA_INBOX"),
           os.environ.get("NURBALA_ADMIN_TOKEN"), os.environ.get("NURBALA_TRUST_PROXY"))
contact_mod.CONTACT_LIMIT.clear()
contact_mod.ADMIN_FAILURES.clear()
with tempfile.TemporaryDirectory() as _d:
    contact_mod.INBOX = Path(_d) / "inbox"
    contact_mod.MESSAGES = contact_mod.INBOX / "messages.jsonl"
    try:
        os.environ.pop("NURBALA_INBOX", None)
        os.environ.pop("NURBALA_TRUST_PROXY", None)
        _codes = [_c19.post("/api/contact", json=_MSG).status_code for _ in range(6)]
        _sixth = _c19.post("/api/contact", json=_MSG)
        check("SEC-3: one address posts five messages in ten minutes; the sixth is 429 with Retry-After, "
              "and nothing more is written",
              _codes == [200] * 5 + [429] and _sixth.status_code == 429
              and int(_sixth.headers.get("retry-after", "0")) > 0
              and len(_lines(contact_mod.MESSAGES)) == 5, str((_codes, len(_lines(contact_mod.MESSAGES)))))
        os.environ["NURBALA_TRUST_PROXY"] = "1"
        _other = _c19.post("/api/contact", json=_MSG, headers={"X-Forwarded-For": "203.0.113.9, 10.0.0.1"})
        os.environ.pop("NURBALA_TRUST_PROXY", None)
        _spoof = _c19.post("/api/contact", json=_MSG, headers={"X-Forwarded-For": "203.0.113.10"})
        check("  X-Forwarded-For is another address only where NURBALA_TRUST_PROXY=1 says so",
              _other.status_code == 200 and _spoof.status_code == 429,
              str((_other.status_code, _spoof.status_code)))

        os.environ["NURBALA_ADMIN_TOKEN"] = "the-right-token-0123456789"
        _fails = [_c19.get("/api/admin/messages", headers={"x-admin-token": f"wrong{i}"}).status_code
                  for i in range(10)]
        _right = _c19.get("/api/admin/messages", headers={"x-admin-token": "the-right-token-0123456789"})
        contact_mod.ADMIN_FAILURES.clear()
        _right2 = _c19.get("/api/admin/messages", headers={"x-admin-token": "the-right-token-0123456789"})
        check("  ten wrong admin tokens are ten 401s; the eleventh try is 429 even with the right token; "
              "once the count is gone the right token opens",
              _fails == [401] * 10 and _right.status_code == 429 and _right2.status_code == 200,
              str((_fails, _right.status_code, _right2.status_code)))

        contact_mod.CONTACT_LIMIT.clear()
        contact_mod.MESSAGES.write_bytes(b"x" * contact_mod.INBOX_MAX_BYTES)
        _full = _c19.post("/api/contact", json=_MSG)
        check("SEC-4: an inbox file of 5 MB takes no more: 503, the «not kept» message, and no growth",
              _full.status_code == 503 and contact_mod.ELSEWHERE in str(_full.json().get("detail", ""))
              and contact_mod.MESSAGES.stat().st_size == contact_mod.INBOX_MAX_BYTES,
              f"HTTP {_full.status_code}")
    finally:
        contact_mod.INBOX, contact_mod.MESSAGES = _kept19[0], _kept19[1]
        for _k, _v in zip(("NURBALA_INBOX", "NURBALA_ADMIN_TOKEN", "NURBALA_TRUST_PROXY"), _kept19[2:]):
            if _v is None:
                os.environ.pop(_k, None)
            else:
                os.environ[_k] = _v
        contact_mod.CONTACT_LIMIT.clear()
        contact_mod.ADMIN_FAILURES.clear()

_pre = _c19.options("/api/search", headers={"Origin": "http://localhost:3000",
                                             "Access-Control-Request-Method": "GET"})
_evil = _c19.options("/api/search", headers={"Origin": "https://evil.example",
                                              "Access-Control-Request-Method": "GET"})
_put = _c19.options("/api/search", headers={"Origin": "http://localhost:3000",
                                            "Access-Control-Request-Method": "PUT"})
check("SEC-5: CORS lets the development origin GET, with no credentials; another origin, or a PUT, is not let",
      _pre.headers.get("access-control-allow-origin") == "http://localhost:3000"
      and "access-control-allow-credentials" not in _pre.headers
      and "access-control-allow-origin" not in _evil.headers and _put.status_code == 400,
      str((dict(_pre.headers), _evil.status_code, _put.status_code)))
_old_cors = os.environ.get("NURBALA_CORS_ORIGINS")
os.environ["NURBALA_CORS_ORIGINS"] = "https://a.example, https://b.example"
check("  NURBALA_CORS_ORIGINS names the origins", sec_mod.cors_origins() == ["https://a.example", "https://b.example"])
if _old_cors is None:
    os.environ.pop("NURBALA_CORS_ORIGINS", None)
else:
    os.environ["NURBALA_CORS_ORIGINS"] = _old_cors
_t = [0.0]
_rl = sec_mod.RateLimiter(2, 10, clock=lambda: _t[0], max_keys=3)
_seq = [_rl.hit("a"), _rl.hit("a"), _rl.hit("a")]
_t[0] = 10.0
_after = _rl.hit("a")
for _k in ("b", "c", "d"):
    _rl.hit(_k)
check("  the limiter: two in ten seconds, the third waits 10, the window slides, and a fourth key "
      "pushes the oldest out",
      _seq[:2] == [None, None] and _seq[2] == 10.0 and _after is None and "a" not in _rl._events
      and len(_rl._events) == 3, str((_seq, _after, list(_rl._events))))
_cfg = (ROOT / "webapp" / "web" / "next.config.mjs").read_text(encoding="utf-8")
check("SEC-6: the site's config sends the policy in production, HSTS, no framing, nosniff, a referrer "
      "policy, a permissions policy, and no X-Powered-By",
      all(x in _cfg for x in ("Content-Security-Policy", "frame-ancestors 'none'", "object-src 'none'",
                              "Strict-Transport-Security", "X-Frame-Options", "nosniff",
                              "Referrer-Policy", "Permissions-Policy", "poweredByHeader: false",
                              "process.env.NODE_ENV === 'production'")))

# ---------------------------------------------------------------------------
print("\n20 — a model's page, as Torob gives a product one: its listings, its range, its runs")
# ---------------------------------------------------------------------------
# Predictions MKT-1..MKT-7 (2026-10-30, locked before the code), on run16 --
# served by name here, so that these rows read the Prides they were written
# for whichever corpus the site serves -- and the published runs.
from webapp.api import market as market_mod                        # noqa: E402

_run_was = os.environ.get("NURBALA_RUN")
os.environ["NURBALA_RUN"] = "run16"
_corpora_was = corpus_reader.CORPORA
corpus_mod.active.cache_clear()
market_mod.published_runs.cache_clear()
try:
    with contextlib.redirect_stdout(io.StringIO()):
        _c20 = TestClient(api.app, raise_server_exceptions=False)
    _ms = _c20.get("/api/models").json()
    _by = {m["model"]: m for m in _ms["models"]}
    check("MKT-1: one summary per model on run16, most listings first: Pride 53 (50 priced, 240 million "
          "to 1.8 billion, the middle 650 million, 1380 to 1405), Quik 10, Tiba 10 (9 priced); the envelope",
          [m["model"] for m in _ms["models"]] == ["Pride", "Quik", "Tiba"]
          and {k: _by["Pride"][k] for k in ("listings", "priced", "price_min", "price_median", "price_max",
                                            "year_min", "year_max")}
          == {"listings": 53, "priced": 50, "price_min": 240000000, "price_median": 650000000,
              "price_max": 1800000000, "year_min": 1380, "year_max": 1405}
          and (_by["Tiba"]["listings"], _by["Tiba"]["priced"]) == (10, 9)
          and _ms["corpus"]["identity"]["run_id"] == "run16", str(_ms["models"])[:400])
    _md = _c20.get("/api/model", params={"make": "Saipa", "model": "Pride"})
    _mj = _md.json()
    _prices = [o["asking_price_toman"] for o in _mj["offers"]]
    _priced_part = [p for p in _prices if p is not None]
    check("MKT-2: Pride's 53 listings, the 50 priced cheapest first and the 3 without a usable price after "
          "them; its summary as on /api/models",
          _md.status_code == 200 and len(_prices) == 53 and _priced_part == sorted(_priced_part)
          and _prices.index(None) == 50 and _mj["summary"] == _by["Pride"]
          and _mj["offers"][0]["url"].startswith("https://bama.ir/"), str(_prices[:5] + _prices[-4:]))
    _years = {y["year_jalali"]: y for y in _mj["by_year"]}
    check("  by year: a year of three priced listings or more has its middle, one of fewer only its count",
          _years[1389] == {"year_jalali": 1389, "priced": 6, "price_median": 582500000}
          and _years[1380] == {"year_jalali": 1380, "priced": 1, "price_median": None}, str(_mj["by_year"][:6]))
    _nf = _c20.get("/api/model", params={"make": "Saipa", "model": "Nope"})
    _long = _c20.get("/api/model", params={"make": "S" * 61, "model": "Pride"})
    check("  a model the corpus does not hold is 404 with the envelope and MODEL_NOT_FOUND; a name over 60 "
          "characters is 422",
          _nf.status_code == 404 and _nf.json()["fault"]["code"] == "MODEL_NOT_FOUND"
          and "corpus" in _nf.json() and _long.status_code == 422, f"{_nf.status_code} {_long.status_code}")
    check("MKT-3: one point per published run, by date, with its source, its priced count and its middle: "
          "Pride 54, 52, 53 and 50 priced on bama, 612.5, 600, 635 and 650 million; and run17, khodro45's "
          "one Pride, priced and with no middle",
          [(h["run_id"], h["collected_on"], h.get("source"), h["priced"], h["price_median"])
           for h in _mj["history"]]
          == [("run11", "2026-09-10", "bama", 54, 612500000), ("run13", "2026-10-06", "bama", 52, 600000000),
              ("run14", "2026-10-11", "bama", 53, 635000000), ("run16", "2026-10-15", "bama", 50, 650000000),
              ("run17", "2026-10-30", "khodro45", 1, None)],
          str(_mj["history"]))
    _run11 = json.loads((ROOT / "data" / "corpora" / "run11.json").read_text(encoding="utf-8"))
    _quik11 = [x for x in _run11["listings"] if x.get("model") == "Quik"]
    _quik_h = _c20.get("/api/model", params={"make": "Saipa", "model": "Quik"}).json()["history"][0]
    check("  an assignment (run11's one حواله, a Quik) is no listing of the model, in a run as in the corpus",
          any(x.get("product_class") == "assignment" for x in _quik11)
          and _quik_h["priced"] == sum(1 for x in _quik11 if x.get("product_class") == "vehicle"
                                       and x.get("asking_price_toman")
                                       and x.get("price_status") not in ("ambiguous", "negotiable", "absent")
                                       and x.get("price_kind") in (None, "cash")), str(_quik_h))
    _fake = [type("L", (), {"asking_price_toman": p, "price_status": st, "price_kind": k, "year_jalali": 1400})()
             for p, st, k in ((100_000_000, "display_confirmed", "cash"), (90_000_000, "negotiable", "cash"),
                              (80_000_000, "display_confirmed", "financing_total"), (None, "absent", "absent"))]
    _sm = market_mod.summarise("M", "X", _fake)
    check("  «priced» is the gate's reading: a negotiable status, a financing total or no number is not; one "
          "priced listing has a range and no middle",
          (_sm.listings, _sm.priced, _sm.price_min, _sm.price_max, _sm.price_median)
          == (4, 1, 100_000_000, 100_000_000, None), str(_sm))

    # SRC-1, SRC-2 (predictions of 2026-10-30, evening, locked before the
    # code): a second source's runs beside Bama's, in a directory of the
    # test's own -- the four Bama runs, named, so a corpus published later
    # does not change these rows, and two of Khodro45's made here. run17 is
    # dated between run14 and run16, so the two sources interleave.
    def _k45(run_id, on, cars):
        return {"schema": SCHEMA, "run_id": run_id, "source": "khodro45", "collected_on": on,
                "listings": [{"listing_id": f"k45-{run_id}-{i}", "make": mk, "model": md,
                              "year_jalali": 1400, "mileage_km": 40_000, "asking_price_toman": p,
                              "price_status": "display_confirmed", "price_kind": "cash",
                              "product_class": "vehicle"} for i, (mk, md, p) in enumerate(cars)]}
    with tempfile.TemporaryDirectory() as _tmp20:
        _src_dir = Path(_tmp20)
        for _rid in ("run11", "run13", "run14", "run16"):
            (_src_dir / f"{_rid}.json").write_bytes(
                (ROOT / "data" / "corpora" / f"{_rid}.json").read_bytes())
        _dena = lambda *ps: [("IKCO", "Dena", p) for p in ps]                      # noqa: E731
        for _rid, _on, _cars in (
                ("run17", "2026-10-12", _dena(1_000_000_000, 1_100_000_000, 1_200_000_000)),
                ("run18", "2026-10-31", _dena(1_050_000_000, 1_150_000_000, 1_250_000_000)
                 + [("Saipa", "Pride", p) for p in (700_000_000, 720_000_000, 760_000_000)])):
            (_src_dir / f"{_rid}.json").write_text(
                json.dumps(_k45(_rid, _on, _cars), ensure_ascii=False, indent=1), encoding="utf-8")
        corpus_reader.CORPORA = _src_dir
        corpus_mod.active.cache_clear()
        market_mod.published_runs.cache_clear()
        _h = lambda r: [(h["run_id"], h["collected_on"], h.get("source"), h["priced"],  # noqa: E731
                         h["price_median"]) for h in r.json().get("history", [])]
        _pride_h = _h(_c20.get("/api/model", params={"make": "Saipa", "model": "Pride"}))
        _quik_hs = _h(_c20.get("/api/model", params={"make": "Saipa", "model": "Quik"}))
        check("SRC-1: beside two Khodro45 runs, Pride's history is its four Bama runs and both Khodro45 "
              "ones, by date -- run17, which holds no Pride, with 0 priced; Quik's is its four Bama runs "
              "and nothing of khodro45, which never lists a Quik",
              _pride_h == [("run11", "2026-09-10", "bama", 54, 612500000),
                           ("run13", "2026-10-06", "bama", 52, 600000000),
                           ("run14", "2026-10-11", "bama", 53, 635000000),
                           ("run17", "2026-10-12", "khodro45", 0, None),
                           ("run16", "2026-10-15", "bama", 50, 650000000),
                           ("run18", "2026-10-31", "khodro45", 3, 720000000)]
              and [(r, s) for r, _on, s, _n, _m in _quik_hs]
              == [("run11", "bama"), ("run13", "bama"), ("run14", "bama"), ("run16", "bama")],
              f"{_pride_h} | {_quik_hs}")
        os.environ["NURBALA_RUN"] = "run17"
        corpus_mod.active.cache_clear()
        _dena_r = _c20.get("/api/model", params={"make": "IKCO", "model": "Dena"})
        check("SRC-2: served run17, Dena's history is run17 and run18, both khodro45, three priced in "
              "each with its middle; no Bama run, which holds no Dena, is a point",
              _dena_r.status_code == 200
              and _dena_r.json()["corpus"]["identity"]["run_id"] == "run17"
              and _h(_dena_r) == [("run17", "2026-10-12", "khodro45", 3, 1_100_000_000),
                                  ("run18", "2026-10-31", "khodro45", 3, 1_150_000_000)],
              f"{_dena_r.status_code} {_h(_dena_r)}")
        # FP8 (predictions FAR, commit A, locked before the code): a run whose
        # fourth Samand promotion held apart, served.
        _sam = _k45("run19", "2026-11-01", [("IKCO", "Samand", p) for p in
                                            (1_900_000_000, 2_100_000_000, 2_200_000_000, 247_500_000_000)])
        _sam["listings"][3]["price_status"] = "far_from_model"
        (_src_dir / "run19.json").write_text(json.dumps(_sam, ensure_ascii=False, indent=1), encoding="utf-8")
        os.environ["NURBALA_RUN"] = "run19"
        corpus_mod.active.cache_clear()
        market_mod.published_runs.cache_clear()
        _sam_r = _c20.get("/api/model", params={"make": "IKCO", "model": "Samand"})
        _sam_j = _sam_r.json() if _sam_r.status_code == 200 else {}
        _sam_s = _sam_j.get("summary") or {}
        _sam_o = [(o.get("asking_price_toman"), o.get("price_status")) for o in _sam_j.get("offers", [])]
        check("FP8: on the site a price held apart is no price -- of four Samands, three priced, from 1.9 to "
              "2.2 billion; the fourth listed after them, its status far_from_model; run19's point has three",
              _sam_r.status_code == 200
              and (_sam_s.get("listings"), _sam_s.get("priced"), _sam_s.get("price_min"), _sam_s.get("price_max"))
              == (4, 3, 1_900_000_000, 2_200_000_000)
              and _sam_o == [(1_900_000_000, "display_confirmed"), (2_100_000_000, "display_confirmed"),
                             (2_200_000_000, "display_confirmed"), (247_500_000_000, "far_from_model")]
              and [(h[0], h[3], h[4]) for h in _h(_sam_r) if h[0] == "run19"] == [("run19", 3, 2_100_000_000)],
              f"{_sam_r.status_code} {_sam_s} {_sam_o} {_h(_sam_r)}")
        os.environ.pop("NURBALA_RUN", None)
        corpus_reader.CORPORA = _corpora_was
finally:
    if _run_was is not None:
        os.environ["NURBALA_RUN"] = _run_was
    else:
        os.environ.pop("NURBALA_RUN", None)
    corpus_reader.CORPORA = _corpora_was
    corpus_mod.active.cache_clear()
    market_mod.published_runs.cache_clear()

# ---------------------------------------------------------------------------
print("\n21 — the operator's login takes a code from an authenticator app (O1)")
# ---------------------------------------------------------------------------
# Predictions A1..A7 (2026-10-30, locked before the code). The owner chose O1;
# the clock is the test's, the inbox a temporary one, and every limit and every
# spent code is cleared before and after.
from webapp.api import totp as totp_mod                            # noqa: E402

_RFC_KEY = b"12345678901234567890"
_RFC_B32 = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"
check("A1: RFC 6238 appendix B, SHA-1, eight digits, at its six times",
      [totp_mod.code_at(_RFC_KEY, t // 30, 8) for t in (59, 1111111109, 1111111111, 1234567890,
                                                        2000000000, 20000000000)]
      == ["94287082", "07081804", "14050471", "89005924", "69279037", "65353130"]
      and totp_mod.decode_secret(_RFC_B32.lower()) == _RFC_KEY)

_kept21 = (contact_mod.INBOX, contact_mod.MESSAGES, contact_mod.ADMIN_CODES.clock,
           os.environ.get("NURBALA_ADMIN_TOKEN"), os.environ.get("NURBALA_ADMIN_TOTP_SECRET"))
_T0 = 1_700_000_000
_now21 = [_T0]
_TOKEN21 = "the-right-token-0123456789"
try:
    with tempfile.TemporaryDirectory() as _tmp21:
        contact_mod.INBOX = Path(_tmp21)
        contact_mod.MESSAGES = Path(_tmp21) / "messages.jsonl"
        contact_mod.ADMIN_CODES.clock = lambda: _now21[0]
        with contextlib.redirect_stdout(io.StringIO()):
            _c21 = TestClient(api.app, raise_server_exceptions=False)

        def _open21(token=_TOKEN21, code=None):
            h = {"x-admin-token": token}
            if code is not None:
                h["x-admin-code"] = code
            return _c21.get("/api/admin/messages", headers=h).status_code

        def _fresh21(at=_T0):
            _now21[0] = at
            contact_mod.ADMIN_CODES.forget()
            contact_mod.ADMIN_FAILURES.clear()

        _code = lambda step: totp_mod.code_at(_RFC_KEY, step)          # noqa: E731
        _s0 = _T0 // 30
        _wrong = next(c for c in ("000000", "111111", "222222") if c != _code(_s0))
        os.environ["NURBALA_ADMIN_TOKEN"] = _TOKEN21
        os.environ["NURBALA_ADMIN_TOTP_SECRET"] = _RFC_B32

        _fresh21()
        _a2 = (_open21(), _open21(code=_code(_s0)), _open21(code=_wrong))
        check("A2: with a secret, the token alone is refused, the token and the step's code open, a wrong "
              "code is refused", _a2 == (401, 200, 401), str(_a2))
        _fresh21()
        _a3 = (_open21(token="wrong-token", code=_code(_s0)), _open21(code=_code(_s0)))
        check("A3: a wrong token with the right code is refused, and does not spend the code",
              _a3 == (401, 200), str(_a3))
        _fresh21()
        _a4 = [_open21(code=_code(_s0)), _open21(code=_code(_s0))]
        _fresh21(_T0 + 30)
        _a4.append(_open21(code=_code(_s0)))
        _fresh21(_T0 + 60)
        _a4.append(_open21(code=_code(_s0)))
        check("A4: a code once; the step before's code is taken, a code two steps old is not",
              _a4 == [200, 401, 200, 401], str(_a4))
        # A header carries no Persian digit -- httpx will not encode one and a
        # browser's fetch refuses to send one -- so the page sends the code's
        # digits in ASCII (lib/format.ts asciiDigits, held by the screens
        # suite), and the verifier reads Persian and Arabic-Indic digits for
        # whatever reaches it another way.
        _fresh21()
        _fa = _code(_s0).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))
        _ar = _code(_s0 + 1).translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))
        _now21[0] = _T0 + 30
        check("A5: a code in Persian digits, and the next in Arabic-Indic ones, are read as their digits",
              contact_mod.ADMIN_CODES.check(_RFC_KEY, _fa) is True
              and contact_mod.ADMIN_CODES.check(_RFC_KEY, _ar) is True, f"{_fa} {_ar}")

        _fresh21()
        os.environ.pop("NURBALA_ADMIN_TOTP_SECRET", None)
        _off = (_open21(), _c21.get("/api/admin/status").json().get("second_factor"))
        _bad = []
        for _secret in ("not base32 !", "GEZDGNBV"):
            os.environ["NURBALA_ADMIN_TOTP_SECRET"] = _secret
            _fresh21()
            _bad.append((_open21(code=_code(_s0)), _c21.get("/api/admin/status").json().get("second_factor")))
        check("A6: no secret, the token alone opens and the status says «off»; a secret that is not base32, "
              "or is under 128 bits, opens nothing and the status says «unreadable»",
              _off == (200, "off") and _bad == [(401, "unreadable")] * 2, str((_off, _bad)))

        os.environ["NURBALA_ADMIN_TOTP_SECRET"] = _RFC_B32
        _fresh21()
        _a7 = [_open21(code=_wrong) for _ in range(10)] + [_open21(code=_code(_s0))]
        check("A7: ten wrong codes with the right token are ten failures; the next try is 429 even with the "
              "right code", _a7 == [401] * 10 + [429], str(_a7))
finally:
    contact_mod.INBOX, contact_mod.MESSAGES, contact_mod.ADMIN_CODES.clock = _kept21[:3]
    for _k, _v in zip(("NURBALA_ADMIN_TOKEN", "NURBALA_ADMIN_TOTP_SECRET"), _kept21[3:]):
        if _v is None:
            os.environ.pop(_k, None)
        else:
            os.environ[_k] = _v
    contact_mod.ADMIN_CODES.forget()
    contact_mod.ADMIN_FAILURES.clear()

# ---------------------------------------------------------------------------
print("\n22 — a seller logs in with a code by SMS, and the session is a cookie (A1, step 2)")
# ---------------------------------------------------------------------------
# Predictions L1..L12 (2026-10-30, locked before the code). The store is a
# temporary SQLite file, the provider the fake, the clock the test's; each
# row starts two days on, so no limit carries over from the row before.
import hashlib as _hashlib                                         # noqa: E402

from webapp.api import accounts as accounts_mod                    # noqa: E402
from webapp.api import sms as sms_mod                              # noqa: E402
from webapp.api.store import TABLES as _TABLES                     # noqa: E402
from webapp.api.store import open_store as _open_store             # noqa: E402

_ENV22 = ("DATABASE_URL", "NURBALA_STORE_SECRET", "NURBALA_SMS_PROVIDER", "NURBALA_SITE_ORIGINS")
_kept22 = ({k: os.environ.get(k) for k in _ENV22}, accounts_mod.CLOCK)
_now22 = [1_700_000_000]
_O = {"origin": "https://testserver"}
try:
    with tempfile.TemporaryDirectory() as _tmp22:
        for _k in _ENV22:
            os.environ.pop(_k, None)
        accounts_mod.CLOCK = lambda: _now22[0]
        with contextlib.redirect_stdout(io.StringIO()):
            _c22 = TestClient(api.app, base_url="https://testserver", raise_server_exceptions=False)
        _URL22 = f"sqlite:///{_tmp22}/store.sqlite3"

        def _on22(sms_on=True):
            os.environ["DATABASE_URL"] = _URL22
            os.environ["NURBALA_STORE_SECRET"] = "made-up-for-the-suites-fedcba9876543210"
            if sms_on:
                os.environ["NURBALA_SMS_PROVIDER"] = "fake"
            else:
                os.environ.pop("NURBALA_SMS_PROVIDER", None)

        def _fresh22():
            _now22[0] += 2 * 86400
            _c22.cookies.clear()

        def _ask(phone, headers=_O):
            return _c22.post("/api/account/code", json={"phone": phone}, headers=headers)

        def _sent():
            return re.search(r"\d{6}", sms_mod.FAKE.outbox[-1][1]).group()

        def _in(phone, code):
            return _c22.post("/api/account/login", json={"phone": phone, "code": code}, headers=_O)

        def _token(r):
            m = re.search(r"nurbala_session=([^;]+)", r.headers.get("set-cookie", ""))
            return m.group(1) if m else None

        def _me(token):
            return _c22.get("/api/account/me", headers={"cookie": f"nurbala_session={token}"}).status_code

        def _log_in(phone):
            _ask(phone)
            return _token(_in(phone, _sent()))

        def _db():
            return _open_store(_URL22, os.environ["NURBALA_STORE_SECRET"], migrate=False)

        _st0 = _c22.get("/api/account/status").json()
        _r1a = _ask("09120000101")
        _on22(sms_on=False)
        _st1 = _c22.get("/api/account/status").json()
        _r1b = _ask("09120000101")
        os.environ["DATABASE_URL"] = "postgresql://u:pw@db.example/x"
        os.environ["NURBALA_SMS_PROVIDER"] = "fake"
        _pg_fake = (sms_mod.provider(), sms_mod.state())
        _on22()
        _st2 = _c22.get("/api/account/status").json()
        check("L1: no store, 503 STORE_OFF; a store and no provider, 503 SMS_OFF; the fake is refused in front of a "
              "Postgres store; /status says which",
              (_r1a.status_code, _r1a.json()["detail"]["code"]) == (503, "STORE_OFF")
              and (_r1b.status_code, _r1b.json()["detail"]["code"]) == (503, "SMS_OFF")
              and _pg_fake == (None, "refused")
              and (_st0, _st1, _st2) == ({"store": "off", "sms": "off"}, {"store": "on", "sms": "off"},
                                         {"store": "on", "sms": "fake"}),
              str((_r1a.json(), _r1b.json(), _pg_fake, _st0, _st1, _st2)))

        _fresh22()
        _n2 = len(sms_mod.FAKE.outbox)
        _r2 = [_ask(p).status_code for p in ("02112345678", "0912345678", "شماره‌ام")]
        check("L2: a phone that is not a mobile number is 422, and no SMS is sent",
              _r2 == [422, 422, 422] and len(sms_mod.FAKE.outbox) == _n2, str(_r2))

        _fresh22()
        _MEMBER, _STRANGER = "09120000103", "09120000104"
        _log_in(_MEMBER)
        _fresh22()
        _r3m, _r3s = _ask(_MEMBER), _ask(_STRANGER)
        _last2 = sms_mod.FAKE.outbox[-2:]
        check("L3: a code request answers a member and a stranger alike, status and body, and each gets one SMS "
              "«کد ورود نوربالا: NNNNNN»",
              (_r3m.status_code, _r3m.content) == (_r3s.status_code, _r3s.content) == (200, _r3s.content)
              and _r3s.json() == {"sent": True, "seconds": 120}
              and [ph for ph, _ in _last2] == [_MEMBER, _STRANGER]
              and all(re.fullmatch(r"کد ورود نوربالا: \d{6}", t) for _, t in _last2), str((_r3m.content, _last2)))

        _fresh22()
        _ask("09120000105")
        _r4 = _in("09120000105", _sent())
        _sc = _r4.headers.get("set-cookie", "")
        _t4 = _token(_r4)
        _db4 = _db()
        _held = _db4.rows("SELECT token_sha256 FROM sessions")
        _db4.close()
        check("L4: the right code is 200, and the cookie is HttpOnly, Secure, SameSite=Lax, Path=/ and 30 days; "
              "/me with it gives the phone; the store holds the token's SHA-256, not the token",
              _r4.status_code == 200 and _r4.json() == {"phone": "09120000105", "created": True}
              and all(a in _sc for a in ("HttpOnly", "Secure", "SameSite=lax", "Path=/", "Max-Age=2592000"))
              and _me(_t4) == 200
              and _c22.get("/api/account/me", headers={"cookie": f"nurbala_session={_t4}"}).json() == {"phone": "09120000105"}
              and {"token_sha256": _hashlib.sha256(_t4.encode()).hexdigest()} in _held
              and all(_t4 not in str(r) for r in _held), _sc)

        _fresh22()
        _ask("09120000106")
        _c5 = _sent()
        _r5 = [_in("09120000106", _c5).status_code, _in("09120000106", _c5).status_code]
        _ask("09120000106")
        _now22[0] += 121
        _r5.append(_in("09120000106", _sent()).status_code)
        _fresh22()
        _ask("09120000106")
        _old5 = _sent()
        _ask("09120000106")
        _new5 = _sent()
        if _new5 == _old5:
            _ask("09120000106")
            _new5 = _sent()
        _r5 += [_in("09120000106", _old5).status_code, _in("09120000106", _new5).status_code]
        check("L5: a code is taken once; one 121 seconds old is not; a new code replaces the one before",
              _r5 == [200, 401, 401, 401, 200], str(_r5))

        _fresh22()
        _ask("09120000107")
        _c6 = _sent()
        _w6 = next(c for c in ("000000", "111111", "222222") if c != _c6)
        _r6 = [_in("09120000107", _w6) for _ in range(5)] + [_in("09120000107", _c6)]
        _never = _in("09120000999", "123456")
        check("L6: five wrong codes kill the code, the right one after them included; a wrong, a dead and a "
              "never-sent code get the same 401",
              [r.status_code for r in _r6] == [401] * 6
              and _r6[0].content == _r6[5].content == _never.content and _never.status_code == 401,
              str([r.status_code for r in _r6]))

        _fresh22()
        _r7m = [_ask(_MEMBER) for _ in range(4)]
        _r7s = [_ask(_STRANGER) for _ in range(4)]
        _r7p = _ask("09120000108")
        _db7 = _db()
        _att = _db7.rows("SELECT kind, who_key FROM attempts")
        _db7.close()
        check("L7: a fourth code for one phone in 15 minutes is 429 with Retry-After, member or stranger; a "
              "seventh from one address in an hour is 429 for a third phone; the limits are rows of attempts, "
              "keyed, no phone or address in clear",
              [r.status_code for r in _r7m] == [200, 200, 200, 429] == [r.status_code for r in _r7s]
              and _r7m[3].headers.get("retry-after") and _r7m[3].content == _r7s[3].content
              and _r7p.status_code == 429
              and {a["kind"] for a in _att} >= {"code_phone", "code_address", "code_all"}
              and all(re.fullmatch(r"[0-9a-f]{64}|all", a["who_key"]) for a in _att),
              str(([r.status_code for r in _r7m], [r.status_code for r in _r7s], _r7p.status_code)))

        _fresh22()
        _r8 = [_ask("09120000109", headers={}).status_code,
               _ask("09120000109", headers={"origin": "https://evil.example"}).status_code,
               _ask("09120000109").status_code]
        os.environ["NURBALA_SITE_ORIGINS"] = "https://nurbala.example"
        _r8 += [_ask("09120000109").status_code,
                _ask("09120000109", headers={"origin": "https://nurbala.example"}).status_code]
        os.environ.pop("NURBALA_SITE_ORIGINS", None)
        check("L8: a POST with no Origin, or another site's, is 403; the site's own is served; with "
              "NURBALA_SITE_ORIGINS set, only those are the site's",
              _r8 == [403, 403, 200, 403, 200], str(_r8))

        _fresh22()
        _t9 = _log_in("09120000110")
        _r9 = _c22.post("/api/account/logout", headers={**_O, "cookie": f"nurbala_session={_t9}"})
        _db9 = _db()
        _left9 = _db9.row("SELECT COUNT(*) AS n FROM sessions WHERE token_sha256 = ?",
                          (_hashlib.sha256(_t9.encode()).hexdigest(),))["n"]
        _db9.close()
        check("L9: logout deletes the session, so the cookie opens nothing, and the answer clears the cookie",
              _r9.status_code == 200 and _me(_t9) == 401 and _left9 == 0
              and "Max-Age=0" in _r9.headers.get("set-cookie", ""), _r9.headers.get("set-cookie", ""))

        _fresh22()
        _t10a = _log_in("09120000111")
        _now22[0] += 30 * 86400 + 1
        _r10 = [_me(_t10a)]
        _fresh22()
        _t10b = _log_in("09120000112")
        _now22[0] += 29 * 86400
        _r10.append(_me(_t10b))
        _now22[0] += 29 * 86400
        _r10.append(_me(_t10b))
        _db10 = _db()
        _rows10 = [_db10.row("SELECT COUNT(*) AS n FROM sessions WHERE token_sha256 = ?",
                             (_hashlib.sha256(t.encode()).hexdigest(),))["n"] for t in (_t10a, _t10b)]
        _db10.close()
        check("L10: a session unused for 30 days is refused and deleted; one used within them is kept, and its "
              "last use moves with it",
              _r10 == [401, 200, 200] and _rows10 == [0, 1], str((_r10, _rows10)))

        _fresh22()
        _r11 = [_c22.post("/api/account/delete", headers=_O).status_code]
        _t11 = _log_in("09120000113")
        _db11 = _db()
        _id11 = _db11.row("SELECT id FROM accounts WHERE phone = ?", ("09120000113",))["id"]
        _db11.close()
        _r11.append(_c22.post("/api/account/delete", headers={**_O, "cookie": f"nurbala_session={_t11}"}).status_code)
        _db11 = _db()
        _gone11 = (_db11.row("SELECT COUNT(*) AS n FROM accounts WHERE phone = ?", ("09120000113",))["n"],
                   _db11.row("SELECT COUNT(*) AS n FROM sessions WHERE account_id = ?", (_id11,))["n"])
        _db11.close()
        _fresh22()
        _ask("09120000113")
        _again11 = _in("09120000113", _sent()).json()
        check("L11: «حذف حساب» needs a session; it deletes the account and its sessions; the number can make "
              "a new account after",
              _r11 == [401, 200] and _gone11 == (0, 0) and _me(_t11) == 401
              and _again11 == {"phone": "09120000113", "created": True}, str((_r11, _gone11, _again11)))

        # A keyed hash is 64 hex characters, and one in a few hundred holds «09»
        # and nine decimal digits by chance; so a number in clear is one the
        # section used, or one no hex character stands beside.
        _used = set(re.findall(r"09120000\d{3}", open(__file__, encoding="utf-8").read()))
        _db12 = _db()
        _clear = []
        for _t in _TABLES:
            for _row in _db12.rows(f"SELECT * FROM {_t}"):
                for _col, _v in _row.items():
                    if (_t, _col) != ("accounts", "phone") and (
                            any(u in str(_v) for u in _used)
                            or re.search(r"(?<![0-9a-fA-F])09\d{9}(?![0-9a-fA-F])", str(_v))):
                        _clear.append((_t, _col))
        _nowhere = _db12.row("SELECT COUNT(*) AS n FROM accounts WHERE phone = ?", (_STRANGER,))["n"]
        _db12.close()
        check("L12: after every flow above, no table but accounts holds a phone number in clear, and the "
              "number that never logged in is nowhere",
              not _clear and _nowhere == 0, str((_clear, _nowhere)))

        # The site reaches the API through its own rewrite (next.config.mjs):
        # the API sees its own host in Host and the site's in X-Forwarded-Host.
        _fresh22()
        _via = {"host": "127.0.0.1:8000", "x-forwarded-host": "nurbala.example"}
        _r13 = [_ask("09120000114", headers={**_via, "origin": "https://nurbala.example"}).status_code,
                _ask("09120000114", headers={**_via, "origin": "https://evil.example"}).status_code,
                _ask("09120000114", headers={**_via, "origin": "http://127.0.0.1:8000"}).status_code]
        check("L13: through the site's rewrite, Host the API's and X-Forwarded-Host the site's, a POST with the "
              "site's Origin is served, and one with another's, or the API's own, is 403",
              _r13 == [200, 403, 403], str(_r13))
finally:
    for _k, _v in _kept22[0].items():
        if _v is None:
            os.environ.pop(_k, None)
        else:
            os.environ[_k] = _v
    accounts_mod.CLOCK = _kept22[1]

# ---------------------------------------------------------------------------
print("\n23 — a seller's listing: the server's rules, the operator's turn, and the number only on a press")
# ---------------------------------------------------------------------------
# Predictions P1..P12 (2026-10-30, locked before the code). The operator's
# view is step 4; until it exists, a row that needs a listing approved does
# the operator's two writes in the store itself (_approve).
from webapp.api import listings as listings_mod                    # noqa: E402

_models_before = TestClient(api.app).get("/api/models").json()
_model_before = TestClient(api.app).get("/api/model", params={"make": "Saipa", "model": "Pride"}).json()
_kept23 = ({k: os.environ.get(k) for k in _ENV22}, accounts_mod.CLOCK)
_now23 = [1_800_000_000]
try:
    with tempfile.TemporaryDirectory() as _tmp23:
        for _k in _ENV22:
            os.environ.pop(_k, None)
        _URL23 = f"sqlite:///{_tmp23}/store.sqlite3"
        os.environ.update(DATABASE_URL=_URL23, NURBALA_STORE_SECRET="made-up-for-the-suites-0a1b2c3d4e5f6789",
                          NURBALA_SMS_PROVIDER="fake")
        accounts_mod.CLOCK = lambda: _now23[0]
        with contextlib.redirect_stdout(io.StringIO()):
            _c23 = TestClient(api.app, base_url="https://testserver", raise_server_exceptions=False)

        def _st23():
            return _open_store(_URL23, os.environ["NURBALA_STORE_SECRET"], migrate=False)

        def _seller23(phone):
            """A logged-in seller: the cookie header to send."""
            _now23[0] += 2 * 86400
            _c23.post("/api/account/code", json={"phone": phone}, headers=_O)
            r = _c23.post("/api/account/login", json={"phone": phone, "code": _sent()}, headers=_O)
            # the client keeps no session of its own: each request says whose it is
            _c23.cookies.clear()
            return {**_O, "cookie": f"nurbala_session={_token(r)}"}

        _GOOD = dict(make="Saipa", model="Pride", trim="131 SE", year_jalali=1395, mileage_km=120000,
                     price_toman=350000000, province="قم", city="قم", gearbox="manual", fuel="petrol",
                     color="سفید", body="intact", description="ماشین تمیز، بیمه دارد", show_phone=True)

        def _post(path, h, body=None):
            return _c23.post(path, json=body, headers=h) if body is not None else _c23.post(path, headers=h)

        def _approve(lid):
            st = _st23()
            v = st.row("SELECT MAX(id) AS v FROM listing_versions WHERE listing_id = ?", (lid,))["v"]
            st.execute("UPDATE listing_versions SET review = 'approved', reviewed_at = ? WHERE id = ?",
                       (_now23[0], v))
            st.execute("UPDATE listings SET live_version = ? WHERE id = ?", (v, lid))
            st.close()

        def _public_ids(q=""):
            return [x["id"] for x in _c23.get(f"/api/listings{q}").json()["listings"]]

        _h1 = _seller23("09120000201")
        _broken = {"year_jalali": {"year_jalali": 1299}, "year_jalali+": {"year_jalali": 1407},
                   "mileage_km": {"mileage_km": -1}, "mileage_km+": {"mileage_km": 2_000_001},
                   "mileage_km0": {"mileage_km": 0}, "price_toman": {"price_toman": 9_999_999},
                   "price_toman2": {"negotiable": True}, "price_toman0": {"price_toman": None},
                   "province": {"province": "کرج"}, "gearbox": {"gearbox": "cvt"}, "body": {"body": "unknown"},
                   "description": {"description": "زنگ بزن ۰۹۱۲۳۴۵۶۷۸۹"},
                   "description+": {"description": "عکس‌ها در instagram"},
                   "description1001": {"description": "ب" * 1001},
                   "make": {"make": "پژو 0912 345 6789"}}
        _named = {k: _post("/api/listings", _h1, {**_GOOD, **v}) for k, v in _broken.items()}
        _wrong = {k: r.json() for k, r in _named.items()
                  if r.status_code != 422 or re.sub(r"[+\d]+$", "", k) not in r.json()["detail"]["faults"]}
        _r1 = _post("/api/listings", _h1, _GOOD)
        check("P1: a listing that keeps every rule is 200 and pending; fifteen that break one are 422, each naming "
              "its field",
              _r1.status_code == 200 and _r1.json()["review"] == "pending" and not _wrong, str((_r1.json(), _wrong)))
        _L1 = _r1.json().get("id")

        _p2 = (_post("/api/listings", _O, _GOOD).status_code,
               _post("/api/listings", {"cookie": _h1["cookie"]}, _GOOD).status_code,
               _c23.get("/api/listings/mine").status_code)
        check("P2: without a session a listing is 401, without the site's Origin 403", _p2 == (401, 403, 401), str(_p2))

        _p3 = [_post("/api/listings", _h1, _GOOD).status_code, _post(f"/api/listings/{_L1}/delete", _h1).status_code]
        _r3 = _post("/api/listings", _h1, _GOOD)
        _p3.append(_r3.status_code)
        _L1 = _r3.json().get("id")
        check("P3: a second active listing for one number is 409; once the first is deleted, a new one is taken",
              _p3 == [409, 200, 200], str(_p3))

        _mine4 = _c23.get("/api/listings/mine", headers=_h1).json()["listings"]
        check("P4: a new listing is the seller's, pending, and nobody else's to see",
              [(x["id"], x["live"], x["pending"]["price_toman"]) for x in _mine4] == [(_L1, None, 350000000)]
              and _L1 not in _public_ids() and _c23.get(f"/api/listings/{_L1}").status_code == 404, str(_mine4))

        _approve(_L1)
        _h5 = _seller23("09120000205")
        _L5 = _post("/api/listings", _h5, {**_GOOD, "show_phone": False, "model": "Tiba"}).json().get("id")
        _approve(_L5)
        _pub = _c23.get("/api/listings")
        _one = _c23.get(f"/api/listings/{_L1}")
        _no5 = _post(f"/api/listings/{_L5}/reveal", _O)
        check("P5: approved, it is public with has_phone; neither the list nor the listing holds the number; one "
              "whose seller did not tick «نمایش شماره» says has_phone false and reveals nothing",
              _L1 in _public_ids() and _one.json()["has_phone"] is True
              and "09120000201" not in _pub.text and "09120000201" not in _one.text
              and "show_phone" not in _one.json() and _c23.get(f"/api/listings/{_L5}").json()["has_phone"] is False
              and _no5.status_code == 404, str((_one.json(), _no5.status_code)))

        _e1 = _post(f"/api/listings/{_L1}/edit", _h1, {**_GOOD, "price_toman": 340000000})
        _e2 = _post(f"/api/listings/{_L1}/edit", _h1, {**_GOOD, "price_toman": 330000000})
        _st6 = _st23()
        _pend6 = _st6.rows("SELECT price_toman FROM listing_versions WHERE listing_id = ? AND review = 'pending'", (_L1,))
        _st6.close()
        _m6 = next((x for x in _c23.get("/api/listings/mine", headers=_h1).json()["listings"] if x["id"] == _L1),
                   {"live": {}, "pending": {}})
        check("P6: an edit waits as a new version while the approved one stays public; a second edit replaces "
              "the first",
              _e1.status_code == _e2.status_code == 200 and _c23.get(f"/api/listings/{_L1}").json()["price_toman"] == 350000000
              and ((_m6["live"] or {}).get("price_toman"), (_m6["pending"] or {}).get("price_toman")) == (350000000, 330000000)
              and _pend6 == [{"price_toman": 330000000}], str((_m6, _pend6)))

        _now23[0] += 2 * 86400
        _r7 = _post(f"/api/listings/{_L1}/reveal", _O)
        _st7 = _st23()
        _counted = _st7.row("SELECT COUNT(*) AS n FROM reveals WHERE listing_id = ?", (_L1,))["n"]
        _st7.close()
        _more = [_post(f"/api/listings/{_L1}/reveal", _O).status_code for _ in range(10)]
        _now23[0] += 2 * 86400
        _st7 = _st23()
        _st7.execute("UPDATE listings SET held = 1 WHERE id = ?", (_L1,))
        _st7.close()
        _held7 = _post(f"/api/listings/{_L1}/reveal", _O).status_code
        _st7 = _st23()
        _st7.execute("UPDATE listings SET held = 0 WHERE id = ?", (_L1,))
        _st7.close()
        _h7 = _seller23("09120000207")
        _L7 = _post("/api/listings", _h7, {**_GOOD, "model": "Quik"}).json().get("id")
        _unseen7 = _post(f"/api/listings/{_L7}/reveal", _O).status_code
        check("P7: the reveal gives the number, uncached and counted; the eleventh from one address in an hour is "
              "429; a listing taken down by reports, and one not yet approved, reveal nothing",
              _r7.status_code == 200 and _r7.json() == {"phone": "09120000201"}
              and _r7.headers.get("cache-control") == "no-store" and _counted == 1
              and _more == [200] * 9 + [429] and _held7 == 404 and _unseen7 == 404,
              str((_r7.status_code, _counted, _more, _held7, _unseen7)))

        _h8 = _seller23("09120000208")
        _L8 = _post("/api/listings", _h8, {**_GOOD, "model": "Saina"}).json().get("id")
        _approve(_L8)
        _t8 = _now23[0]
        _now23[0] += 10 * 86400
        _r8 = _post(f"/api/listings/{_L8}/renew", _h8).json().get("ends_at", 0)
        # the seller looks in midway: a session unused for 30 days would be gone (L10)
        _now23[0] += 20 * 86400
        _c23.get("/api/listings/mine", headers=_h8)
        _now23[0] += 11 * 86400
        _gone8 = _L8 not in _public_ids()
        _back8 = (_post(f"/api/listings/{_L8}/renew", _h8).status_code, _L8 in _public_ids())
        _now23[0] += 20 * 86400
        _c23.get("/api/listings/mine", headers=_h8)
        _now23[0] += 11 * 86400
        _L8b = _post("/api/listings", _h8, {**_GOOD, "model": "Shahin"}).json().get("id")
        _no8 = _post(f"/api/listings/{_L8}/renew", _h8).status_code
        check("P8: a renewal gives 30 days from now; an ended listing leaves the public list and its renewal within "
              "90 days brings it back; an ended one is not renewed while another of the account's is active",
              _r8 == _t8 + 10 * 86400 + 30 * 86400 and _gone8 and _back8 == (200, True) and _no8 == 409
              and _L8b is not None, str((_r8 - _t8, _gone8, _back8, _no8)))

        _h1 = _seller23("09120000201")              # weeks have passed: a new session
        _st9 = _st23()
        _v9 = _st9.row("SELECT COUNT(*) AS n FROM listing_versions WHERE listing_id = ?", (_L1,))["n"]
        _st9.close()
        _d9 = _post(f"/api/listings/{_L1}/delete", _h1).status_code
        _st9 = _st23()
        _left9 = [_st9.row(f"SELECT COUNT(*) AS n FROM {t} WHERE {c} = ?", (_L1,))["n"]
                  for t, c in (("listings", "id"), ("listing_versions", "listing_id"), ("reveals", "listing_id"))]
        _st9.close()
        check("P9: a seller deletes a listing and it is gone -- its versions and its reveals too -- and public 404",
              _v9 >= 2 and _d9 == 200 and _left9 == [0, 0, 0] and _c23.get(f"/api/listings/{_L1}").status_code == 404,
              str((_v9, _d9, _left9)))

        _st10 = _st23()
        _ended10 = _st10.row("SELECT COUNT(*) AS n FROM listings WHERE id = ?", (_L8,))["n"]
        _st10.close()
        _now23[0] += 91 * 86400
        _public_ids()
        _st10 = _st23()
        _after10 = _st10.row("SELECT COUNT(*) AS n FROM listings WHERE id = ?", (_L8,))["n"]
        _st10.close()
        check("P10: a listing more than 90 days past its end is deleted at the next public list",
              (_ended10, _after10) == (1, 0), str((_ended10, _after10)))

        _st11 = _st23()
        _t11 = _now23[0]
        for _i in range(52):
            _a = _st11.create_account(f"0913{_i:07d}")
            _lid = _st11.insert("INSERT INTO listings (account_id, created_at, ends_at) VALUES (?, ?, ?)",
                                (_a, _t11, _t11 + 86400))
            _vid = _st11.insert("INSERT INTO listing_versions (listing_id, created_at, make, model, year_jalali, "
                                "mileage_km, price_toman, province, review, reviewed_at) "
                                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'approved', ?)",
                                (_lid, _t11, "IKCO", "Dena" if _i < 3 else "Samand", 1400, 50000, 900000000, "قم", _t11))
            _st11.execute("UPDATE listings SET live_version = ? WHERE id = ?", (_vid, _lid))
        _st11.close()
        _r11 = _c23.get("/api/listings?limit=500").json()
        _dena = _public_ids("?make=IKCO&model=Dena")
        check("P11: the public list gives at most 50 however many are asked for, and filters by make and model",
              len(_r11["listings"]) == 50 and _r11["limit"] == 50 and len(_dena) == 3
              and len(_public_ids("?make=IKCO&model=Samand&limit=50")) == 49, str((len(_r11["listings"]), len(_dena))))

        _models_after = _c23.get("/api/models").json()
        _model_after = _c23.get("/api/model", params={"make": "Saipa", "model": "Pride"}).json()
        check("P12: listings sellers post reach no answer of the decision API: /api/models and /api/model are what "
              "they are with the store empty",
              _models_after == _models_before and _model_after == _model_before,
              str((len(json.dumps(_models_after)), len(json.dumps(_models_before)))))
finally:
    for _k, _v in _kept23[0].items():
        if _v is None:
            os.environ.pop(_k, None)
        else:
            os.environ[_k] = _v
    accounts_mod.CLOCK = _kept23[1]

# ---------------------------------------------------------------------------
print("\n24 — the operator approves, rejects and removes; three reports take a listing down")
# ---------------------------------------------------------------------------
# Predictions R1..R10 (2026-10-30, locked before the code). The operator
# opens with the token alone here (no TOTP secret set: A6); the addresses a
# report comes from are told apart by X-Forwarded-For, which the API reads
# only where NURBALA_TRUST_PROXY=1 says a proxy sets it.
_ENV24 = _ENV22 + ("NURBALA_ADMIN_TOKEN", "NURBALA_ADMIN_TOTP_SECRET", "NURBALA_TRUST_PROXY")
_kept24 = ({k: os.environ.get(k) for k in _ENV24}, accounts_mod.CLOCK)
_now24 = [1_900_000_000]
try:
    with tempfile.TemporaryDirectory() as _tmp24:
        for _k in _ENV24:
            os.environ.pop(_k, None)
        _URL24 = f"sqlite:///{_tmp24}/store.sqlite3"
        os.environ.update(DATABASE_URL=_URL24, NURBALA_STORE_SECRET="made-up-for-the-suites-99aa88bb77cc66dd",
                          NURBALA_SMS_PROVIDER="fake", NURBALA_ADMIN_TOKEN="the-operators-token-24-0123456789",
                          NURBALA_TRUST_PROXY="1")
        accounts_mod.CLOCK = lambda: _now24[0]
        contact_mod.ADMIN_FAILURES.clear()
        with contextlib.redirect_stdout(io.StringIO()):
            _c24 = TestClient(api.app, base_url="https://testserver", raise_server_exceptions=False)
        _A = {"x-admin-token": "the-operators-token-24-0123456789"}

        def _seller24(phone):
            _now24[0] += 2 * 86400
            _c24.post("/api/account/code", json={"phone": phone}, headers=_O)
            r = _c24.post("/api/account/login", json={"phone": phone, "code": _sent()}, headers=_O)
            _c24.cookies.clear()
            return {**_O, "cookie": f"nurbala_session={_token(r)}"}

        def _pending():
            return _c24.get("/api/admin/listings/pending", headers=_A).json()["pending"]

        def _ids24(q=""):
            return [x["id"] for x in _c24.get(f"/api/listings{q}").json()["listings"]]

        def _report(lid, n, reason="spam"):
            return _c24.post(f"/api/listings/{lid}/report", json={"reason": reason},
                             headers={**_O, "x-forwarded-for": f"198.51.100.{n}"})

        def _last(h, lid):
            m = _c24.get("/api/listings/mine", headers=h).json()["listings"]
            return next((x for x in m if x["id"] == lid), {})

        _r1 = (_c24.get("/api/admin/listings/pending").status_code,
               _c24.get("/api/admin/listings/pending", headers={"x-admin-token": "wrong"}).status_code,
               _c24.get("/api/admin/listings/pending", headers=_A).status_code,
               _c24.post("/api/admin/listings/versions/1/approve").status_code)
        check("R1: the operator's listings need the operator's token: none or a wrong one 401, the right one 200",
              _r1 == (401, 401, 200, 401), str(_r1))

        _hA, _hB = _seller24("09120000301"), _seller24("09120000302")
        _LA = _c24.post("/api/listings", json={**_GOOD, "model": "Pride"}, headers=_hA).json().get("id")
        _now24[0] += 60
        _LB = _c24.post("/api/listings", json={**_GOOD, "model": "Tiba"}, headers=_hB).json().get("id")
        _p2 = _pending()
        _vA = next((x["version"] for x in _p2 if x["listing"] == _LA), None)
        _c24.post(f"/api/admin/listings/versions/{_vA}/approve", headers=_A)
        _now24[0] += 60
        _c24.post(f"/api/listings/{_LA}/edit", json={**_GOOD, "model": "Pride", "price_toman": 320000000}, headers=_hA)
        _p2 = _pending()
        _raw2 = _c24.get("/api/admin/listings/pending", headers=_A).text
        check("R2: pending holds every waiting version, oldest first, each marked a first version or an edit, "
              "and no seller's number",
              [(x["listing"], x["kind"]) for x in _p2] == [(_LB, "first"), (_LA, "edit")]
              and "0912000030" not in _raw2, str([(x["listing"], x["kind"]) for x in _p2]))

        _vB = _p2[0]["version"]
        _a3 = _c24.post(f"/api/admin/listings/versions/{_vB}/approve", headers=_A).status_code
        _again3 = _c24.post(f"/api/admin/listings/versions/{_vB}/approve", headers=_A).status_code
        check("R3: approving a first version makes the listing public; approving it again is 409",
              _a3 == 200 and _LB in _ids24() and _again3 == 409
              and (_last(_hB, _LB).get("live") or {}).get("model") == "Tiba", str((_a3, _again3)))

        _vA2 = _p2[1]["version"]
        _c24.post(f"/api/admin/listings/versions/{_vA2}/approve", headers=_A)
        _st4 = _open_store(_URL24, os.environ["NURBALA_STORE_SECRET"], migrate=False)
        _rev4 = {r["id"]: r["review"] for r in _st4.rows("SELECT id, review FROM listing_versions WHERE listing_id = ?",
                                                         (_LA,))}
        _st4.close()
        check("R4: approving an edit puts its fields on the public listing, and the version before is superseded",
              _c24.get(f"/api/listings/{_LA}").json().get("price_toman") == 320000000
              and _rev4 == {_vA: "superseded", _vA2: "approved"}, str(_rev4))

        _c24.post(f"/api/listings/{_LA}/edit", json={**_GOOD, "model": "Pride", "price_toman": 99_000_000}, headers=_hA)
        _vA3 = next(x["version"] for x in _pending() if x["listing"] == _LA)
        _no5 = (_c24.post(f"/api/admin/listings/versions/{_vA3}/reject", json={"reason": "  "}, headers=_A).status_code,
                _c24.post(f"/api/admin/listings/versions/{_vA3}/reject", json={}, headers=_A).status_code)
        _r5 = _c24.post(f"/api/admin/listings/versions/{_vA3}/reject",
                        json={"reason": "قیمت با خودرو نمی‌خواند"}, headers=_A).status_code
        check("R5: a rejection needs a reason (422 without one); the seller reads it; a rejected edit leaves the "
              "approved version public",
              _no5 == (422, 422) and _r5 == 200
              and _last(_hA, _LA).get("last_review") == {"review": "rejected", "reason": "قیمت با خودرو نمی‌خواند"}
              and _c24.get(f"/api/listings/{_LA}").json().get("price_toman") == 320000000, str((_no5, _r5)))

        _bad6 = _report(_LB, 1, reason="ugly").status_code
        _six = [_report(_LB, 1).status_code, _report(_LB, 1).status_code, _report(_LB, 2, "fake").status_code]
        _before6 = _LB in _ids24()
        _third = _report(_LB, 3, "fake").status_code
        _held6 = _c24.get("/api/admin/listings/held", headers=_A).json()["held"]
        check("R6: a report is a reason from the list (422 otherwise); one address counts once; the third address "
              "takes the listing down -- off the list, no reveal -- and the operator sees the reports by reason",
              _bad6 == 422 and _six == [200, 200, 200] and _before6 and _third == 200 and _LB not in _ids24()
              and _c24.post(f"/api/listings/{_LB}/reveal", headers=_O).status_code == 404
              and [(h["listing"], h["reports"]) for h in _held6] == [(_LB, {"spam": 1, "fake": 2})],
              str((_bad6, _six, _third, _held6)))

        _rel = _c24.post(f"/api/admin/listings/{_LB}/release", headers=_A).status_code
        _back7 = _LB in _ids24()
        _report(_LB, 4)
        check("R7: released, the listing is public again, its reports gone, and one new report does not take it "
              "down", _rel == 200 and _back7 and _LB in _ids24()
              and _c24.get("/api/admin/listings/held", headers=_A).json()["held"] == [], str((_rel, _back7)))

        _rm = _c24.post(f"/api/admin/listings/{_LB}/remove", json={"reason": "خودرو فروخته شده است"},
                        headers=_A).status_code
        _seen8 = _LB in _ids24()
        _c24.post(f"/api/listings/{_LB}/edit", json={**_GOOD, "model": "Tiba", "price_toman": 300000000}, headers=_hB)
        check("R8: removed with a reason, the listing leaves the public list, its seller reads the reason, and an "
              "edit goes back through the queue",
              _rm == 200 and not _seen8
              and _last(_hB, _LB).get("last_review") == {"review": "rejected", "reason": "خودرو فروخته شده است"}
              and any(x["listing"] == _LB for x in _pending()), str((_rm, _seen8)))

        _now24[0] += 2 * 86400
        _c24.post(f"/api/admin/listings/{_LB}/release", headers=_A)
        _r9 = [_report(_LA, 9).status_code for _ in range(21)]
        check("R9: one address's 21st report in a day is 429", _r9[:20] == [200] * 20 and _r9[20] == 429, str(_r9))

        _raw10 = (_c24.get("/api/admin/listings/pending", headers=_A).text
                  + _c24.get("/api/admin/listings/held", headers=_A).text)
        check("R10: no answer of the operator's holds a seller's number",
              "0912000030" not in _raw10 and "phone" not in _raw10.replace("show_phone", ""), _raw10[:200])
finally:
    for _k, _v in _kept24[0].items():
        if _v is None:
            os.environ.pop(_k, None)
        else:
            os.environ[_k] = _v
    accounts_mod.CLOCK = _kept24[1]
    contact_mod.ADMIN_FAILURES.clear()

# ---------------------------------------------------------------------------
print("\n25 — from the catalog, every answer is the one the files give")
# ---------------------------------------------------------------------------
# Predictions C3, C4 (2026-11-02, locked before the code). data/corpora is
# loaded into a catalog -- a temporary SQLite file, or the empty Postgres
# database NURBALA_TEST_API_CATALOG_URL names -- and every question the site
# asks is asked twice, of the files and of the catalog. While the catalog
# answers, the reader is pointed at an empty directory: an answer that came
# from a file would then differ.
from nurbala.catalog import CATALOG_ENV, open_catalog as _open_catalog  # noqa: E402

_ENV25 = (CATALOG_ENV, corpus_mod.RUN_ENV)
_kept25 = ({k: os.environ.get(k) for k in _ENV25}, corpus_reader.CORPORA, corpus_mod._monotonic)


def _mode25(url=None, corpora=None, run=None):
    """Serve from the catalog at `url`, or from the files where it is None."""
    for _k in _ENV25:
        os.environ.pop(_k, None)
    if url is not None:
        os.environ[CATALOG_ENV] = url
    if run is not None:
        os.environ[corpus_mod.RUN_ENV] = run
    corpus_reader.CORPORA = corpora if corpora is not None else _kept25[1]
    corpus_mod.active.cache_clear()
    market_mod.published_runs.cache_clear()


def _ask25(client, questions):
    out = []
    for method, path, kw in questions:
        r = client.request(method, path, **kw)
        out.append((r.status_code, r.json()))
    return out


_Q25 = ["دنا", "پژو ۲۰۶ زیر ۱.۵ میلیارد", "ماشین برای اسنپ، کم‌مصرف، قطعاتش ارزون باشه، زیر ۲ میلیارد",
        "ماشین اول خانواده، تصادفی نباشه، بودجه ۳ میلیارد", "یه کوییک کم‌کارکرد تا ۱.۸ میلیارد میخوام",
        "دنا از ۳ میلیارد به بالا", "دنا در مشهد", "دنا زیر ۱۰۰ هزار کیلومتر", "کوییک در تهران", "پراید"]
try:
    with tempfile.TemporaryDirectory() as _tmp25:
        _URL25 = os.environ.get("NURBALA_TEST_API_CATALOG_URL") or f"sqlite:///{_tmp25}/catalog.sqlite3"
        _empty25 = Path(_tmp25) / "no-corpora"
        _empty25.mkdir()
        with contextlib.redirect_stdout(io.StringIO()):
            _c25 = TestClient(api.app, raise_server_exceptions=False)
        _cat25 = _open_catalog(_URL25, migrate=True)
        _done25, _refused25 = _cat25.load_corpora(corpus_reader.CORPORA)
        _cat25.close()

        _mode25()
        _served = _c25.get("/api/corpus").json()
        _models = _c25.get("/api/models").json()["models"]
        _ids = [x.listing_id for x in corpus_mod.active().listings]
        _pairs = [(m["make"] or "", m["model"]) for m in _models]
        _questions = (
            [("GET", "/api/corpus", {}), ("GET", "/api/models", {})]
            + [("GET", "/api/model", {"params": {"make": mk, "model": md}}) for mk, md in _pairs]
            + [("GET", "/api/model", {"params": {"model": md}}) for md in sorted({md for _, md in _pairs})]
            + [("GET", "/api/model", {"params": {"make": "Peugeot", "model": "no such model"}})]
            + [("GET", "/api/search", {"params": {"q": q, "k": 24}}) for q in _Q25]
            + [("POST", "/api/search/reweight", {"params": {"q": _Q25[1], "k": 12}, "json": {"value": 3, "risk": 1}})]
            + [("GET", f"/api/listing/{i}", {}) for i in _ids]
            + [("GET", "/api/listing/no-such-listing", {}),
               ("POST", "/api/compare", {"json": {"ids": _ids[:3] + ["no-such-listing"], "q": _Q25[1]}})])
        _from_files = _ask25(_c25, _questions)

        _mode25(_URL25, corpora=_empty25)
        _from_catalog = _ask25(_c25, _questions)
        _differ = [(q[1], q[2].get("params")) for q, a, b in zip(_questions, _from_files, _from_catalog, strict=True)
                   if a != b]
        check(f"CAT1: data/corpora loads into the catalog ({len(_done25)} runs), and served from it the corpus "
              f"is REAL with the file's run, digest and size",
              not _refused25 and _from_catalog[0][0] == 200 and _from_catalog[0][1]["status"]["kind"] == "REAL"
              and _from_catalog[0][1]["corpus"]["identity"] == _served["corpus"]["identity"]
              and _served["corpus"]["identity"]["run_id"] == RUN, str((_refused25, _from_catalog[0])))
        check(f"CAT2: {len(_questions)} questions -- the corpus, the models, every model's page with its make and "
              f"without it, ten searches, a reweight, every listing of {RUN} and one that is not there, a "
              f"compare -- answer the same from the catalog as from the files, status and body, field for "
              f"field, with no file to read",
              not _differ and len(_from_files) == len(_questions), str(_differ[:3]))
        _hist = [b for q, (st, b) in zip(_questions, _from_catalog, strict=True)
                 if q[1] == "/api/model" and st == 200]
        check("CAT3: the model pages' histories come from the catalog: every page has one, and no corpus file "
              "was read for any of them",
              _hist and all(len(b["history"]) >= 1 for b in _hist)
              and market_mod.published_runs.cache_info().currsize == 0,
              str((len(_hist), market_mod.published_runs.cache_info())))

        # A catalog that cannot serve: never the files, never the synthetic
        # corpus, never a 500, and never the password.
        _cases = {
            "an address it does not know": "mysql://u:hunter2-pw@db.example/x",
            "a Postgres that refuses": "postgresql://u:hunter2-pw@127.0.0.1:1/x",
            "a database never loaded": f"sqlite:///{_tmp25}/never-loaded.sqlite3",
        }
        _bad4 = {}
        for _why, _u in list(_cases.items()) + [("a run it does not hold", _URL25)]:
            _mode25(_u, run="run_no_such_thing" if _u == _URL25 else None)
            _rs = [_c25.get("/api/corpus"), _c25.get("/api/search", params={"q": "دنا"}),
                   _c25.get(f"/api/listing/{_ids[0]}"), _c25.get("/api/models"),
                   _c25.get("/api/model", params={"make": "IKCO", "model": "Dena"}),
                   _c25.post("/api/compare", json={"ids": _ids[:2], "q": "دنا"})]
            _bodies = [r.json() for r in _rs]
            _bad4[_why] = (all(r.status_code == 200 for r in _rs)
                           and all(b["status"]["kind"] == "UNUSABLE" and not b["status"]["served"]
                                   and (b.get("fault") or {}).get("code") == "CATALOG_UNAVAILABLE" for b in _bodies)
                           and not any("hunter2" in r.text for r in _rs)
                           and _bodies[1]["evidence"] == [] and _bodies[3]["models"] == []
                           and _bodies[2]["listing"] is None)
        check("CAT4: a catalog that cannot serve -- an address it does not know, a Postgres that refuses, a "
              "database never loaded, a run it does not hold -- answers UNUSABLE and CATALOG_UNAVAILABLE on every "
              "endpoint, 200 and never a 500, serves nothing, and no answer holds the password",
              all(_bad4.values()) and len(_bad4) == 4, str(_bad4))

        _now25 = [1000.0]
        corpus_mod._monotonic = lambda: _now25[0]
        _late = f"sqlite:///{_tmp25}/late.sqlite3"
        _mode25(_late, corpora=_empty25)
        _k1 = _c25.get("/api/corpus").json()["status"]["kind"]
        _lc = _open_catalog(_late, migrate=True)
        _lc.load_corpora(_kept25[1])
        _lc.close()
        _now25[0] += corpus_mod.RETRY_S - 1
        _k2 = _c25.get("/api/corpus").json()["status"]["kind"]
        _now25[0] += 2
        _k3 = _c25.get("/api/corpus").json()
        _now25[0] += 10 * corpus_mod.RETRY_S
        _k4 = _c25.get("/api/corpus").json()["status"]["kind"]
        check("CAT5: a catalog that could not serve is asked again after RETRY_S, without a restart: loaded "
              "meanwhile, it is still UNUSABLE a second before and REAL after, and stays REAL",
              (_k1, _k2, _k3["status"]["kind"], _k4) == ("UNUSABLE", "UNUSABLE", "REAL", "REAL")
              and _k3["corpus"]["identity"]["sha256"] == _served["corpus"]["identity"]["sha256"],
              str((_k1, _k2, _k3["status"], _k4)))
        corpus_mod._monotonic = _kept25[2]

        _gone = Path(_tmp25) / "goes-away.sqlite3"
        _gc = _open_catalog(f"sqlite:///{_gone}", migrate=True)
        _gc.load_corpora(_kept25[1])
        _gc.close()
        _mode25(f"sqlite:///{_gone}", corpora=_empty25)
        _before6 = _c25.get("/api/model", params={"make": "IKCO", "model": "Dena"}).status_code
        for _f in Path(_tmp25).glob("goes-away.sqlite3*"):
            _f.unlink()
        _r6 = _c25.get("/api/model", params={"make": "IKCO", "model": "Dena"})
        _m6 = _c25.get("/api/models")
        check("CAT6: when the catalog stops answering after the run was served, a model's page is 503 with "
              "CATALOG_UNAVAILABLE rather than a page with no history, and what is in memory is still served",
              _before6 == 200 and _r6.status_code == 503
              and (_r6.json().get("fault") or {}).get("code") == "CATALOG_UNAVAILABLE"
              and _m6.status_code == 200 and len(_m6.json()["models"]) == len(_models),
              str((_before6, _r6.status_code, _r6.text[:200])))
finally:
    for _k, _v in _kept25[0].items():
        if _v is None:
            os.environ.pop(_k, None)
        else:
            os.environ[_k] = _v
    corpus_reader.CORPORA = _kept25[1]
    corpus_mod._monotonic = _kept25[2]
    corpus_mod.active.cache_clear()
    market_mod.published_runs.cache_clear()

# ---------------------------------------------------------------------------
print("\n26 — error reports, and nothing personal in them")
# ---------------------------------------------------------------------------
# Predictions (PHASE0, 2026-11-02, locked before the code): Sentry on the
# API, off without SENTRY_DSN; with it, an event carries an exception's type,
# message and frames, and nothing a person could be found by. Made data
# throughout; the real SDK is sent through a transport that keeps what it is
# given, and nothing leaves this process.
import subprocess as _ob_sp                                            # noqa: E402

from webapp.api import observability as ob_mod                        # noqa: E402

_ob_env = {k: v for k, v in os.environ.items() if k != "SENTRY_DSN"}
_ob_child = _ob_sp.run([sys.executable, "-c",
                        "import sys; sys.path.insert(0, sys.argv[1]); import webapp.api.main; "
                        "print('sentry_sdk' in sys.modules)", str(ROOT)],
                       capture_output=True, text=True, env=_ob_env, timeout=120)
check("OB1: with no SENTRY_DSN, the API starts with Sentry off and the SDK never imported",
      ob_mod.init_sentry({}) is False and ob_mod.init_sentry({"SENTRY_DSN": "  "}) is False
      and _ob_child.returncode == 0 and _ob_child.stdout.strip().splitlines()[-1:] == ["False"],
      _ob_child.stdout[-200:] + _ob_child.stderr[-300:])


def _ob_missing(name):
    raise ImportError(f"No module named {name!r}")


class _OBBroken:
    @staticmethod
    def init(**kw):
        raise RuntimeError("the SDK refused its options")


_ob_err = io.StringIO()
with contextlib.redirect_stderr(_ob_err):
    _ob2 = (ob_mod.init_sentry({"SENTRY_DSN": "https://k@sentry.example.invalid/1"}, importer=_ob_missing),
            ob_mod.init_sentry({"SENTRY_DSN": "https://k@sentry.example.invalid/1"}, importer=lambda n: _OBBroken))
check("OB2: a DSN with the SDK missing, or an SDK that will not start, leaves error reports off with a "
      "warning, and the API starting",
      _ob2 == (False, False) and "not installed" in _ob_err.getvalue()
      and "would not start" in _ob_err.getvalue() and "k@sentry" not in _ob_err.getvalue(), _ob_err.getvalue())

_ob_kw = {}


class _OBStandIn:
    @staticmethod
    def init(**kw):
        _ob_kw.update(kw)


_ob3 = ob_mod.init_sentry({"SENTRY_DSN": "https://k@sentry.example.invalid/1", "SENTRY_ENVIRONMENT": "staging",
                           "SENTRY_TRACES_SAMPLE_RATE": "not a number"}, importer=lambda n: _OBStandIn)
check("OB3: with a DSN, the SDK starts with no default PII, no frame's variables and no source lines, both "
      "scrubbers, the environment named, and no tracing unless a rate is given",
      _ob3 is True and _ob_kw.get("send_default_pii") is False and _ob_kw.get("include_local_variables") is False
      and _ob_kw.get("include_source_context") is False
      and _ob_kw.get("before_send") is ob_mod.scrub and _ob_kw.get("before_breadcrumb") is ob_mod.scrub_breadcrumb
      and _ob_kw.get("environment") == "staging" and _ob_kw.get("traces_sample_rate") == 0.0,
      str({k: v for k, v in _ob_kw.items() if k != "dsn"}))

_OB_SHAPES = ("۰۹۱۲ ۳۴۵ ۶۷۸۹", "+98 912 345 6789", "0098-912-345-6789", "9123456789", "٠٩١٢٣٤٥٦٧٨٩",
              "989123456789", "(0912) 345.67.89")
_ob_event = {
    "event_id": "0" * 32, "level": "error", "environment": "production", "server_name": "api-1",
    "request": {"url": "https://nurbala.example/api/account/code?phone=09123456789#x", "method": "POST",
                "query_string": "phone=09123456789",
                "headers": {"Cookie": "nurbala_session=abc", "Authorization": "Bearer t",
                            "X-Admin-Token": "the-token", "X-Admin-Code": "123456",
                            "X-Forwarded-For": "198.51.100.7", "User-Agent": "Mozilla/5.0",
                            "Content-Type": "application/json", "Host": "nurbala.example"},
                "cookies": {"nurbala_session": "abc"}, "data": {"phone": "09123456789", "code": "4821"},
                "env": {"REMOTE_ADDR": "198.51.100.7"}},
    "user": {"ip_address": "198.51.100.7"},
    "exception": {"values": [{"type": "ValueError",
                              "value": f"no account for {_OB_SHAPES[0]} (price 1850000000)",
                              "stacktrace": {"frames": [{"filename": "webapp/api/accounts.py", "function": "login",
                                                         "lineno": 214, "vars": {"phone": "09123456789"}}]}}]},
    "breadcrumbs": {"values": [{"message": f"asked for {x}", "category": "auth"} for x in _OB_SHAPES[1:]]},
    "extra": {"note": "a seller at " + _OB_SHAPES[6]},
}
_ob_out = ob_mod.scrub(_ob_event)
_ob_txt = json.dumps(_ob_out, ensure_ascii=False)
_ob_req = _ob_out["request"]
check("OB4: an event loses the cookies, the body, the query string, the environment, the user, every header "
      "but four, the URL's query and every frame's variables, and every mobile number in the seven shapes "
      "people write one; it keeps the exception's type, frames and message, and a price",
      set(_ob_req) == {"url", "method", "headers"} and _ob_req["url"] == "https://nurbala.example/api/account/code"
      and set(_ob_req["headers"]) == {"Content-Type", "Host"} and "user" not in _ob_out
      and not any(x in _ob_txt for x in ("abc", "the-token", "198.51.100.7", "4821", "Bearer", "123456"))
      and not any(d in _ob_txt for d in ("912", "۹۱۲", "٩١٢"))
      and _ob_out["exception"]["values"][0]["type"] == "ValueError"
      and _ob_out["exception"]["values"][0]["stacktrace"]["frames"][0] == {
          "filename": "webapp/api/accounts.py", "function": "login", "lineno": 214}
      and "price 1850000000" in _ob_out["exception"]["values"][0]["value"]
      and _ob_out["server_name"] == "api-1", _ob_txt[:600])

import sentry_sdk as _ob_sdk                                          # noqa: E402
from sentry_sdk.transport import Transport as _OBTransport            # noqa: E402

_ob_sent: list = []


class _OBCapture(_OBTransport):
    def capture_envelope(self, envelope):
        for item in envelope.items:
            _ob_sent.append(item.payload.get_bytes().decode("utf-8", "replace"))


class _OBReal:
    @staticmethod
    def init(**kw):
        return _ob_sdk.init(**kw, transport=_OBCapture(kw))


try:
    _ob5_on = ob_mod.init_sentry({"SENTRY_DSN": "https://public@sentry.example.invalid/1"},
                                 importer=lambda n: _OBReal)
    _ob_sdk.add_breadcrumb(message=f"login asked for {_OB_SHAPES[1]}", category="auth")

    def _ob_fails(phone="09123456789", secret="made-up-secret-0123456789abcdef0123"):
        raise ValueError(f"no account for {_OB_SHAPES[0]} (price 1850000000)")
    try:
        _ob_fails()
    except ValueError:
        _ob_sdk.capture_exception()
    _ob_sdk.flush(2)
finally:
    _ob_sdk.init(dsn=None)          # off again, for every row after this one
_ob_body = "\n".join(_ob_sent)
_ob_ev = next((json.loads(x) for x in _ob_sent if '"exception"' in x), {})
_ob_frames = [f for v in _ob_ev.get("exception", {}).get("values", []) for f in v["stacktrace"]["frames"]]
check("OB5: through the real SDK, an exception raised beside a seller's number and a secret is sent with "
      "its type, its message without the number, its frames without their variables, and a breadcrumb "
      "without the number; nothing else is sent",
      _ob5_on is True and len(_ob_sent) == 1 and _ob_frames and not any("vars" in f for f in _ob_frames)
      and not any(d in _ob_body for d in ("9123456789", "912 345", "۹۱۲", "made-up-secret"))
      and _ob_ev["exception"]["values"][0]["type"] == "ValueError"
      and _ob_ev["exception"]["values"][0]["value"] == f"no account for {ob_mod.REDACTED} (price 1850000000)"
      and [b.get("message") for b in _ob_ev.get("breadcrumbs", {}).get("values", [])][-1:]
      == [f"login asked for {ob_mod.REDACTED}"],
      _ob_body[:400])

_OB_TOKEN = "the-operators-token-26-0123456789"
_ob_kept6 = {k: os.environ.get(k) for k in ("NURBALA_ADMIN_TOKEN", "NURBALA_ADMIN_TOTP_SECRET")}
try:
    os.environ["NURBALA_ADMIN_TOKEN"] = _OB_TOKEN
    os.environ.pop("NURBALA_ADMIN_TOTP_SECRET", None)
    contact_mod.ADMIN_FAILURES.clear()
    with contextlib.redirect_stdout(io.StringIO()):
        _ob_c6 = TestClient(api.app)
    _ob_no = _ob_c6.post("/api/admin/report-test").status_code
    ob_mod._ON = False
    _ob_off = _ob_c6.post("/api/admin/report-test", headers={"x-admin-token": _OB_TOKEN}).json()
    _ob_sent.clear()
    ob_mod.init_sentry({"SENTRY_DSN": "https://public@sentry.example.invalid/1"}, importer=lambda n: _OBReal)
    _ob_on = _ob_c6.post("/api/admin/report-test", headers={"x-admin-token": _OB_TOKEN}).json()
finally:
    _ob_sdk.init(dsn=None)
    ob_mod._ON = False
    for _k, _v in _ob_kept6.items():
        if _v is None:
            os.environ.pop(_k, None)
        else:
            os.environ[_k] = _v
    contact_mod.ADMIN_FAILURES.clear()
_ob_sent6 = "\n".join(_ob_sent)
check("OB6: the operator's test report -- refused without the operator's token; «off» where reports are "
      "off; where they are on, one message sent through the scrubbers, its id given back, and the token "
      "nowhere in what was sent",
      _ob_no == 401 and _ob_off == {"reports": "off"} and _ob_on.get("reports") == "on"
      and re.fullmatch(r"[0-9a-f]{32}", str(_ob_on.get("event_id"))) is not None
      and len(_ob_sent) == 1 and ob_mod.TEST_MESSAGE in _ob_sent6 and _OB_TOKEN not in _ob_sent6,
      str((_ob_no, _ob_off, _ob_on, _ob_sent6[:300])))

# The site's reports, relayed by POST /api/report (predictions SITESENTRY,
# locked before the code). The forward is recorded, never sent.
_ob_fw: list = []
_ob_send_was = ob_mod.SEND


def _ob_env(*items, dsn="https://other-key@o9.ingest.elsewhere.example/9", size=None):
    head = json.dumps({"event_id": "f" * 32, "sent_at": "2026-11-02T22:00:00Z", "dsn": dsn})
    out = [head]
    for kind, payload, with_length in items:
        body = json.dumps(payload, ensure_ascii=False)
        ih = {"type": kind}
        if with_length:
            ih["length"] = len(body.encode("utf-8"))
        out += [json.dumps(ih), body]
    raw = "\n".join(out) + "\n"
    return raw.encode("utf-8") + (b" " * (size - len(raw.encode("utf-8"))) if size else b"")


_ob_js_event = {
    "event_id": "e" * 32, "platform": "javascript", "level": "error",
    "message": f"login failed for {_OB_SHAPES[0]}",
    "request": {"url": "https://nurbala.example/sell?phone=09123456789",
                "headers": {"Cookie": "nurbala_session=abc", "User-Agent": "Mozilla/5.0", "Referer": "https://x/?p=1"},
                "cookies": "nurbala_session=abc"},
    "user": {"ip_address": "{{auto}}"},
    "breadcrumbs": [{"category": "ui.input", "message": f"typed {_OB_SHAPES[1]}"}],
    "exception": {"values": [{"type": "TypeError", "value": "x is undefined",
                              "stacktrace": {"frames": [{"filename": "app:///_next/static/chunks/app.js",
                                                         "function": "submit", "lineno": 1, "colno": 4096}]}}]},
}
try:
    ob_mod.SEND = lambda url, key, body: _ob_fw.append((url, key, body))
    ob_mod.REPORT_LIMIT.clear()
    with contextlib.redirect_stdout(io.StringIO()):
        _ob_c7 = TestClient(api.app)
    ob_mod._ON, ob_mod._DSN = False, None
    _ob_t1 = _ob_c7.post("/api/report", content=_ob_env(("event", _ob_js_event, True))).status_code
    _ob_t1_sent = len(_ob_fw)
    ob_mod._ON, ob_mod._DSN = True, "https://our-key@o1.ingest.sentry.example/42"
    _ob_t2 = _ob_c7.post("/api/report", content=_ob_env(
        ("session", {"sid": "s", "status": "ok"}, False), ("event", _ob_js_event, True),
        ("event", {**_ob_js_event, "event_id": "d" * 32}, False))).status_code
    _ob_t4a = _ob_c7.post("/api/report", content=_ob_env(("event", _ob_js_event, True), size=65 * 1024)).status_code
    ob_mod.SEND = lambda url, key, body: (_ for _ in ()).throw(OSError("unreachable"))
    _ob_t5 = _ob_c7.post("/api/report", content=_ob_env(("event", _ob_js_event, True))).status_code
    ob_mod.SEND = lambda url, key, body: None
    _ob_t4b = [_ob_c7.post("/api/report", content=_ob_env(("event", _ob_js_event, True))).status_code
               for _ in range(30)]
finally:
    ob_mod.SEND = _ob_send_was
    ob_mod._ON, ob_mod._DSN = False, None
    ob_mod.REPORT_LIMIT.clear()
_ob_url, _ob_key, _ob_body = _ob_fw[0] if _ob_fw else ("", "", b"")
_ob_lines = _ob_body.decode("utf-8").splitlines()
_ob_fwd = [json.loads(_ob_lines[i]) for i in range(2, len(_ob_lines), 2)] if _ob_lines else []
check("OB7: the site's reports are relayed only where reports are on -- 204 and nothing sent where they "
      "are off; where on, each error event of the envelope goes to the project SENTRY_DSN names, whatever "
      "the envelope names, and everything else in it is dropped",
      _ob_t1 == 204 and _ob_t1_sent == 0 and _ob_t2 == 202 and len(_ob_fw) == 1
      and _ob_url == "https://o1.ingest.sentry.example/api/42/envelope/" and _ob_key == "our-key"
      and json.loads(_ob_lines[0])["dsn"] == "https://our-key@o1.ingest.sentry.example/42"
      and "elsewhere" not in _ob_body.decode("utf-8") and len(_ob_fwd) == 2
      and all(json.loads(_ob_lines[i])["type"] == "event" for i in range(1, len(_ob_lines), 2)),
      str((_ob_t1, _ob_t1_sent, _ob_t2, _ob_url, _ob_lines[:1])))
_ob_fwd_txt = _ob_body.decode("utf-8")
check("OB8: a relayed event goes through the API's own scrubber: no mobile number in its message or "
      "breadcrumbs, no query in its URL, no cookie, no user, headers but four; its type, message and "
      "frames kept",
      bool(_ob_fwd) and not any(d in _ob_fwd_txt for d in ("912", "۹۱۲", "abc", "{{auto}}", "Mozilla"))
      and all(e["request"] == {"url": "https://nurbala.example/sell", "headers": {}} for e in _ob_fwd)
      and all("user" not in e for e in _ob_fwd)
      and _ob_fwd[0]["exception"]["values"][0]["type"] == "TypeError"
      and _ob_fwd[0]["exception"]["values"][0]["stacktrace"]["frames"][0]["function"] == "submit"
      and _ob_fwd[0]["message"] == f"login failed for {ob_mod.REDACTED}", _ob_fwd_txt[:400])
check("OB9: a report over 64 KB is refused, 413; a forward that fails still answers 202; the 31st report "
      "in a minute from one address is 429",
      _ob_t4a == 413 and _ob_t5 == 202 and _ob_t4b[:27] == [202] * 27 and _ob_t4b[-1] == 429,
      str((_ob_t4a, _ob_t5, _ob_t4b[-5:])))

# ---------------------------------------------------------------------------
print("\n27 — a model the search did not know is the model the buyer is shown")
# ---------------------------------------------------------------------------
# MODELS-B1 P1 (2026-11-02, locked before the build): on the served corpus,
# «سمند زیر ۲ میلیارد» used to show every car under two billion. Counted here
# from the served corpus with the site's own rule for a price, so the row
# follows the corpus.
from webapp.api.market import priced as _md_priced                   # noqa: E402

corpus_mod.active.cache_clear()
with contextlib.redirect_stdout(io.StringIO()):
    _md_c = TestClient(api.app)
    _md_cars = [x for x in corpus_mod.active().listings if x.product_class == "vehicle"]
_md_rows = {}
for _md_name, _md_model in (("سمند", "Samand"), ("تارا", "Tara"), ("رانا", "Runna")):
    _r = _md_c.get("/api/search", params={"q": f"{_md_name} زیر ۲ میلیارد", "k": 24}).json()
    _xs = [x for x in _md_cars if x.model == _md_model]
    _shown = {e["model"] for e in _r["evidence"] + _r.get("evidence_unchecked", [])}
    _md_rows[_md_model] = (
        _r["intent"]["models"] == [_md_model.lower()] and _shown <= {_md_model}
        and _r["evidence_total"] == sum(1 for x in _xs if _md_priced(x) is not None and _md_priced(x) <= 2_000_000_000)
        and _r.get("evidence_unchecked_total") == sum(1 for x in _xs if _md_priced(x) is None),
        _r["evidence_total"], _r.get("evidence_unchecked_total"), len(_xs))
check(f"MD3: on {RUN}, «سمند», «تارا» and «رانا زیر ۲ میلیارد» show that model alone -- its priced listings "
      f"under two billion, and apart the ones whose price is unread -- and none of another model",
      all(v[0] for v in _md_rows.values()) and any(v[1] for v in _md_rows.values()), str(_md_rows))


# run17's hundred (2026-11-26, the owner's choice on a measurement, M2kc): each
# asked for by its first Persian name alone shows that model's listings in the
# served corpus and no other's, the eight whose name holds another model's too
# since 2026-11-28 (the owner's choice on a measurement, L1). Counted from the
# served corpus.
from nurbala.ingest import models as _rn_models                         # noqa: E402

_rn_ids = {}
for _x in _md_cars:
    _rn_ids.setdefault((_x.make, _x.model), set()).add(_x.listing_id)
_rn_bad = []
for _mk, _md, _ns in _rn_models._RUN17 + _rn_models._TWO_MAKES:
    _q = next(n for n in _ns if any("\u0600" <= ch <= "\u06ff" for ch in n))
    _r = _md_c.get("/api/search", params={"q": _q, "k": 100}).json()
    _got = {e["id"] for e in _r["evidence"] + _r.get("evidence_unchecked", [])}
    _want = _rn_ids.get((_mk, _md), set())
    if _got != _want or not _want:
        _rn_bad.append((_q, len(_got), len(_want)))
check(f"RN7: on {RUN}, each of the hundred, and each of the four two makes write, asked for by its first "
      "Persian name shows that model's listings -- the four, their make's alone -- and none of another model's, "
      "the eight whose name holds another's too",
      len(_rn_models.MODELS) == 117 + len(_rn_models._CRAWL) and not _rn_bad, str(_rn_bad[:6]))


# The longer name wins (2026-11-28, the owner's choice on a measurement, L1):
# the X22 Pro asked for shows its listings and not the X22's; both asked for,
# each in a place of its own, show both.
_ln_pro = {e["id"] for e in _md_c.get("/api/search", params={"q": "ام وی ام x22 پرو", "k": 100}).json()["evidence"]}
_ln_both = {e["id"] for e in _md_c.get("/api/search", params={"q": "ام وی ام x22 پرو یا ام وی ام x22", "k": 100}).json()["evidence"]}
check(f"LN5: on {RUN}, «ام وی ام x22 پرو» shows the X22 Pro's listings and none of the X22's; «… یا ام وی ام x22» "
      "shows both",
      _ln_pro == _rn_ids.get(("MVM", "X22 Pro"), set()) and bool(_ln_pro)
      and _ln_both == _rn_ids.get(("MVM", "X22 Pro"), set()) | _rn_ids.get(("MVM", "X22"), set()),
      str((len(_ln_pro), len(_ln_both))))


# A make named in the sentence (2026-11-27, the owner's choice on a
# measurement): each of run17's makes asked for by its first Persian name alone
# shows that make's listings and none of another make's, as many as the
# served corpus holds -- IKCO's and Saipa's names their company's makes (the
# owner's choice of the same day, G2), written out here. Counted from the
# served corpus.
_mk_count = {}
for _x in _md_cars:
    _mk_count[_x.make] = _mk_count.get(_x.make, 0) + 1
_MK_COMPANY = {"IKCO": {"IKCO", "Peugeot", "Reera"}, "Saipa": {"Saipa", "Atlas", "Sahand"}}
_mk_bad = []
for _mk, _ns in _rn_models.MAKES:
    if _mk in ("Nissan", "Zamyad"):          # the crawl's own; run17 holds neither
        continue
    _q = next(n for n in _ns if any("\u0600" <= ch <= "\u06ff" for ch in n))
    _want = _MK_COMPANY.get(_mk, {_mk})
    _r = _md_c.get("/api/search", params={"q": _q, "k": 100}).json()
    _shown = _r["evidence"] + _r.get("evidence_unchecked", [])
    if (not _shown or any(e["make"] not in _want for e in _shown)
            or _r["evidence_total"] + _r.get("evidence_unchecked_total", 0) != sum(_mk_count.get(m, 0) for m in _want)):
        _mk_bad.append((_q, len(_shown), _r["evidence_total"], sum(_mk_count.get(m, 0) for m in _want)))
check(f"MK5: on {RUN}, each make asked for by its first Persian name shows that make's listings, all of them, "
      "and none of another make's -- «ایران خودرو» IKCO's, Peugeot's and Reera's, «سایپا» Saipa's, Atlas's and "
      "Sahand's", len(_rn_models.MAKES) == 47 and not _mk_bad, str(_mk_bad[:6]))
_r = _md_c.get("/api/search", params={"q": "ایران خودرو", "make": "IKCO", "k": 100}).json()
check(f"MK6: on {RUN}, a filter's make is the corpus's make and is not widened -- «ایران خودرو» with the make IKCO "
      "shows IKCO's listings alone, all of them",
      _r["evidence"] and all(e["make"] == "IKCO" for e in _r["evidence"])
      and _r["evidence_total"] + _r.get("evidence_unchecked_total", 0) == _mk_count.get("IKCO"),
      str((_r["evidence_total"], _mk_count.get("IKCO"))))


# ---------------------------------------------------------------------------
print("\n28 — the build a process runs")
# ---------------------------------------------------------------------------
# The server pulls a new image a minute or two after it is pushed, and a
# deploy is waited for until /api/health names the commit
# (scripts/deploy_wait.py). The image sets NURBALA_BUILD when it is built; a
# laptop and the suites do not, and then nothing is claimed.
_bh_was = os.environ.pop("NURBALA_BUILD", None)
_bh_vwas = os.environ.pop("VERCEL_GIT_COMMIT_SHA", None)
with contextlib.redirect_stdout(io.StringIO()):
    _bh_c = TestClient(api.app)
_bh_none = _bh_c.get("/api/health").json()
os.environ["NURBALA_BUILD"] = "0123456789abcdef0123456789abcdef01234567"
_bh_set = _bh_c.get("/api/health").json()
os.environ["NURBALA_BUILD"] = ""
_bh_empty = _bh_c.get("/api/health").json()
# Vercel deploys from a commit and gives its functions that commit's sha:
# health names it where no image named one, and an image's always wins.
os.environ["VERCEL_GIT_COMMIT_SHA"] = "fedcba9876543210fedcba9876543210fedcba98"
_bh_vercel = _bh_c.get("/api/health").json()
os.environ["NURBALA_BUILD"] = "0123456789abcdef0123456789abcdef01234567"
_bh_both = _bh_c.get("/api/health").json()
os.environ["VERCEL_GIT_COMMIT_SHA"] = ""
del os.environ["NURBALA_BUILD"]
_bh_vempty = _bh_c.get("/api/health").json()
del os.environ["VERCEL_GIT_COMMIT_SHA"]
if _bh_was is not None:
    os.environ["NURBALA_BUILD"] = _bh_was
if _bh_vwas is not None:
    os.environ["VERCEL_GIT_COMMIT_SHA"] = _bh_vwas
check("BH1: /api/health says the commit the process was built from where NURBALA_BUILD names one, and "
      "null where nothing does, an empty value included",
      all({k: h.get(k) for k in ("ok", "build")} == want for h, want in (
          (_bh_none, {"ok": True, "build": None}), (_bh_empty, {"ok": True, "build": None}),
          (_bh_set, {"ok": True, "build": "0123456789abcdef0123456789abcdef01234567"}))),
      str((_bh_none, _bh_set, _bh_empty)))
check("BH2: on Vercel, where no image names a build, /api/health says the commit Vercel deployed; an "
      "image's NURBALA_BUILD wins over it, and an empty one is nothing",
      all({k: h.get(k) for k in ("ok", "build")} == want for h, want in (
          (_bh_vercel, {"ok": True, "build": "fedcba9876543210fedcba9876543210fedcba98"}),
          (_bh_both, {"ok": True, "build": "0123456789abcdef0123456789abcdef01234567"}),
          (_bh_vempty, {"ok": True, "build": None}))),
      str((_bh_vercel, _bh_both, _bh_vempty)))


# ---------------------------------------------------------------------------
print("\n29 — Kavenegar sends the code, and says nothing of its key")
# ---------------------------------------------------------------------------
# The plan's phase 2: the provider the owner chooses behind the interface the
# login already uses, tried by the owner on the owner's own number first. No
# request leaves this suite: the provider is given an opener that keeps what
# it is handed and answers as Kavenegar would.
from webapp.api import sms as _sms_mod                                     # noqa: E402

_KEY = "made-up-kavenegar-key-0123456789/abc"
_SMS_ENV = ("NURBALA_SMS_PROVIDER", "NURBALA_SMS_KAVENEGAR_KEY", "NURBALA_SMS_KAVENEGAR_TEMPLATE",
            "NURBALA_SMS_KAVENEGAR_SENDER", "DATABASE_URL")
_sms_was = {k: os.environ.pop(k, None) for k in _SMS_ENV}


def _sms_state(**env):
    for k in _SMS_ENV:
        os.environ.pop(k, None)
    os.environ.update(env)
    return _sms_mod.state()


_states = (_sms_state(), _sms_state(NURBALA_SMS_PROVIDER="kavenegar"),
           _sms_state(NURBALA_SMS_PROVIDER="kavenegar", NURBALA_SMS_KAVENEGAR_KEY=_KEY),
           _sms_state(NURBALA_SMS_PROVIDER="fake", DATABASE_URL="postgresql://x/y"))
_from_env = _sms_mod.provider() if _sms_state(NURBALA_SMS_PROVIDER="kavenegar", NURBALA_SMS_KAVENEGAR_KEY=_KEY,
                                         NURBALA_SMS_KAVENEGAR_TEMPLATE="nurbala-login") == "kavenegar" else None
check("SMS1: Kavenegar is the provider only with its key; without one it is refused, and so is the fake "
      "in front of Postgres; the provider takes its template and line from the environment",
      _states == ("off", "refused", "kavenegar", "refused") and isinstance(_from_env, _sms_mod.KavenegarProvider)
      and _from_env.template == "nurbala-login" and _from_env.sender == "", str((_states, _from_env)))

_lk = _sms_mod.KavenegarProvider(_KEY, template="nurbala-login")
_tx = _sms_mod.KavenegarProvider(_KEY, sender="10004346")
check("SMS2: with a template the code goes alone by verify/lookup; without one the whole text goes by "
      "sms/send, from the line where one is named",
      _lk.request("09123456789", "کد ورود نوربالا: 123456", "123456")
      == ("verify/lookup.json", {"receptor": "09123456789", "token": "123456", "template": "nurbala-login"})
      and _tx.request("09123456789", "کد ورود نوربالا: 123456", "123456")
      == ("sms/send.json", {"receptor": "09123456789", "message": "کد ورود نوربالا: 123456", "sender": "10004346"})
      and _sms_mod.KavenegarProvider(_KEY).request("09123456789", "t", None)
      == ("sms/send.json", {"receptor": "09123456789", "message": "t"}), "")


class _Answer:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self.body


def _opener(answer, seen):
    def open_(req, timeout):
        seen.append((req.get_method(), req.full_url, req.data.decode(), timeout))
        if isinstance(answer, Exception):
            raise answer
        return _Answer(answer)
    return open_


_seen, _outs = [], []
_results = []
import urllib.error as _ue                                              # noqa: E402
for _ans in (b'{"return":{"status":200,"message":"ok"},"entries":[]}',
             b'{"return":{"status":411,"message":"receptor"},"entries":null}',
             b"<html>not json</html>",
             b'{"return":[200]}',
             _ue.HTTPError("u", 401, "Unauthorized", {}, None),
             TimeoutError("slow")):
    _buf = io.StringIO()
    with contextlib.redirect_stdout(_buf), contextlib.redirect_stderr(_buf):
        _results.append(_sms_mod.KavenegarProvider(_KEY, template="nurbala-login", opener=_opener(_ans, _seen))
                        .send("09123456789", "کد ورود نوربالا: 654321", "654321"))
    _outs.append(_buf.getvalue())
_sms_lines = ["", "kavenegar: not sent (status 411)\n", "kavenegar: not sent (JSONDecodeError)\n",
          "kavenegar: not sent (no status in the answer)\n", "kavenegar: not sent (status 401)\n",
          "kavenegar: not sent (TimeoutError)\n"]
check("SMS3: one POST, form-encoded, to the account's key quoted into Kavenegar's path, ten seconds at most; "
      "handed over only on Kavenegar's own status 200 -- another status, a page that is no answer, an answer "
      "without a status, a refusal or no answer is not sent -- nothing is raised, and each failure leaves one "
      "line that names Kavenegar's status or the kind of failure, never the key or the number",
      _results == [True, False, False, False, False, False] and _outs == _sms_lines
      and all(m == "POST" for m, *_ in _seen) and all(t == 10 for *_, t in _seen)
      and _seen[0][1] == "https://api.kavenegar.com/v1/made-up-kavenegar-key-0123456789%2Fabc/verify/lookup.json"
      and _seen[0][2] == "receptor=09123456789&token=654321&template=nurbala-login",
      str((_results, _outs, _seen[:1])))

for k, v in _sms_was.items():
    os.environ.pop(k, None)
    if v is not None:
        os.environ[k] = v


# ---------------------------------------------------------------------------
print("\n31 — what the edge may keep: three answers, by the served corpus's digest")
# ---------------------------------------------------------------------------
# The plan's phase 4 (webapp/api/edge.py): /api/models, /api/model and
# /api/corpus say a shared cache may keep them, with an ETag and the served
# corpus's digest; nothing else does, and no fault about the source is kept.
from webapp.api import edge as _edge                                  # noqa: E402

_ttl_was = os.environ.pop("NURBALA_EDGE_TTL", None)
corpus_mod.active.cache_clear()
from webapp.api.main import app as _app30                              # noqa: E402

_c30 = TestClient(_app30)
_h31 = _c30.get("/api/health").json()
_three = {p: _c30.get(p) for p in ("/api/models", "/api/corpus", "/api/model?make=IKCO&model=Samand")}
_others = {p: _c30.get(p) for p in ("/api/search?q=سمند", "/api/health", "/api/model?make=x&model=nothing")}
_served = _h31["corpus"]
check("EC1: the three answers may be kept by a shared cache for five minutes and a browser for one, each "
      "with an ETag that begins with the served corpus's digest and the digest itself, which /api/health "
      "names; a search, health and a model not found say nothing of the kind",
      isinstance(_served, str) and len(_served) == 64
      and all(r.status_code == 200 and r.headers.get("cache-control") == "public, max-age=60, s-maxage=300"
              and r.headers.get("etag", "").startswith(f'"{_served[:12]}-')
              and r.headers.get("x-nurbala-corpus") == _served for r in _three.values())
      and all("x-nurbala-corpus" not in r.headers and "etag" not in r.headers for r in _others.values())
      and _others["/api/model?make=x&model=nothing"].headers.get("cache-control") == "no-store"
      and "public" not in (_others["/api/search?q=سمند"].headers.get("cache-control") or ""),
      str({p: (r.status_code, r.headers.get("cache-control"), r.headers.get("etag")) for p, r in
           {**_three, **_others}.items()}))

_tag = _three["/api/models"].headers["etag"]
_304 = [_c30.get("/api/models", headers={"If-None-Match": v}) for v in (_tag, f'W/{_tag}', f'"x", {_tag}', "*")]
_200 = _c30.get("/api/models", headers={"If-None-Match": '"not-this-one"'})
check("EC2: an If-None-Match that names the answer's ETag -- strong, weak, in a list, or * -- is 304 with "
      "nothing in its body and the same ETag; another is the whole answer again, the same bytes",
      all(r.status_code == 304 and r.content == b"" and r.headers.get("etag") == _tag for r in _304)
      and _200.status_code == 200 and _200.content == _three["/api/models"].content,
      str([(r.status_code, len(r.content)) for r in _304]))

os.environ["NURBALA_EDGE_TTL"] = "3600"
_long = _c30.get("/api/corpus").headers.get("cache-control")
os.environ["NURBALA_EDGE_TTL"] = "a week"
_bad_ttl = _c30.get("/api/corpus").headers.get("cache-control")
os.environ.pop("NURBALA_EDGE_TTL", None)
if _ttl_was is not None:
    os.environ["NURBALA_EDGE_TTL"] = _ttl_was
with corpus_dir(None, run_env="run_gone"):
    _gone = {p: _c30.get(p) for p in ("/api/models", "/api/corpus")}
    _gone_health = _c30.get("/api/health").json()
check("EC3: the edge's time is NURBALA_EDGE_TTL where it is a number of seconds, five minutes otherwise; and "
      "while no corpus can be served, the three are kept by nobody and health names no digest",
      _long == "public, max-age=60, s-maxage=3600" and _bad_ttl == "public, max-age=60, s-maxage=300"
      and all(r.headers.get("cache-control") == "no-store" and "etag" not in r.headers
              and r.json()["fault"]["code"] == "RUN_NOT_FOUND" for r in _gone.values())
      and _gone_health["corpus"] is None, str(({p: r.headers.get("cache-control") for p, r in _gone.items()},
                                               _gone_health)))
check("EC4: a fault about the source is never kept; one about the claim or the resource, read from a "
      "corpus known by its digest, is; an answer that is not a 200, not JSON, or not an envelope is not",
      all(_edge.keepable(200, json.dumps({"corpus": {"identity": {"sha256": "a" * 64}},
                                          "fault": {"code": c}}).encode()) is None
          for c in ("CORPUS_INVALID", "RUN_NOT_FOUND", "CATALOG_UNAVAILABLE"))
      and _edge.keepable(200, json.dumps({"corpus": {"identity": {"sha256": "a" * 64}},
                                          "fault": {"code": "ESTIMATOR_NOT_GATED"}}).encode()) == "a" * 64
      and _edge.keepable(404, json.dumps({"corpus": {"identity": {"sha256": "a" * 64}}}).encode()) is None
      and _edge.keepable(200, b"<html>") is None and _edge.keepable(200, b"[1]") is None
      and _edge.keepable(200, json.dumps({"corpus": {"identity": None}}).encode()) is None)
corpus_mod.active.cache_clear()

# ---------------------------------------------------------------------------
print("\n32 — Turnstile, where its secret is set, before a code is sent or a message kept")
# ---------------------------------------------------------------------------
# The plan's phase 4 (webapp/api/turnstile.py): every code the login sends
# spends the SMS account's credit, and the contact form writes the inbox.
# Cloudflare is an opener of the suite's, answering as siteverify would.
from webapp.api import contact as _contact32                          # noqa: E402
from webapp.api import turnstile as _ts                               # noqa: E402

_ENV32 = ("DATABASE_URL", "NURBALA_STORE_SECRET", "NURBALA_SMS_PROVIDER", "NURBALA_SITE_ORIGINS",
          "NURBALA_TURNSTILE_SECRET", "NURBALA_INBOX")
_kept32 = ({k: os.environ.get(k) for k in _ENV32}, accounts_mod.CLOCK, _ts.OPENER, _contact32.MESSAGES)
_seen32 = []


def _cf32(answers):
    def open_(req, timeout):
        _seen32.append((req.full_url, dict(_up.parse_qsl(req.data.decode())), timeout))
        a = answers.pop(0)
        if isinstance(a, Exception):
            raise a
        return _Answer(json.dumps(a).encode())
    return open_


import urllib.parse as _up                                            # noqa: E402

try:
    with tempfile.TemporaryDirectory() as _tmp32:
        for _k in _ENV32:
            os.environ.pop(_k, None)
        _now32 = [1_800_000_000]
        accounts_mod.CLOCK = lambda: _now32[0]
        os.environ.update({"DATABASE_URL": f"sqlite:///{_tmp32}/store.sqlite3",
                           "NURBALA_STORE_SECRET": "made-up-for-the-suites-0123456789abcdef",
                           "NURBALA_SMS_PROVIDER": "fake"})
        with contextlib.redirect_stdout(io.StringIO()):
            _c32 = TestClient(api.app, base_url="https://testserver", raise_server_exceptions=False)
        _O32 = {"origin": "https://testserver"}

        def _code32(phone, token=None):
            _now32[0] += 2 * 86400
            body = {"phone": phone} if token is None else {"phone": phone, "turnstile": token}
            return _c32.post("/api/account/code", json=body, headers=_O32)

        _n0 = len(sms_mod.FAKE.outbox)
        _off32 = _code32("09120000321")
        _n1 = len(sms_mod.FAKE.outbox)
        os.environ["NURBALA_TURNSTILE_SECRET"] = "made-up-turnstile-secret-0123"
        _ts.OPENER = _cf32([{"success": False, "error-codes": ["invalid-input-response"]},
                            {"success": True}, TimeoutError("slow")])
        _none32 = _code32("09120000322")
        _bad32 = _code32("09120000323", "a-token-cloudflare-refuses")
        _n2 = len(sms_mod.FAKE.outbox)
        _good32 = _code32("09120000324", "a-token-cloudflare-takes")
        _n3 = len(sms_mod.FAKE.outbox)
        _slow32 = _code32("09120000325", "a-token-nobody-answers-for")
        _n4 = len(sms_mod.FAKE.outbox)
        check("TS1: without Turnstile's secret the code is sent as before; with it, a request without a token "
              "is refused 403 TURNSTILE, in Persian, before Cloudflare is asked, and so are a token "
              "Cloudflare refuses and one it does not answer for -- no message sent for any of them -- and "
              "a token it takes sends the code",
              _off32.status_code == 200 and _n1 == _n0 + 1
              and all(r.status_code == 403 and r.json()["detail"]["code"] == "TURNSTILE"
                      and r.json()["detail"]["fa"] == _ts.REFUSED_FA for r in (_none32, _bad32, _slow32))
              and _n2 == _n1 and _good32.status_code == 200 and _n3 == _n2 + 1 and _n4 == _n3
              and len(_seen32) == 3,
              str((_off32.status_code, _none32.status_code, _bad32.status_code, _good32.status_code,
                   _slow32.status_code, _n0, _n1, _n2, _n3, _n4)))
        check("TS2: Cloudflare is asked by one POST to siteverify with the secret, the token and the client's "
              "address, ten seconds at most",
              all(u == "https://challenges.cloudflare.com/turnstile/v0/siteverify" and t == 10
                  and f["secret"] == "made-up-turnstile-secret-0123" and "remoteip" in f
                  for u, f, t in _seen32)
              and [f["response"] for _, f, _ in _seen32]
              == ["a-token-cloudflare-refuses", "a-token-cloudflare-takes", "a-token-nobody-answers-for"],
              str(_seen32))

        os.environ["NURBALA_INBOX"] = "on"
        _contact32.MESSAGES = Path(_tmp32) / "messages.jsonl"
        _contact32.CONTACT_LIMIT.clear()
        _msg = {"name": "سهند", "email": "someone@example.com", "subject": "یک پرسش", "body": "این یک پیام آزمایشی است."}
        _ts.OPENER = _cf32([{"success": True}])
        _c_none = _c32.post("/api/contact", json=_msg)
        _kept_none = _contact32.MESSAGES.exists()
        _c_good = _c32.post("/api/contact", json={**_msg, "turnstile": "a-token-cloudflare-takes"})
        check("TS3: with Turnstile's secret, a message without a token is refused 403 TURNSTILE and nothing is "
              "written; with a token Cloudflare takes, it is kept",
              _c_none.status_code == 403 and _c_none.json()["detail"]["code"] == "TURNSTILE" and not _kept_none
              and _c_good.status_code == 200 and _contact32.MESSAGES.exists(),
              str((_c_none.status_code, _c_good.status_code, _kept_none)))
finally:
    for _k, _v in _kept32[0].items():
        os.environ.pop(_k, None)
        if _v is not None:
            os.environ[_k] = _v
    accounts_mod.CLOCK, _ts.OPENER, _contact32.MESSAGES = _kept32[1], _kept32[2], _kept32[3]
    _contact32.CONTACT_LIMIT.clear()


# ---------------------------------------------------------------------------
print("\n33 — the API's own numbers, for the server's collector and nobody else")
# ---------------------------------------------------------------------------
# The plan's phase 7 (webapp/api/metrics.py): GET /metrics, Prometheus's text
# format, counted by route template; refused through the edge.
import re as _re33                                                      # noqa: E402

from starlette.applications import Starlette as _Starlette33           # noqa: E402
from starlette.middleware import Middleware as _Middleware33           # noqa: E402
from starlette.routing import Route as _Route33                        # noqa: E402

from webapp.api import metrics as _mt                                   # noqa: E402
from webapp.api.main import app as _app33                              # noqa: E402

_c33 = TestClient(_app33, raise_server_exceptions=False)


def _count33(text: str, route: str, code: str | None = None) -> int:
    """nurbala_requests_total for a route (and a status), summed over methods."""
    total = 0
    for line in text.splitlines():
        m = _re33.match(r'nurbala_requests_total\{route="([^"]*)",method="([^"]*)",code="([^"]*)"\} (\d+)$', line)
        if m and m.group(1) == route and (code is None or m.group(3) == code):
            total += int(m.group(4))
    return total


def _value33(text: str, name: str) -> float | None:
    for line in text.splitlines():
        if line.startswith(name + " "):
            return float(line.split()[-1])
    return None


_q33 = "سمند زیر ۲ میلیارد"
_b33 = _c33.get("/metrics").text
_c33.get("/api/search", params={"q": _q33})
_c33.get("/api/listing/bama:q571duyy", headers={"X-Real-IP": "203.0.113.9"})
_c33.get("/nothing/here/0912345")
_r33 = _c33.get("/metrics")
_a33 = _r33.text
check("MT1: /metrics answers in Prometheus's text format and counts each answer by its route's template -- "
      "a listing under /api/listing/{listing_id}, never its id; a path no route has under «unmatched» -- "
      "and each route's histogram counts what its counter counts; the question, the id and the address "
      "are nowhere in it",
      _r33.status_code == 200 and _r33.headers["content-type"] == "text/plain; version=0.0.4; charset=utf-8"
      and _count33(_a33, "/api/search", "200") == _count33(_b33, "/api/search", "200") + 1
      and _count33(_a33, "/api/listing/{listing_id}") == _count33(_b33, "/api/listing/{listing_id}") + 1
      and _count33(_a33, "unmatched", "404") == _count33(_b33, "unmatched", "404") + 1
      and _value33(_a33, 'nurbala_request_seconds_count{route="/api/search"}') == _count33(_a33, "/api/search")
      and _value33(_a33, 'nurbala_request_seconds_bucket{route="/api/search",le="+Inf"}')
      == _count33(_a33, "/api/search")
      and _q33 not in _a33 and "سمند" not in _a33 and "q571duyy" not in _a33 and "203.0.113.9" not in _a33
      and "0912345" not in _a33,
      _a33[:600])

_edge33 = [_c33.get("/metrics", headers={h: "198.51.100.7"}).status_code
           for h in ("X-Forwarded-For", "CF-Connecting-IP")]
check("MT2: a request that came through the edge -- it carries nginx's X-Forwarded-For or Cloudflare's "
      "CF-Connecting-IP -- is answered 404: only the collector, on the environment's own network, reads it",
      _edge33 == [404, 404], str(_edge33))

_reg33 = _mt.Registry(clock=lambda: 1793750400.0)
for _sec in (0.25, 0.3, 0.31, 20.0):
    _reg33.observe("/api/search", "GET", 200, _sec)
_reg33.observe("/api/search", "BREW", 405, 0.001)
_l33 = "\n".join(_reg33.lines())
check("MT3: the histogram is cumulative, with a bucket at the search's 300 ms target: 0.25 and 0.3 are "
      "within it, 0.31 is not, 20 s only in +Inf; a method no route takes is «other», so a client cannot "
      "add labels",
      'nurbala_request_seconds_bucket{route="/api/search",le="0.2"} 1' in _l33
      and 'nurbala_request_seconds_bucket{route="/api/search",le="0.3"} 3' in _l33
      and 'nurbala_request_seconds_bucket{route="/api/search",le="0.5"} 4' in _l33
      and 'nurbala_request_seconds_bucket{route="/api/search",le="10"} 4' in _l33
      and 'nurbala_request_seconds_bucket{route="/api/search",le="+Inf"} 5' in _l33
      and 'nurbala_request_seconds_count{route="/api/search"} 5' in _l33
      and 'nurbala_requests_total{route="/api/search",method="other",code="405"} 1' in _l33
      and "BREW" not in _l33 and "nurbala_process_start_time_seconds 1793750400.0" in _l33, _l33)


async def _boom33(request):
    raise RuntimeError("an error of ours")

_bc33 = TestClient(_Starlette33(routes=[_Route33("/boom", _boom33)],
                                middleware=[_Middleware33(_mt.Measure)]), raise_server_exceptions=False)
_before500 = _mt.REGISTRY.requests.get(("/boom", "GET", 500), 0)
_boom_status = _bc33.get("/boom").status_code
check("MT4: an answer that ended in an error of ours is counted, as a 500, by its route",
      _boom_status == 500 and _mt.REGISTRY.requests.get(("/boom", "GET", 500), 0) == _before500 + 1,
      str((_boom_status, _mt.REGISTRY.requests.get(("/boom", "GET", 500)))))

_h33 = _c33.get("/api/health").json()
_cp33 = _c33.get("/api/corpus").json()
check("MT5: the corpus served is named by its run, its kind and the digest /api/health names",
      f'nurbala_corpus_info{{run_id="{_cp33["corpus"]["identity"]["run_id"]}",kind="{_cp33["status"]["kind"]}",'
      f'sha256="{_h33["corpus"]}"}} 1' in _a33 and _cp33["status"]["kind"] == "REAL",
      str([l for l in _a33.splitlines() if l.startswith("nurbala_corpus_info")]))


# ---------------------------------------------------------------------------
print("\n34 — the filter panel: a price, a year and a mileage between two ends, a make, a model, a province, the order and how many")
# ---------------------------------------------------------------------------
# The owner's choice of 2026-11-25: a reader filters as on Divar, chooses the
# order -- «ارزان نسبت به بازار», «ارزان‌ترین», «کم‌کارکردترین» -- and how many
# listings to see, on the filter page (`/api/filter`) or beside the sentence
# (`/api/search`), where the panel's end of a constraint replaces the
# sentence's same end. Over HTTP, from an artifact written to a temporary
# directory. Every expected list below is worked out by hand from the twelve
# listings, not by the code under test.
#
#   id  make    model year  km        grade       price (M)  province
#   a1  Peugeot 206   1398  120,000   plausible   400        تهران
#   a2  Peugeot 206   1398   90,000   plausible   500        فارس
#   a3  Peugeot 206   1398   60,000   plausible   600        تهران
#   b1  Peugeot 206   1400   40,000   plausible   700        تهران
#   b2  Peugeot 206   1400   30,000   plausible   800        --
#   c1  IKCO    Dena  1400   50,000   plausible   1000       تهران
#   c2  IKCO    Dena  1400   20,000   plausible   1100       فارس
#   c3  IKCO    Dena  1400   70,000   plausible   1200       تهران
#   c4  IKCO    Dena  1400   10,000   plausible   1300       اصفهان
#   u1  Peugeot 206   1398   80,000   plausible   --         تهران
#   y0  Peugeot 206   --    100,000   plausible   450        تهران
#   k0  IKCO    Dena  1400  999,990   suspicious  900        تهران
#
# The middles, as a model's page gives them by year (three priced or more):
# 206 of 1398, a1 a2 a3, 500M of 3; 206 of 1400, two priced, none; Dena of
# 1400, c1 to c4 and k0, 1100M of 5. Against them: a1 -20%, a2 0, a3 +20%,
# k0 -18.2%, c1 -9.1%, c2 0, c3 +9.1%, c4 +18.2%.
_F34 = [
    ("a1", "Peugeot", "206", 1398, 120_000, "plausible", 400, "تهران"),
    ("a2", "Peugeot", "206", 1398, 90_000, "plausible", 500, "فارس"),
    ("a3", "Peugeot", "206", 1398, 60_000, "plausible", 600, "تهران"),
    ("b1", "Peugeot", "206", 1400, 40_000, "plausible", 700, "تهران"),
    ("b2", "Peugeot", "206", 1400, 30_000, "plausible", 800, None),
    ("c1", "IKCO", "Dena", 1400, 50_000, "plausible", 1000, "تهران"),
    ("c2", "IKCO", "Dena", 1400, 20_000, "plausible", 1100, "فارس"),
    ("c3", "IKCO", "Dena", 1400, 70_000, "plausible", 1200, "تهران"),
    ("c4", "IKCO", "Dena", 1400, 10_000, "plausible", 1300, "اصفهان"),
    ("u1", "Peugeot", "206", 1398, 80_000, "plausible", None, "تهران"),
    ("y0", "Peugeot", "206", None, 100_000, "plausible", 450, "تهران"),
    ("k0", "IKCO", "Dena", 1400, 999_990, "suspicious", 900, "تهران"),
]


def _filter_artifact() -> str:
    rows = []
    for i, mk, md, y, km, grade, price, prov in _F34:
        r = {"listing_id": i, "product_class": "vehicle", "make": mk, "model": md,
             "trim": "base", "mileage_km": km, "mileage_status": grade, "price_kind": "cash"}
        if y is not None:
            r["year_jalali"] = y
        if price is not None:
            r["asking_price_toman"] = price * 1_000_000
            r["price_status"] = "display_confirmed"
        if prov is not None:
            r["province"] = prov
        rows.append(r)
    return json.dumps({"schema": SCHEMA, "run_id": RUN, "source": "bama.ir",
                       "collected_on": "2026-11-25", "listings": rows}, ensure_ascii=False)


def _ids34(j, key="evidence"):
    return [x["id"] for x in j[key]]


with corpus_dir(_filter_artifact()):
    _c34 = TestClient(api.app, raise_server_exceptions=False)

    def _f34(params, path="/api/filter"):
        r = _c34.get(path, params={"k": 100, **params})
        return r.status_code, r.json()

    _st, _j = _f34({})
    check("FL1: the filter page with nothing set: every car, in «ارزان نسبت به بازار» order -- furthest below "
          "its middle first, a tie the cheaper first, then the listings with no middle, the priced "
          "cheapest first, then the unpriced",
          _st == 200 and _j["sort"] == "market" and _j["evidence_total"] == 12
          and _ids34(_j) == ["a1", "k0", "c1", "a2", "c2", "c3", "c4", "a3", "y0", "b1", "b2", "u1"],
          str((_st, _ids34(_j))))
    _by = {x["id"]: x for x in _j["evidence"]}
    check("FL2: each listing carries its make, model and year's middle and how many priced listings stand "
          "behind it; none under three, and none where the year is missing",
          (_by["a1"]["year_middle_toman"], _by["a1"]["year_middle_priced"]) == (500_000_000, 3)
          and (_by["u1"]["year_middle_toman"], _by["u1"]["year_middle_priced"]) == (500_000_000, 3)
          and (_by["b1"]["year_middle_toman"], _by["b1"]["year_middle_priced"]) == (None, 2)
          and (_by["c1"]["year_middle_toman"], _by["c1"]["year_middle_priced"]) == (1_100_000_000, 5)
          and (_by["y0"]["year_middle_toman"], _by["y0"]["year_middle_priced"]) == (None, 0),
          str({i: (x["year_middle_toman"], x["year_middle_priced"]) for i, x in _by.items()}))

    _st, _j = _f34({"sort": "price"})
    check("FL3: «ارزان‌ترین»: by price, the unpriced last",
          _ids34(_j) == ["a1", "y0", "a2", "a3", "b1", "b2", "k0", "c1", "c2", "c3", "c4", "u1"],
          str(_ids34(_j)))
    _st, _j = _f34({"sort": "mileage"})
    check("FL4: «کم‌کارکردترین»: by a plausible odometer, a suspicious one last",
          _ids34(_j) == ["c4", "c2", "b2", "b1", "c1", "a3", "c3", "u1", "a2", "y0", "a1", "k0"],
          str(_ids34(_j)))

    _st, _j = _f34({"price_min": 500_000_000, "price_max": 1_000_000_000})
    check("FL5: a price between two amounts, both ends inclusive; a listing with no price is held apart, "
          "saying the budget could not be checked",
          _ids34(_j) == ["k0", "c1", "a2", "a3", "b1", "b2"]
          and _ids34(_j, "evidence_unchecked") == ["u1"]
          and _j["evidence_unchecked"][0]["unchecked"] == ["budget"]
          and _j["intent"]["budget_min_toman"] == 500_000_000
          and _j["intent"]["budget_max_toman"] == 1_000_000_000
          and _j["intent"]["from_filter"] == ["budget"],
          str((_ids34(_j), _ids34(_j, "evidence_unchecked"), _j["intent"]["from_filter"])))
    _st, _j = _f34({"year_min": 1399, "year_max": 1400, "sort": "price"})
    check("FL6: a year between two years; a listing with no year is held apart",
          _ids34(_j) == ["b1", "b2", "k0", "c1", "c2", "c3", "c4"]
          and _ids34(_j, "evidence_unchecked") == ["y0"]
          and (_j["intent"]["year_min"], _j["intent"]["year_max"]) == (1399, 1400),
          str((_ids34(_j), _ids34(_j, "evidence_unchecked"))))
    _st, _j = _f34({"km_min": 20_000, "km_max": 60_000, "sort": "mileage"})
    check("FL7: a mileage between two readings, both inclusive; a suspicious reading is held apart",
          _ids34(_j) == ["c2", "b2", "b1", "c1", "a3"]
          and _ids34(_j, "evidence_unchecked") == ["k0"]
          and _j["evidence_unchecked"][0]["unchecked"] == ["mileage"]
          and (_j["intent"]["min_mileage_km"], _j["intent"]["max_mileage_km"]) == (20_000, 60_000),
          str((_ids34(_j), _ids34(_j, "evidence_unchecked"))))
    _st, _j = _f34({"make": "IKCO", "sort": "price"})
    _st2, _j2 = _f34({"make": "IKCO", "model": "Dena", "sort": "price"})
    _st3, _j3 = _f34({"make": "Peugeot", "model": "Dena"})
    check("FL8: a make, and a make with its model: another make or model is no candidate at all, not held apart",
          _ids34(_j) == ["k0", "c1", "c2", "c3", "c4"] and _j["evidence_unchecked_total"] == 0
          and _ids34(_j2) == _ids34(_j) and _j2["intent"]["from_filter"] == ["make", "model"]
          and _j3["evidence_total"] == 0 and _j3["evidence_unchecked_total"] == 0,
          str((_ids34(_j), _ids34(_j2), _j3["evidence_total"])))
    _st, _j = _f34({"province": "تهران", "sort": "price"})
    check("FL9: a province: another is left out, a listing with none is held apart",
          _ids34(_j) == ["a1", "y0", "a3", "b1", "k0", "c1", "c3", "u1"]
          and _ids34(_j, "evidence_unchecked") == ["b2"],
          str((_ids34(_j), _ids34(_j, "evidence_unchecked"))))
    _st, _j = _f34({"k": 3})
    check("FL10: as many as the reader asked for, and the total of all",
          _ids34(_j) == ["a1", "k0", "c1"] and _j["evidence_total"] == 12, str((_ids34(_j), _j["evidence_total"])))
    _st, _j = _f34({"make": "", "model": " ", "province": ""})
    check("FL11: a field left empty is no filter", _st == 200 and _j["evidence_total"] == 12
          and _j["intent"]["from_filter"] == [], str((_st, _j.get("evidence_total"))))

    _bad = [({"price_min": 2, "price_max": 1}, "price_min"), ({"year_min": 1401, "year_max": 1400}, "year_min"),
            ({"km_min": 5, "km_max": 4}, "km_min"), ({"province": "مشهد"}, "province"),
            ({"year_min": 1299}, None), ({"year_max": 1500}, None), ({"sort": "newest"}, None),
            ({"price_min": -1}, None)]
    _got = [(_f34(p)[0], w is None or w in json.dumps(_f34(p)[1])) for p, w in _bad]
    check("FL12: a range whose low end is above its high end, a province not of the thirty-one, a year out "
          "of the calendar, an order not offered and a negative price: each a 422, saying which",
          all(st == 422 and said for st, said in _got), str(_got))

    _st, _j = _f34({"q": "پژو ۲۰۶ زیر ۷۵۰ میلیون", "price_min": 500_000_000, "sort": "price"}, "/api/search")
    check("FL13: beside a sentence, the panel's floor joins the sentence's ceiling: 500M to 750M, the 206s "
          "between, the unpriced 206 held apart, and the answer says the budget came from the panel",
          _st == 200 and (_j["intent"]["budget_min_toman"], _j["intent"]["budget_max_toman"])
          == (500_000_000, 750_000_000)
          and _ids34(_j) == ["a2", "a3", "b1"] and _ids34(_j, "evidence_unchecked") == ["u1"]
          and _j["intent"]["from_filter"] == ["budget"],
          str((_st, _j.get("intent", {}).get("budget_min_toman"), _ids34(_j))))
    _st, _j = _f34({"q": "پژو ۲۰۶ زیر ۷۵۰ میلیون", "price_max": 650_000_000, "sort": "price"}, "/api/search")
    check("FL14: and the panel's ceiling replaces the sentence's",
          _j["intent"]["budget_max_toman"] == 650_000_000 and _ids34(_j) == ["a1", "y0", "a2", "a3"],
          str((_j["intent"]["budget_max_toman"], _ids34(_j))))
    _st, _j = _f34({"q": "پژو ۲۰۶"}, "/api/search")
    check("FL15: a search that asks for no order is in the corpus's order, as before, and says so",
          _j["sort"] is None and _ids34(_j) == ["a1", "a2", "a3", "b1", "b2", "u1", "y0"],
          str((_j["sort"], _ids34(_j))))
    _rw = _c34.post("/api/search/reweight", params={"q": "پژو ۲۰۶", "k": 100, "price_max": 600_000_000,
                                                    "sort": "market"}, json={}).json()
    _sr = _f34({"q": "پژو ۲۰۶", "price_max": 600_000_000, "sort": "market"}, "/api/search")[1]
    check("FL16: reweight carries the panel and the order as search does",
          _ids34(_rw) == _ids34(_sr) == ["a1", "a2", "a3", "y0"] and _rw["sort"] == "market",
          str((_ids34(_rw), _ids34(_sr))))

# The ranked path, where a corpus clears the gate: a filter's other ends are
# checks there too, never let through.
from nurbala.appraisal import Row as _Row34                           # noqa: E402
from nurbala.ranking import IntentSpec as _Spec34, retrieve as _retrieve34   # noqa: E402

_rows34 = [_Row34(listing_id=i, cluster_id=i, first_seen_ordinal=0, model_key=k, year_jalali=y,
                  mileage_km=km, asking_price_toman=p)
           for i, k, y, km, p in (("r1", "IKCO|Dena|x", 1398, 30_000, 1e9), ("r2", "IKCO|Dena|x", 1402, 30_000, 1e9),
                                  ("r3", "IKCO|Dena|x", 1400, 5_000, 1e9), ("r4", "Saipa|Pride|x", 1400, 30_000, 1e9),
                                  ("r5", "IKCO|Dena|x", 1400, 30_000, 1e9), ("r6", "pride", 1400, 30_000, 1e9))]
_kept34, _, _ = _retrieve34(_rows34, _Spec34(raw_query="", year_max=1401, min_mileage_km=10_000,
                                             makes=("ikco",)), min_results=1)
check("FL17: on the ranked path a latest year, a least mileage and a make are checked: of six rows, the "
      "two IKCOs of 1401 or before with 10,000 km or more stay, and a row whose key names no make is no make's",
      [r.listing_id for r in _kept34] == ["r1", "r5"], str([r.listing_id for r in _kept34]))


# ---------------------------------------------------------------------------
print("\n35 — the live corpus: the crawl's file, read again when a crawl writes it")
# ---------------------------------------------------------------------------
_env35 = {k: os.environ.get(k) for k in ("NURBALA_RUN", "NURBALA_LIVE")}
_dir35 = tempfile.TemporaryDirectory()
_file35 = Path(_dir35.name) / "corpus.json"
_seed35, _mono35 = corpus_reader.LIVE_SEED, corpus_mod._monotonic
_clock35 = [1000.0]
_row35 = json.loads((ROOT / "data" / "corpora" / f"{RUN}.json").read_text(encoding="utf-8"))["listings"][0]


def _write35(path, n):
    path.write_text(json.dumps({"schema": "caro.corpus/1", "run_id": "live", "source": "bama+divar",
                                "collected_on": "2026-12-31",
                                "listings": [{**_row35, "listing_id": f"bama:x{i}"} for i in range(n)]}), encoding="utf-8")


def _rows35():
    return TestClient(api.app).get("/api/corpus").json()["corpus"]["rows"]


def _settled35(want):
    for _ in range(100):
        if _rows35() == want:
            return True
        time.sleep(0.02)
    return False


try:
    corpus_reader.LIVE_SEED = Path(_dir35.name) / "seed.json"
    _write35(corpus_reader.LIVE_SEED, 1)
    os.environ.update({"NURBALA_RUN": "live", "NURBALA_LIVE": str(_file35)})
    corpus_mod._monotonic = lambda: _clock35[0]
    corpus_mod.active.cache_clear()
    _first35 = _rows35()
    _write35(_file35, 3)
    _soon35 = _rows35()
    _clock35[0] += corpus_mod.RETRY_S
    _then35 = _settled35(3)
    _file35.write_text('{"schema": "caro.corpus/1", "listi', encoding="utf-8")
    _clock35[0] += corpus_mod.RETRY_S
    _rows35()
    time.sleep(0.2)
    _broken35 = (_rows35(), TestClient(api.app).get("/api/corpus").json()["status"]["kind"])
finally:
    corpus_reader.LIVE_SEED, corpus_mod._monotonic = _seed35, _mono35
    for _k, _v in _env35.items():
        os.environ.pop(_k, None)
        if _v is not None:
            os.environ[_k] = _v
    corpus_mod.active.cache_clear()
check("LV1: until the first crawl the image's snapshot is served; a file a crawl wrote is read at the next look, "
      f"{corpus_mod.RETRY_S:.0f} s at most, and not before", (_first35, _soon35, _then35) == (1, 1, True),
      str((_first35, _soon35, _then35)))
check("LV2: a file that will not load is not swapped in: the last good corpus goes on being served",
      _broken35 == (3, "REAL"), str(_broken35))


print()
if FAILS:
    print(f"FAILED ({len(FAILS)}): " + ", ".join(FAILS))
    raise SystemExit(1)
print("all tests passed")
