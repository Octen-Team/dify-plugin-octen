import pytest
from octen.models import FullContentOptions

from tests.conftest import invoke
from tools._common import OctenToolError
from tools.broad_search import BroadSearchTool
from tools.web_search import WebSearchTool
from tools.web_search_premier import WebSearchPremierTool


def test_web_search_maps_form_fields(fake_octen):
    invoke(WebSearchTool, query="q", count=10.0, include_domains="a.com, b.com,,a.com",
           exclude_domains="", time_range="week", language="en, zh", full_content=True,
           result_type="dynamic", safesearch="off")
    name, kwargs = fake_octen.last
    assert name == "search.search"
    assert kwargs == {
        "query": "q", "count": 10, "include_domains": ["a.com", "b.com"], "time_range": "week",
        "language": ["en", "zh"], "full_content": FullContentOptions(enable=True),
        "result_type": "dynamic", "safesearch": "off",
    }


def test_unset_and_any_fields_are_not_sent(fake_octen):
    invoke(WebSearchTool, query="q", include_domains="  ", time_range="any", language="", count=None,
           full_content=False)
    assert fake_octen.last == ("search.search", {"query": "q"})


def test_count_out_of_range_is_refused_before_any_request(fake_octen):
    with pytest.raises(OctenToolError, match="count must be a whole number from 1 to 100"):
        invoke(WebSearchTool, query="q", count=101)
    assert fake_octen.calls == []


def test_empty_query_is_refused(fake_octen):
    with pytest.raises(OctenToolError, match="query"):
        invoke(WebSearchTool, query="   ")
    assert fake_octen.calls == []


def test_premier_calls_search_premier(fake_octen):
    invoke(WebSearchPremierTool, query="q", count=3)
    assert fake_octen.last == ("search.search_premier", {"query": "q", "count": 3})


def test_broad_search_uses_120s_and_max_queries(fake_octen):
    invoke(BroadSearchTool, query="q", max_queries=8.0, count=5)
    assert fake_octen.last == ("search.broad_search", {"query": "q", "max_queries": 8, "count": 5})
    assert fake_octen.inits[-1]["timeout"] == 120


def test_broad_search_max_queries_range(fake_octen):
    with pytest.raises(OctenToolError, match="max_queries must be a whole number from 1 to 30"):
        invoke(BroadSearchTool, query="q", max_queries=31)


def test_yields_result_then_text(fake_octen):
    msgs = invoke(WebSearchTool, query="q")
    assert [m.type.value for m in msgs] == ["variable", "text"]
