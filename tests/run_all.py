#!/usr/bin/env python3
"""Run every suite and print one summary.

    python3 tests/run_all.py            all four layers
    python3 tests/run_all.py ranking    just one

No `make`, no pytest, no arguments needed — the suites are plain scripts and
this is a plain script. That matters more than it sounds: a reviewer who has
to install a build tool before seeing a test pass usually just doesn't.

Two suites need more than numpy, and that used to be a lie by omission. This
file claimed "the project runs anywhere Python does" while `test_appraisal`
imported scipy and `test_api_contract` imported fastapi, so a clean clone
with only numpy — the setup the README describes — got a red build naming a
missing module. A reviewer reads that as "the tests are broken", which is
the same class of failure as D46: the command the documentation gives does
not work for the person told to run it.

A suite whose extra dependency is absent is now SKIPPED, by name, with the
command that would enable it. Skipped is not passed and is never printed as
though it were: the summary says how many ran out of how many exist, and
lists what did not. The skip is allowed ONLY for a declared optional module
that is genuinely absent — any other import error is still a failure, so
this cannot become a way for a broken suite to go quiet.
"""

from __future__ import annotations

import importlib.util
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (label, path, blurb, modules it needs beyond numpy, how to get them,
#  modules that must actually IMPORT — see `unimportable`)
SUITES = [
    ("W4  ingest", "tests/test_ingest.py",
     "persian parsing, car fields, politeness enforcement", (), "", ()),
    ("W4  seller", "tests/test_seller_type.py",
     "dealer vs private, the ported primitives, and D26", (), "", ()),
    ("W0  tracking", "tests/test_tracking.py",
     "observation integrity, repost identity, censoring", (), "", ()),
    ("W1  appraisal", "tests/test_appraisal.py",
     "leak-free split, baselines, acceptance gate",
     ("scipy",), "pip install scipy", ()),
    ("W3  ranking", "tests/test_ranking.py",
     "persian intent, relaxation ladder, win-rate vs price sort", (), "", ()),
    ("W2  agents", "tests/test_agents.py",
     "evidence ledger, adversarial review, judge", (), "", ()),
    ("W1+ pooling", "tests/test_hierarchical.py",
     "empirical-bayes shrinkage, visible extrapolation, held-out trims",
     (), "", ()),
    ("--  claims", "tests/test_claims.py",
     "retired overclaims do not return (D36)", (), "", ()),
    ("--  corpus", "tests/test_corpus.py",
     "publishable artifact guards, and the laundering regression", (), "", ()),
    ("--  survival", "tests/test_field_survival.py",
     "parser → snapshot → corpus: what crosses, and what is named as lost",
     (), "", ()),
    ("--  bench", "tests/test_benchmark_contract.py",
     "the benchmark reads the artifact and cannot reach a scrape", (), "", ()),
    ("--  shift", "tests/test_shift_contract.py",
     "comparability is measured; the runner, not the measurement, decides",
     (), "", ()),
    # `probes` is the sixth field and only this suite has one — see
    # `unimportable`. It is imported for real, in this process, because a
    # findable module that raises on import is exactly the case that got past
    # the cheap check.
    ("--  contract", "tests/test_api_contract.py",
     "every endpoint, in every corpus state, against the client's types",
     ("fastapi", "pydantic", "sentry_sdk"), "pip install -r webapp/requirements.txt",
     ("fastapi.testclient",)),
    # Draws the site's own components with the site's own TypeScript, so it
    # needs node and the web app's node_modules. Declared like any module and
    # skipped by name without them — a render check that silently did not
    # run is the one outcome this runner exists to prevent.
    ("--  screens", "tests/test_screens.py",
     "nothing that is not a car is drawn as one",
     ("fastapi", "pydantic", "bin:node",
      "path:webapp/web/node_modules/typescript",
      "path:webapp/web/node_modules/react-dom"),
     "pip install -r webapp/requirements.txt && (cd webapp/web && npm install)",
     ()),
    ("--  palette", "tests/test_palette.py",
     "the site and the demo carry one palette, or the build stops",
     (), "", ()),
    ("--  store", "tests/test_store.py",
     "the seller listings' store keeps, deletes and migrates as it says",
     (), "", ()),
    ("--  catalog", "tests/test_catalog.py",
     "the published runs in a database: their bytes come back, and only adds",
     (), "", ()),
    ("--  deploy", "tests/test_deploy.py",
     "the images and the server's files keep what the deploy rests on",
     (), "", ()),
    ("--  collection", "tests/test_collection.py",
     "the queue, the worker, the bucket and the alerts do what they say",
     (), "", ()),
]


def absent(mods: tuple[str, ...]) -> list[str]:
    """Which of `mods` are missing. Checked WITHOUT importing anything.

    A need is a Python module by default. Two prefixes name the other kinds
    a suite can depend on, and nothing else: `bin:node` is a program that
    must be on PATH, and `path:webapp/web/node_modules/typescript` is a
    directory that must exist under the repository. They exist for the one
    suite that draws the site's components with the site's own TypeScript —
    and they go through the same skip as a missing module, so a reader
    without node gets a suite skipped by name, never a red build and never
    a silent pass.
    """
    out = []
    for m in mods:
        if m.startswith("bin:"):
            if shutil.which(m[4:]) is None:
                out.append(m[4:])
            continue
        if m.startswith("path:"):
            if not (ROOT / m[5:]).exists():
                out.append(m[5:])
            continue
        try:
            if importlib.util.find_spec(m) is None:
                out.append(m)
        except (ImportError, ValueError):
            out.append(m)
    return out


def unimportable(mods: tuple[str, ...]) -> str:
    """Why one of `mods` refuses to IMPORT, or "" if they all do.

    `absent()` asks whether a module can be FOUND, which is a different
    question and the cheaper one. It is not always the right one:
    `fastapi.testclient` is findable and raises on import when the HTTP client
    starlette wants is missing, so find_spec said yes, the suite started, and
    it died thirty-five assertions in — printing a traceback where a skip
    belonged. A suite that half-runs is worse than one that does not run,
    because the count it contributes is real and the coverage it implies is
    not.

    The reason comes from the exception rather than from a package name kept
    here. That name has already moved once (httpx → httpx2, depending on the
    starlette in front of it) and this file should not be the place that has
    to track it — whatever the runtime says is both current and specific.
    """
    for m in mods:
        try:
            importlib.import_module(m)
        except Exception as e:                      # noqa: BLE001
            first = str(e).strip().splitlines()
            return f"{m}: {first[0] if first else type(e).__name__}"
    return ""

TTY = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
GREEN, RED, DIM, BOLD, OFF = (
    ("\033[32m", "\033[31m", "\033[2m", "\033[1m", "\033[0m") if TTY
    else ("", "", "", "", ""))


def provenance() -> str:
    """Which commit this output came from, printed in the header.

    Added after three consecutive reviews were carried out against an export
    that was one or two commits behind, each concluding the implementation
    was missing work that had already landed. Nothing was wrong with the
    code and a lot of attention was spent finding that out.

    A pasted transcript should be able to answer "which version is this?" on
    its own. `+dirty` marks uncommitted changes, so a run against a working
    tree is never mistaken for a run against a commit. Outside a git
    checkout this returns nothing rather than failing — the suite must stay
    runnable from a tarball.
    """
    try:
        p = subprocess.run(["git", "log", "-1", "--format=%h %cs"],
                           cwd=ROOT, capture_output=True, text=True,
                           timeout=5)
        if p.returncode != 0:
            return ""
        d = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT,
                           capture_output=True, text=True, timeout=5)
        return p.stdout.strip() + ("+dirty" if d.stdout.strip() else "")
    except Exception:
        return ""


