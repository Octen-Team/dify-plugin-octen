"""Shared helpers for the Octen tools: client, parameter parsing, errors, summaries."""
from collections.abc import Callable, Generator, Iterable
from typing import Any
from urllib.parse import urlparse

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from octen import (
    Octen,
    OctenAPIError,
    OctenAuthenticationError,
    OctenConnectionError,
    OctenError,
    OctenRateLimitError,
    OctenTimeoutError,
    OctenValidationError,
)

SUMMARY_LIMIT = 4000
SNIPPET_LIMIT = 300
TRUNCATED_NOTE = "(truncated: see the result output for every result)"
_SNIPPET_KEYS = ("highlight", "highlights", "summary", "description", "address", "snippet", "content", "full_content", "text")
_LINK_KEYS = ("url", "website", "source_page")


class OctenToolError(Exception):
    """An error whose message is safe to show to the user and the model."""


def make_client(credentials: dict, timeout: float | None = None) -> Octen:
    # No retries: the SDK retries 5xx even with retry_after_send=False, and a 502/504 may follow a billed call.
    kwargs = {"api_key": (credentials.get("octen_api_key") or "").strip(), "retry_after_send": False, "max_retries": 0}
    if timeout is not None:
        kwargs["timeout"] = timeout
    return Octen(**kwargs)


def parse_list(value: Any) -> list[str] | None:
    if value is None:
        return None
    items: list[str] = []
    for part in str(value).replace("\n", ",").split(","):
        part = part.strip()
        if part and part not in items:
            items.append(part)
    return items or None


def parse_int(value: Any, name: str, lo: int, hi: int) -> int | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    message = f"{name} must be a whole number from {lo} to {hi}."
    if isinstance(value, bool):
        raise OctenToolError(message)
    try:
        number = float(str(value).strip())
    except ValueError:
        raise OctenToolError(message) from None
    if not number.is_integer() or not lo <= number <= hi:
        raise OctenToolError(message)
    return int(number)


def parse_choice(value: Any, name: str, allowed: Iterable[str]) -> str | None:
    if value is None or not str(value).strip():
        return None
    allowed = tuple(allowed)
    text = str(value).strip()
    if text not in allowed:
        raise OctenToolError(f"{name} must be one of: {', '.join(allowed)}.")
    return text


def drop_unset(**kwargs: Any) -> dict[str, Any]:
    return {k: v for k, v in kwargs.items() if v is not None}


def friendly_error(exc: Exception, secret: str | None = None) -> str:
    if isinstance(exc, OctenAuthenticationError):
        text = "Octen API key was rejected. Check the key in the Octen plugin settings."
    elif isinstance(exc, OctenRateLimitError):
        wait = f" Try again in {int(exc.retry_after)} seconds." if exc.retry_after else " Try again shortly."
        text = "Too many requests to Octen." + wait
    elif isinstance(exc, OctenAPIError):
        code = exc.code if exc.code is not None else exc.status_code
        text = f"Octen API error {code}: {exc.message}" if code else f"Octen API error: {exc.message}"
    elif isinstance(exc, OctenTimeoutError):
        text = "The request to Octen timed out. You can retry."
    elif isinstance(exc, OctenConnectionError):
        text = "Octen could not reach api.octen.ai. Check the network and retry."
    elif isinstance(exc, OctenValidationError):
        text = f"Invalid request: {exc}"
    else:
        text = f"Octen request failed: {exc}"
    if secret:
        text = text.replace(secret, "***")
    return text


def _items(node: Any) -> Generator[dict, None, None]:
    if isinstance(node, dict):
        # Place, company and storyline cards are named rather than titled.
        if any(isinstance(node.get(k), str) for k in ("url", "title", "name")):
            yield node
            return
        for value in node.values():
            yield from _items(value)
    elif isinstance(node, list):
        for value in node:
            yield from _items(value)


def _snippet(item: dict, limit: int, keep_lines: bool = False) -> str:
    for key in _SNIPPET_KEYS:
        value = item.get(key)
        if isinstance(value, list):
            value = " ".join(str(v) for v in value if v)
        if isinstance(value, dict):
            value = value.get("text") or value.get("content")
        if isinstance(value, str) and value.strip():
            if keep_lines:
                return value.replace("\r\n", "\n").strip()[:limit]
            return " ".join(value.split())[:limit]
    return ""


def _token(value: Any) -> str:
    # Design tokens: colors are objects with a hex code, font families are lists.
    if isinstance(value, dict):
        return str(value.get("hex") or "")
    if isinstance(value, list):
        return " / ".join(str(v) for v in value if v)
    return str(value or "")


