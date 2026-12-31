"""Turn the raw five-source crawl into the corpus the evidence engine serves.

build_index.py answers «which offers are the same car, and what do they ask».
This answers the engine's question, «what does each listing say, and how much of
it may be believed», in the engine's own published format and through its own
classifiers (nurbala/ingest): one meaning of «priced», «vehicle» and «plausible
odometer» for the whole project.

No seller prose crosses. The format forbids titles and descriptions, both of its
guards run on the exact text written, and a row that fails one is left out alone
rather than taking the other thousands down with it.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from datetime import datetime, timezone

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / ".." / "..")]

from build_index import newest_rows  # noqa: E402
from normalize import normalize  # noqa: E402
from nurbala.ingest.corpus import SCHEMA, scan_text, serialize, validate  # noqa: E402
from nurbala.ingest.divar_car import extract_body_condition, extract_make_model  # noqa: E402
from nurbala.ingest.persian import province_from_city  # noqa: E402
from nurbala.ingest.quality import (  # noqa: E402
    PriceStatus, classify_mileage, classify_product, hold_apart_far_prices)
from plausibility import flags  # noqa: E402

RUN_ID = "live"
GEARBOX = {"دنده\u200cای": "manual", "اتوماتیک": "automatic"}
# Divar states damage as a slug; the other sources write it in words, which
# extract_body_condition reads. `half-paint` is «دور رنگ» on the page.
DAMAGE = {"intact": "intact", "paintless-dent-removal": "intact", "some-scratches": "minor_paint",
          "some-paint": "minor_paint", "half-paint": "multi_paint", "full-paint": "multi_paint",
          "accidental": "accident"}


def condition_of(row: dict) -> str:
    p = row["payload"]
    said = str(p.get("knownVehicleDamages") or (p.get("detail") or {}).get("body_status") or "").strip()
    return DAMAGE.get(said.lower()) or (extract_body_condition(said) if said else "unknown")


def record(row: dict) -> dict:
    car = normalize(row)
    found = {f["code"] for f in flags(car)}
    named = " ".join(str(x) for x in (car["brand_raw"], car["model_raw"], car["trim_raw"], car["title"]) if x)
    make, model = extract_make_model(named)
    product, product_source = classify_product(car["title"], from_canonical=False)
    if "not_a_car_yet" in found:
        product, product_source = "assignment", "listing_title"
    price, status, kind = car["price_toman"], PriceStatus.STRUCTURED_ONLY, "cash"
    if price is None:
        status, kind = PriceStatus.ABSENT, "absent"
    elif "instalment_price" in found:
        kind = "financing_total"
    elif "off_market_sale" in found:
        status = PriceStatus.AMBIGUOUS
    condition = condition_of(row)
    province = province_from_city(car["city"])
    return {k: v for k, v in {
        "listing_id": f"{car['source']}:{car['source_id']}",
        "source": car["source"],
        # Divar's own address carries the seller's headline; the token alone opens the same page.
        "source_url": f"https://divar.ir/v/{car['source_id']}" if car["source"] == "divar" else car["url"],
        "make": make, "model": model,
        "year_jalali": car["year_jalali"],
        "mileage_km": car["mileage_km"],
        "mileage_status": classify_mileage(car["mileage_km"], car["year_jalali"]).status.value,
        "asking_price_toman": price,
        "price_status": status.value, "price_kind": kind,
        "price_kind_source": "none" if price is None else "listing_title" if kind != "cash" else "no_contrary_evidence",
        "gearbox": GEARBOX.get(car["transmission"] or ""),
        "color": car["colour"],
        "condition": condition, "condition_source": "none" if condition == "unknown" else "field",
        "province": province, "province_source": "city" if province else "none",
        "product_class": product, "product_class_source": product_source,
        "seller_type": "unknown", "dealer_badge": False,
    }.items() if v is not None}


def build(raw: pathlib.Path) -> tuple[dict, str]:
    rows, captured = newest_rows(raw)
    made = [record(r) for r in rows]
    clean = [r for r in made if not scan_text(serialize(r))]
    listings, far = hold_apart_far_prices(clean)
    artifact = {
        "schema": SCHEMA, "run_id": RUN_ID, "source": "+".join(sorted({r["source"] for r in rows})),
        # The day the newest listing was read, not the day this ran: a crawl
        # that stopped must look as old as it is.
        "collected_on": max(r["fetched_at"] for r in rows)[:10],
        "promoted_on": datetime.now(timezone.utc).date().isoformat(),
        "provenance": {"input_name": raw.name, "records_in": captured, "records_published": len(listings),
                       "records_refused": len(made) - len(clean), "far_from_model": len(far)},
        "listings": listings,
    }
    return artifact, serialize(artifact)


def main() -> int:
    ap = argparse.ArgumentParser(description="Build the evidence engine's live corpus.")
    ap.add_argument("--raw", type=pathlib.Path, required=True)
    ap.add_argument("--out", type=pathlib.Path, required=True)
    args = ap.parse_args()
    artifact, text = build(args.raw)
    problems = validate(artifact, text)
    if problems:
        print("not written:\n" + "\n".join(map(str, problems[:10])), file=sys.stderr)
        return 1
    # Write-then-rename, as build_index does: the engine reloads on change and
    # must never read half a file.
    args.out.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.out.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(args.out)
    print(f"corpus {json.dumps(artifact['provenance'], ensure_ascii=False)} collected_on={artifact['collected_on']} "
          f"-> {args.out} ({args.out.stat().st_size / 1e6:.1f} MB)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
