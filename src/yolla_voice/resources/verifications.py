from __future__ import annotations

from uuid import uuid4

from yolla_voice._http.client import AsyncHttpClient, HttpClient
from yolla_voice._http.types import RequestSpec
from yolla_voice._models.numbers import strip_plus
from yolla_voice.models import (
    CheckVerificationRequest,
    CreateVerificationRequest,
    GetVerificationMethodsResponse,
    ResendVerificationRequest,
    Verification,
    VerificationChecked,
    VerificationMethod,
    VerificationSent,
)

from ._common import parse_model, path_param


def _idempotency_key(value: str | None) -> str:
    key = str(uuid4()) if value is None else value
    if len(key) > 128:
        raise ValueError("idempotency_key must not exceed 128 characters")
    return key


def _create_spec(request: CreateVerificationRequest, idempotency_key: str | None) -> RequestSpec:
    return RequestSpec(
        method="POST",
        path="/v1/verifications",
        body=request.model_dump(mode="json", by_alias=True, exclude_unset=True),
        headers={"Idempotency-Key": _idempotency_key(idempotency_key)},
    )


def _methods_spec(phone: str) -> RequestSpec:
    return RequestSpec(
        method="GET", path="/v1/verifications/methods", query={"phone": strip_plus(phone)}
    )


def _get_spec(verification_id: str) -> RequestSpec:
    return RequestSpec(method="GET", path=f"/v1/verifications/{path_param(verification_id)}")


def _check_spec(verification_id: str, request: CheckVerificationRequest) -> RequestSpec:
    # Not retried: a repeat could use another of the 5 checks.
    return RequestSpec(
        method="POST",
        path=f"/v1/verifications/{path_param(verification_id)}/check",
        body=request.model_dump(mode="json", by_alias=True, exclude_unset=True),
        retryable=False,
    )


def _resend_spec(verification_id: str, request: ResendVerificationRequest | None) -> RequestSpec:
    body = (
        {}
        if request is None
        else request.model_dump(mode="json", by_alias=True, exclude_unset=True)
    )
    # Not retried: a repeat could charge twice.
    return RequestSpec(
        method="POST",
        path=f"/v1/verifications/{path_param(verification_id)}/resend",
        body=body,
        retryable=False,
    )


class Verifications:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list_methods(
        self,
        phone: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> list[VerificationMethod]:
        """Return the methods a code can be sent by, in the recommended order, with prices."""
        response = self._http.request(
            _methods_spec(phone), timeout=timeout, max_retries=max_retries
        )
        return parse_model(response, GetVerificationMethodsResponse).items

    def create(
        self,
        request: CreateVerificationRequest,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> VerificationSent:
        """Send a code. The price of the send is charged before the code goes out."""
        response = self._http.request(
            _create_spec(request, idempotency_key), timeout=timeout, max_retries=max_retries
        )
        return parse_model(response, VerificationSent)

    def get(
        self,
        verification_id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> Verification:
        response = self._http.request(
            _get_spec(verification_id), timeout=timeout, max_retries=max_retries
        )
        return parse_model(response, Verification)

    def check(
        self,
        verification_id: str,
        code: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> VerificationChecked:
        """Check the code. A wrong code raises ValidationError with code `invalid_code`."""
        response = self._http.request(
            _check_spec(verification_id, CheckVerificationRequest(code=code)),
            timeout=timeout,
            max_retries=max_retries,
        )
        return parse_model(response, VerificationChecked)

    def resend(
        self,
        verification_id: str,
        request: ResendVerificationRequest | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> VerificationSent:
        """Send a new code, by the method of the last send unless `request` names another."""
        response = self._http.request(
            _resend_spec(verification_id, request), timeout=timeout, max_retries=max_retries
        )
        return parse_model(response, VerificationSent)


class AsyncVerifications:
    def __init__(self, http: AsyncHttpClient) -> None:
        self._http = http

    async def list_methods(
        self,
        phone: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> list[VerificationMethod]:
        """Return the methods a code can be sent by, in the recommended order, with prices."""
        response = await self._http.request(
            _methods_spec(phone), timeout=timeout, max_retries=max_retries
        )
        return parse_model(response, GetVerificationMethodsResponse).items

    async def create(
        self,
        request: CreateVerificationRequest,
        *,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> VerificationSent:
        """Send a code. The price of the send is charged before the code goes out."""
        response = await self._http.request(
            _create_spec(request, idempotency_key), timeout=timeout, max_retries=max_retries
        )
        return parse_model(response, VerificationSent)

    async def get(
        self,
        verification_id: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> Verification:
        response = await self._http.request(
            _get_spec(verification_id), timeout=timeout, max_retries=max_retries
        )
        return parse_model(response, Verification)

    async def check(
        self,
        verification_id: str,
        code: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> VerificationChecked:
        """Check the code. A wrong code raises ValidationError with code `invalid_code`."""
        response = await self._http.request(
            _check_spec(verification_id, CheckVerificationRequest(code=code)),
            timeout=timeout,
            max_retries=max_retries,
        )
        return parse_model(response, VerificationChecked)

    async def resend(
        self,
        verification_id: str,
        request: ResendVerificationRequest | None = None,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> VerificationSent:
        """Send a new code, by the method of the last send unless `request` names another."""
        response = await self._http.request(
            _resend_spec(verification_id, request), timeout=timeout, max_retries=max_retries
        )
        return parse_model(response, VerificationSent)


__all__ = ["AsyncVerifications", "Verifications"]
