import base64

import pytest
import respx
from httpx import Response

from mtnmomo.errors import MoMoAuthenticationError, MoMoConflictError, MoMoNotFoundError, MoMoRateLimitError, MoMoServerError, MoMoValidationError

BASE = "https://sandbox.example"


@respx.mock
def test_sandbox_provisioning_operations(sandbox):
    create_user = respx.post(f"{BASE}/v1_0/apiuser").mock(return_value=Response(201))
    create_key = respx.post(f"{BASE}/v1_0/apiuser/ref/apikey").mock(return_value=Response(201, json={"apiKey": "created-key"}))
    get_user = respx.get(f"{BASE}/v1_0/apiuser/ref").mock(return_value=Response(200, json={"providerCallbackHost": "callback.example"}))
    assert sandbox.create_api_user("callback.example", reference_id="ref") == "ref"
    assert sandbox.create_api_key("ref") == "created-key"
    assert sandbox.get_api_user("ref").provider_callback_host == "callback.example"
    assert create_user.calls.last.request.headers["X-Reference-Id"] == "ref"
    assert create_user.called and create_key.called and get_user.called


@pytest.mark.parametrize(
    ("status", "error"),
    [
        (400, MoMoValidationError),
        (401, MoMoAuthenticationError),
        (404, MoMoNotFoundError),
        (409, MoMoConflictError),
        (429, MoMoRateLimitError),
        (500, MoMoServerError),
    ],
)
@respx.mock
def test_http_errors_are_typed(transport, status, error):
    route = respx.get(f"{BASE}/error").mock(return_value=Response(status, json={"code": "ERROR", "message": "failure"}))
    with pytest.raises(error) as raised:
        transport.request("GET", "/error")
    assert "failure" in str(raised.value)
    assert route.called


def test_basic_authorization(credentials, transport):
    expected = base64.b64encode(b"api-user:api-key").decode()
    assert transport.basic_auth(credentials) == f"Basic {expected}"


@respx.mock
def test_access_token_is_cached(transport, credentials):
    route = respx.post(f"{BASE}/collection/token/").mock(return_value=Response(200, json={"access_token": "token", "expires_in": 3600}))
    assert transport.access_token("collection", credentials).access_token == "token"
    assert transport.access_token("collection", credentials).access_token == "token"
    assert route.call_count == 1
