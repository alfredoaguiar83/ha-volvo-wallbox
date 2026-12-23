
"""Application credentials platform for the Volvo Wallbox integration."""

from __future__ import annotations

import aiohttp

from homeassistant.components.application_credentials import ClientCredential
from homeassistant.core import HomeAssistant
from homeassistant.helpers import aiohttp_client
from homeassistant.helpers.config_entry_oauth2_flow import (
    LocalOAuth2ImplementationWithPkce,
)

from .const import AUTHORIZE_URL, SCOPES, TOKEN_URL


async def async_get_auth_implementation(
    hass: HomeAssistant, auth_domain: str, credential: ClientCredential
) -> VolvoWallboxOAuth2Implementation:
    """Return auth implementation."""
    return VolvoWallboxOAuth2Implementation(
        hass,
        auth_domain,
        credential.client_id,
        AUTHORIZE_URL,
        TOKEN_URL,
        credential.client_secret,
    )


class VolvoWallboxOAuth2Implementation(LocalOAuth2ImplementationWithPkce):
    """Volvo ID OAuth2 implementation with PKCE and HTTP Basic authentication."""

    @property
    def extra_authorize_data(self) -> dict:
        """Extra data appended to the authorize url."""
        return super().extra_authorize_data | {"scope": " ".join(SCOPES)}

    async def _token_request(self, data: dict) -> dict:
        """Exchange authorization code using client_secret_basic."""
        session = aiohttp_client.async_get_clientsession(self.hass)

        # Volvo's new authentication server rejects credentials duplicated
        # in both the HTTP Basic header and the POST body.
        body = {
            key: value
            for key, value in data.items()
            if key not in ("client_id", "client_secret")
        }

        auth = aiohttp.BasicAuth(self.client_id, self.client_secret)

        async with session.post(
            self.token_url,
            data=body,
            auth=auth,
        ) as response:
            response.raise_for_status()
            return await response.json()
