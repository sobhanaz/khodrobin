"""Which corpus the site is serving, and the honesty that follows from it.

The platform has to answer one question before it answers any other: *what is
this data?* Nurbala's whole claim is that a number never travels without the
grade of the evidence behind it, and a website is the easiest place in the
world to lose that — a listing card looks identical whether it came from a
real Bama page or from a generated fixture.

So the corpus is loaded through here, it always reports which kind it is, and
every API response carries that label. `docs/DEMO_SCRIPT.md` makes the same
rule for the video: the SYNTHETIC / REAL DATA marker is persistent, not a
title card. This is that rule, in the product.

Three states, and which one you are in is chosen here:

    REAL        data/corpora/<run>.json, if a published artifact exists.
                Loaded through nurbala.corpus_reader, which fails closed on
                missing provenance: how much of it reaches W1 depends on
                whether the artifact carries price and mileage provenance,
                and on an artifact that does not, `rows` is empty while
                `listings` is not. Either way `gated` is False — D43, no
                estimator has cleared the gate on a real corpus — so what is
                served is evidence, never a ranking.

    SYNTHETIC   the corpus nurbala/synthetic.py generates, the one the ranking
                suite measures ranking on. Real code, real ranking, known true
                prices — which is why the gate passes on it and a shortlist
                can actually be served.

    UNUSABLE    nothing may be served and this is not the documented absence.
                Two ways in, kept apart by `fault`: an artifact that EXISTS
                and would not load, and a run an operator ASKED FOR that is
                not on disk.

The synthetic fallback is deliberate and is not a workaround: with no real
corpus present the product should still be usable and should say, on every
screen, that what it is showing is a demonstration.

The third state exists because the first two used to absorb it. D49: absence
is a fallback, failure is not. A corpus that fails validate(), a volume that
cannot be addressed, a truncated write, a tampered file — every one of them
used to return None from `_real()` and come back as a working site serving
generated data under a SYNTHETIC badge that was, in each case, displayed
correctly. Nothing lied, nobody was told, and there was no error to notice.

## Which run, and why the default was never reached

`active()` defaulted to `run3` and `data/corpora/run3.json` has not existed
since D46 — that corpus was never committed and is not recoverable. So the
existence check at the top of `_real()` failed on every request of every
deployment, and the site served SYNTHETIC unconditionally. It did so while
labelling itself correctly, which is why nobody noticed: the badge said
SYNTHETIC and it was.

That is the same defect D49 was written about, one level up. D49 closed the
case where a real artifact failed to LOAD; this was the case where a real
artifact was never LOOKED FOR. The fix is `NURBALA_RUN` — an explicit name, a
default that points at an artifact that actually exists, and no path where
the run in force is unstated:

    NURBALA_RUN set, artifact present    → REAL
    NURBALA_RUN set, artifact absent     → UNUSABLE / RUN_NOT_FOUND. An operator
                                        named a run; serving a different
                                        corpus instead is the silent
                                        substitution this module exists to
                                        prevent.
    unset, DEFAULT_RUN present        → REAL
    unset, DEFAULT_RUN absent         → SYNTHETIC, and `note_fa` NAMES the
                                        path it looked for.

The last line is D49 applied rather than softened. On a fresh clone there is
no corpus, because none is committed; that is absence, absence is a fallback,
and a fault that fires on the documented normal state is a fault nobody reads.
What was wrong before was not the fallback — it was that the fallback said
nothing about what it had looked for. It says so now.

## From the catalog

`NURBALA_CATALOG_URL` names a database that holds the published runs
(nurbala/catalog.py, docs/SERVICES.md step 1). Where it is set, the run is read
from there and the files are not looked at: the same records, through the
same mapping, so the same corpus — and a model's history becomes one indexed
read instead of every corpus in memory (webapp/api/market.py).

    NURBALA_CATALOG_URL set, run in it      → REAL, as from the file
    set, and it cannot serve the run     → UNUSABLE / CATALOG_UNAVAILABLE:
                                           not opened, never loaded, or
                                           without the run. Never the files
                                           and never the synthetic corpus —
                                           the deployment said where its
                                           evidence is read from.

A database can be down for a minute where a file cannot, so that one state
is not kept for the life of the process: after `RETRY_S` the next request
opens the catalog again.
"""

from __future__ import annotations

import os
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from nurbala.catalog import CATALOG_ENV