def run(path: str) -> tuple[bool, int, float, str]:
    env = {**os.environ, "PYTHONPATH": str(ROOT), "NO_COLOR": "1"}
    t0 = time.time()
    p = subprocess.run([sys.executable, path], cwd=ROOT, env=env,
                       capture_output=True, text=True)
    out = p.stdout + p.stderr
    return p.returncode == 0, out.count("✓"), time.time() - t0, out


def main(argv: list[str]) -> int:
    wanted = argv[1].lower() if len(argv) > 1 else None
    suites = [s for s in SUITES
              if not wanted or wanted in s[0].lower() or wanted in s[1]]
    if not suites:
        print(f"no suite matching {wanted!r}. "
              f"try: {', '.join(s[0].split()[-1] for s in SUITES)}")
        return 2

    print(f"\n{BOLD}Nurbala test suite{OFF}  {DIM}python "
          f"{sys.version.split()[0]}  {provenance()}{OFF}\n")
    total = failed = optional = 0
    outputs: list[tuple[str, str]] = []
    skipped: list[tuple[str, list[str], str]] = []
    headline = ""

    for name, path, blurb, needs, how, probes in suites:
        gone = absent(needs)
        if not gone and probes:
            # Findable is not importable. Checked here, before the suite is
            # started, so a dependency that only fails at import time produces
            # a skip rather than a traceback with a partial count above it.
            why = unimportable(probes)
            if why:
                gone = [why]
        if gone:
            # Declared optional dependency, genuinely absent. Named here and
            # again in the summary — never folded into the pass count.
            skipped.append((name, gone, how))
            reason = ", ".join(gone)
            print(f"  {DIM}–{OFF} {name:<16}{'skipped':>15}  "
                  f"{DIM}{reason if ':' in reason else 'needs ' + reason}{OFF}")
            continue

        # The in-progress line is overwritten with \r, which only works on a
        # terminal — piped or redirected it would print every suite twice.
        if TTY:
            print(f"  {name:<16}{DIM}{blurb}{OFF}", end="", flush=True)
        ok, n, secs, out = run(path)
        total += n
        # What a reader without scipy or fastapi would NOT have run. The
        # README prints that reduced figure beside the full one, so this file
        # has to know it rather than trusting the README to have guessed.
        if needs:
            optional += n
        mark = f"{GREEN}✓{OFF}" if ok else f"{RED}✗{OFF}"
        print(f"{chr(13) if TTY else ''}  {mark} {name:<16}{n:>4} assertions  {DIM}{secs:5.1f}s{OFF}"
              f"  {DIM}{blurb}{OFF}")
        if not ok:
            failed += 1
            outputs.append((name, out))
        # The number the whole product rests on belongs in the summary, not
        # buried in scrollback.
        m = re.search(r"(queries=\d+\s+win-rate=[\d.]+%.*)", out)
        if m:
            headline = m.group(1).strip()

    print()
    if headline:
        print(f"  {BOLD}ranking vs price-sort{OFF}  {headline}\n")

    if skipped:
        # Said before the verdict, not after it, so it cannot be read past.
        print(f"  {BOLD}{len(skipped)} suite(s) did NOT run — skipped is not "
              f"passed{OFF}")
        for name, gone, how in skipped:
            reason = ", ".join(gone)
            # A missing package name is short and sits in a column. A reason
            # quoted from an exception is a sentence and does not, so it gets
            # its own line rather than running into the `how` column — which
            # is what «…installed.pip install -r …» looked like.
            if len(reason) > 24:
                print(f"    {name:<16}{reason}")
                if how:
                    print(f"    {'':<16}{DIM}{how}{OFF}")
            else:
                print(f"    {name:<16}needs {reason:<18}{DIM}{how}{OFF}")
        print()

    if failed:
        for name, out in outputs:
            print(f"{RED}--- {name} ---{OFF}\n{out}")
        print(f"{RED}{BOLD}{failed} suite(s) failed{OFF}  ({total} assertions ran)\n")
        return 1

    # The website advertises this total, and only this file knows it. A count
    # maintained by hand beside a suite that grows is a count that goes stale —
    # `/about` said 47 decisions for as long as there were 48, and nobody saw
    # it. The check lives here rather than inside a suite because a suite that
    # asserts on the total assertion count changes the number it is asserting.
    #
    # When this fires the fix is to edit the page, not to delete the check.
    # Only meaningful when everything ran. With a suite skipped the total is
    # legitimately lower, and firing here would tell someone whose only fault
    # is not having scipy that the website is lying to them. A run narrowed
    # to some suites is the same case and was missed: `run_all.py ranking`,
    # which the README and the demo script both tell a reader to type, ran
    # its 114 assertions, called the page stale, and said to change it to
    # «۱۱۴».
    if not skipped and len(suites) == len(SUITES):
        drift = _about_disagrees(total, len(suites)) or _readme_disagrees(
            total, total - optional, len(suites),
            len(suites) - sum(1 for su in suites if su[3]))
        if drift:
            # Two surfaces now, so the banner names neither: the message
            # itself says which file and what it claims.
            print(f"{RED}{BOLD}a published number is stale{OFF}  "
                  f"{drift}\n")
            return 1

    ran = len(suites) - len(skipped)
    scope = (f"across {ran} of {len(suites)} suite(s)" if skipped
             else f"across {ran} suite(s)")
    print(f"{GREEN}{BOLD}all {total} assertions passed{OFF} {scope}\n")
    return 0


