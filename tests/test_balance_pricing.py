import json

import httpx
import pytest

from yolla_voice import (
    AsyncYollaVoice,
    Balance,
    NumberPrice,
    PriceChanges,
    PriceList,
    YollaVoice,
)

API_KEY = "test-api-key"
BASE_URL = "https://platform.yolla.io/api"


VERSION = "rv_01JY0000000000000000000000"
OLD_VERSION = "rv_01JX0000000000000000000000"


def json_response(body, headers=None):
    return httpx.Response(
        200,
        content=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", **(headers or {})},
    )


def balance_payload():
    return {
        "available": {"amount": "9.50", "currency": "USD"},
        "balance": {"amount": "10.00", "currency": "USD"},
        "billingMode": "prepaid",
        "creditLimit": None,
    }


def price_payload():
    return {
        "number": "14155550100",
        "country": "US",
        "rate": {
            "prefix": "1",
            "perMinute": {"amount": "0.01", "currency": "USD"},
            "firstIncrementSec": 1,
            "nextIncrementSec": 1,
        },
    }


def test_balance_and_pricing_get_typed_models_and_encode_number():
    seen = []

    def handler(request):
        seen.append(request)
        if request.url.path == "/api/v1/balance":
            return json_response(balance_payload())
        return json_response(price_payload())

    with YollaVoice(api_key=API_KEY, transport=httpx.MockTransport(handler)) as client:
        balance = client.balance.get(timeout=2.0, max_retries=0)
        price = client.pricing.get_number_price("1415/55 0100", timeout=3.0, max_retries=0)

    assert isinstance(balance, Balance)
    assert balance.available.amount == "9.50"
    assert isinstance(price, NumberPrice)
    assert price.rate.per_minute.amount == "0.01"
    assert str(seen[0].url) == f"{BASE_URL}/v1/balance"
    assert str(seen[1].url) == f"{BASE_URL}/v1/pricing/numbers/1415%2F55%200100"
    assert seen[0].extensions["timeout"]["read"] == 2.0
    assert seen[1].extensions["timeout"]["read"] == 3.0


async def test_async_balance_and_pricing_match_sync_behavior():
    seen = []

    def handler(request):
        seen.append(request)
        if request.url.path == "/api/v1/balance":
            return json_response(balance_payload())
        return json_response(price_payload())

    async with AsyncYollaVoice(api_key=API_KEY, transport=httpx.MockTransport(handler)) as client:
        balance = await client.balance.get(timeout=2.0, max_retries=0)
        price = await client.pricing.get_number_price("1415/55 0100", timeout=3.0, max_retries=0)

    assert isinstance(balance, Balance)
    assert balance.available.amount == "9.50"
    assert isinstance(price, NumberPrice)
    assert price.rate.per_minute.amount == "0.01"
    assert str(seen[0].url) == f"{BASE_URL}/v1/balance"
    assert str(seen[1].url) == f"{BASE_URL}/v1/pricing/numbers/1415%2F55%200100"
    assert seen[0].extensions["timeout"]["read"] == 2.0
    assert seen[1].extensions["timeout"]["read"] == 3.0


def price_list_payload():
    return {
        "version": VERSION,
        "currency": "USD",
        "items": [
            {
                "prefix": "4420",
                "description": "United Kingdom - London",
                "perMinute": "0.012",
                "firstIncrementSec": 60,
                "nextIncrementSec": 1,
            }
        ],
    }


def price_changes_payload():
    point = {"perMinute": "0.020", "firstIncrementSec": 1, "nextIncrementSec": 1}
    return {
        "version": VERSION,
        "currency": "USD",
        "items": [
            {
                "prefix": "4479",
                "description": "United Kingdom - Mobile",
                "kind": "price",
                "direction": "worse",
                "effectiveFrom": "2026-12-09T00:00:00Z",
                "old": {**point, "perMinute": "0.015"},
                "new": point,
            },
            {
                "prefix": "4480",
                "description": "United Kingdom - Freephone",
                "kind": "added",
                "direction": "better",
                "effectiveFrom": "2026-12-09T00:00:00Z",
                "old": None,
                "new": point,
            },
            {
                "prefix": "4470",
                "description": "United Kingdom - Personal",
                "kind": "removed",
                "direction": "worse",
                "effectiveFrom": "2026-12-09T00:00:00Z",
                "old": point,
                "new": None,
            },
        ],
    }


def pricing_handler(seen, *, not_modified=False):
    def handler(request):
        seen.append(request)
        if not_modified:
            return httpx.Response(304, headers={"ETag": f'"{VERSION}"'})
        etag = {"ETag": f'"{VERSION}"'}
        if request.url.path == "/api/v1/pricing/changes":
            return json_response(price_changes_payload(), etag)
        return json_response(price_list_payload(), etag)

    return handler


