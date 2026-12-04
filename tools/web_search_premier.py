from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools._common import require_text, run
from tools._web import web_options


class WebSearchPremierTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        query = require_text(tool_parameters.get("query"), "query")
        options = web_options(tool_parameters)
        yield from run(self, lambda client: client.search.search_premier(query=query, **options))
