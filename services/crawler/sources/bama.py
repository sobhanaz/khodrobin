"""Bama — https://bama.ir/car/{brand}

Bama is a Nuxt app: every list page server-renders the ads it shows, whole, in
its ``__NUXT_DATA__`` script. That carries the richest attributes of any source —
trim, body_status («بدون رنگ»), fuel, body type — which makes it the best source
for attributes and a useful arbiter when the others disagree.

These are the same ad objects the site's JSON search API returns, and this module
used to call that API. Bama's robots.txt disallows ``/*/api/``, so it reads the
pages the site does allow instead. A page shows about thirty ads and ignores
``?page=``, so depth comes from asking brand by brand, as Divar's does.

Prices here are **tomans**, formatted with commas.
"""
from __future__ import annotations

import json
import re
from typing import Any

import httpx

from politeness import HostLimiter, polite_client

HOST = "bama.ir"
LIST_URL = "https://bama.ir/car"

# Bama's own slugs, each checked against https://bama.ir/sitemap/car. Ordered by
# how common the marque is, because `pages` cuts the list from the end.
BRANDS = [
    "pride", "peugeot", "samand", "tiba", "dena", "quick", "tara", "shahin", "saina",
    "runna", "renault", "kia", "hyundai", "mvm", "chery", "fownix", "jac", "kmc",
    "haima", "toyota", "mazda", "nissan", "lifan", "bmw", "mercedesbenz", "changan",
    "geely", "suzuki", "lamari", "honda", "arisun", "mg", "byd", "brilliance",
]
_NUXT = re.compile(r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>', re.S)


def _hydrate(flat: list[Any], i: Any, seen: dict[int, Any]) -> Any:
    """One value out of Nuxt's flat payload, where a container holds the
    positions of its members rather than the members."""
    if not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < len(flat):
        return None
    if i in seen:
        return seen[i]
    v = flat[i]
    if isinstance(v, dict):
        out = seen[i] = {}
        out.update((k, _hydrate(flat, x, seen)) for k, x in v.items())
        return out
    if isinstance(v, list):
        if v and isinstance(v[0], str):          # ["Reactive", 7]: a wrapper around one value
            return _hydrate(flat, v[1], seen) if len(v) > 1 else None
        out = seen[i] = []
        out.extend(_hydrate(flat, x, seen) for x in v)
        return out
    return v


def ads_from_html(html: str) -> list[dict[str, Any]]:
    """The page's ads, each in the shape normalize.from_bama reads: the price on
    its own, everything else under ``detail``."""
    m = _NUXT.search(html)
    try:
        flat = json.loads(m.group(1)) if m else []
    except json.JSONDecodeError:
        return []
    out = []
    for i, v in enumerate(flat if isinstance(flat, list) else []):
        if not (isinstance(v, dict) and "ads" in v):
            continue
        for ad in (_hydrate(flat, i, {}).get("ads") or []):
            # The feed interleaves banners with real ads.
            if isinstance(ad, dict) and ad.get("type") == "ad" and ad.get("code"):
                detail = {k: x for k, x in ad.items() if k not in ("type", "price")}
                out.append({"type": "ad", "detail": detail, "price": ad.get("price")})
    return out


def fetch(limiter: HostLimiter, pages: int = 2) -> list[dict[str, Any]]:
    if limiter.is_open(HOST):
        return []
    out: list[dict[str, Any]] = []
    with polite_client() as c:
        for url in [LIST_URL, *(f"{LIST_URL}/{b}" for b in BRANDS)][:pages]:
            if limiter.is_open(HOST):
                break
            limiter.wait(HOST)
            try:
                r = c.get(url)
            except httpx.HTTPError:
                limiter.record(HOST, 599)
                continue
            limiter.record(HOST, r.status_code)
            if r.status_code != 200:
                continue
            ads = ads_from_html(r.text)
            if not ads:
                limiter.record_empty(HOST)       # a 200 with no ads is a soft block or a new layout
                continue
            out.extend({"source": "bama", "city": None, "list_url": url, "payload": ad} for ad in ads)
    return out


def source_id(raw: dict[str, Any]) -> str:
    return raw["payload"]["detail"]["code"]
