from __future__ import annotations

from dataclasses import asdict, dataclass, is_dataclass
from typing import Any, Mapping


@dataclass(frozen=True)
class Party:
    party_id_type: str
    party_id: str

    def to_dict(self) -> dict[str, str]:
        return {"partyIdType": self.party_id_type, "partyId": self.party_id}


@dataclass(frozen=True)
class Balance:
    available_balance: str | None = None
    currency: str | None = None

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "Balance":
        return cls(value.get("availableBalance"), value.get("currency"))


@dataclass(frozen=True)
class ErrorReason:
    code: str | None = None
    message: str | None = None

    @classmethod
    def from_dict(cls, value: Mapping[str, Any] | None) -> "ErrorReason | None":
        return cls(value.get("code"), value.get("message")) if value else None


@dataclass(frozen=True)
class Token:
    access_token: str
    token_type: str = "Bearer"
    expires_in: int | float | None = None
    scope: str | None = None
    refresh_token: str | None = None
    refresh_token_expires_in: int | None = None

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "Token":
        return cls(value["access_token"], value.get("token_type", "Bearer"), value.get("expires_in"), value.get("scope"), value.get("refresh_token"), value.get("refresh_token_expired_in"))


@dataclass(frozen=True)
class TransactionResult:
    amount: str | None = None
    currency: str | None = None
    financial_transaction_id: str | None = None
    external_id: str | None = None
    payer: Party | None = None
    payee: Party | None = None
    payer_message: str | None = None
    payee_note: str | None = None
    status: str | None = None
    reason: ErrorReason | None = None

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "TransactionResult":
        payer = value.get("payer")
        payee = value.get("payee")
        return cls(value.get("amount"), value.get("currency"), value.get("financialTransactionId"), value.get("externalId"), Party(payer["partyIdType"], payer["partyId"]) if payer else None, Party(payee["partyIdType"], payee["partyId"]) if payee else None, value.get("payerMessage"), value.get("payeeNote"), value.get("status"), ErrorReason.from_dict(value.get("reason")))


@dataclass(frozen=True)
class ApiUser:
    provider_callback_host: str | None = None
    payment_server_url: Any = None
    target_environment: Any = None

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "ApiUser":
        return cls(value.get("providerCallbackHost"), value.get("paymentServerUrl"), value.get("targetEnvironment"))


def to_wire(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, Party):
        return value.to_dict()
    if is_dataclass(value):
        return {key: to_wire(item) for key, item in asdict(value).items() if item is not None}
    if isinstance(value, Mapping):
        return {key: to_wire(item) for key, item in value.items() if item is not None}
    if isinstance(value, (list, tuple)):
        return [to_wire(item) for item in value]
    return value
