from collections.abc import Generator

import pytest
from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from octen import (
    OctenAPIError,
    OctenAuthenticationError,
    OctenConnectionError,
    OctenRateLimitError,
    OctenTimeoutError,
    OctenValidationError,
)

from tests.conftest import FakeResponse
from tools._common import (
    OctenToolError,
    drop_unset,
    friendly_error,
    http_url,
    parse_choice,
    parse_int,
    parse_list,
    run,
    summarize,
)

KEY = "sk-secret-123"


@pytest.mark.parametrize("value", [None, "", "   ", ",, ,\n"])
def test_parse_list_empty_is_none(value):
    assert parse_list(value) is None


def test_parse_list_cleans_separators_and_duplicates():
    assert parse_list(" a.com, b.com,,a.com\n c.com ,") == ["a.com", "b.com", "c.com"]


@pytest.mark.parametrize("value,expected", [(5, 5), (5.0, 5), ("5", 5), (" 7 ", 7)])
def test_parse_int_coerces(value, expected):
    assert parse_int(value, "count", 1, 100) == expected


@pytest.mark.parametrize("value", [None, ""])
def test_parse_int_unset_is_none(value):
    assert parse_int(value, "count", 1, 100) is None


@pytest.mark.parametrize("value", [0, 101, 5.5, "five", True])
def test_parse_int_out_of_range_or_not_integer(value):
    with pytest.raises(OctenToolError, match="count must be a whole number from 1 to 100"):
        parse_int(value, "count", 1, 100)


def test_parse_choice():
    assert parse_choice("week", "time_range", ("day", "week")) == "week"
    assert parse_choice("", "time_range", ("day", "week")) is None
    with pytest.raises(OctenToolError, match="time_range must be one of: day, week"):
        parse_choice("decade", "time_range", ("day", "week"))


def test_drop_unset():
    assert drop_unset(a=1, b=None, c=False, d=0) == {"a": 1, "c": False, "d": 0}


@pytest.mark.parametrize(
    "exc,needle",
    [
        (OctenAuthenticationError(f"bad {KEY}"), "API key was rejected"),
        (OctenRateLimitError("slow down", retry_after=7), "7 seconds"),
        (OctenAPIError(f"Insufficient balance {KEY}", status_code=403, response_data={"code": 403}), "Insufficient balance"),
        (OctenTimeoutError("timed out", timeout=30), "timed out"),
        (OctenConnectionError(f"reset {KEY}"), "could not reach api.octen.ai"),
        (OctenValidationError(f"count too large {KEY}"), "count too large"),
    ],
)
def test_friendly_error_wording_and_no_key(exc, needle):
    text = friendly_error(exc, secret=KEY)
    assert needle in text
    assert KEY not in text


def test_friendly_error_keeps_403_server_message():
    exc = OctenAPIError("Video Search is in beta: contact us for beta access", status_code=403)
    assert "beta access" in friendly_error(exc)


def test_summarize_lists_title_url_and_snippet():
    data = {"data": {"results": [{"title": "T1", "url": "https://a.com", "highlight": "first hit"}]}}
    text = summarize(data)
    assert "T1" in text and "https://a.com" in text and "first hit" in text


def test_summarize_caps_length_with_note():
    items = [{"title": f"t{i}", "url": f"https://x.com/{i}", "full_content": "x" * 5000} for i in range(100)]
    text = summarize({"data": {"results": items}})
    assert len(text) <= 4000
    assert text.rstrip().endswith("(truncated: see the result output for every result)")


def test_summarize_with_no_items_says_so():
    assert summarize({"data": {"results": []}}) == "No results."


class _EchoTool(Tool):
    def _invoke(self, tool_parameters: dict) -> Generator[ToolInvokeMessage, None, None]:
        yield from run(self, lambda c: c.search.search(query=tool_parameters["query"]))


