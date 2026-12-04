from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from octen.models import PlacesOptions, PlaceWebSearchOptions

from tools._common import OctenToolError, drop_unset, parse_float, parse_int, require_text, run


class PlaceSearchTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        query = require_text(tool_parameters.get("query"), "query")
        latitude = parse_float(tool_parameters.get("latitude"), "latitude", -90, 90)
        longitude = parse_float(tool_parameters.get("longitude"), "longitude", -180, 180)
        radius = parse_int(tool_parameters.get("radius"), "radius", 1, 50000)
        if (latitude is None) != (longitude is None):
            raise OctenToolError("Give both latitude and longitude, or neither and name the place in the query.")
        if radius is not None and latitude is None:
            raise OctenToolError("radius needs latitude and longitude; otherwise name the area in the query.")
        count = parse_int(tool_parameters.get("place_count"), "place_count", 1, 20)
        options = drop_unset(
            latitude=latitude,
            longitude=longitude,
            radius=radius,
            places=PlacesOptions(count=count) if count is not None else None,
            web_search=PlaceWebSearchOptions(enable=True) if tool_parameters.get("web_results") is True else None,
        )
        yield from run(self, lambda client: client.place_search.search(query=query, **options))
