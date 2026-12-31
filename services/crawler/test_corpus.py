"""The bridge to the evidence engine, the gate every request passes, and Bama's page."""
import json

import httpx
import pytest

import build_corpus
import politeness
from normalize import normalize
from nurbala.corpus_reader import rows_from_corpus
from nurbala.ingest.corpus import validate
from nurbala.ingest.robots import RobotsGate
from sources import bama


def bama_row(code, **over):
    detail = {"code": code, "url": f"/car/detail-{code}-peugeot-207-1403", "title": "پژو، 207", "brand_fa": "پژو",
              "brand": "peugeot", "trim": "اتوماتیک", "year": "1403", "mileage": "کارکرد 33,000 کیلومتر",
              "location": "اصفهان، باغ غدیر", "transmission": "اتوماتیک", "body_status": "بدون رنگ", **over}
    price = detail.pop("price", {"price": "3,500,000,000", "type": "lumpsum"})
    return {"source": "bama", "source_id": code, "fetched_at": "2026-12-30T10:00:00+00:00",
            "payload": {"type": "ad", "detail": detail, "price": price}}


def write(tmp_path, rows):
    p = tmp_path / "raw.jsonl"
    p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    return p


def test_a_listing_reaches_the_engine_as_the_engine_reads_one(tmp_path):
    artifact, text = build_corpus.build(write(tmp_path, [bama_row("a1")]))
    assert validate(artifact, text) == []
    listings, eligible = rows_from_corpus(artifact)
    x = listings[0]
    assert (x.listing_id, x.make, x.model, x.year_jalali, x.mileage_km) == ("bama:a1", "Peugeot", "207", 1403, 33000)
    assert (x.asking_price_toman, x.gearbox, x.city, x.body_condition) == (3_500_000_000, "automatic", "اصفهان", "intact")
    assert len(eligible) == 1


def test_what_is_not_a_cash_price_for_a_car_is_said_and_never_priced(tmp_path):
    rows = [bama_row("havale", title="حواله پژو 207"), bama_row("ghesti", title="پژو 207 فروش اقساطی"),
            bama_row("dolati", title="فروش دولتی پژو 207"), bama_row("tavafoghi", price={"price": "0", "type": "negotiable"})]
    artifact, _ = build_corpus.build(write(tmp_path, rows))
    by = {r["listing_id"].split(":")[1]: r for r in artifact["listings"]}
    assert by["havale"]["product_class"] == "assignment"
    assert by["ghesti"]["price_kind"] == "financing_total"
    assert by["dolati"]["price_status"] == "ambiguous"
    assert "asking_price_toman" not in by["tavafoghi"] and by["tavafoghi"]["price_kind"] == "absent"
    assert rows_from_corpus(artifact)[1] == []


def test_a_row_holding_a_phone_number_is_left_out_and_the_rest_published(tmp_path):
    artifact, text = build_corpus.build(write(tmp_path, [
        bama_row("ok"), bama_row("phone", url="/car/detail-09123456789-peugeot")]))
    assert [r["listing_id"] for r in artifact["listings"]] == ["bama:ok"]
    assert artifact["provenance"]["records_refused"] == 1 and "0912" not in text


def test_no_seller_prose_is_published(tmp_path):
    divar = {"source": "divar", "source_id": "gaXyZ", "fetched_at": "2026-12-30T10:00:00+00:00", "payload": {
        "name": "تیبا خیلی تمیز خانم دکتر", "url": "https://divar.ir/v/تیبا-خیلی-تمیز-خانم-دکتر/gaXyZ",
        "brand": {"name": "Tiba"}, "productionDate": "1396", "offers": {"price": "5000000000"},
        "knownVehicleDamages": "half-paint", "web_info": {"city_persian": "تبریز"}}}
    artifact, text = build_corpus.build(write(tmp_path, [divar]))
    row = artifact["listings"][0]
    assert row["source_url"] == "https://divar.ir/v/gaXyZ" and "دکتر" not in text
    assert (row["condition"], row["province"], row["model"]) == ("multi_paint", "آذربایجان شرقی", "Tiba")


def nuxt_page(*ads):
    flat, at = [{"data": 1}, {"ads": 2}, []], {}

    def put(v):
        flat.append(None)
        i = len(flat) - 1
        flat[i] = {k: put(x) for k, x in v.items()} if isinstance(v, dict) else v
        return i
    flat[2] = [put(a) for a in ads]
    return f'<html><script type="application/json" id="__NUXT_DATA__">{json.dumps(flat)}</script></html>'


def test_bama_ads_are_read_from_the_page_the_site_allows():
    page = nuxt_page({"type": "banner"}, {"type": "ad", "code": "x1", "title": "پژو، 206", "brand_fa": "پژو", "year": "1395",
                                          "mileage": "کارکرد صفر", "price": {"price": "900,000,000", "type": "lumpsum"}})
    ads = bama.ads_from_html(page)
    assert len(ads) == 1
    car = normalize({"source": "bama", "source_id": "x1", "fetched_at": "t", "payload": ads[0]})
    assert (car["price_toman"], car["year_jalali"], car["mileage_km"]) == (900_000_000, 1395, 0)
    assert bama.ads_from_html("<html>checking your browser</html>") == []
    assert all("/api/" not in u for u in (bama.LIST_URL, *bama.BRANDS))


@pytest.fixture
def robots(monkeypatch):
    asked = []

    def gate(text):
        monkeypatch.setattr(politeness, "_gates", {})
        monkeypatch.setattr(politeness, "_read_robots", lambda url: (200, text))
        monkeypatch.setattr(politeness, "polite_client", lambda **h: httpx.Client(
            event_hooks={"request": [politeness.ask_robots]}, follow_redirects=True,
            transport=httpx.MockTransport(lambda r: asked.append(str(r.url)) or (
                httpx.Response(302, headers={"location": "https://bama.ir/cad/api/x"}) if r.url.path == "/hop"
                else httpx.Response(200, text="ok")))))
        return asked
    return gate


def test_an_address_robots_txt_disallows_is_never_asked(robots):
    asked = robots("User-agent: *\nDisallow: /*/api/\n")
    with politeness.polite_client() as c:
        assert c.get("https://bama.ir/car/peugeot").status_code == 200
        for url in ("https://bama.ir/cad/api/search?pageIndex=0", "https://bama.ir/hop"):   # and not by a redirect either
            with pytest.raises(httpx.HTTPError):
                c.get(url)
    assert asked == ["https://bama.ir/car/peugeot", "https://bama.ir/hop"]


def test_a_robots_txt_that_cannot_be_read_allows_nothing(robots):
    asked = robots("<html>are you human</html>")
    with politeness.polite_client() as c, pytest.raises(politeness.RobotsDisallowed):
        c.get("https://divar.ir/s/tehran/car")
    assert asked == []


def test_the_gate_is_asked_about_the_name_the_crawler_sends():
    assert "NurbalaBot" in politeness.USER_AGENT
    gate = RobotsGate("https://x.ir", lambda u: (200, "User-agent: NurbalaBot\nDisallow: /\n"), source="x", token="NurbalaBot")
    assert not gate.allows("https://x.ir/car")
