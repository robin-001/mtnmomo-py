import pytest
import respx
from httpx import Response

from mtnmomo.models import Party

BASE = "https://sandbox.example"
PAYLOAD = {"amount": "10", "currency": "EUR", "externalId": "external", "payee": Party("MSISDN", "46733123453")}


@respx.mock
@pytest.mark.parametrize(
    ("method", "args", "path", "response"),
    [
        ("get_account_balance", (), "/disbursement/v1_0/account/balance", {"availableBalance": "1", "currency": "EUR"}),
        ("get_account_balance", ("EUR",), "/disbursement/v1_0/account/balance/EUR", {"availableBalance": "1", "currency": "EUR"}),
        ("validate_account_holder_status", ("msisdn", "46733123453"), "/disbursement/v1_0/accountholder/msisdn/46733123453/active", {"result": True}),
        ("get_basic_user_info", ("MSISDN", "46733123453"), "/disbursement/v1_0/accountholder/MSISDN/46733123453/basicuserinfo", {"given_name": "Ada"}),
        ("get_transfer_status", ("ref",), "/disbursement/v1_0/transfer/ref", {"status": "PENDING"}),
        ("get_deposit_status", ("ref",), "/disbursement/v1_0/deposit/ref", {"status": "PENDING"}),
        ("get_refund_status", ("ref",), "/disbursement/v1_0/refund/ref", {"status": "PENDING"}),
    ],
)
def test_disbursement_read_operations(disbursement, method, args, path, response):
    route = respx.get(f"{BASE}{path}").mock(return_value=Response(200, json=response))
    assert getattr(disbursement, method)(*args, access_token="provided") is not None
    assert route.calls.last.request.headers["Authorization"] == "Bearer provided"


@respx.mock
@pytest.mark.parametrize(
    ("method", "kwargs", "path"),
    [
        ("transfer", {"reference_id": "ref"}, "/disbursement/v1_0/transfer"),
        ("deposit", {"reference_id": "ref", "version": "v1_0"}, "/disbursement/v1_0/deposit"),
        ("deposit", {"reference_id": "ref", "version": "v2_0"}, "/disbursement/v2_0/deposit"),
        ("refund", {"reference_id": "ref", "version": "v1_0"}, "/disbursement/v1_0/refund"),
        ("refund", {"reference_id": "ref", "version": "v2_0"}, "/disbursement/v2_0/refund"),
    ],
)
def test_disbursement_create_operations(disbursement, method, kwargs, path):
    route = respx.post(f"{BASE}{path}").mock(return_value=Response(202))
    assert getattr(disbursement, method)(PAYLOAD, access_token="provided", callback_url="https://callback.example", **kwargs) == "ref"
    assert route.calls.last.request.headers["X-Reference-Id"] == "ref"


@respx.mock
def test_disbursement_auth_and_consent_operations(disbursement):
    token = respx.post(f"{BASE}/disbursement/token/").mock(return_value=Response(200, json={"access_token": "token", "expires_in": 3600}))
    ciba = respx.post(f"{BASE}/disbursement/v1_0/bc-authorize").mock(return_value=Response(200, json={"auth_req_id": "id"}))
    oauth = respx.post(f"{BASE}/disbursement/oauth2/token/").mock(return_value=Response(200, json={"access_token": "oauth"}))
    userinfo = respx.get(f"{BASE}/disbursement/oauth2/v1_0/userinfo").mock(return_value=Response(200, json={"sub": "user"}))
    assert disbursement.create_access_token().access_token == "token"
    assert disbursement.authorize_ciba({"scope": "openid"})["auth_req_id"] == "id"
    assert disbursement.create_oauth2_token({"grant_type": "refresh_token", "refresh_token": "refresh"}).access_token == "oauth"
    assert disbursement.get_user_info_with_consent("oauth")["sub"] == "user"
    assert token.called and ciba.called and oauth.called and userinfo.called
