from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ._transport import Transport
from .config import ProductCredentials
from .models import ApiUser, Balance, Token, TransactionResult


class CollectionAPI:
    product = "collection"

    def __init__(self, transport: Transport, credentials: ProductCredentials, target_environment: str = "sandbox") -> None:
        self._transport = transport
        self._credentials = credentials
        self._target_environment = target_environment

    def create_access_token(self, force_refresh: bool = False) -> Token:
        return self._transport.access_token(self.product, self._credentials, force_refresh)

    def _auth(self, access_token: str | None) -> str:
        return f"Bearer {access_token or self.create_access_token().access_token}"

    def _request(self, method: str, path: str, *, access_token: str | None = None, callback_url: str | None = None, reference_id: str | None = None, json: Any = None, data: Mapping[str, Any] | None = None, extra_headers: Mapping[str, str] | None = None) -> Any:
        return self._transport.request(method, path, credentials=self._credentials, authorization=self._auth(access_token), target_environment=self._target_environment, callback_url=callback_url, reference_id=reference_id, json=json, data=data, extra_headers=extra_headers)

    def get_account_balance(self, currency: str | None = None, *, access_token: str | None = None) -> Balance:
        path = f"/collection/v1_0/account/balance/{currency}" if currency else "/collection/v1_0/account/balance"
        return Balance.from_dict(self._request("GET", path, access_token=access_token))

    def validate_account_holder_status(self, account_holder_id_type: str, account_holder_id: str, *, access_token: str | None = None) -> bool | None:
        result = self._request("GET", f"/collection/v1_0/accountholder/{account_holder_id_type}/{account_holder_id}/active", access_token=access_token)
        return result.get("result") if isinstance(result, Mapping) else None

    def get_basic_user_info(self, account_holder_id_type: str, account_holder_id: str, *, access_token: str | None = None) -> dict[str, Any]:
        return self._request("GET", f"/collection/v1_0/accountholder/{account_holder_id_type}/{account_holder_id}/basicuserinfo", access_token=access_token)

    def request_to_pay(self, payload: Any, *, reference_id: str | None = None, callback_url: str | None = None, access_token: str | None = None) -> str:
        reference_id = self._transport.reference_id(reference_id)
        self._request("POST", "/collection/v1_0/requesttopay", access_token=access_token, callback_url=callback_url, reference_id=reference_id, json=payload)
        return reference_id

    def get_request_to_pay_status(self, reference_id: str, *, access_token: str | None = None) -> TransactionResult:
        return TransactionResult.from_dict(self._request("GET", f"/collection/v1_0/requesttopay/{reference_id}", access_token=access_token))

    def send_request_to_pay_delivery_notification(self, reference_id: str, notification_message: str, *, language: str | None = None, access_token: str | None = None) -> None:
        path = f"/collection/v1_0/requesttopay/{reference_id}/deliverynotification"
        headers = {"notificationMessage": notification_message}
        if language:
            headers["Language"] = language
        self._request("POST", path, access_token=access_token, json={"notificationMessage": notification_message}, extra_headers=headers)

    def request_to_withdraw(self, payload: Any, *, version: str = "v1_0", reference_id: str | None = None, callback_url: str | None = None, access_token: str | None = None) -> str:
        if version not in {"v1_0", "v2_0"}:
            raise ValueError("version must be 'v1_0' or 'v2_0'")
        reference_id = self._transport.reference_id(reference_id)
        self._request("POST", f"/collection/{version}/requesttowithdraw", access_token=access_token, callback_url=callback_url, reference_id=reference_id, json=payload)
        return reference_id

    def get_request_to_withdraw_status(self, reference_id: str, *, access_token: str | None = None) -> TransactionResult:
        return TransactionResult.from_dict(self._request("GET", f"/collection/v1_0/requesttowithdraw/{reference_id}", access_token=access_token))

    def authorize_ciba(self, payload: Mapping[str, Any], *, callback_url: str | None = None) -> dict[str, Any]:
        return self._transport.request("POST", "/collection/v1_0/bc-authorize", credentials=self._credentials, authorization=self._transport.basic_auth(self._credentials), target_environment=self._target_environment, callback_url=callback_url, data=payload)

    def create_oauth2_token(self, payload: Mapping[str, Any]) -> Token:
        result = self._transport.request("POST", "/collection/oauth2/token/", credentials=self._credentials, authorization=self._transport.basic_auth(self._credentials), target_environment=self._target_environment, data=payload)
        return Token.from_dict(result)

    def get_user_info_with_consent(self, oauth_token: str) -> dict[str, Any]:
        return self._transport.request("GET", "/collection/oauth2/v1_0/userinfo", credentials=self._credentials, authorization=f"Bearer {oauth_token}", target_environment=self._target_environment)

    def create_invoice(self, payload: Any, *, reference_id: str | None = None, callback_url: str | None = None, access_token: str | None = None) -> str:
        return self._create_async("/collection/v2_0/invoice", payload, reference_id, callback_url, access_token)

    def get_invoice_status(self, reference_id: str, *, access_token: str | None = None) -> dict[str, Any]:
        return self._request("GET", f"/collection/v2_0/invoice/{reference_id}", access_token=access_token)

    def cancel_invoice(self, reference_id: str, payload: Mapping[str, Any], *, cancellation_reference_id: str | None = None, callback_url: str | None = None, access_token: str | None = None) -> str:
        cancellation_reference_id = self._transport.reference_id(cancellation_reference_id)
        self._request("DELETE", f"/collection/v2_0/invoice/{reference_id}", access_token=access_token, callback_url=callback_url, reference_id=cancellation_reference_id, json=payload)
        return cancellation_reference_id

    def create_preapproval(self, payload: Any, *, reference_id: str | None = None, callback_url: str | None = None, access_token: str | None = None) -> str:
        return self._create_async("/collection/v2_0/preapproval", payload, reference_id, callback_url, access_token)

    def get_preapproval_status(self, reference_id: str, *, access_token: str | None = None) -> dict[str, Any]:
        return self._request("GET", f"/collection/v2_0/preapproval/{reference_id}", access_token=access_token)

    def get_approved_preapprovals(self, account_holder_id_type: str, account_holder_id: str, *, access_token: str | None = None) -> list[dict[str, Any]]:
        return self._request("GET", f"/collection/v1_0/preapprovals/{account_holder_id_type}/{account_holder_id}", access_token=access_token)

    def cancel_preapproval(self, preapproval_id: str, *, access_token: str | None = None) -> None:
        self._request("DELETE", f"/collection/v1_0/preapproval/{preapproval_id}", access_token=access_token)

    def create_payment(self, payload: Any, *, reference_id: str | None = None, callback_url: str | None = None, access_token: str | None = None) -> str:
        return self._create_async("/collection/v2_0/payment", payload, reference_id, callback_url, access_token)

    def get_payment_status(self, reference_id: str, *, access_token: str | None = None) -> dict[str, Any]:
        return self._request("GET", f"/collection/v2_0/payment/{reference_id}", access_token=access_token)

    def _create_async(self, path: str, payload: Any, reference_id: str | None, callback_url: str | None, access_token: str | None) -> str:
        reference_id = self._transport.reference_id(reference_id)
        self._request("POST", path, access_token=access_token, callback_url=callback_url, reference_id=reference_id, json=payload)
        return reference_id
