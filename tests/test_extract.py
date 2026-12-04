import pytest

from tests.conftest import FakeResponse, invoke
from tools._common import OctenToolError
from tools.extract import ExtractTool


def test_urls_are_cleaned_and_options_mapped(fake_octen):
    invoke(ExtractTool, urls="https://a.com/x, https://b.com\nhttps://a.com/x,", query="pricing",
           mode="advanced", format="text", max_age_seconds=3600.0)
    assert fake_octen.last == ("extract.extract", {
        "urls": ["https://a.com/x", "https://b.com"], "query": "pricing",
        "mode": "advanced", "format": "text", "max_age_seconds": 3600})


def test_defaults_send_only_urls(fake_octen):
    invoke(ExtractTool, urls="https://a.com", query=" ", mode="", format=None)
    assert fake_octen.last == ("extract.extract", {"urls": ["https://a.com"]})


@pytest.mark.parametrize("urls,message", [
    ("", "urls is required"),
    (",\n,", "urls is required"),
    (",".join(f"https://a.com/{i}" for i in range(21)), "at most 20"),
    ("ftp://a.com/file", "must be an http or https URL"),
    ("example.com", "must be an http or https URL"),
    ("https://", "must be an http or https URL"),
])
def test_bad_urls_are_refused_before_any_request(fake_octen, urls, message):
    with pytest.raises(OctenToolError, match=message):
        invoke(ExtractTool, urls=urls)
    assert fake_octen.calls == []


@pytest.mark.parametrize("params,message", [
    ({"mode": "turbo"}, "mode must be one of: standard, advanced, auto"),
    ({"format": "html"}, "format must be one of: markdown, text"),
    ({"max_age_seconds": 299}, "max_age_seconds must be a whole number from 300 to 31536000"),
    ({"max_age_seconds": 31536001}, "max_age_seconds must be a whole number from 300 to 31536000"),
])
def test_option_refusals(fake_octen, params, message):
    with pytest.raises(OctenToolError, match=message):
        invoke(ExtractTool, urls="https://a.com", **params)
    assert fake_octen.calls == []


def test_text_gives_the_model_page_content(fake_octen):
    page = {"title": "Doc", "url": "https://a.com", "full_content": "w" * 6000}
    fake_octen.result = FakeResponse({"data": {"results": [page]}})
    text = invoke(ExtractTool, urls="https://a.com")[-1].message.text
    assert text.count("w") == 6000


def test_text_shares_the_budget_across_pages(fake_octen):
    pages = [{"title": f"P{i}", "url": f"https://a.com/{i}", "full_content": "v" * 15000} for i in range(2)]
    fake_octen.result = FakeResponse({"data": {"results": pages}})
    text = invoke(ExtractTool, urls="https://a.com/0, https://a.com/1")[-1].message.text
    assert len(text) <= 20000
    assert "P0" in text and "P1" in text and "truncated" not in text
    assert text.count("v") >= 19000


def test_http_timeout_has_headroom_over_the_page_fetch_budget(fake_octen):
    # SDK docs: request_timeout should exceed the per-URL upstream timeout (default 30 s).
    invoke(ExtractTool, urls="https://a.com")
    assert fake_octen.inits[-1]["timeout"] >= 60


@pytest.mark.parametrize("urls,expected", [
    ("https://example.com/search?q=red,blue", ["https://example.com/search?q=red,blue"]),
    ("https://a.com,https://b.com", ["https://a.com", "https://b.com"]),
    ("https://a.com/x?t=1,2, https://b.com\nhttps://c.com", ["https://a.com/x?t=1,2", "https://b.com", "https://c.com"]),
])
def test_commas_inside_urls_are_kept(fake_octen, urls, expected):
    invoke(ExtractTool, urls=urls)
    assert fake_octen.last[1]["urls"] == expected


def test_page_text_keeps_markdown_lines(fake_octen):
    page = {"title": "Doc", "url": "https://a.com", "full_content": "```python\ndef f():\n    return 1\n```"}
    fake_octen.result = FakeResponse({"data": {"results": [page]}})
    assert "def f():\n    return 1" in invoke(ExtractTool, urls="https://a.com")[-1].message.text


def test_uppercase_scheme_starts_a_new_url(fake_octen):
    invoke(ExtractTool, urls="https://a.com/x?t=1,2,HTTPS://b.com")
    assert fake_octen.last[1]["urls"] == ["https://a.com/x?t=1,2", "HTTPS://b.com"]
