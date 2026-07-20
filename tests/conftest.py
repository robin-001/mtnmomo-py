import httpx
import pytest

from mtnmomo._transport import Transport
from mtnmomo.collection import CollectionAPI
from mtnmomo.config import ProductCredentials
from mtnmomo.disbursement import DisbursementAPI
from mtnmomo.sandbox import SandboxProvisioningAPI


@pytest.fixture
def credentials():
    return ProductCredentials("subscription-key", "api-user", "api-key")


@pytest.fixture
def http_client():
    client = httpx.Client()
    yield client
    client.close()


@pytest.fixture
def transport(http_client):
    return Transport("https://sandbox.example", client=http_client)


@pytest.fixture
def collection(transport, credentials):
    return CollectionAPI(transport, credentials)


@pytest.fixture
def disbursement(transport, credentials):
    return DisbursementAPI(transport, credentials)


@pytest.fixture
def sandbox(transport, credentials):
    return SandboxProvisioningAPI(transport, credentials.subscription_key)
