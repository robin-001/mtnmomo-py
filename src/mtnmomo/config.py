from __future__ import annotations

import os
from dataclasses import dataclass


SANDBOX_BASE_URL = "https://sandbox.momodeveloper.mtn.com"


@dataclass(frozen=True)
class ProductCredentials:
    subscription_key: str
    api_user: str
    api_key: str


@dataclass(frozen=True)
class MoMoConfig:
    collection: ProductCredentials | None = None
    disbursement: ProductCredentials | None = None
    target_environment: str = "sandbox"
    base_url: str = SANDBOX_BASE_URL
    timeout: float = 30.0

    @classmethod
    def from_env(cls) -> "MoMoConfig":
        def credentials(product: str) -> ProductCredentials | None:
            prefix = f"MTN_MOMO_{product}_"
            values = {
                "subscription_key": os.getenv(f"{prefix}SUBSCRIPTION_KEY"),
                "api_user": os.getenv(f"{prefix}API_USER"),
                "api_key": os.getenv(f"{prefix}API_KEY"),
            }
            if not any(values.values()):
                return None
            if not all(values.values()):
                missing = ", ".join(name for name, value in values.items() if not value)
                raise ValueError(f"Incomplete {product.lower()} credentials; missing {missing}")
            return ProductCredentials(**values)

        return cls(
            collection=credentials("COLLECTION"),
            disbursement=credentials("DISBURSEMENT"),
            target_environment=os.getenv("MTN_MOMO_TARGET_ENVIRONMENT", "sandbox"),
            base_url=os.getenv("MTN_MOMO_BASE_URL", SANDBOX_BASE_URL).rstrip("/"),
            timeout=float(os.getenv("MTN_MOMO_TIMEOUT", "30")),
        )
