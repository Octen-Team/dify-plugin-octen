from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools._common import (
    OctenToolError,
    drop_unset,
    http_url,
    limit_list,
    parse_choice,
    parse_int,
    parse_list,
    run,
)
from tools._web import user_location


class ImageSearchTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        query = str(tool_parameters.get("query") or "").strip() or None
        image_url = http_url(tool_parameters.get("image_url"), "image_url")
        if query is None and image_url is None:
            raise OctenToolError("Give a query or image_url to search images.")
        if query is not None and image_url is not None:
            raise OctenToolError("Give a query or image_url, not both.")
        options = drop_unset(
            query=query,
            image_url=image_url,
            count=parse_int(tool_parameters.get("count"), "count", 1, 30),
            include_domains=limit_list(parse_list(tool_parameters.get("include_domains")), "include_domains", 10),
            exclude_domains=limit_list(parse_list(tool_parameters.get("exclude_domains")), "exclude_domains", 10),
            safesearch=parse_choice(tool_parameters.get("safesearch"), "safesearch", ("strict", "off")),
            user_location=user_location(tool_parameters),
        )
        yield from run(self, lambda client: client.image_search.search(**options))
