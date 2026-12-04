from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from octen import OctenError
from octen.models import FullContentOptions, HighlightOptions

from tools._common import OctenToolError, friendly_error, make_client

# Kept from the Marketplace octen/octen 0.0.x tool so upgraded workflows keep their inputs and outputs.


def _split(value: Any) -> list[str]:
    return [part.strip() for part in str(value).split(",") if part.strip()]


class OctenSearchTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        query = tool_parameters.get("query", "")
        if not query:
            yield self.create_text_message("Please provide a search query.")
            return
        options: dict[str, Any] = {}
        if count := tool_parameters.get("count"):
            options["count"] = int(count)
        for name in ("include_domains", "exclude_domains", "include_text", "exclude_text"):
            if value := tool_parameters.get(name):
                options[name] = _split(value)
        for name in ("time_basis", "start_time", "end_time"):
            if value := tool_parameters.get(name):
                options[name] = value
        try:
            options["highlight"] = HighlightOptions(
                enable=tool_parameters.get("highlight_enabled", True),
                max_tokens=_tokens(tool_parameters, "highlight_max_tokens", 512, 20000),
            )
            if tool_parameters.get("full_content_enabled", False):
                options["full_content"] = FullContentOptions(
                    enable=True, max_tokens=_tokens(tool_parameters, "full_content_max_tokens", 2048, 100000)
                )
        except OctenToolError as exc:
            yield self.create_text_message(str(exc))
            return
        for name in ("format", "safesearch"):
            if value := tool_parameters.get(name):
                options[name] = value

        credentials = self.runtime.credentials
        try:
            response = make_client(credentials).search.search(query=query, **options)
        except OctenError as exc:
            yield self.create_text_message(
                friendly_error(exc, secret=(credentials.get("octen_api_key") or "").strip())
            )
            return
        data = (response.to_dict() if hasattr(response, "to_dict") else response).get("data") or {}
        results = data.get("results") or []
        if not results:
            yield self.create_text_message(f"No results found for '{query}'.")
            return
        yield self.create_json_message(data)
        yield self.create_text_message(_markdown(results))


def _tokens(tool_parameters: dict[str, Any], name: str, default: int, most: int) -> int:
    # Truncate like 0.0.x did (int()), then answer out-of-range values with text instead of failing the node.
    raw = tool_parameters.get(name)
    if raw is None or raw == "":
        return default
    try:
        value = int(float(raw))
    except (TypeError, ValueError):
        value = None
    if value is None or not 100 <= value <= most:
        raise OctenToolError(f"{name} must be a whole number from 100 to {most}.")
    return value


def _markdown(results: list[dict]) -> str:
    lines = []
    for idx, result in enumerate(results, 1):
        lines.append(f"## {idx}. [{result.get('title', 'No Title')}]({result.get('url', '')})")
        if result.get("authors"):
            lines.append(f"**Source:** {result['authors']}")
        if result.get("time_published"):
            lines.append(f"**Published:** {result['time_published']}")
        if result.get("highlight"):
            lines.append(f"{result['highlight']}")
        if result.get("full_content"):
            lines.append(f"\n**Full Content:**\n{result['full_content']}")
        lines.append("")
    return "\n".join(lines)