def test_run_yields_result_variable_then_text(fake_octen):
    # Dify appends JSON messages to an agent's observation but skips variables (core/tools/tool_engine.py).
    big = {"data": {"results": [{"title": "t", "url": "https://a.com", "full_content": "y" * 9000}]}}
    fake_octen.result = FakeResponse(big)
    msgs = list(_EchoTool.from_credentials({"octen_api_key": KEY})._invoke({"query": "q"}))
    assert [m.type for m in msgs] == [ToolInvokeMessage.MessageType.VARIABLE, ToolInvokeMessage.MessageType.TEXT]
    assert msgs[0].message.variable_name == "result"
    assert msgs[0].message.variable_value == big
    assert len(msgs[1].message.text) < 1000
    assert fake_octen.inits[-1]["api_key"] == KEY


def test_summarize_snippet_length_is_adjustable():
    data = {"data": {"results": [{"title": "t", "url": "https://a.com", "full_content": "z" * 9000}]}}
    assert summarize(data, limit=20000, snippet_limit=5000).count("z") == 5000


def test_run_turns_sdk_errors_into_tool_errors(fake_octen):
    fake_octen.error = OctenAuthenticationError(f"bad {KEY}")
    with pytest.raises(OctenToolError) as e:
        list(_EchoTool.from_credentials({"octen_api_key": KEY})._invoke({"query": "q"}))
    assert KEY not in str(e.value)


def test_summarize_place_cards_use_name_website_and_address():
    data = {"data": {"places": [{"name": "Blue Bottle", "address": "66 Mint St", "website": "https://bb.com", "rating": 4.5}]}}
    text = summarize(data)
    assert "Blue Bottle" in text and "https://bb.com" in text and "66 Mint St" in text


def test_summarize_people_show_the_name_not_the_role():
    data = {"data": {"entities": [{"name": "Nvidia", "description": "Chip maker",
                                   "key_people": [{"name": "Jensen Huang", "title": "CEO"}]}]}}
    text = summarize(data)
    assert text.startswith("1. Nvidia")
    assert "1. CEO" not in text


def test_summarize_storylines_keep_name_and_summary():
    data = {"data": {"subjects": [{"name": "Export rules", "summary": "New limits on chips",
                                   "sub_news": [{"title": "t", "url": "https://n.com"}]}]}}
    text = summarize(data)
    assert "Export rules" in text and "New limits on chips" in text


def test_summarize_link_falls_back_to_source_page():
    data = {"data": {"results": [{"title": "Clip", "source_page": "https://v.com/watch"}]}}
    assert "https://v.com/watch" in summarize(data)


# Shapes recorded from live /extract responses on 2026-12-04.
def test_summarize_says_when_no_passage_matches():
    item = {"url": "https://example.com", "status": "success", "title": "Example Domain", "highlights": []}
    assert "No passage on this page matches the query." in summarize({"data": {"results": [item]}})


def test_summarize_shows_why_a_page_failed():
    item = {"url": "https://nope.test/x", "status": "failed", "error_message": "Failed to resolve domain"}
    assert "Failed: Failed to resolve domain" in summarize({"data": {"results": [item]}})



def test_summarize_keeps_part_of_a_long_single_line_body():
    item = {"title": "T", "url": "https://a.com/" + "p" * 300, "full_content": "b" * 25000}
    text = summarize({"data": {"results": [item]}}, limit=20000, snippet_limit=19800)
    assert len(text) <= 20000 and text.endswith("(truncated: see the result output for every result)")
    assert text.count("b") > 15000


# Card shapes recorded from the live Place / Business / Broad responses on 2026-12-04 (local Dify run 4).
def test_summarize_place_cards_list_rating_phone_and_hours():
    place = {"name": "Blue Bottle", "address": "66 Mint St", "website": "https://bb.com", "rating": 4.5,
             "review_count": 120, "phone": "+1 510-653-3394", "opening_hours": ["Monday: 7AM-5PM", "Tuesday: 7AM-5PM"]}
    text = summarize({"data": {"places": [place]}})
    for fact in ("Rating 4.5 (120 reviews)", "+1 510-653-3394", "Monday: 7AM-5PM; Tuesday: 7AM-5PM"):
        assert fact in text


