import pytest
from octen.models import EntitiesOptions, FullContentOptions, SubjectsOptions

from tests.conftest import invoke
from tools._common import OctenToolError
from tools.business_search import BusinessSearchTool
from tools.news_search import NewsSearchTool
from tools.pulse_search import PulseSearchTool


def test_news_maps_fields_and_subject_count(fake_octen):
    invoke(NewsSearchTool, query="q", count=20, include_domains="a.com", time_range="day",
           language="en", full_content=True, subject_count=3.0)
    assert fake_octen.last == ("search.news_search", {
        "query": "q", "count": 20, "include_domains": ["a.com"], "time_range": "day",
        "language": ["en"], "full_content": FullContentOptions(enable=True),
        "subjects": SubjectsOptions(count=3),
    })


def test_news_does_not_send_web_only_fields(fake_octen):
    invoke(NewsSearchTool, query="q", result_type="dynamic", safesearch="off")
    assert fake_octen.last == ("search.news_search", {"query": "q"})


def test_news_subject_count_range(fake_octen):
    with pytest.raises(OctenToolError, match="subject_count must be a whole number from 1 to 5"):
        invoke(NewsSearchTool, query="q", subject_count=6)


def test_business_entity_count(fake_octen):
    invoke(BusinessSearchTool, query="Nvidia", entity_count=2, count=5)
    assert fake_octen.last == ("search.business_search", {
        "query": "Nvidia", "count": 5, "entities": EntitiesOptions(count=2),
    })


def test_business_entity_count_range(fake_octen):
    with pytest.raises(OctenToolError, match="entity_count must be a whole number from 1 to 20"):
        invoke(BusinessSearchTool, query="q", entity_count=21)
    assert fake_octen.calls == []


def test_pulse_mode_and_count(fake_octen):
    invoke(PulseSearchTool, query="docs for x", mode="standard", count=10)
    assert fake_octen.last == ("search.pulse_search", {"query": "docs for x", "mode": "standard", "count": 10})


def test_pulse_count_range_and_mode_choice(fake_octen):
    with pytest.raises(OctenToolError, match="count must be a whole number from 1 to 10"):
        invoke(PulseSearchTool, query="q", count=11)
    with pytest.raises(OctenToolError, match="mode must be one of: lite, standard"):
        invoke(PulseSearchTool, query="q", mode="deep")
    assert fake_octen.calls == []


@pytest.mark.parametrize("tool_cls", [NewsSearchTool, BusinessSearchTool])
def test_news_and_business_send_no_location(fake_octen, tool_cls):
    invoke(tool_cls, query="q", city="Paris", country="FR")
    assert "user_location" not in fake_octen.last[1]
