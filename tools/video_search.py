from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools._common import drop_unset, parse_choice, parse_int, require_text, run
from tools._web import time_range


class VideoSearchTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        query = require_text(tool_parameters.get("query"), "query")
        options = drop_unset(
            count=parse_int(tool_parameters.get("count"), "count", 1, 10),
            time_range=time_range(tool_parameters.get("time_range")),
            safesearch=parse_choice(tool_parameters.get("safesearch"), "safesearch", ("strict", "off")),
        )
        yield from run(self, lambda client: client.video_search.search(query=query, **options))
