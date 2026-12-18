import pytest
from octen import OctenAPIError
from octen.models import PlacesOptions, PlaceWebSearchOptions

from tests.conftest import invoke
from tools._common import OctenToolError
from tools.design_search import DesignSearchTool
from tools.image_search import ImageSearchTool
from tools.place_search import PlaceSearchTool
from tools.video_search import VideoSearchTool


def test_place_with_coordinates_radius_and_count(fake_octen):
    invoke(PlaceSearchTool, query="coffee", latitude=37.78, longitude="-122.41", radius=800.0, place_count=3,
           web_results=True)
    assert fake_octen.last == ("place_search.search", {
        "query": "coffee", "latitude": 37.78, "longitude": -122.41, "radius": 800,
        "places": PlacesOptions(count=3), "web_search": PlaceWebSearchOptions(enable=True),
    })


def test_place_query_only(fake_octen):
    invoke(PlaceSearchTool, query="coffee in Shibuya", web_results=False, latitude="", longitude=None)
    assert fake_octen.last == ("place_search.search", {"query": "coffee in Shibuya"})


@pytest.mark.parametrize("params,message", [
    ({"latitude": 37.7}, "latitude and longitude"),
    ({"longitude": 120}, "latitude and longitude"),
    ({"radius": 500}, "radius needs latitude and longitude"),
    ({"latitude": 91, "longitude": 0}, "latitude must be a number from -90 to 90"),
    ({"latitude": 0, "longitude": 181}, "longitude must be a number from -180 to 180"),
    ({"latitude": 0, "longitude": 0, "radius": 50001}, "radius must be a whole number from 1 to 50000"),
    ({"place_count": 21}, "place_count must be a whole number from 1 to 20"),
])
def test_place_refusals_send_nothing(fake_octen, params, message):
    with pytest.raises(OctenToolError, match=message):
        invoke(PlaceSearchTool, query="coffee", **params)
    assert fake_octen.calls == []


def test_image_by_text_or_url(fake_octen):
    invoke(ImageSearchTool, query="red bridge", count=4, include_domains="a.com", safesearch="strict")
    assert fake_octen.last == ("image_search.search", {
        "query": "red bridge", "count": 4, "include_domains": ["a.com"], "safesearch": "strict"})
    invoke(ImageSearchTool, image_url="https://img.example.com/x.png")
    assert fake_octen.last == ("image_search.search", {"image_url": "https://img.example.com/x.png"})


@pytest.mark.parametrize("params,message", [
    ({}, "query or image_url"),
    ({"image_url": "ftp://x/y.png"}, "image_url must be an http or https URL"),
    ({"query": "x", "include_domains": ",".join(f"d{i}.com" for i in range(11))}, "include_domains takes at most 10"),
    ({"query": "x", "count": 31}, "count must be a whole number from 1 to 30"),
])
def test_image_refusals_send_nothing(fake_octen, params, message):
    with pytest.raises(OctenToolError, match=message):
        invoke(ImageSearchTool, **params)
    assert fake_octen.calls == []


def test_video_fields(fake_octen):
    invoke(VideoSearchTool, query="cold brew", count=2, time_range="month", safesearch="off")
    assert fake_octen.last == ("video_search.search", {
        "query": "cold brew", "count": 2, "time_range": "month", "safesearch": "off"})


def test_video_beta_403_message_reaches_the_user(fake_octen):
    fake_octen.error = OctenAPIError("Video Search is in beta: contact us for beta access", status_code=403)
    with pytest.raises(OctenToolError, match="beta access"):
        invoke(VideoSearchTool, query="x")


def test_design_defaults_keep_web_results_on(fake_octen):
    invoke(DesignSearchTool, query="pricing page", image_count=8)
    assert fake_octen.last == ("design_search.search", {"query": "pricing page", "images": {"count": 8}})
    invoke(DesignSearchTool, query="pricing page", web_results=False)
    assert fake_octen.last == ("design_search.search", {"query": "pricing page", "web_search": {"enable": False}})


def test_design_image_count_range(fake_octen):
    with pytest.raises(OctenToolError, match="image_count must be a whole number from 1 to 100"):
        invoke(DesignSearchTool, query="x", image_count=101)



def test_image_refuses_query_and_url_together(fake_octen):
    # SDK image_search: exactly one of query / image_url.
    with pytest.raises(OctenToolError, match="not both"):
        invoke(ImageSearchTool, query="bridge", image_url="https://a.com/x.jpg")
    assert fake_octen.calls == []


def test_image_count_accepts_30(fake_octen):
    invoke(ImageSearchTool, query="x", count=30)
    assert fake_octen.last[1]["count"] == 30