def assert_price_list(prices):
    assert isinstance(prices, PriceList)
    assert prices.version == VERSION
    assert prices.currency == "USD"
    item = prices.items[0]
    assert item.prefix == "4420"
    assert item.per_minute == "0.012"
    assert isinstance(item.per_minute, str)
    assert item.first_increment_sec == 60
    assert item.next_increment_sec == 1


def assert_price_changes(changes):
    assert isinstance(changes, PriceChanges)
    assert changes.version == VERSION
    changed, added, removed = changes.items
    assert changed.kind == "price"
    assert changed.direction == "worse"
    assert changed.old is not None and changed.old.per_minute == "0.015"
    assert changed.new is not None and changed.new.per_minute == "0.020"
    assert changed.effective_from.utcoffset() is not None
    assert added.kind == "added" and added.old is None and added.new is not None
    assert removed.kind == "removed" and removed.new is None and removed.old is not None


def test_price_list_and_changes_return_typed_models_without_if_none_match():
    seen = []

    with YollaVoice(
        api_key=API_KEY, transport=httpx.MockTransport(pricing_handler(seen))
    ) as client:
        prices = client.pricing.get_price_list(timeout=2.0, max_retries=0)
        changes = client.pricing.get_price_changes()

    assert_price_list(prices)
    assert_price_changes(changes)
    assert str(seen[0].url) == f"{BASE_URL}/v1/pricing"
    assert str(seen[1].url) == f"{BASE_URL}/v1/pricing/changes"
    assert all(request.method == "GET" for request in seen)
    assert all("If-None-Match" not in request.headers for request in seen)
    assert seen[0].extensions["timeout"]["read"] == 2.0


async def test_async_price_list_and_changes_return_typed_models_without_if_none_match():
    seen = []
    transport = httpx.MockTransport(pricing_handler(seen))

    async with AsyncYollaVoice(api_key=API_KEY, transport=transport) as client:
        prices = await client.pricing.get_price_list(timeout=2.0, max_retries=0)
        changes = await client.pricing.get_price_changes()

    assert_price_list(prices)
    assert_price_changes(changes)
    assert str(seen[0].url) == f"{BASE_URL}/v1/pricing"
    assert str(seen[1].url) == f"{BASE_URL}/v1/pricing/changes"
    assert all("If-None-Match" not in request.headers for request in seen)
    assert seen[0].extensions["timeout"]["read"] == 2.0


@pytest.mark.parametrize("method", ["get_price_list", "get_price_changes"])
def test_pricing_sends_quoted_version_and_returns_none_on_304(method):
    seen = []
    handler = pricing_handler(seen, not_modified=True)

    with YollaVoice(api_key=API_KEY, transport=httpx.MockTransport(handler)) as client:
        result = getattr(client.pricing, method)(version=OLD_VERSION)

    assert result is None
    assert len(seen) == 1
    assert seen[0].headers["If-None-Match"] == f'"{OLD_VERSION}"'


@pytest.mark.parametrize("method", ["get_price_list", "get_price_changes"])
async def test_async_pricing_sends_quoted_version_and_returns_none_on_304(method):
    seen = []
    handler = pricing_handler(seen, not_modified=True)

    async with AsyncYollaVoice(api_key=API_KEY, transport=httpx.MockTransport(handler)) as client:
        result = await getattr(client.pricing, method)(version=OLD_VERSION)

    assert result is None
    assert len(seen) == 1
    assert seen[0].headers["If-None-Match"] == f'"{OLD_VERSION}"'


def test_pricing_with_stale_version_returns_the_new_list():
    seen = []

    with YollaVoice(
        api_key=API_KEY, transport=httpx.MockTransport(pricing_handler(seen))
    ) as client:
        prices = client.pricing.get_price_list(version=OLD_VERSION)

    assert_price_list(prices)
    assert seen[0].headers["If-None-Match"] == f'"{OLD_VERSION}"'


def test_pricing_get_is_retried_on_server_errors(monkeypatch):
    monkeypatch.setattr("yolla_voice._http.client.random", lambda: 0.0)
    responses = [httpx.Response(503), json_response(price_list_payload())]
    seen = []

    def handler(request):
        seen.append(request)
        return responses.pop(0)

    with YollaVoice(api_key=API_KEY, transport=httpx.MockTransport(handler)) as client:
        prices = client.pricing.get_price_list(version=OLD_VERSION, max_retries=1)

    assert_price_list(prices)
    assert len(seen) == 2
    assert all(r.headers["If-None-Match"] == f'"{OLD_VERSION}"' for r in seen)


async def test_async_pricing_get_is_retried_on_server_errors(monkeypatch):
    monkeypatch.setattr("yolla_voice._http.client.random", lambda: 0.0)
    responses = [httpx.Response(503), json_response(price_changes_payload())]
    seen = []

    def handler(request):
        seen.append(request)
        return responses.pop(0)

    async with AsyncYollaVoice(api_key=API_KEY, transport=httpx.MockTransport(handler)) as client:
        changes = await client.pricing.get_price_changes(max_retries=1)

    assert_price_changes(changes)
    assert len(seen) == 2
