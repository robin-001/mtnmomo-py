from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ._transport import Transport
from .config import ProductCredentials
from .models import Balance, Token, TransactionResult


class DisbursementAPI:
    product = "disbursement"

    def __init__(self, transport: Transport, credentials: ProductCredentials, target_environment: str = "sandbox") -> None:
        self._transport = transport
        self._credentials = credentials
        self._target_environment = target_environment

    def create_access_token(self, force_refresh: bool = False) -> Token:
        return self._transport.access_token(self.product, self._credentials, force_refresh)

    def _auth(self, access_token: str | None) -> str:
        return f"Bearer {access_token or self.create_access_token().access_token}"

    def _request(self, method: str, path: str, *, access_token: str | None = None, callback_url: str | None = None, reference_id: str | None = None, json: Any = None, data: Mapping[str, Any] | None = None) -> Any:
        return self._transport.request(method, path, credentials=self._credentials, authorization=self._auth(access_token), target_environment=self._target_environment, callback_url=callback_url, reference_id=reference_id, json=json, data=data)

    def get_account_balance(self, currency: str | None = None, *, access_token: str | None = None) -> Balance:
        path = f"/disbursement/v1_0/account/balance/{currency}" if currency else "/disbursement/v1_0/account/balance"
        return Balance.from_dict(self._request("GET", path, access_token=access_token))

    def validate_account_holder_status(self, account_holder_id_type: str, account_holder_id: str, *, access_token: str | None = None) -> bool | None:
        result = self._request("GET", f"/disbursement/v1_0/accountholder/{account_holder_id_type}/{account_holder_id}/active", access_token=access_token)
        return result.get("result") if isinstance(result, Mapping) else None

    def get_basic_user_info(self, account_holder_id_type: str, account_holder_id: str, *, access_token: str | None = None) -> dict[str, Any]:
        return self._request("GET", f"/disbursement/v1_0/accountholder/{account_holder_id_type}/{account_holder_id}/basicuserinfo", access_token=access_token)

    def transfer(self, payload: Any, *, reference_id: str | None = None, callback_url: str | None = None, access_token: str | None = None) -> str:
        return self._create_async("/disbursement/v1_0/transfer", payload, reference_id, callback_url, access_token)

    def get_transfer_status(self, reference_id: str, *, access_token: str | None = None) -> TransactionResult:
        return TransactionResult.from_dict(self._request("GET", f"/disbursement/v1_0/transfer/{reference_id}", access_token=access_token))

    def deposit(self, payload: Any, *, version: str = "v1_0", reference_id: str | None = None, callback_url: str | None = None, access_token: str | None = None) -> str:
        return self._versioned_async("deposit", payload, version, reference_id, callback_url, access_token)

    def get_deposit_status(self, reference_id: str, *, access_token: str | None = None) -> TransactionResult:
        return TransactionResult.from_dict(self._request("GET", f"/disbursement/v1_0/deposit/{reference_id}", access_token=access_token))

    def refund(self, payload: Any, *, version: str = "v1_0", reference_id: str | None = None, callback_url: str | None = None, access_token: str | None = None) -> str:
        return self._versioned_async("refund", payload, version, reference_id, callback_url, access_token)

    def get_refund_status(self, reference_id: str, *, access_token: str | None = None) -> TransactionResult:
        return TransactionResult.from_dict(self._request("GET", f"/disbursement/v1_0/refund/{reference_id}", access_token=access_token))

    def authorize_ciba(self, payload: Mapping[str, Any], *, callback_url: str | None = None) -> dict[str, Any]:
        return self._transport.request("POST", "/disbursement/v1_0/bc-authorize", credentials=self._credentials, authorization=self._transport.basic_auth(self._credentials), target_environment=self._target_environment, callback_url=callback_url, data=payload)

    def create_oauth2_token(self, payload: Mapping[str, Any]) -> Token:
        result = self._transport.request("POST", "/disbursement/oauth2/token/", credentials=self._credentials, authorization=self._transport.basic_auth(self._credentials), target_environment=self._target_environment, data=payload)
        return Token.from_dict(result)

    def get_user_info_with_consent(self, oauth_token: str) -> dict[str, Any]:
        return self._transport.request("GET", "/disbursement/oauth2/v1_0/userinfo", credentials=self._credentials, authorization=f"Bearer {oauth_token}", target_environment=self._target_environment)

    def _versioned_async(self, operation: str, payload: Any, version: str, reference_id: str | None, callback_url: str | None, access_token: str | None) -> str:
        if version not in {"v1_0", "v2_0"}:
            raise ValueError("version must be 'v1_0' or 'v2_0'")
        return self._create_async(f"/disbursement/{version}/{operation}", payload, reference_id, callback_url, access_token)

    def _create_async(self, path: str, payload: Any, reference_id: str | None, callback_url: str | None, access_token: str | None) -> str:
        reference_id = self._transport.reference_id(reference_id)
        self._request("POST", path, access_token=access_token, callback_url=callback_url, reference_id=reference_id, json=payload)
        return reference_id
