import pytest
from dify_plugin.errors.tool import ToolProviderCredentialValidationError
from octen import OctenAuthenticationError, OctenConnectionError

from provider.octen import OctenProvider
from tools._common import make_client

KEY = "sk-secret-123"


def test_valid_key_lists_one_monitor(fake_octen):
    OctenProvider()._validate_credentials({"octen_api_key": KEY})
    assert fake_octen.calls == [("monitors.list", {"limit": 1})]


def test_missing_key_is_refused_without_request(fake_octen):
    with pytest.raises(ToolProviderCredentialValidationError, match="API key"):
        OctenProvider()._validate_credentials({"octen_api_key": "  "})
    assert fake_octen.calls == []


def test_rejected_key_says_invalid(fake_octen):
    fake_octen.error = OctenAuthenticationError(f"bad key {KEY}")
    with pytest.raises(ToolProviderCredentialValidationError) as e:
        OctenProvider()._validate_credentials({"octen_api_key": KEY})
    assert "not valid" in str(e.value)
    assert KEY not in str(e.value)


def test_network_error_does_not_say_invalid(fake_octen):
    fake_octen.error = OctenConnectionError(f"reset while sending {KEY}")
    with pytest.raises(ToolProviderCredentialValidationError) as e:
        OctenProvider()._validate_credentials({"octen_api_key": KEY})
    assert "not valid" not in str(e.value)
    assert "try again" in str(e.value)
    assert KEY not in str(e.value)


def test_client_disables_retry_after_send(fake_octen):
    make_client({"octen_api_key": KEY})
    assert fake_octen.inits[-1]["retry_after_send"] is False
    assert fake_octen.inits[-1]["api_key"] == KEY


def test_client_passes_timeout_when_given(fake_octen):
    make_client({"octen_api_key": KEY}, timeout=120)
    assert fake_octen.inits[-1]["timeout"] == 120


def test_client_never_retries(fake_octen):
    # The SDK retries 408/429/5xx even with retry_after_send=False; a 502/504 may follow a billed call.
    make_client({"octen_api_key": KEY})
    assert fake_octen.inits[-1]["max_retries"] == 0


def test_client_trims_the_key_like_validation_does(fake_octen):
    make_client({"octen_api_key": f"  {KEY}\n"})
    assert fake_octen.inits[-1]["api_key"] == KEY