ROOT = Path(__file__).resolve().parent.parent.parent

# The run served when nothing says otherwise. It is a constant rather than a
# literal in a signature so that the tests can follow it: a suite that hardcodes
# "run11" keeps passing on the day the default stops existing, which is exactly
# the failure this replaces.
DEFAULT_RUN = "run17"
RUN_ENV = "NURBALA_RUN"


def configured() -> tuple[str, bool]:
    """(the run to serve, whether an operator named it).

    The flag is the whole reason this is not one `os.environ.get` at the call
    site. A missing artifact means two different things depending on it — a
    misconfiguration to report, or the documented absence to fall back from —
    and those two cases are indistinguishable once the name has been resolved.
    """
    named = os.environ.get(RUN_ENV, "").strip()
    return (named, True) if named else (DEFAULT_RUN, False)


@dataclass(frozen=True)
class Corpus:
    kind: str                 # "SYNTHETIC" | "REAL" | "UNUSABLE"
    label_fa: str
    rows: list                # nurbala.appraisal.Row — the APPRAISABLE subset
    pipeline: object          # nurbala.ranking.RankingPipeline
    gated: bool               # may an estimate be served at all?
    source: str
    note_fa: str
    # Present only when the numbers rest on a published artifact. `source` is
    # a path and a path is not an identity: two deployments can serve
    # different files from `data/corpora/run3.json` and both report that
    # string honestly. The digest is what makes a served number traceable to
    # exact bytes a reviewer can fetch and re-hash.
    identity: object | None = None      # nurbala.corpus_reader.CorpusIdentity
    # Every parsed listing, not only the appraisable ones. Kept because the
    # two counts diverge on a published artifact: `eligibility()` fails closed
    # on a listing whose price or mileage arrives without provenance, so how
    # far `rows` falls short of `listings` is a property of the artifact — on
    # one that carries no provenance at all, `rows` is empty while the corpus
    # holds hundreds of listings. Reporting only `rows` there would tell a
    # buyer we looked at nothing.
    listings: list = field(default_factory=list)
    # Set only on the UNUSABLE state: what went wrong. Travels in the envelope
    # because the person who needs to see it is looking at the site (D49).
    #
    # `fault_code` is what a client branches on and `fault` is what a person
    # reads. They are two fields because UNUSABLE now has two causes — a file
    # that will not load, and a run that is not there — and those need
    # different actions from whoever sees them: fix the artifact, or fix the
    # configuration. Deriving the code by matching on the message would make
    # the branch depend on wording.
    fault: str | None = None
    fault_code: str | None = None
    # Set on a corpus read from the catalog: where a model's history is read
    # from. An address can carry a password, so it is in no repr and in no
    # response.
    catalog_url: str | None = field(default=None, repr=False)
    # When `active()` builds this state again (time.monotonic); None for a
    # state that is kept: see `RETRY_S`.
    retry_at: float | None = None

    def as_dict(self) -> dict:
        return {"kind": self.kind, "label_fa": self.label_fa,
                "rows": len(self.listings) or len(self.rows),
                "appraisable": len(self.rows), "gated": self.gated,
                "source": self.source, "note_fa": self.note_fa,
                # null, not a placeholder. A synthetic corpus has no artifact,
                # and minting a digest for it — of the generating module, say
                # — would put a number that LOOKS like evidence identity next
                # to a corpus that has none. The client renders the absence.
                "identity": (self.identity.as_dict()
                             if self.identity is not None else None),
                "fault": self.fault, "fault_code": self.fault_code}


def _synthetic(sought: str | None = None) -> Corpus:
    """The generated corpus. `sought` is the run that was looked for and was
    not there — named in the note, because a fallback that does not say what
    it fell back FROM is the silent substitution one level down."""
    # Built by the package, not by the ranking suite. The site used to import
    # tests/test_ranking.py for this, which ran every check in it and ended in
    # SystemExit when one was red: under uvicorn every request that needed a
    # corpus then answered a bare 500 (measured on 2026-10-06). Nothing here
    # imports from tests/, and the contract suite holds it to that.
    from nurbala.synthetic import build            # noqa: PLC0415
    S = build()

    note = ("این نتایج روی پیکره‌ای اجرا می‌شوند که خود پروژه تولید کرده و "
            "قیمت‌های واقعی‌اش معلوم است. رفتار سامانه را نشان می‌دهد، نه "
            "بازار ایران را.")
    if sought is not None:
        note += (f" پیکره‌ی واقعی بارگذاری نشد چون data/corpora/{sought}.json "
                 "روی دیسک نیست. پیکره‌ها در مخزن نگهداری نمی‌شوند (D46)؛ "
                 f"با NURBALA_RUN می‌شود run دیگری را صریحاً انتخاب کرد.")

    return Corpus(
        kind="SYNTHETIC",
        label_fa="پیکره‌ی ساختگی",
        rows=list(S.pool),
        pipeline=S.pipeline,
        gated=bool(S.ok),
        source="nurbala/synthetic.py",
        note_fa=note,
        identity=None,      # generated, not collected: there is no artifact
    )