def test_summarize_company_cards_list_key_facts():
    entity = {"name": "NVIDIA", "type": "company", "summary": "Makes GPUs.",
              "attributes": {"industry": "Semiconductors", "hq_location": "Santa Clara, CA", "founded_year": 1993},
              "identifiers": {"website": "nvidia.com", "stock_ticker": "NASDAQ:NVDA"},
              "key_people": [{"name": "Jensen Huang", "title": "CEO"}]}
    text = summarize({"data": {"entities": [entity]}})
    for fact in ("Makes GPUs.", "Industry: Semiconductors", "HQ: Santa Clara, CA", "Founded: 1993",
                 "Ticker: NASDAQ:NVDA", "Key people: Jensen Huang (CEO)"):
        assert fact in text


def test_summarize_groups_broad_search_by_sub_query():
    groups = [{"query": "A vs B: A", "results": [{"title": "a1", "url": "https://a.com"}]},
              {"query": "A vs B: B", "results": [{"title": "b1", "url": "https://a.com"}]}]
    text = summarize({"data": {"queries": ["A vs B: A", "A vs B: B"], "search_results": groups}})
    assert text.index("Sub-query: A vs B: A") < text.index("a1") < text.index("Sub-query: A vs B: B") < text.index("b1")


@pytest.mark.parametrize("url", ["https://a.com:abc/x", "http://[::1", "https://a.com:99999"])
def test_http_url_refuses_bad_ports_and_brackets(url):
    with pytest.raises(OctenToolError, match="must be an http or https URL"):
        http_url(url, "image_url")


def test_summarize_gives_every_broad_sub_query_a_share():
    long = "h" * 290
    groups = [{"query": f"angle {g}", "results": [{"title": f"g{g}r{i}", "url": f"https://a.com/{g}/{i}", "highlight": long}
                                              for i in range(5)]} for g in range(5)]
    text = summarize({"data": {"search_results": groups}})
    assert len(text) <= 4000
    for g in range(5):
        assert f"Sub-query: angle {g}" in text and f"g{g}r0" in text


def test_summarize_can_keep_line_structure():
    body = "# Title\n\n| a | b |\n|---|---|\n\n```python\ndef f():\n    return 1\n```"
    item = {"title": "Doc", "url": "https://a.com", "full_content": body}
    text = summarize({"data": {"results": [item]}}, limit=20000, snippet_limit=19800, keep_lines=True)
    assert "| a | b |\n|---|---|" in text and "def f():\n    return 1" in text


# Shape recorded from a live Design Search response on 2026-12-04 (local Dify run 5).
def test_summarize_design_cards_list_colors_and_fonts():
    card = {"title": "SaaSio", "url": "https://cdn.octen.ai/x.png", "source_page": "https://saasio.example/pricing",
            "design_facts": {"color": {"primary": {"$type": "color", "$value": {
                                           "alpha": 1, "colorSpace": "srgb", "components": [0.95, 0.69, 0.54],
                                           "hex": "#f3af89"}}},
                             "fontFamily": {"heading": {"$type": "fontFamily", "$value": ["Plus Jakarta Sans"]},
                                            "body": {"$type": "fontFamily", "$value": ["Inter", "sans-serif"]}}}}
    text = summarize({"data": {"images": [card]}})
    assert "Colors: primary #f3af89" in text and "Fonts: heading Plus Jakarta Sans, body Inter / sans-serif" in text


def test_run_redacts_the_trimmed_key(fake_octen):
    fake_octen.error = OctenAPIError(f"Insufficient balance {KEY}", status_code=403, response_data={"code": 403})
    with pytest.raises(OctenToolError) as e:
        list(_EchoTool.from_credentials({"octen_api_key": f"  {KEY}\n"})._invoke({"query": "q"}))
    assert KEY not in str(e.value)


def test_summarize_keeps_a_result_under_each_of_many_long_sub_queries():
    groups = [{"query": f"q{g} " + "x" * 150, "results": [{"title": f"t{g}", "url": f"https://a.com/{g}",
                                                       "highlight": "h" * 290}] * 5} for g in range(30)]
    text = summarize({"data": {"search_results": groups}})
    assert len(text) <= 4000
    for g in range(30):
        assert f"t{g}" in text
