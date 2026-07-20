from __future__ import annotations

from ._transport import Transport
from .collection import CollectionAPI
from .config import MoMoConfig
from .disbursement import DisbursementAPI
from .sandbox import SandboxProvisioningAPI


class MoMoClient:
    def __init__(self, config: MoMoConfig, transport: Transport | None = None) -> None:
        self.config = config
        self._transport = transport or Transport(config.base_url, config.timeout)
        self.collection = CollectionAPI(self._transport, config.collection, config.target_environment) if config.collection else None
        self.disbursement = DisbursementAPI(self._transport, config.disbursement, config.target_environment) if config.disbursement else None
        subscription_key = (config.collection or config.disbursement).subscription_key if config.collection or config.disbursement else None
        self.sandbox = SandboxProvisioningAPI(self._transport, subscription_key) if subscription_key else None

    @classmethod
    def from_env(cls) -> "MoMoClient":
        return cls(MoMoConfig.from_env())

    def close(self) -> None:
        self._transport.close()

    def __enter__(self) -> "MoMoClient":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
