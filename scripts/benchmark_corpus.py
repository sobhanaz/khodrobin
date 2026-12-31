#!/usr/bin/env python3
"""Benchmark the estimator against a PUBLISHED CORPUS ARTIFACT. Nothing else.

    python3 scripts/benchmark_corpus.py --run-id run11

Every benchmark this project has produced read rebuilt pages and re-parsed
them: `benchmark_run5.py` calls `replay_run3.rebuild`, which reconstructs a
detail page from a positional record and hands it back to
`parse_detail_page`. That measured the estimator against the PARSER's output,
and it is why nobody noticed that every published artifact held zero
appraisal-eligible rows — the artifact was never the input to anything.

So the rule this file exists to enforce, and the reason it is a separate file
rather than a flag on the old one:

    Benchmark evidence comes exclusively from the published corpus artifact,
    identified by its run id and its SHA-256.

There is no fetch here, no `parse_detail_page`, no rebuild, and no fallback
to any of them. `tests/test_benchmark_contract.py` asserts that by reading
this module's own imports, because a rule enforced by intention is a rule
that lasts until someone is in a hurry.

FOUR OUTCOMES, AND THREE OF THEM ARE NOT A NUMBER
-------------------------------------------------
    artifact missing    PREREQUISITE_MISSING. The benchmark does not run.
                        Not synthetic data, not a warning banner, not a zero.
    artifact unusable   CORPUS_UNUSABLE. A file that fails the schema or
                        content guard is not a corpus with problems; it is
                        not a corpus (D49).
    evidence too thin   UNJUDGEABLE. The gate's own verdict, unchanged.
    evidence sufficient the estimator runs and the frozen gate answers.

The corpus identity is printed with the verdict and belongs in whatever
records it, so nobody can later say a number was "run 11" when it was run on
a snapshot, a scrape, or a different promotion of the same day.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np                                                # noqa: E402

from nurbala.appraisal import (                                      # noqa: E402
    Comparability, MIN_COMPARABLE_N, cluster_temporal_split,
    distribution_shift,
)
from nurbala.corpus_reader import (                                  # noqa: E402
    CorpusUnavailable, corpus_identity, load_corpus, rows_from_corpus,
)
from nurbala.hierarchical import (                                   # noqa: E402
    GateVerdict, HierarchicalGate, MIN_SLICE_N, PartialPoolingQuantiles,
    four_slices,
)

HOLDOUT_FRACTION = 0.25          # frozen, D34
SEED = 0                         # frozen

# WHICH QUESTION THIS FILE ANSWERS, carried in every line of output it emits.
#
#   temporal          does the estimator hold up on listings it did not see,
#                     separated IN TIME and with no cluster leaking across?
#                     Needs first-seen history, which needs more than one
#                     snapshot.
#
# A second protocol is imaginable — a cluster-aware split inside ONE snapshot
# — and it answers a different question: does the estimator generalise to
# other listings in the same collection. That is not weaker evidence of the
# same thing; it is evidence of another thing, and it must arrive as its own
# runner with its own name rather than as a flag here. A flag would let one
# number be produced under either meaning and quoted under whichever suits.
PROTOCOL = "temporal"

# Closed vocabulary. A status line that reads `reason: <free text>` is a
# status line nobody can grep, and the point of these is that a transcript
# can be searched for what actually happened months later.
REASONS = {
    "prerequisite_missing":  "no published artifact for this run id",
    "corpus_unusable":       "the artifact fails a guard; it is not a corpus",
    "no_eligible_rows":      "valid artifact, nothing appraisable in it",
    "missing_temporal_axis": "one snapshot has no first-seen history to "
                             "split on",
    "split_leaked":          "a cluster appears on both sides of the split",
    # Two states, not one. A corpus whose halves are demonstrably unalike
    # and a corpus too small to tell are both reasons the test error means
    # nothing, and they call for completely different work: one needs a
    # different sampling window, the other needs more days. Reporting them
    # under one word would send the reader to the wrong fix.
    "severe_shift":          "train and test are not alike; test error is "
                             "not evidence about the temporal question",
    "shift_unknown":         "too few rows a side to establish whether they "
                             "are comparable at all",
    "insufficient_slices":   "the gate's own verdict: the corpus cannot "
                             "answer",
    "measured_failure":      "the estimator was assessed and fell short",
    "accepted":              "every condition of the frozen gate held",
}


def report(status: str, reason: str, ident=None) -> None:
    """The block that must appear on EVERY exit, including the good one.

    A bare `MAE = 63,900,000` in a transcript is a number without a question
    attached, and six months later it is quoted as "Nurbala's accuracy". The
    protocol is what makes it mean anything, so it travels with the result
    rather than being something a reader is trusted to remember.
    """
    assert reason in REASONS, f"undeclared reason {reason!r}"
    print()
    print("EVALUATION")
    print("-" * 62)
    print(f"  protocol   {PROTOCOL}")
    print(f"  status     {status}")
    print(f"  reason     {reason}   ({REASONS[reason]})")
    if ident is not None:
        print(f"  run_id     {ident.run_id}")
        print(f"  sha256     {ident.sha256}")
    print()


def _baseline_mae(train, test) -> float:
    """Median asking price per make|model, which is what D12 ships if it wins.

    Deliberately the dumbest thing that could work. A baseline that is itself
    a model makes the comparison flattering, and D12's rule — if the baseline
    wins, ship the baseline — only means anything if the baseline is the
    thing a person would otherwise do.
    """
    by: dict[str, list[float]] = {}
    for r in train:
        key = "|".join(r.model_key.split("|")[:2])
        by.setdefault(key, []).append(float(r.asking_price_toman))
    med = {k: float(np.median(v)) for k, v in by.items()}
    overall = float(np.median([float(r.asking_price_toman) for r in train]))
    err = [abs(med.get("|".join(r.model_key.split("|")[:2]), overall)
               - float(r.asking_price_toman)) for r in test]
    return float(np.mean(err)) if err else float("nan")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-id", required=True)
    a = ap.parse_args()

    # ---- the artifact, or nothing ---------------------------------------
    try:
        artifact = load_corpus(a.run_id)
    except CorpusUnavailable as e:
        print(f"PREREQUISITE_MISSING\n\n{e}\n")
        print("The benchmark did not run. There is no fallback to a snapshot "
              "or a scrape:\nan estimate produced from anything but the "
              "published artifact would be a\nnumber about a different "
              "corpus wearing this one's run id.")
        report("refused", "prerequisite_missing")
        return 2
    except ValueError as e:
        print(f"CORPUS_UNUSABLE\n\n{e}\n")
        print("A file that fails the schema or content guard is not a corpus "
              "with problems.\nIt is not a corpus (D49), and the benchmark "
              "does not run on one.")
        report("refused", "corpus_unusable")
        return 2

    ident = corpus_identity(a.run_id)
    print("CORPUS")
    print("-" * 62)
    print(f"  run_id     {ident.run_id}")
    print(f"  path       {ident.path}")
    print(f"  sha256     {ident.sha256}")
    print(f"  bytes      {ident.bytes:,}")
    print(f"  collected  {artifact.get('collected_on')}   "
          f"promoted {artifact.get('promoted_on')}")
    print()

    listings, rows = rows_from_corpus(artifact)
    print("EVIDENCE")
    print("-" * 62)
    print(f"  published            {len(listings):>5}")
    print(f"  appraisal-eligible   {len(rows):>5}")
    if not rows:
        print()
        print("UNJUDGEABLE\n")
        print("  The artifact is valid and holds no appraisal-eligible row. "
              "That is not a\n  model result and not a corpus fault — it is "
              "an answer about the evidence.")
        report("unjudgeable", "no_eligible_rows", ident)
        return 1

    # A published corpus carries no per-listing first-seen date, so
    # `rows_from_corpus` sets `first_seen_ordinal=0` on every row. A temporal
    # split then has no axis: `cluster_temporal_split` puts the whole corpus
    # on one side and reports a clean, meaningless 0/N.
    #
    # Refused rather than repaired. A single snapshot genuinely cannot
    # support a leak-free TEMPORAL evaluation — time-on-market is what W0
    # collects across snapshots, and one collection has no time in it. What
    # it could support is a cluster-aware RANDOM split, and swapping one for
    # the other changes what a verdict from this file means. That is a
    # decision about the claim, not a bug fix, and it is not made here.
    ordinals = {r.first_seen_ordinal for r in rows}
    if len(ordinals) < 2:
        print("UNJUDGEABLE\n")
        print(f"  Every row carries first_seen_ordinal={ordinals.pop()}. A "
              "published corpus has no\n  per-listing first-seen date, so a "
              "temporal split has no axis to split on and\n  puts the whole "
              "corpus on one side.")
        print()
        print("  A single snapshot cannot support a leak-free TEMPORAL "
              "evaluation. It could\n  support a cluster-aware random split "
              "— which is a different claim, not a\n  repair, and this file "
              "does not make that choice on its own.")
        print()
        print("  That other question is asked by scripts/benchmark_within.py, "
              "under its own\n  name (protocol within_collection). Its answer "
              "is about one collection and\n  is not an answer to this one.")
        report("unjudgeable", "missing_temporal_axis", ident)
        return 1

    split = cluster_temporal_split(rows, test_fraction=HOLDOUT_FRACTION)
    train, test = split.train, split.test
    leak = split.leakage()
    print(f"  train / test         {len(train):>5} / {len(test)}")
    print(f"  leakage              {len(leak):>5}   (must be 0)")
    print(f"  dropped straddling   {split.dropped_straddling:>5}")
    print()
    if leak:
        print("REFUSING: the split leaked. Nothing below this line would "
              "mean anything.")
        report("refused", "split_leaked", ident)
        return 1
    if not test or not train:
        print("UNJUDGEABLE\n")
        print(f"  {len(train)} train / {len(test)} test rows. A hold-out of "
              "this size cannot\n  answer anything about calibration.")
        report("unjudgeable", "insufficient_slices", ident)
        return 1

    # ---- is the test half evidence about anything? ----------------------
    #
    # Asked HERE, after the split and before the estimator, because this is
    # a question about the corpus and the answer decides whether measuring
    # the estimator would mean anything. `distribution_shift` returns
    # evidence and no verdict; the verdict is made on these four lines and
    # nowhere else. A threshold moved into that function would be a gate on
    # the estimator hidden in a measurement, which is the one place a reader
    # would never look for one.
    shift = distribution_shift(split)
    print("COMPARABILITY")
    print("-" * 62)
    print(f"  state                {shift.comparability.value}")
    print(f"  {shift}")
    print()

    if shift.comparability is Comparability.INSUFFICIENT:
        print("UNJUDGEABLE\n")
        print(f"  {shift.n_train} train / {shift.n_test} test rows, against a "
              f"floor of {MIN_COMPARABLE_N} a side.\n  Below it the comparison "
              "has no power: a small KS statistic would not mean\n  the halves "
              "agree, only that this could not have told them apart.")
        print()
        print("  This is an answer about the CORPUS. The estimator was not "
              "run and has\n  not failed anything.")
        report("unjudgeable", "shift_unknown", ident)
        return 1

    if shift.comparability is Comparability.SHIFTED:
        print("UNJUDGEABLE\n")
        print("  Train and test are measurably unalike, so the test error is "
              "still a\n  number and is no longer evidence about the temporal "
              "question.")
        print()
        print("  NOT a rejection. REJECTED is spent only on an estimator that "
              "was measured\n  on a valid evaluation population and fell "
              "short; a sampling fault recorded\n  as a model failure retires "
              "a model for something it did not do.")
        report("unjudgeable", "severe_shift", ident)
        return 1

    model = PartialPoolingQuantiles().fit(train)
    counts: dict[str, int] = {}
    for r in train:
        counts[r.model_key] = counts.get(r.model_key, 0) + 1
    slices = four_slices(model, test, counts)

    preds = model.predict(test)
    med = preds[:, preds.shape[1] // 2]
    truth = np.array([float(r.asking_price_toman) for r in test])
    model_mae = float(np.mean(np.abs(med - truth)))
    base_mae = _baseline_mae(train, test)

    print("SLICES")
    print("-" * 62)
    for s in slices:
        flag = "" if s.reliable else f"   <-- below n={MIN_SLICE_N}"
        print(f"  {s.name:<24}n={s.n:<5}coverage {s.coverage:>5.0%}"
              f"  mae {s.mae:>13,.0f}{flag}")
    if not any(s.reliable for s in slices):
        print(f"  no slice reaches n={MIN_SLICE_N}, the size a calibration "
              "verdict needs")
    print()

    print("ERROR")
    print("-" * 62)
    print(f"  model MAE            {model_mae:>15,.0f}")
    print(f"  baseline MAE         {base_mae:>15,.0f}   "
          f"(median asking price per make|model)")
    if base_mae == base_mae and base_mae:      # not NaN
        print(f"  difference           {(model_mae / base_mae - 1):>14.1%}")
    print()

    verdict, failures, unanswered = HierarchicalGate().verdict(
        slices, baseline_mae=base_mae, model_mae=model_mae)

    print("VERDICT")
    print("-" * 62)
    print(f"  {verdict.value}")
    print()
    if failures:
        print("  demonstrated failures — the model was measured and fell short")
        for f in failures:
            print(f"    · {f}")
        print()
    if unanswered:
        print("  unanswered questions — the corpus cannot say")
        for u in unanswered:
            print(f"    · {u}")
        print()
    if verdict is GateVerdict.UNJUDGEABLE:
        print("  NOT a model failure and emphatically not a pass. Nothing "
              "here may be\n  served as a conditional appraisal (D30, D31, "
              "D32).")
    elif verdict is GateVerdict.ACCEPTED:
        print("  Every condition held. The identity above is what this "
              "verdict is about;\n  quote them together or not at all.")
    report({GateVerdict.ACCEPTED: "accepted",
            GateVerdict.REJECTED: "rejected"}.get(verdict, "unjudgeable"),
           {GateVerdict.ACCEPTED: "accepted",
            GateVerdict.REJECTED: "measured_failure"}.get(
               verdict, "insufficient_slices"),
           ident)
    return 0 if verdict is GateVerdict.ACCEPTED else 1


if __name__ == "__main__":
    raise SystemExit(main())
