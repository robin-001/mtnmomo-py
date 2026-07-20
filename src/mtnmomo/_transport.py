from __future__ import annotations

import base64
import time
from collections.abc import Mapping
from typing import Any
from uuid import uuid4

import httpx

from .config import ProductCredentials
from .errors import (
    MoMoAuthenticationError,
    MoMoConflictError,
    MoMoError,
    MoMoNotFoundError,
    MoMoRateLimitError,
    MoMoServerError,
    MoMoTransportError,
    MoMoValidationError,
)
from .models import ErrorReason, Token, to_wire


class Transport:
    def __init__(self, base_url: str, timeout: float = 30.0, client: httpx.Client | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.client = client or httpx.Client(timeout=timeout)
        self._owns_client = client is None
        self._tokens: dict[str, tuple[Token, float]] = {}

    def close(self) -> None:
        if self._owns_client:
            self.client.close()

    def __enter__(self) -> "Transport":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    @staticmethod
    def reference_id(reference_id: str | None) -> str:
        return reference_id or str(uuid4())

    @staticmethod
    def basic_auth(credentials: ProductCredentials) -> str:
        raw = f"{credentials.api_user}:{credentials.api_key}".encode()
        return f"Basic {base64.b64encode(raw).decode()}"

    def access_token(self, product: str, credentials: ProductCredentials, force_refresh: bool = False) -> Token:
        cached = self._tokens.get(product)
        if cached and not force_refresh and cached[1] > time.monotonic():
            return cached[0]
        response = self.request(
            "POST",
            f"/{product}/token/",
            credentials=credentials,
            authorization=self.basic_auth(credentials),
        )
        token = Token.from_dict(response)
        expires_in = float(token.expires_in or 0)
        self._tokens[product] = (token, time.monotonic() + max(0, expires_in - 30))
        return token

    def request(
        self,
        method: str,
        path: str,
        *,
        credentials: ProductCredentials | None = None,
        authorization: str | None = None,
        target_environment: str | None = None,
        callback_url: str | None = None,
        reference_id: str | None = None,
        json: Any = None,
        data: Mapping[str, Any] | None = None,
        extra_headers: Mapping[str, str] | None = None,
    ) -> Any:
        headers: dict[str, str] = {"Accept": "application/json"}
        if credentials:
            headers["Ocp-Apim-Subscription-Key"] = credentials.subscription_key
        if authorization:
            headers["Authorization"] = authorization
        if target_environment:
            headers["X-Target-Environment"] = target_environment
        if callback_url:
            headers["X-Callback-Url"] = callback_url
        if reference_id:
            headers["X-Reference-Id"] = reference_id
        if extra_headers:
            headers.update(extra_headers)
        try:
            response = self.client.request(
                method,
                f"{self.base_url}{path}",
                headers=headers,
                json=to_wire(json) if json is not None else None,
                data=data,
            )
        except httpx.HTTPError as exc:
            raise MoMoTransportError("MTN MoMo request failed", method=method, path=path) from exc
        if response.is_error:
            self._raise_error(response, method, path)
        if not response.content:
            return None
        try:
            return response.json()
        except ValueError:
            return response.text

    @staticmethod
    def _raise_error(response: httpx.Response, method: str, path: str) -> None:
        try:
            payload: Any = response.json()
        except ValueError:
            payload = response.text
        reason = ErrorReason.from_dict(payload) if isinstance(payload, Mapping) else None
        message = (reason.message if reason and reason.message else "MTN MoMo API request failed")
        error_type: type[MoMoError]
        match response.status_code:
            case 400:
                error_type = MoMoValidationError
            case 401 | 403:
                error_type = MoMoAuthenticationError
            case 404:
                error_type = MoMoNotFoundError
            case 409:
                error_type = MoMoConflictError
            case 429:
                error_type = MoMoRateLimitError
            case _ if response.status_code >= 500:
                error_type = MoMoServerError
            case _:
                error_type = MoMoError
        raise error_type(message, response.status_code, method, path, reason.code if reason else None, payload)
