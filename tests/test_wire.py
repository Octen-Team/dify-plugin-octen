"""The request bodies the web and image tools send, through the real octen client.

EXPECTED was recorded on dify-plugin-octen 037b21e (0.1.1) with octen 0.14.0, the version its
requirements.txt pinned. A difference means a tool now sends another request, from this
plugin or from an octen upgrade.
"""
from typing import Any
from unittest.mock import patch

import pytest

from tests.conftest import invoke
from tools.broad_search import BroadSearchTool
from tools.image_search import ImageSearchTool
from tools.web_search import WebSearchTool
from tools.web_search_premier import WebSearchPremierTool

CANNED = {"code": 0, "msg": "success", "request_id": "rid", "data": {"results": []}, "meta": {}}

WEB = {
    "query": "rust async runtimes",
    "count": 7,
    "include_domains": "docs.rs, github.com",
    "exclude_domains": "spam.example",
    "time_range": "month",
    "language": "en",
    "full_content": True,
    "result_type": "dynamic",
    "safesearch": "off",
}
WEB_BODY = {
    "query": "rust async runtimes",
    "count": 7,
    "include_domains": ["docs.rs", "github.com"],
    "exclude_domains": ["spam.example"],
    "language": ["en"],
    "time_range": "month",
    "full_content": {"enable": True, "max_tokens": 2048},
    "result_type": "dynamic",
    "safesearch": "off",
}

CASES: dict[str, tuple[Any, dict[str, Any], str, dict[str, Any]]] = {
    "web_search": (WebSearchTool, WEB, "/search", WEB_BODY),
    "web_search_premier": (WebSearchPremierTool, WEB, "/search-premier", WEB_BODY),
    "broad_search": (
        BroadSearchTool,
        {**WEB, "max_queries": 4},
        "/broad-search",
        {
            "query": "rust async runtimes",
            "max_queries": 4,
            "search_options": {k: v for k, v in WEB_BODY.items() if k != "query"},
        },
    ),
    "image_search": (
        ImageSearchTool,
        {"query": "golden gate bridge", "count": 8, "include_domains": "wikimedia.org", "safesearch": "strict"},
        "/image-search",
        {
            "inputs": [{"type": "text", "data": "golden gate bridge"}],
            "count": 8,
            "include_domains": ["wikimedia.org"],
            "safesearch": "strict",
        },
    ),
    "image_search_url": (
        ImageSearchTool,
        {"image_url": "https://upload.wikimedia.org/a.jpg"},
        "/image-search",
        {"inputs": [{"type": "image", "url": "https://upload.wikimedia.org/a.jpg"}]},
    ),
}


def send(tool_cls: Any, params: dict[str, Any]) -> tuple[str, str, dict[str, Any]]:
    calls = []

    def fake(self, method, endpoint, timeout=None, json=None, params=None, **kwargs):
        calls.append((method, endpoint, json))
        return CANNED

    with patch("octen.core.http_client.HTTPClient.request", fake):
        invoke(tool_cls, **params)
    assert len(calls) == 1, calls
    return calls[0]


@pytest.mark.parametrize("name", CASES)
def test_request_body_matches_the_recorded_one(name):
    tool_cls, params, endpoint, body = CASES[name]
    assert send(tool_cls, params) == ("POST", endpoint, body)


# Placement: top level on /search, /search-premier and /image-search, inside search_options on
# /broad-search (public API reference; Broad Search checked against the live API on 2026-12-17).
LOCATION = {"city": "San Francisco", "region": "California", "country": "US", "timezone": "America/Los_Angeles"}
LOCATION_BODY = {"type": "approximate", **LOCATION}


def with_location(name: str, body: dict[str, Any], location: dict[str, Any]) -> dict[str, Any]:
    if name == "broad_search":
        return {**body, "search_options": {**body["search_options"], "user_location": location}}
    return {**body, "user_location": location}


@pytest.mark.parametrize("name", CASES)
def test_location_adds_only_user_location(name):
    tool_cls, params, endpoint, body = CASES[name]
    assert send(tool_cls, {**params, **LOCATION}) == ("POST", endpoint, with_location(name, body, LOCATION_BODY))


@pytest.mark.parametrize("name", CASES)
def test_empty_strings_send_no_location(name):
    tool_cls, params, endpoint, body = CASES[name]
    blank = {"city": "", "region": "", "country": "", "timezone": ""}
    assert send(tool_cls, {**params, **blank}) == ("POST", endpoint, body)


@pytest.mark.parametrize("name", CASES)
def test_blank_fields_are_left_out(name):
    tool_cls, params, endpoint, body = CASES[name]
    sent = send(tool_cls, {**params, "city": "  ", "country": "US", "region": None})
    assert sent == ("POST", endpoint, with_location(name, body, {"type": "approximate", "country": "US"}))


@pytest.mark.parametrize("name", CASES)
def test_location_values_are_trimmed(name):
    # Same trimming as the other text inputs of this plugin (tools/_common.py).
    tool_cls, params, endpoint, body = CASES[name]
    sent = send(tool_cls, {**params, "city": " San Francisco ", "country": "US\n"})
    location = {"type": "approximate", "city": "San Francisco", "country": "US"}
    assert sent == ("POST", endpoint, with_location(name, body, location))
