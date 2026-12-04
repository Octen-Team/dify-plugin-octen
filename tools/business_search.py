from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from octen.models import EntitiesOptions

from tools._common import parse_int, require_text, run
from tools._web import news_options


class BusinessSearchTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        query = require_text(tool_parameters.get("query"), "query")
        options = news_options(tool_parameters)
        entities = parse_int(tool_parameters.get("entity_count"), "entity_count", 1, 20)
        if entities is not None:
            options["entities"] = EntitiesOptions(count=entities)
        yield from run(self, lambda client: client.search.business_search(query=query, **options))
