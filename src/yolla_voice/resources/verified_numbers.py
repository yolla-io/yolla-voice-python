from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from typing import Any

from yolla_voice._http.client import AsyncHttpClient, HttpClient
from yolla_voice._http.types import RequestSpec
from yolla_voice._models.numbers import strip_plus
from yolla_voice.models import ListVerifiedNumbersResponse, VerifiedNumber
from yolla_voice.pagination import (
    AsyncVerifiedNumberPage,
    VerifiedNumberPage,
    aiter_verified_numbers,
    iter_verified_numbers,
)

from ._common import number_param, parse_model


def _list_spec(
    phone: str | None, external_user_id: str | None, limit: int | None, cursor: str | None
) -> RequestSpec:
    values: dict[str, Any] = {
        "phone": strip_plus(phone),
        "externalUserId": external_user_id,
        "limit": limit,
        "cursor": cursor,
    }
    query = {key: value for key, value in values.items() if value is not None}
    return RequestSpec(method="GET", path="/v1/verified-numbers", query=query)


def _delete_spec(phone: str) -> RequestSpec:
    return RequestSpec(
        method="DELETE", path=f"/v1/verified-numbers/{number_param(phone)}", retryable=False
    )


class VerifiedNumbers:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def list(
        self,
        *,
        phone: str | None = None,
        external_user_id: str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> VerifiedNumberPage:
        """Return one page of verified numbers, the last verified first."""
        response = self._http.request(
            _list_spec(phone, external_user_id, limit, cursor),
            timeout=timeout,
            max_retries=max_retries,
        )
        data = parse_model(response, ListVerifiedNumbersResponse)

        def fetch_page(next_cursor: str) -> VerifiedNumberPage:
            return self.list(
                phone=phone,
                external_user_id=external_user_id,
                limit=limit,
                cursor=next_cursor,
                timeout=timeout,
                max_retries=max_retries,
            )

        return VerifiedNumberPage(data.items, data.next_cursor, fetch_page)

    def iter_all(
        self,
        *,
        phone: str | None = None,
        external_user_id: str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> Iterator[VerifiedNumber]:
        first_page = self.list(
            phone=phone,
            external_user_id=external_user_id,
            limit=limit,
            cursor=cursor,
            timeout=timeout,
            max_retries=max_retries,
        )
        yield from iter_verified_numbers(first_page)

    def delete(
        self,
        phone: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> None:
        """Remove the number from your verified numbers. The verifications of the number stay."""
        self._http.request(_delete_spec(phone), timeout=timeout, max_retries=max_retries)


class AsyncVerifiedNumbers:
    def __init__(self, http: AsyncHttpClient) -> None:
        self._http = http

    async def list(
        self,
        *,
        phone: str | None = None,
        external_user_id: str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> AsyncVerifiedNumberPage:
        """Return one page of verified numbers, the last verified first."""
        response = await self._http.request(
            _list_spec(phone, external_user_id, limit, cursor),
            timeout=timeout,
            max_retries=max_retries,
        )
        data = parse_model(response, ListVerifiedNumbersResponse)

        async def fetch_page(next_cursor: str) -> AsyncVerifiedNumberPage:
            return await self.list(
                phone=phone,
                external_user_id=external_user_id,
                limit=limit,
                cursor=next_cursor,
                timeout=timeout,
                max_retries=max_retries,
            )

        return AsyncVerifiedNumberPage(data.items, data.next_cursor, fetch_page)

    async def iter_all(
        self,
        *,
        phone: str | None = None,
        external_user_id: str | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> AsyncIterator[VerifiedNumber]:
        first_page = await self.list(
            phone=phone,
            external_user_id=external_user_id,
            limit=limit,
            cursor=cursor,
            timeout=timeout,
            max_retries=max_retries,
        )
        async for number in aiter_verified_numbers(first_page):
            yield number

    async def delete(
        self,
        phone: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> None:
        """Remove the number from your verified numbers. The verifications of the number stay."""
        await self._http.request(_delete_spec(phone), timeout=timeout, max_retries=max_retries)


__all__ = ["AsyncVerifiedNumbers", "VerifiedNumbers"]
