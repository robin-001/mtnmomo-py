from __future__ import annotations

from ._transport import Transport
from .config import ProductCredentials
from .models import ApiUser


class SandboxProvisioningAPI:
    def __init__(self, transport: Transport, subscription_key: str) -> None:
        self._transport = transport
        self._credentials = ProductCredentials(subscription_key, "", "")

    def create_api_user(self, provider_callback_host: str, *, reference_id: str | None = None) -> str:
        reference_id = self._transport.reference_id(reference_id)
        self._transport.request("POST", "/v1_0/apiuser", credentials=self._credentials, reference_id=reference_id, json={"providerCallbackHost": provider_callback_host})
        return reference_id

    def create_api_key(self, reference_id: str) -> str:
        result = self._transport.request("POST", f"/v1_0/apiuser/{reference_id}/apikey", credentials=self._credentials)
        return result["apiKey"]

    def get_api_user(self, reference_id: str) -> ApiUser | None:
        result = self._transport.request("GET", f"/v1_0/apiuser/{reference_id}", credentials=self._credentials)
        return ApiUser.from_dict(result) if result else None
