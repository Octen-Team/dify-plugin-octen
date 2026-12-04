from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools._common import drop_unset, parse_int, require_text, run
from tools._web import web_options


class BroadSearchTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        query = require_text(tool_parameters.get("query"), "query")
        max_queries = parse_int(tool_parameters.get("max_queries"), "max_queries", 1, 30)
        options = drop_unset(max_queries=max_queries) | web_options(tool_parameters)
        yield from run(self, lambda client: client.search.broad_search(query=query, **options), timeout=120)
