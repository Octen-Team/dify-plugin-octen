"""Shared helpers for the Octen tools: client, parameter parsing, errors, summaries."""
from octen import Octen


def make_client(credentials: dict, timeout: float | None = None) -> Octen:
    # A request that may have reached the API is never sent again: each call is billed.
    kwargs = {"api_key": credentials.get("api_key", ""), "retry_after_send": False}
    if timeout is not None:
        kwargs["timeout"] = timeout
    return Octen(**kwargs)
