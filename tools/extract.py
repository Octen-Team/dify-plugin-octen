import re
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
    run,
)

# The model reads pages through the text output, so it gets far more than a search snippet.
TEXT_LIMIT = 20000
# Split on new lines, and on commas only where the next URL starts; commas inside a URL stay.
_URL_SEPARATOR = re.compile(r"\n|,\s*(?=https?://)", re.IGNORECASE)


def split_urls(value: Any) -> list[str] | None:
    urls: list[str] = []
    for part in _URL_SEPARATOR.split(str(value or "")):
        part = part.strip().rstrip(",").strip()
        if part and part not in urls:
            urls.append(part)
    return urls or None


class ExtractTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        urls = limit_list(split_urls(tool_parameters.get("urls")), "urls", 20)
        if not urls:
            raise OctenToolError("urls is required: give 1 to 20 http or https URLs.")
        urls = [http_url(url, f"Each URL ({url})") for url in urls]
        options = drop_unset(
            query=str(tool_parameters.get("query") or "").strip() or None,
            mode=parse_choice(tool_parameters.get("mode"), "mode", ("standard", "advanced", "auto")),
            format=parse_choice(tool_parameters.get("format"), "format", ("markdown", "text")),
            max_age_seconds=parse_int(tool_parameters.get("max_age_seconds"), "max_age_seconds", 300, 31536000),
        )
        yield from run(
            self,
            lambda client: client.extract.extract(urls=urls, **options),
            timeout=60,  # headroom over the 30 s per-URL fetch budget, as the SDK advises
            limit=TEXT_LIMIT,
            snippet_limit=TEXT_LIMIT // len(urls) - 200,
            keep_lines=True,
        )