def _ungated_pipeline():
    """The pipeline of a corpus nothing may be ranked on: REAL (D43) and both
    UNUSABLE states. Only its parser runs there — measured on 2026-10-06, a
    request on any of the three calls `RuleIntentParser.parse` and nothing in
    `Ranker` — and the two UNUSABLE states used to build the whole SYNTHETIC
    corpus, estimator and gate included, to borrow a parser from it.

    The estimator has never been benchmarked. `MarketEstimator.predict`
    raises `NotBenchmarked` until `benchmark()` approves it, so `Ranker` can
    physically not produce a number — which is the refusal the product shows,
    arrived at through the shipped mechanism rather than through a flag that
    says "pretend it refused". `PartialPoolingQuantiles` is named rather than
    left abstract because it is the candidate that would be fitted the day a
    corpus can judge one. It is constructed but never fitted and never called.
    """
    from nurbala.appraisal import MarketEstimator      # noqa: PLC0415
    from nurbala.hierarchical import PartialPoolingQuantiles  # noqa: PLC0415
    from nurbala.ranking import (                      # noqa: PLC0415
        RankingPipeline, Ranker, RuleIntentParser,
    )
    return RankingPipeline(
        parser=RuleIntentParser(),
        ranker=Ranker(estimator=MarketEstimator(PartialPoolingQuantiles())))


def _unusable(run_id: str, fault: BaseException) -> Corpus:
    """An artifact exists and will not load. D49: this is not a fallback.

    Serves nothing, in the state the product already knows how to render, and
    carries the fault so the site can show it rather than leaving it in a log
    nobody reads.
    """
    return Corpus(
        kind="UNUSABLE",
        label_fa="پیکره‌ی معیوب",
        rows=[], listings=[], pipeline=_ungated_pipeline(),
        gated=False,
        source=f"data/corpora/{run_id}.json",
        note_fa="یک پیکره‌ی واقعی روی دیسک هست و خوانده نمی‌شود. تا وقتی این "
                "خطا برطرف نشده، چیزی سرو نمی‌شود — و به‌جای آن به داده‌ی "
                "ساختگی برنمی‌گردیم، چون آن‌وقت سایت سالم به‌نظر می‌رسید و "
                "کسی نمی‌فهمید شواهد واقعی رد شده است.",
        fault=f"{type(fault).__name__}: {fault}",
        fault_code="CORPUS_INVALID",
    )


def _missing(run_id: str) -> Corpus:
    """`NURBALA_RUN` names a run and there is no artifact for it.

    Not the same thing as having no corpus at all, which is the SYNTHETIC
    fallback and stays one. Somebody stated which evidence this deployment
    serves; the honest answers are that run or nothing, and serving a
    generated corpus instead would be a substitution nobody asked for and
    nobody would see — the badge would read SYNTHETIC and be correct.

    It is UNUSABLE rather than a fourth kind because `kind` answers "what may
    be shown on this screen", and the answer is identical to the broken-file
    case: nothing, plus a reason. The difference between the two causes is
    what `fault_code` is for, and a fourth kind every client switch handled
    exactly like UNUSABLE would put one distinction in two places.
    """
    return Corpus(
        kind="UNUSABLE",
        label_fa="پیکره‌ی انتخاب‌شده پیدا نشد",
        rows=[], listings=[], pipeline=_ungated_pipeline(),
        gated=False,
        source=f"data/corpora/{run_id}.json",
        note_fa=f"متغیر {RUN_ENV} روی «{run_id}» تنظیم شده و فایل آن روی دیسک "
                "نیست. به‌جای این‌که بی‌صدا پیکره‌ی ساختگی سرو شود، چیزی سرو "
                "نمی‌شود: وقتی کسی صریحاً گفته کدام شواهد باید سرو شود، "
                "جایگزین‌کردن آن با داده‌ی تولیدشده همان اشتباهی است که "
                "برچسب پیکره برای جلوگیری از آن ساخته شده.",
        fault=f"{RUN_ENV}={run_id!r} names a run with no artifact at "
              f"data/corpora/{run_id}.json",
        fault_code="RUN_NOT_FOUND",
    )


