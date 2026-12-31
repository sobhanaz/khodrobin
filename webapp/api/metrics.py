"""The API's own numbers, read by the server's collector
(docs/REARCHITECTURE.md, phase 7; docs/SLO.md).

    GET /metrics     Prometheus's text format, 0.0.4

Since this process started:

    nurbala_requests_total{route,method,code}   every answer, by the route that
                                             gave it -- the route's template,
                                             never the path a client wrote,
                                             and «unmatched» for a path no
                                             route has
    nurbala_request_seconds{route}              how long each took, a histogram
                                             with a bucket at 300 ms, the
                                             search's target (docs/PERF.md)
    nurbala_process_start_time_seconds          when it started

and, read when asked:

    nurbala_corpus_info{run_id,kind,sha256}     the corpus served, 1

Nothing in it is a person's: no address, no question, no listing, no
number, so there is nothing to scrub. A label holds only what the code
names: a route's template, a method, a status, a source, a run.

Only the server's own network reads it. Caddy sends /api/ to the services and
every other path to the site (Caddyfile), so the edge never reaches /metrics;
a request that came through it all the same carries X-Forwarded-For, and is
answered 404.
"""

from __future__ import annotations

import os
import threading
import time

from fastapi import APIRouter, HTTPException, Request
from starlette.responses import Response

# Seconds. 0.3 is the search's target, so that the share of searches within
# it is read from a bucket and not interpolated between two.
BUCKETS = (0.01, 0.025, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0, 2.5, 5.0, 10.0)
METHODS = ("GET", "POST", "HEAD", "OPTIONS", "PUT", "PATCH", "DELETE")
THROUGH_EDGE = ("x-forwarded-for", "cf-connecting-ip")
CONTENT_TYPE = "text/plain; version=0.0.4; charset=utf-8"


def _label(value: object) -> str:
    return str(value).replace("\\", "\\\\").replace("\n", "\\n").replace('"', '\\"')


def _labels(**kw: object) -> str:
    return "{" + ",".join(f'{k}="{_label(v)}"' for k, v in kw.items()) + "}"


def _num(x: float) -> str:
    return repr(float(x)) if x != int(x) else str(int(x))


class Registry:
    def __init__(self, clock=time.time) -> None:
        self._lock = threading.Lock()
        self.started = clock()
        self.requests: dict[tuple[str, str, int], int] = {}
        # route -> ([count at or under each bucket], sum, count)
        self.seconds: dict[str, tuple[list[int], float, int]] = {}

    def observe(self, route: str, method: str, code: int, seconds: float) -> None:
        method = method if method in METHODS else "other"
        with self._lock:
            key = (route, method, int(code))
            self.requests[key] = self.requests.get(key, 0) + 1
            buckets, total, n = self.seconds.get(route, ([0] * len(BUCKETS), 0.0, 0))
            for i, le in enumerate(BUCKETS):
                if seconds <= le:
                    buckets[i] += 1
            self.seconds[route] = (buckets, total + seconds, n + 1)

    def lines(self) -> list[str]:
        with self._lock:
            requests = sorted(self.requests.items())
            seconds = sorted((r, (list(b), s, n)) for r, (b, s, n) in self.seconds.items())
        out = ["# HELP nurbala_requests_total Answers, by the route that gave them.",
               "# TYPE nurbala_requests_total counter"]
        out += [f"nurbala_requests_total{_labels(route=r, method=m, code=c)} {n}" for (r, m, c), n in requests]
        out += ["# HELP nurbala_request_seconds How long an answer took, by route.",
                "# TYPE nurbala_request_seconds histogram"]
        for route, (buckets, total, n) in seconds:
            for le, count in zip(BUCKETS, buckets):
                out.append(f"nurbala_request_seconds_bucket{_labels(route=route, le=_num(le))} {count}")
            out.append(f"nurbala_request_seconds_bucket{_labels(route=route, le='+Inf')} {n}")
            out.append(f"nurbala_request_seconds_sum{_labels(route=route)} {total!r}")
            out.append(f"nurbala_request_seconds_count{_labels(route=route)} {n}")
        out += ["# HELP nurbala_process_start_time_seconds When this process started.",
                "# TYPE nurbala_process_start_time_seconds gauge",
                f"nurbala_process_start_time_seconds {self.started!r}"]
        return out


REGISTRY = Registry()


class Measure:
    """Counts and times every answer, by its route's template: from the
    request in to the last of the answer out.

    A plain ASGI middleware, not Starlette's BaseHTTPMiddleware: that one
    runs each request through streams and a task group of its own, which cost
    a search about 0.3 ms of its 2.5 (scripts/d56_measure.py profile). The
    router writes the route it chose into the request's scope, which is the
    one this holds, so the template is read once the answer is out. An error
    of ours that no answer was started for is counted as the 500 it becomes.
    """

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        t0 = time.perf_counter()
        code = 500

        async def sending(message) -> None:
            nonlocal code
            if message["type"] == "http.response.start":
                code = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, sending)
        finally:
            route = getattr(scope.get("route"), "path", None) or "unmatched"
            REGISTRY.observe(route, scope.get("method", ""), code, time.perf_counter() - t0)


def corpus_lines() -> list[str]:
    from webapp.api import corpus as corpus_mod
    try:
        c = corpus_mod.active()
    except Exception:              # noqa: BLE001 -- no corpus is a line of its own, not a failed scrape
        return []
    ident = c.identity
    if ident is None:
        return []
    return ["# HELP nurbala_corpus_info The corpus served.", "# TYPE nurbala_corpus_info gauge",
            f"nurbala_corpus_info{_labels(run_id=ident.run_id, kind=c.kind, sha256=ident.sha256)} 1"]


router = APIRouter()


@router.get("/metrics", include_in_schema=False)
def metrics(request: Request) -> Response:
    if any(h in request.headers for h in THROUGH_EDGE):
        raise HTTPException(404)
    lines = REGISTRY.lines() + corpus_lines()
    return Response("\n".join(lines) + "\n", media_type=CONTENT_TYPE)