# The README prints four numbers this file computes, and printed three wrong
# ones for as long as they were wrong: 1333 when the suites ran 1414, 1168 for
# a reduced run that was 1240, and "8 of 10" for twelve of fourteen. /about had
# the same defect and a check; the README did not, and it is the first file a
# reviewer opens.
#
# Each entry is (pattern, which number it must equal). The patterns are the
# documented commands themselves, so a line that stops looking like a command
# stops being checked rather than silently matching something else.
#
# Two of the four also name the suite count in WORDS — «across all fourteen»
# — and the word used to be part of the pattern rather than part of the
# check. A fifteenth suite would have left both lines saying fourteen and
# both still matching: the stale-number failure above, one word to the left.
# So the word is captured and compared with the count this run actually has.
_README_NUMBERS = (
    (re.compile(r"# (\d+) assertions, no API key"), "full"),
    (re.compile(r"# (\d+) assertions across (\d+) of (\d+) suites?"), "reduced"),
    (re.compile(r"# (\d+) across all ([a-z]+)\b"), "full"),
    (re.compile(r"^tests/\s+(\d+) assertions across ([a-z]+) suites", re.M),
     "full"),
)

_WORDS = ("zero one two three four five six seven eight nine ten eleven "
          "twelve thirteen fourteen fifteen sixteen seventeen eighteen "
          "nineteen twenty").split()


