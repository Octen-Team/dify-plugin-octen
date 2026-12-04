from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError
from octen import OctenAuthenticationError, OctenError

from tools._common import make_client


class OctenProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        api_key = (credentials.get("api_key") or "").strip()
        if not api_key:
            raise ToolProviderCredentialValidationError("Enter your Octen API key.")
        try:
            # Listing monitors is free, so checking the key costs nothing.
            make_client({"api_key": api_key}).monitors.list(limit=1)
        except OctenAuthenticationError:
            raise ToolProviderCredentialValidationError(
                "This Octen API key is not valid. Check it at https://octen.ai/platform/api-keys."
            ) from None
        except OctenError:
            raise ToolProviderCredentialValidationError(
                "Could not reach the Octen API to check the key. Please try again."
            ) from None
