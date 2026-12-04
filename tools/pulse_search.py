from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools._common import drop_unset, parse_choice, parse_int, require_text, run


class PulseSearchTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        query = require_text(tool_parameters.get("query"), "query")
        options = drop_unset(
            mode=parse_choice(tool_parameters.get("mode"), "mode", ("lite", "standard")),
            count=parse_int(tool_parameters.get("count"), "count", 1, 10),
        )
        yield from run(self, lambda client: client.search.pulse_search(query=query, **options))
