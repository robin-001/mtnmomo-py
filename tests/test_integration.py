import os

import pytest

from mtnmomo import MoMoClient, MoMoConfig, ProductCredentials


@pytest.mark.integration
def test_collection_access_token_against_sandbox():
    if os.getenv("MTN_MOMO_RUN_INTEGRATION") != "1":
        pytest.skip("set MTN_MOMO_RUN_INTEGRATION=1 to run sandbox integration tests")
    config = MoMoConfig.from_env()
    if not config.collection:
        pytest.skip("Collection environment credentials are not configured")
    with MoMoClient(config) as client:
        assert client.collection is not None
        assert client.collection.create_access_token().access_token


@pytest.mark.integration
def test_disbursement_access_token_against_sandbox():
    if os.getenv("MTN_MOMO_RUN_INTEGRATION") != "1":
        pytest.skip("set MTN_MOMO_RUN_INTEGRATION=1 to run sandbox integration tests")
    config = MoMoConfig.from_env()
    if not config.disbursement:
        pytest.skip("Disbursement environment credentials are not configured")
    with MoMoClient(config) as client:
        assert client.disbursement is not None
        assert client.disbursement.create_access_token().access_token
