from typing import Any, overload

from yolla_voice._http.client import AsyncHttpClient, HttpClient
from yolla_voice._http.types import HttpResponse, RequestSpec
from yolla_voice.models import NumberPrice, PriceChanges, PriceList

from ._common import ModelT, parse_model, path_param

_PRICE_LIST_PATH = "/v1/pricing"
_PRICE_CHANGES_PATH = "/v1/pricing/changes"


def _conditional_get(path: str, version: str | None) -> RequestSpec:
    headers = None if version is None else {"If-None-Match": f'"{version}"'}
    return RequestSpec(method="GET", path=path, headers=headers)


def _parse_unless_not_modified(
    response: HttpResponse[Any], model_type: type[ModelT]
) -> ModelT | None:
    if response.status == 304:
        return None
    return parse_model(response, model_type)


class Pricing:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def get_number_price(
        self,
        number: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> NumberPrice:
        response = self._http.request(
            RequestSpec(method="GET", path=f"/v1/pricing/numbers/{path_param(number)}"),
            timeout=timeout,
            max_retries=max_retries,
        )
        return parse_model(response, NumberPrice)

    @overload
    def get_price_list(
        self,
        *,
        version: None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> PriceList: ...

    @overload
    def get_price_list(
        self,
        *,
        version: str,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> PriceList | None: ...

    def get_price_list(
        self,
        *,
        version: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> PriceList | None:
        """Return the whole price list, or None when `version` is still current."""
        response = self._http.request(
            _conditional_get(_PRICE_LIST_PATH, version),
            timeout=timeout,
            max_retries=max_retries,
        )
        return _parse_unless_not_modified(response, PriceList)

    @overload
    def get_price_changes(
        self,
        *,
        version: None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> PriceChanges: ...

    @overload
    def get_price_changes(
        self,
        *,
        version: str,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> PriceChanges | None: ...

    def get_price_changes(
        self,
        *,
        version: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> PriceChanges | None:
        """Return the scheduled price changes, or None when `version` is still current."""
        response = self._http.request(
            _conditional_get(_PRICE_CHANGES_PATH, version),
            timeout=timeout,
            max_retries=max_retries,
        )
        return _parse_unless_not_modified(response, PriceChanges)


class AsyncPricing:
    def __init__(self, http: AsyncHttpClient) -> None:
        self._http = http

    async def get_number_price(
        self,
        number: str,
        *,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> NumberPrice:
        response = await self._http.request(
            RequestSpec(method="GET", path=f"/v1/pricing/numbers/{path_param(number)}"),
            timeout=timeout,
            max_retries=max_retries,
        )
        return parse_model(response, NumberPrice)

    @overload
    async def get_price_list(
        self,
        *,
        version: None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> PriceList: ...

    @overload
    async def get_price_list(
        self,
        *,
        version: str,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> PriceList | None: ...

    async def get_price_list(
        self,
        *,
        version: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> PriceList | None:
        """Return the whole price list, or None when `version` is still current."""
        response = await self._http.request(
            _conditional_get(_PRICE_LIST_PATH, version),
            timeout=timeout,
            max_retries=max_retries,
        )
        return _parse_unless_not_modified(response, PriceList)

    @overload
    async def get_price_changes(
        self,
        *,
        version: None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> PriceChanges: ...

    @overload
    async def get_price_changes(
        self,
        *,
        version: str,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> PriceChanges | None: ...

    async def get_price_changes(
        self,
        *,
        version: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> PriceChanges | None:
        """Return the scheduled price changes, or None when `version` is still current."""
        response = await self._http.request(
            _conditional_get(_PRICE_CHANGES_PATH, version),
            timeout=timeout,
            max_retries=max_retries,
        )
        return _parse_unless_not_modified(response, PriceChanges)


__all__ = ["AsyncPricing", "Pricing"]
