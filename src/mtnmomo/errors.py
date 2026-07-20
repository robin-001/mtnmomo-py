from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class MoMoError(Exception):
    message: str
    status_code: int | None = None
    method: str | None = None
    path: str | None = None
    code: str | None = None
    payload: Any = None

    def __str__(self) -> str:
        details = [self.message]
        if self.status_code is not None:
            details.append(f"status={self.status_code}")
        if self.code:
            details.append(f"code={self.code}")
        if self.method and self.path:
            details.append(f"request={self.method} {self.path}")
        return " (" + ", ".join(details) + ")" if len(details) > 1 else details[0]


class MoMoAuthenticationError(MoMoError):
    pass


class MoMoValidationError(MoMoError):
    pass


class MoMoNotFoundError(MoMoError):
    pass


class MoMoConflictError(MoMoError):
    pass


class MoMoRateLimitError(MoMoError):
    pass


class MoMoServerError(MoMoError):
    pass


class MoMoTransportError(MoMoError):
    pass
