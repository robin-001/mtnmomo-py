import json

import pytest
import respx
from httpx import Response

from mtnmomo.models import Party

BASE = "https://sandbox.example"
TOKEN = {"access_token": "token", "expires_in": 3600}
PAYLOAD = {"amount": "10", "currency": "EUR", "externalId": "external", "payer": Party("MSISDN", "46733123453")}


@respx.mock
def test_access_token_and_balance(collection):
    token_route = respx.post(f"{BASE}/collection/token/").mock(return_value=Response(200, json=TOKEN))
    balance_route = respx.get(f"{BASE}/collection/v1_0/account/balance").mock(return_value=Response(200, json={"availableBalance": "5", "currency": "EUR"}))
    balance = collection.get_account_balance()
    assert balance.available_balance == "5"
    assert token_route.called and balance_route.called
    assert balance_route.calls.last.request.headers["Authorization"] == "Bearer token"


@respx.mock
@pytest.mark.parametrize(
    ("method", "args", "path", "response"),
    [
        ("get_account_balance", ("EUR",), "/collection/v1_0/account/balance/EUR", {"availableBalance": "1", "currency": "EUR"}),
        ("validate_account_holder_status", ("msisdn", "46733123453"), "/collection/v1_0/accountholder/msisdn/46733123453/active", {"result": True}),
        ("get_basic_user_info", ("MSISDN", "46733123453"), "/collection/v1_0/accountholder/MSISDN/46733123453/basicuserinfo", {"given_name": "Ada"}),
        ("get_request_to_pay_status", ("ref",), "/collection/v1_0/requesttopay/ref", {"status": "PENDING"}),
        ("get_request_to_withdraw_status", ("ref",), "/collection/v1_0/requesttowithdraw/ref", {"status": "PENDING"}),
        ("get_invoice_status", ("ref",), "/collection/v2_0/invoice/ref", {"status": "CREATED"}),
        ("get_preapproval_status", ("ref",), "/collection/v2_0/preapproval/ref", {"status": "PENDING"}),
        ("get_approved_preapprovals", ("msisdn", "46733123453"), "/collection/v1_0/preapprovals/msisdn/46733123453", []),
        ("get_payment_status", ("ref",), "/collection/v2_0/payment/ref", {"status": "PENDING"}),
    ],
)
def test_collection_read_operations(collection, method, args, path, response):
    route = respx.get(f"{BASE}{path}").mock(return_value=Response(200, json=response))
    result = getattr(collection, method)(*args, access_token="provided")
    assert route.called
    assert route.calls.last.request.headers["Authorization"] == "Bearer provided"
    assert result is not None


@respx.mock
@pytest.mark.parametrize(
    ("method", "kwargs", "path"),
    [
        ("request_to_pay", {"reference_id": "ref"}, "/collection/v1_0/requesttopay"),
        ("request_to_withdraw", {"reference_id": "ref", "version": "v1_0"}, "/collection/v1_0/requesttowithdraw"),
        ("request_to_withdraw", {"reference_id": "ref", "version": "v2_0"}, "/collection/v2_0/requesttowithdraw"),
        ("create_invoice", {"reference_id": "ref"}, "/collection/v2_0/invoice"),
        ("create_preapproval", {"reference_id": "ref"}, "/collection/v2_0/preapproval"),
        ("create_payment", {"reference_id": "ref"}, "/collection/v2_0/payment"),
    ],
)
def test_collection_create_operations(collection, method, kwargs, path):
    route = respx.post(f"{BASE}{path}").mock(return_value=Response(202))
    result = getattr(collection, method)(PAYLOAD, access_token="provided", callback_url="https://callback.example", **kwargs)
    assert result == "ref"
    request = route.calls.last.request
    assert request.headers["X-Reference-Id"] == "ref"
    assert request.headers["X-Callback-Url"] == "https://callback.example"
    assert json.loads(request.content)["payer"]["partyId"] == "46733123453"


@respx.mock
def test_collection_delivery_and_cancellation_operations(collection):
    notification = respx.post(f"{BASE}/collection/v1_0/requesttopay/ref/deliverynotification").mock(return_value=Response(200))
    cancellation = respx.delete(f"{BASE}/collection/v2_0/invoice/ref").mock(return_value=Response(200))
    preapproval = respx.delete(f"{BASE}/collection/v1_0/preapproval/preapproval").mock(return_value=Response(200))
    collection.send_request_to_pay_delivery_notification("ref", "Message", language="en", access_token="provided")
    assert notification.calls.last.request.headers["notificationMessage"] == "Message"
    assert notification.calls.last.request.headers["Language"] == "en"
    assert collection.cancel_invoice("ref", {"externalId": "external"}, cancellation_reference_id="cancel", access_token="provided") == "cancel"
    collection.cancel_preapproval("preapproval", access_token="provided")
    assert cancellation.called and preapproval.called


@respx.mock
def test_collection_ciba_oauth_and_userinfo(collection):
    ciba = respx.post(f"{BASE}/collection/v1_0/bc-authorize").mock(return_value=Response(200, json={"auth_req_id": "id"}))
    oauth = respx.post(f"{BASE}/collection/oauth2/token/").mock(return_value=Response(200, json=TOKEN))
    userinfo = respx.get(f"{BASE}/collection/oauth2/v1_0/userinfo").mock(return_value=Response(200, json={"sub": "user"}))
    assert collection.authorize_ciba({"scope": "openid"})["auth_req_id"] == "id"
    assert collection.create_oauth2_token({"grant_type": "refresh_token", "refresh_token": "refresh"}).access_token == "token"
    assert collection.get_user_info_with_consent("oauth")["sub"] == "user"
    assert ciba.called and oauth.called and userinfo.called
