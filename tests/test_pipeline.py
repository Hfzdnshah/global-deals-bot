from src import main, site, telegram
from src.models import Deal
from src.sources import aliexpress


def _deal(i, discount=50, source="AliExpress"):
    return Deal(id=f"csv-{i}" if source == "Manual" else f"x{i}", title=f"Item {i}", url=f"https://s.click.example/{i}",
                price=5, original_price=10, discount=discount, source=source)


def test_sign_is_stable():
    sig = aliexpress.sign({"b": "2", "a": "1"}, "secret")
    assert sig == aliexpress.sign({"a": "1", "b": "2"}, "secret")
    assert len(sig) == 64 and sig.isupper()


def test_parse_products():
    data = {"aliexpress_affiliate_hotproduct_query_response": {"resp_result": {"result": {"products": {"product": [
        {"product_id": 1, "product_title": "USB-C Cable", "promotion_link": "https://s.click.aliexpress.com/e/abc",
         "target_sale_price": "2.50", "target_original_price": "5.00", "discount": "50%", "evaluate_rate": "96.5%",
         "lastest_volume": 1200, "target_sale_price_currency": "USD"},
        {"product_id": 2, "product_title": "no link"},
    ]}}}}}
    deals = aliexpress.parse_products(data)
    assert len(deals) == 1 and deals[0].discount == 50 and deals[0].rating == 96 and deals[0].sales == 1200


def test_select_dedupes_and_filters():
    deals = [_deal(1), _deal(1), _deal(2, discount=5), _deal(3), _deal(4, discount=0, source="Manual")]
    chosen = main.select(deals, posted={"x3": 0}, n=10)
    assert [d.id for d in chosen] == ["csv-4", "x1"]


def test_format_escapes_html():
    d = _deal(1)
    d.title = "<b>bad</b>"
    assert "&lt;b&gt;" in telegram.format_deal(d)


def test_site_build(tmp_path, monkeypatch):
    monkeypatch.setattr(site.config, "DOCS_DIR", tmp_path / "docs")
    monkeypatch.setattr(site.config, "DATA_DIR", tmp_path)
    url = site.build([_deal(1)])
    assert url.endswith(".html")
    assert "Item 1" in (tmp_path / "docs" / "index.html").read_text()


def test_report_formats():
    stats = {"steps": ["AliExpress: 3 found"], "posted": 3, "ai": "Gemini", "page": "https://x/2026-01-01.html"}
    assert "SUCCESS" in main.report(stats, None, 5)
    assert "FAILED" in main.report(None, "Traceback boom", 5)


def test_empty_env_uses_default(monkeypatch):
    from src import config
    monkeypatch.setenv("DEALS_PER_DAY", "")
    assert config.env("DEALS_PER_DAY", "8") == "8"


def test_token_cleanup():
    from src.config import _clean_token
    tok = "123456789:AAH" + "x" * 32
    assert _clean_token(f"Use this token to access the HTTP API:\n{tok} ") == tok


def test_shopee_parse():
    from src.sources import shopee
    data = {"data": {"productOfferV2": {"nodes": [
        {"itemId": 9, "productName": "Air Fryer 5L", "priceMin": "79.00", "priceDiscountRate": 50,
         "ratingStar": "4.8", "sales": 3200, "imageUrl": "https://cf.shopee/x.jpg", "offerLink": "https://s.shopee.com.my/abc"}]}}}
    d = shopee.parse(data)[0]
    assert d.currency == "MYR" and d.original_price == 158.0 and d.rating == 96
    assert "RM79.00" in telegram.format_deal(d) and "4.8/5" in telegram.format_deal(d)


def test_card_render(tmp_path, monkeypatch):
    from src import cards
    monkeypatch.setattr(cards.config, "DOCS_DIR", tmp_path)
    d = _deal(1)
    d.title, d.caption, d.currency, d.source = "Laptop stand untuk kurangkan sakit leher", "Sesuai untuk kerja lama 💻", "MYR", "Shopee"
    assert cards.make_cards([d]) == 1 and (tmp_path / d.card).stat().st_size > 1000


def test_same_day_runs_append(tmp_path, monkeypatch):
    import json
    monkeypatch.setattr(site.config, "DOCS_DIR", tmp_path / "docs")
    monkeypatch.setattr(site.config, "DATA_DIR", tmp_path)
    site.build([_deal(1)])
    site.build([_deal(2)])
    day = max(json.loads((tmp_path / "archive.json").read_text()).items())
    assert [x["id"] for x in day[1]] == ["x1", "x2"]


def test_low_stock_warning():
    stats = {"steps": [], "posted": 3, "ai": "Gemini", "page": "x", "stock": 2, "has_api": False}
    assert "Link tinggal: 2" in main.report(stats, None, 1)
    stats["stock"] = 50
    assert "Link tinggal" not in main.report(stats, None, 1)