def _readme_disagrees(full: int, reduced: int, n_suites: int,
                      n_without_extras: int) -> str:
    """'' if README.md states this run's numbers, else what it says instead."""
    readme = ROOT / "README.md"
    if not readme.exists():
        return ""                       # a tarball without it; not a fault
    body = readme.read_text(encoding="utf-8")
    want = {"full": full, "reduced": reduced}
    wrong = []
    for pat, which in _README_NUMBERS:
        m = pat.search(body)
        if not m:
            wrong.append(f"README.md no longer states «{pat.pattern}»")
            continue
        if int(m.group(1)) != want[which]:
            wrong.append(f"README.md says {m.group(1)} where the suites ran "
                         f"{want[which]}")
        if which == "full" and m.lastindex == 2:
            said, n = m.group(2), n_suites
            if said != (_WORDS[n] if n < len(_WORDS) else str(n)):
                wrong.append(f"README.md says «{said}» suites; it is {n}")
        if which == "reduced" and m.lastindex == 3:
            if (int(m.group(2)), int(m.group(3))) != (n_without_extras, n_suites):
                wrong.append(f"README.md says {m.group(2)} of {m.group(3)} "
                             f"suite(s); it is {n_without_extras} of {n_suites}")
    return " · ".join(wrong)


_FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def _about_disagrees(total: int, n_suites: int) -> str:
    """'' if the about page states this run's two totals, else what it says."""
    page = ROOT / "webapp" / "web" / "app" / "about" / "page.tsx"
    if not page.exists():
        return ""                       # no site in this checkout; not a fault
    body = page.read_text(encoding="utf-8")
    rel = page.relative_to(ROOT)
    wrong = []
    # The assertion count had a check from the start. The suite count beside
    # it did not, so a fifteenth suite would have left the page saying «۱۴»
    # with every check green — the gap the README's words had, on the site.
    for label, n, fact in (("گزاره‌ی آزمون", total, "the suites ran {n}"),
                           ("مجموعه‌ی آزمون", n_suites, "there are {n} suites")):
        m = re.search(rf"\['([۰-۹]+)', '{label}'", body)
        if not m:
            wrong.append(f"{rel} no longer states «{label}» — restore it or "
                         f"drop this check deliberately")
            continue
        want = str(n).translate(_FA)
        if m.group(1) != want:
            wrong.append(f"{rel} says «{m.group(1)}», {fact.format(n=n)} "
                         f"→ change it to «{want}»")
    return " · ".join(wrong)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
