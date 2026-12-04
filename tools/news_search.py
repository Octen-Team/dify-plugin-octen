from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from octen.models import SubjectsOptions

from tools._common import parse_int, require_text, run
from tools._web import news_options


class NewsSearchTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        query = require_text(tool_parameters.get("query"), "query")
        options = news_options(tool_parameters)
        subjects = parse_int(tool_parameters.get("subject_count"), "subject_count", 1, 5)
        if subjects is not None:
            options["subjects"] = SubjectsOptions(count=subjects)
        yield from run(self, lambda client: client.search.news_search(query=query, **options))