def _facts(item: dict) -> str:
    facts = []
    if item.get("rating") is not None:
        reviews = f" ({item['review_count']} reviews)" if item.get("review_count") is not None else ""
        facts.append(f"Rating {item['rating']}{reviews}")
    if isinstance(item.get("phone"), str):
        facts.append(f"Phone: {item['phone']}")
    if isinstance(item.get("opening_hours"), list) and item["opening_hours"]:
        facts.append("Hours: " + "; ".join(str(h) for h in item["opening_hours"]))
    design = item.get("design_facts") if isinstance(item.get("design_facts"), dict) else {}
    for label, key in (("Colors", "color"), ("Fonts", "fontFamily")):
        tokens = design.get(key) if isinstance(design.get(key), dict) else {}
        values = [f"{name} {_token(t.get('$value'))}" for name, t in tokens.items()
                  if isinstance(t, dict) and _token(t.get("$value"))]
        if values:
            facts.append(f"{label}: " + ", ".join(values[:6]))
    attributes = item.get("attributes") if isinstance(item.get("attributes"), dict) else {}
    identifiers = item.get("identifiers") if isinstance(item.get("identifiers"), dict) else {}
    for label, value in (("Industry", attributes.get("industry")), ("HQ", attributes.get("hq_location")),
                         ("Founded", attributes.get("founded_year")), ("Ticker", identifiers.get("stock_ticker"))):
        if value not in (None, ""):
            facts.append(f"{label}: {value}")
    people = [p for p in item.get("key_people") or [] if isinstance(p, dict) and p.get("name")][:5]
    if people:
        facts.append("Key people: " + ", ".join(f"{p['name']} ({p['title']})" if p.get("title") else p["name"]
                                                for p in people))
    return " · ".join(facts)


def _groups(data: Any) -> list[tuple[str | None, Any]]:
    # Broad Search returns one result list per generated sub-query; keep them apart for the model.
    groups = data.get("search_results") if isinstance(data, dict) else None
    if isinstance(groups, list) and groups and all(isinstance(g, dict) and "query" in g for g in groups):
        return [(str(g["query"]), g.get("results")) for g in groups]
    return [(None, data)]


def summarize(
    data: Any, limit: int = SUMMARY_LIMIT, snippet_limit: int = SNIPPET_LIMIT, keep_lines: bool = False
) -> str:
    blocks: list[str] = []
    n = 0
    body = data.get("data", data) if isinstance(data, dict) else data
    for heading, node in _groups(body):
        lines = [f"Sub-query: {heading}"] if heading is not None else []
        for item in _items(node):
            n += 1
            lines.append(_entry(n, item, snippet_limit, keep_lines))
        blocks.append("\n".join(lines))
    if not n:
        return "No results."
    text = "\n".join(blocks)
    if len(text) <= limit:
        return text
    room = limit - len(TRUNCATED_NOTE) - 1
    if len(blocks) > 1:
        # Give each sub-query an equal share so later ones are not cut away entirely.
        share = room // len(blocks) - 1
        return "\n".join(_fit(b, share) for b in blocks) + f"\n{TRUNCATED_NOTE}"
    return f"{text[:room]}\n{TRUNCATED_NOTE}"


def _fit(block: str, share: int) -> str:
    # A long sub-query heading may take at most a third of the share, so a result still fits.
    heading, _, rest = block.partition("\n")
    heading = heading[: max(share // 3, 1)]
    return f"{heading}\n{rest}"[:share]


def _entry(n: int, item: dict, snippet_limit: int, keep_lines: bool = False) -> str:
    link = next((item[k] for k in _LINK_KEYS if isinstance(item.get(k), str) and item[k]), None)
    entry = f"{n}. {item.get('name') or item.get('title') or link}"
    if link:
        entry += f"\n   {link}"
    snippet = _snippet(item, snippet_limit, keep_lines)
    if item.get("status") == "failed":
        snippet = f"Failed: {item.get('error_message') or 'unknown error'}"
    elif not snippet and item.get("highlights") == []:
        snippet = "No passage on this page matches the query."
    if snippet:
        entry += f"\n   {snippet}"
    facts = _facts(item)
    if facts:
        entry += f"\n   {facts}"
    return entry


def run(
    tool: Tool,
    call: Callable[[Octen], Any],
    timeout: float | None = None,
    limit: int = SUMMARY_LIMIT,
    snippet_limit: int = SNIPPET_LIMIT,
    keep_lines: bool = False,
) -> Generator[ToolInvokeMessage, None, None]:
    credentials = tool.runtime.credentials
    try:
        response = call(make_client(credentials, timeout=timeout))
    except OctenError as exc:
        raise OctenToolError(friendly_error(exc, secret=(credentials.get("octen_api_key") or "").strip())) from None
    data = response.to_dict() if hasattr(response, "to_dict") else response
    # A variable, not a JSON message: Dify would append JSON to an agent's observation.
    yield tool.create_variable_message("result", data)
    yield tool.create_text_message(summarize(data, limit, snippet_limit, keep_lines))


def require_text(value: Any, name: str) -> str:
    text = str(value or "").strip()
    if not text:
        raise OctenToolError(f"{name} is required.")
    return text


def parse_float(value: Any, name: str, lo: float, hi: float) -> float | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    message = f"{name} must be a number from {lo:g} to {hi:g}."
    if isinstance(value, bool):
        raise OctenToolError(message)
    try:
        number = float(str(value).strip())
    except ValueError:
        raise OctenToolError(message) from None
    if not lo <= number <= hi:
        raise OctenToolError(message)
    return number


def http_url(value: Any, name: str) -> str | None:
    text = str(value or "").strip()
    if not text:
        return None
    message = f"{name} must be an http or https URL."
    try:
        parsed = urlparse(text)
        parsed.port  # noqa: B018 - raises ValueError on a non-numeric or out-of-range port
    except ValueError:
        raise OctenToolError(message) from None
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise OctenToolError(message)
    return text


def limit_list(items: list[str] | None, name: str, most: int) -> list[str] | None:
    if items and len(items) > most:
        raise OctenToolError(f"{name} takes at most {most} items.")
    return items
