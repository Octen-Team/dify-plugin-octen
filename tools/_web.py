"""Form options shared by Web Search, Web Search Premier and Broad Search."""
from typing import Any

from octen.models import FullContentOptions

from tools._common import drop_unset, parse_choice, parse_int, parse_list

TIME_RANGES = ("day", "week", "month", "year")


def time_range(value: Any) -> str | None:
    # "any" is the form's way of saying no window.
    if str(value or "").strip() == "any":
        return None
    return parse_choice(value, "time_range", TIME_RANGES)


def full_content(value: Any) -> FullContentOptions | None:
    return FullContentOptions(enable=True) if value is True else None


def user_location(params: dict[str, Any]) -> dict[str, Any] | None:
    """The user's approximate location; values are trimmed, blank ones left out, and the API checks the rest."""
    values = {key: params.get(key) for key in ("city", "region", "country", "timezone")}
    fields = {key: str(value).strip() for key, value in values.items() if value is not None and str(value).strip()}
    return {"type": "approximate", **fields} if fields else None


def web_options(params: dict[str, Any]) -> dict[str, Any]:
    return drop_unset(
        count=parse_int(params.get("count"), "count", 1, 100),
        include_domains=parse_list(params.get("include_domains")),
        exclude_domains=parse_list(params.get("exclude_domains")),
        time_range=time_range(params.get("time_range")),
        language=parse_list(params.get("language")),
        full_content=full_content(params.get("full_content")),
        result_type=parse_choice(params.get("result_type"), "result_type", ("standard", "dynamic")),
        safesearch=parse_choice(params.get("safesearch"), "safesearch", ("strict", "off")),
        user_location=user_location(params),
    )


def news_options(params: dict[str, Any]) -> dict[str, Any]:
    """The options News and Business Search share; they take no result_type or safesearch."""
    return drop_unset(
        count=parse_int(params.get("count"), "count", 1, 100),
        include_domains=parse_list(params.get("include_domains")),
        exclude_domains=parse_list(params.get("exclude_domains")),
        time_range=time_range(params.get("time_range")),
        language=parse_list(params.get("language")),
        full_content=full_content(params.get("full_content")),
    )
