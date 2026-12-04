from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools._common import drop_unset, parse_int, require_text, run


class DesignSearchTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        query = require_text(tool_parameters.get("query"), "query")
        count = parse_int(tool_parameters.get("image_count"), "image_count", 1, 100)
        # Web results are on by default in the API; only turning them off is sent.
        web_off = tool_parameters.get("web_results") is False
        options = drop_unset(
            images={"count": count} if count is not None else None,
            web_search={"enable": False} if web_off else None,
        )
        yield from run(self, lambda client: client.design_search.search(query=query, **options))
