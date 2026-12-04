"""octen_search keeps the behavior of the Marketplace octen/octen 0.0.2 tool, so upgraded workflows keep working.

Source of every expectation: tools/octen_search.{yaml,py} in langgenius/dify-plugins
octen/octen-search/octen-0.0.2.difypkg (read 2026-12-04).
"""
import pathlib

import yaml
from octen import OctenAPIError
from octen.models import FullContentOptions, HighlightOptions

from tests.conftest import FakeResponse, invoke
from tools.octen_search import OctenSearchTool

ROOT = pathlib.Path(__file__).resolve().parent.parent

# name, type, form, default, min, max, options
OLD_PARAMETERS = [
    ("query", "string", "llm", None, None, None, None),
    ("count", "number", "form", 5, 1, 100, None),
    ("include_domains", "string", "llm", None, None, None, None),
    ("exclude_domains", "string", "llm", None, None, None, None),
    ("include_text", "string", "llm", None, None, None, None),
    ("exclude_text", "string", "llm", None, None, None, None),
    ("time_basis", "select", "form", "auto", None, None, ["auto", "published", "crawled"]),
    ("start_time", "string", "llm", None, None, None, None),
    ("end_time", "string", "llm", None, None, None, None),
    ("highlight_enabled", "boolean", "form", True, None, None, None),
    ("highlight_max_tokens", "number", "form", 512, 100, 20000, None),
    ("full_content_enabled", "boolean", "form", False, None, None, None),
    ("full_content_max_tokens", "number", "form", 2048, 100, 100000, None),
    ("format", "select", "form", "text", None, None, ["markdown", "text"]),
    ("safesearch", "select", "form", "strict", None, None, ["strict", "off"]),
]


def test_parameters_match_the_old_tool():
    doc = yaml.safe_load((ROOT / "tools/octen_search.yaml").read_text())
    assert doc["identity"]["name"] == "octen_search"
    got = [(p["name"], p["type"], p["form"], p.get("default"), p.get("min"), p.get("max"),
            [o["value"] for o in p["options"]] if "options" in p else None) for p in doc["parameters"]]
    assert got == OLD_PARAMETERS
    assert doc["parameters"][0]["required"] is True


def test_maps_every_option_like_the_old_tool(fake_octen):
    invoke(OctenSearchTool, query="ai chips", count=8.0, include_domains="a.com, b.com",
           exclude_domains="c.com", include_text="nvidia,", exclude_text="rumor", time_basis="published",
           start_time="2026-01-01T00:00:00Z", end_time="2026-02-01T00:00:00Z", highlight_enabled=True,
           highlight_max_tokens=300.0, full_content_enabled=True, full_content_max_tokens=4000.0,
           format="markdown", safesearch="off")
    assert fake_octen.last == ("search.search", {
        "query": "ai chips", "count": 8, "include_domains": ["a.com", "b.com"], "exclude_domains": ["c.com"],
        "include_text": ["nvidia"], "exclude_text": ["rumor"], "time_basis": "published",
        "start_time": "2026-01-01T00:00:00Z", "end_time": "2026-02-01T00:00:00Z",
        "highlight": HighlightOptions(enable=True, max_tokens=300),
        "full_content": FullContentOptions(enable=True, max_tokens=4000),
        "format": "markdown", "safesearch": "off"})


def test_query_alone_sends_the_old_default_highlight(fake_octen):
    invoke(OctenSearchTool, query="q")
    assert fake_octen.last == ("search.search", {"query": "q", "highlight": HighlightOptions(enable=True, max_tokens=512)})


def test_outputs_the_data_object_and_markdown_like_the_old_tool(fake_octen):
    data = {"results": [{"title": "T", "url": "https://a.com", "highlight": "hit", "authors": "Reuters",
                         "time_published": "2026-12-01", "full_content": "body"}]}
    fake_octen.result = FakeResponse({"code": 0, "msg": "success", "data": data})
    msgs = invoke(OctenSearchTool, query="q")
    assert [m.type.value for m in msgs] == ["json", "text"]
    assert msgs[0].message.json_object == data
    assert msgs[1].message.text == ("## 1. [T](https://a.com)\n**Source:** Reuters\n**Published:** 2026-12-01\n"
                                    "hit\n\n**Full Content:**\nbody\n")


def test_no_results_and_missing_query_answer_with_text(fake_octen):
    fake_octen.result = FakeResponse({"code": 0, "data": {"results": []}})
    assert [m.message.text for m in invoke(OctenSearchTool, query="q")] == ["No results found for 'q'."]
    assert [m.message.text for m in invoke(OctenSearchTool, query="")] == ["Please provide a search query."]
    assert len(fake_octen.calls) == 1


def test_api_errors_answer_with_text_and_hide_the_key(fake_octen):
    fake_octen.error = OctenAPIError("Insufficient balance test-key", status_code=403, response_data={"code": 403})
    texts = [m.message.text for m in invoke(OctenSearchTool, query="q")]
    assert len(texts) == 1 and "Insufficient balance" in texts[0] and "test-key" not in texts[0]


def test_out_of_range_token_limits_answer_with_text(fake_octen):
    # Dify does not enforce number bounds on saved workflows; 0.0.2 answered API errors with text.
    for params in ({"highlight_max_tokens": 99}, {"full_content_enabled": True, "full_content_max_tokens": 100001}):
        texts = [m.message.text for m in invoke(OctenSearchTool, query="q", **params)]
        assert len(texts) == 1 and "must be a whole number" in texts[0]
    assert fake_octen.calls == []


def test_fractional_token_limits_are_truncated_like_the_old_tool(fake_octen):
    # 0.0.2 used int(), so 512.5 searched with 512.
    invoke(OctenSearchTool, query="q", highlight_max_tokens=512.5, full_content_enabled=True,
           full_content_max_tokens=3000.9)
    assert fake_octen.last[1]["highlight"] == HighlightOptions(enable=True, max_tokens=512)
    assert fake_octen.last[1]["full_content"] == FullContentOptions(enable=True, max_tokens=3000)