_REAL_NOTE = ("آگهی‌های واقعی. هیچ برآوردگری روی پیکره‌ی واقعی از دروازه‌ی "
              "پذیرش عبور نکرده، پس رتبه‌بندی سرو نمی‌شود و آنچه می‌بینید "
              "شواهد است، نه توصیه.")


def _real(run_id: str) -> Corpus | None:
    from nurbala.corpus_reader import (            # noqa: PLC0415
        corpus_identity, corpus_path, load_corpus, rows_from_corpus,
    )
    # Absence is a fallback; failure is not (D49). The existence check is made
    # HERE, before anything can raise, so the two cases can never collapse into
    # one `except`. Everything after this line runs with an artifact on disk,
    # and no error below is allowed to end in a synthetic success.
    if not corpus_path(run_id).exists():
        return None

    try:
        artifact = load_corpus(run_id)
        identity = corpus_identity(run_id)
        listings, rows = rows_from_corpus(artifact)
    except Exception as e:                      # noqa: BLE001 — deliberate
        # Broad on purpose. The catalogue of ways a file fails to load is not
        # closeable — ValueError from the guards, OSError from a volume,
        # UnicodeDecodeError from a truncated write, a TypeError from a schema
        # change — and narrowing this would silently re-open the exact hole
        # D49 exists to close, because the uncaught ones would propagate out
        # of `active()` and 500 the site instead of reporting the fault.
        return _unusable(run_id, e)

    return Corpus(
        kind="REAL",
        label_fa="داده‌ی واقعی",
        rows=rows,
        listings=listings,
        # No estimator has ever cleared the acceptance gate on a real corpus
        # (D43), so `Ranker.score` raises and no shortlist exists. The product
        # shows evidence and refuses the ranking rather than inventing one.
        pipeline=_ungated_pipeline(),
        gated=False,
        source=identity.path,
        note_fa=_REAL_NOTE,
        identity=identity,
    )


# How long a catalog that could not serve is believed before it is asked again.
RETRY_S = 30.0
_monotonic = time.monotonic          # the suites move it


def _catalog_unavailable(run_id: str, why: str) -> Corpus:
    """NURBALA_CATALOG_URL names the catalog and it cannot serve `run_id`.

    Not a fallback to the files and not to the synthetic corpus: a deployment
    that says where its evidence is read from, and serves it from somewhere
    else, is the substitution this module exists to prevent. `why` never
    holds the address."""
    return Corpus(
        kind="UNUSABLE",
        label_fa="انبار کاتالوگ در دسترس نیست",
        rows=[], listings=[], pipeline=_ungated_pipeline(),
        gated=False,
        source=f"catalog: {run_id}",
        note_fa="این استقرار آگهی‌ها را از انبار کاتالوگ می‌خواند و آن انبار "
                "الان نمی‌تواند این run را سرو کند، پس چیزی سرو نمی‌شود. به "
                "فایل‌ها یا داده‌ی ساختگی برنمی‌گردیم: وقتی گفته شده شواهد از "
                "کجا خوانده شود، خواندن از جای دیگر همان جایگزینی بی‌صدایی است "
                "که برچسب پیکره برای جلوگیری از آن ساخته شده. چند ثانیه بعد "
                "دوباره امتحان می‌شود.",
        fault=why,
        fault_code="CATALOG_UNAVAILABLE",
        retry_at=_monotonic() + RETRY_S,
    )


