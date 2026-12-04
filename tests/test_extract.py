import pytest

from tests.conftest import invoke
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