def _from_catalog(url: str, run_id: str) -> Corpus:
    """The run, read from the catalog: its records through the reader's own
    mapping, its identity as it was loaded. The guards ran when it was
    loaded (`Catalog.load_run`), and do not run again on every read: that
    was most of a cold start (docs/SERVICES.md)."""
    from nurbala.catalog import HEAD, CatalogError, open_catalog     # noqa: PLC0415
    from nurbala.corpus_reader import CorpusIdentity, rows_from_records  # noqa: PLC0415
    try:
        cat = open_catalog(url)
    except CatalogError as e:
        return _catalog_unavailable(run_id, str(e))
    assert cat is not None
    try:
        version = cat.version()
        if version < HEAD:
            return _catalog_unavailable(
                run_id, f"the catalog {CATALOG_ENV} names is at version {version} and this code "
                        f"reads version {HEAD}: scripts/catalog_load.py migrates it and loads the runs")
        run = cat.run(run_id)
        if run is None:
            return _catalog_unavailable(
                run_id, f"the catalog {CATALOG_ENV} names holds no run {run_id!r}: "
                        "scripts/catalog_load.py loads data/corpora into it")
        records = cat.records(run_id)
    except Exception as e:                      # noqa: BLE001 — a database that stops answering
        return _catalog_unavailable(run_id, f"the catalog did not answer ({type(e).__name__})")
    finally:
        cat.close()
    try:
        listings, rows = rows_from_records(records)
    except Exception as e:                      # noqa: BLE001 — as `_real` does
        return _unusable(run_id, e)
    return Corpus(
        kind="REAL",
        label_fa="داده‌ی واقعی",
        rows=rows,
        listings=listings,
        pipeline=_ungated_pipeline(),
        gated=False,
        source=f"data/corpora/{run_id}.json",
        note_fa=_REAL_NOTE,
        identity=CorpusIdentity(run_id=run["run_id"], path=run["path"],
                                sha256=run["sha256"], bytes=int(run["bytes"])),
        catalog_url=url,
    )


def _serve() -> Corpus:
    """The corpus to serve, and never one this process was not asked for.

    Takes no argument on purpose. The run was a default parameter, every call
    site omitted it, and the default named an artifact that does not exist —
    so the choice was made in a signature nobody read. It is made here, from
    the environment, and `configured()` is the only place that answers
    "which run"; NURBALA_CATALOG_URL is the only one that answers "from where".
    """
    run_id, explicit = configured()
    url = os.environ.get(CATALOG_ENV, "").strip()
    if url:
        return _from_catalog(url, run_id)
    real = _real(run_id)
    if real is not None:
        return real
    return _missing(run_id) if explicit else _synthetic(sought=run_id)


def _live_version() -> tuple[str, int] | None:
    """Which bytes the live run would be read from now, or None where the run
    served is a published one, which never changes under a running process."""
    from nurbala.corpus_reader import LIVE_RUN, corpus_path     # noqa: PLC0415
    if configured()[0] != LIVE_RUN or os.environ.get(CATALOG_ENV, "").strip():
        return None
    p = corpus_path(LIVE_RUN)
    try:
        return str(p), p.stat().st_mtime_ns
    except OSError:
        return None


class _Served:
    """`active()`: the corpus this process serves, built once.
    `active.cache_clear()` forgets it, as the suites do between corpora.

    The live run is the one that changes: each crawl writes it again. Every
    `RETRY_S` a request looks at the file, and a new one is read beside the
    traffic, on a thread, while the last good one goes on being served; one
    that will not load is not swapped in.

    Once, but for one state: a catalog that could not serve is asked again
    after `RETRY_S`, because a process that kept that first answer would
    serve nothing until it was restarted. A file that will not load is kept
    as it is: reading it again gives the same answer."""

    def __init__(self) -> None:
        self._corpus: Corpus | None = None
        self._lock = threading.Lock()
        self._version: tuple[str, int] | None = None
        self._look_at = 0.0

    def _reload(self) -> None:
        fresh = _serve()
        if fresh.kind == "REAL":
            self._corpus = fresh

    def _look(self) -> None:
        now = _monotonic()
        if now < self._look_at:
            return
        self._look_at = now + RETRY_S
        version = _live_version()
        if version is not None and version != self._version:
            self._version = version
            threading.Thread(target=self._reload, name="live-corpus", daemon=True).start()

    def _stale(self, c: Corpus | None) -> bool:
        return c is None or (c.retry_at is not None and _monotonic() >= c.retry_at)

    def __call__(self) -> Corpus:
        c = self._corpus
        if not self._stale(c):
            self._look()
            return c                            # type: ignore[return-value]
        with self._lock:
            if self._stale(self._corpus):
                self._version, self._look_at = _live_version(), _monotonic() + RETRY_S
                self._corpus = _serve()
            return self._corpus                 # type: ignore[return-value]

    def cache_clear(self) -> None:
        with self._lock:
            self._corpus = None


active = _Served()
