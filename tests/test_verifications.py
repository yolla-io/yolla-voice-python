import json

import httpx
import pytest

import yolla_voice._http.client as http_module
from yolla_voice import (
    AsyncYollaVoice,
    CreateVerificationRequest,
    ResendVerificationRequest,
    Verification,
    VerificationChecked,
    VerificationMethodName,
    VerificationPriceChanges,
    VerificationPriceList,
    VerificationSent,
    VerificationSource,
    VerificationStatus,
    VerifiedNumber,
    YollaVoice,
)
from yolla_voice.errors import ConflictError, NotFoundError, ServerError, ValidationError
from yolla_voice.resources import verifications as verifications_module

API_KEY = "test-api-key"
BASE_URL = "https://platform.yolla.io/api"
VERSION = "rv_01JY0000000000000000000000"


def json_response(status, body=None, headers=None):
    all_headers = {"Content-Type": "application/json"} if body is not None else {}
    all_headers.update(headers or {})
    content = b"" if body is None else json.dumps(body).encode()
    return httpx.Response(status, content=content, headers=all_headers)


def error_body(code):
    return {"error": {"code": code, "message": "message", "requestId": "req-1"}}


SENT = {
    "verificationId": "ver_1",
    "method": "sms",
    "expiresAt": "2026-12-03T10:10:12.000Z",
    "codeLength": 6,
    "price": "0.02",
    "currency": "USD",
}
VERIFIED_NUMBER = {
    "phone": "4915112345678",
    "externalUserId": "u1",
    "source": "api",
    "method": "sms",
    "verificationId": "ver_1",
    "verifiedAt": "2026-12-03T10:05:12.000Z",
}
VERIFICATION = {
    "verificationId": "ver_1",
    "phone": "4915112345678",
    "externalUserId": None,
    "source": "dashboard",
    "status": "pending",
    "codeLength": 6,
    "expiresAt": "2026-12-03T10:10:12.000Z",
    "checks": 1,
    "resends": 0,
    "createdAt": "2026-12-03T10:00:12.000Z",
    "verifiedAt": None,
    "attempts": [
        {
            "attemptId": "vat_1",
            "method": "voice",
            "language": "en",
            "deliveryStatus": "sent",
            "price": "0.05",
            "currency": "USD",
            "createdAt": "2026-12-03T10:00:12.000Z",
        }
    ],
}


async def _call(client, is_async, path, *args, **kwargs):
    target = client
    for part in path.split("."):
        target = getattr(target, part)
    result = target(*args, **kwargs)
    return await result if is_async else result


class Factory:
    def __init__(self, is_async):
        self.is_async = is_async
        self.clients = []

    def __call__(self, handler):
        transport = httpx.MockTransport(handler)
        client = (AsyncYollaVoice if self.is_async else YollaVoice)(
            api_key=API_KEY, transport=transport
        )
        self.clients.append(client)
        return client

    async def call(self, client, path, *args, **kwargs):
        return await _call(client, self.is_async, path, *args, **kwargs)


@pytest.fixture(params=[False, True], ids=["sync", "async"])
def make_client(request, monkeypatch):
    monkeypatch.setattr(http_module, "sleep", lambda delay: None)

    async def no_sleep(delay):
        return None

    monkeypatch.setattr(http_module, "async_sleep", no_sleep)
    factory = Factory(request.param)
    yield factory
    for client in factory.clients:
        if isinstance(client, YollaVoice):
            client.close()


async def test_list_methods_sends_phone_and_returns_the_items(make_client):
    seen = []

    def handler(request):
        seen.append(request)
        return json_response(
            200,
            {
                "items": [
                    {
                        "method": "voice",
                        "price": "0.05",
                        "currency": "USD",
                        "codeLength": 6,
                        "codeTtlSeconds": 600,
                        "languages": ["en", "de"],
                    }
                ]
            },
        )

    client = make_client(handler)
    methods = await make_client.call(client, "verifications.list_methods", "4915112345678")

    assert seen[0].method == "GET"
    assert str(seen[0].url) == f"{BASE_URL}/v1/verifications/methods?phone=4915112345678"
    assert methods[0].method == VerificationMethodName.voice
    assert methods[0].languages == ["en", "de"]
    assert methods[0].code_ttl_seconds == 600


async def test_create_sends_aliases_and_an_idempotency_key(make_client):
    seen = []

    def handler(request):
        seen.append(request)
        return json_response(201, SENT)

    client = make_client(handler)
    request = CreateVerificationRequest(phone="4915112345678", external_user_id="u1")
    sent = await make_client.call(client, "verifications.create", request)

    assert isinstance(sent, VerificationSent)
    assert sent.verification_id == "ver_1"
    assert sent.method == VerificationMethodName.sms
    assert sent.expires_at.utcoffset() is not None
    assert seen[0].method == "POST"
    assert seen[0].url.path == "/api/v1/verifications"
    assert json.loads(seen[0].content) == {"phone": "4915112345678", "externalUserId": "u1"}
    assert len(seen[0].headers["Idempotency-Key"]) == 36


async def test_create_uses_a_given_key_and_keeps_it_across_retries(make_client):
    keys = []

    def handler(request):
        keys.append(request.headers["Idempotency-Key"])
        if len(keys) == 1:
            return json_response(503, error_body("provider_unavailable"))
        return json_response(201, SENT)

    client = make_client(handler)
    request = CreateVerificationRequest(
        phone="4915112345678",
        external_user_id="u1",
        method=VerificationMethodName.voice,
        language="en",
    )
    await make_client.call(client, "verifications.create", request, idempotency_key="key-1")

    assert keys == ["key-1", "key-1"]


async def test_create_rejects_a_129_character_key_before_io(make_client):
    seen = []

    def handler(request):
        seen.append(request)
        return json_response(201, SENT)

    client = make_client(handler)
    request = CreateVerificationRequest(phone="4915112345678", external_user_id="u1")
    with pytest.raises(ValueError, match="idempotency_key"):
        await make_client.call(client, "verifications.create", request, idempotency_key="k" * 129)

    assert seen == []


async def test_create_generates_a_fresh_uuid_per_call(make_client, monkeypatch):
    monkeypatch.setattr(verifications_module, "uuid4", lambda: "generated-key")
    keys = []

    def handler(request):
        keys.append(request.headers["Idempotency-Key"])
        return json_response(201, SENT)

    client = make_client(handler)
    request = CreateVerificationRequest(phone="4915112345678", external_user_id="u1")
    await make_client.call(client, "verifications.create", request)

    assert keys == ["generated-key"]


@pytest.mark.parametrize(
    ("status", "code", "error_type"),
    [(409, "idempotency_conflict", ConflictError), (422, "invalid_params", ValidationError)],
)
async def test_create_maps_errors(make_client, status, code, error_type):
    client = make_client(lambda request: json_response(status, error_body(code)))
    request = CreateVerificationRequest(phone="4915112345678", external_user_id="u1")

    with pytest.raises(error_type) as caught:
        await make_client.call(client, "verifications.create", request)

    assert caught.value.code == code


async def test_get_encodes_the_id_and_parses_nulls(make_client):
    seen = []

    def handler(request):
        seen.append(request)
        return json_response(200, VERIFICATION)

    client = make_client(handler)
    verification = await make_client.call(client, "verifications.get", "a/b")

    assert isinstance(verification, Verification)
    assert seen[0].url.raw_path == b"/api/v1/verifications/a%2Fb"
    assert verification.external_user_id is None
    assert verification.verified_at is None
    assert verification.source == VerificationSource.dashboard
    assert verification.status == VerificationStatus.pending
    assert verification.attempts[0].language == "en"


async def test_get_maps_404(make_client):
    client = make_client(lambda request: json_response(404, error_body("verification_not_found")))

    with pytest.raises(NotFoundError):
        await make_client.call(client, "verifications.get", "ver_x")


async def test_check_posts_the_code(make_client):
    seen = []

    def handler(request):
        seen.append(request)
        return json_response(
            200, {"status": "verified", "phone": "4915112345678", "externalUserId": "u1"}
        )

    client = make_client(handler)
    checked = await make_client.call(client, "verifications.check", "ver_1", "482913")

    assert isinstance(checked, VerificationChecked)
    assert checked.external_user_id == "u1"
    assert seen[0].url.path == "/api/v1/verifications/ver_1/check"
    assert json.loads(seen[0].content) == {"code": "482913"}


async def test_check_wrong_code_is_a_validation_error_and_is_not_retried(make_client):
    seen = []

    def handler(request):
        seen.append(request)
        return json_response(422, error_body("invalid_code"))

    client = make_client(handler)
    with pytest.raises(ValidationError) as caught:
        await make_client.call(client, "verifications.check", "ver_1", "1")

    assert caught.value.code == "invalid_code"
    assert len(seen) == 1


async def test_check_and_resend_are_not_retried_on_server_errors(make_client):
    seen = []

    def handler(request):
        seen.append(request.url.path)
        return json_response(503, error_body("service_unavailable"))

    client = make_client(handler)
    with pytest.raises(ServerError):
        await make_client.call(client, "verifications.check", "ver_1", "1")
    with pytest.raises(ServerError):
        await make_client.call(client, "verifications.resend", "ver_1")

    assert seen == ["/api/v1/verifications/ver_1/check", "/api/v1/verifications/ver_1/resend"]


async def test_resend_posts_an_empty_object_by_default(make_client):
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return json_response(200, SENT)

    client = make_client(handler)
    await make_client.call(client, "verifications.resend", "ver_1")
    await make_client.call(
        client,
        "verifications.resend",
        "ver_1",
        ResendVerificationRequest(method=VerificationMethodName.voice, language="en"),
    )

    assert bodies == [{}, {"method": "voice", "language": "en"}]


async def test_verified_numbers_list_sends_filters_and_pages(make_client):
    seen = []

    def handler(request):
        seen.append(request)
        cursor = request.url.params.get("cursor")
        if cursor is None:
            return json_response(200, {"items": [VERIFIED_NUMBER], "nextCursor": "c2"})
        return json_response(200, {"items": [VERIFIED_NUMBER], "nextCursor": None})

    client = make_client(handler)
    page = await make_client.call(client, "verified_numbers.list", external_user_id="u1", limit=1)

    assert isinstance(page.items[0], VerifiedNumber)
    assert page.items[0].source == VerificationSource.api
    assert page.has_next_page
    assert dict(seen[0].url.params) == {"externalUserId": "u1", "limit": "1"}
    next_page = page.next_page()
    next_page = await next_page if hasattr(next_page, "__await__") else next_page
    assert not next_page.has_next_page
    assert dict(seen[1].url.params) == {"externalUserId": "u1", "limit": "1", "cursor": "c2"}
    with pytest.raises(ValueError, match="next cursor"):
        result = next_page.next_page()
        if hasattr(result, "__await__"):
            await result


async def test_verified_numbers_iter_all_follows_cursors(make_client):
    def handler(request):
        if request.url.params.get("cursor") is None:
            return json_response(200, {"items": [VERIFIED_NUMBER], "nextCursor": "c2"})
        return json_response(200, {"items": [VERIFIED_NUMBER], "nextCursor": None})

    client = make_client(handler)
    iterator = client.verified_numbers.iter_all()
    if hasattr(iterator, "__aiter__"):
        numbers = [number async for number in iterator]
    else:
        numbers = list(iterator)

    assert [number.phone for number in numbers] == ["4915112345678"] * 2


async def test_verified_numbers_delete_sends_delete_and_is_not_retried(make_client):
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(204)

    client = make_client(handler)
    result = await make_client.call(client, "verified_numbers.delete", "4915112345678")

    assert result is None
    assert seen[0].method == "DELETE"
    assert seen[0].url.path == "/api/v1/verified-numbers/4915112345678"

    failing = make_client(lambda request: json_response(503, error_body("service_unavailable")))
    with pytest.raises(ServerError):
        await make_client.call(failing, "verified_numbers.delete", "4915112345678")


async def test_verified_numbers_delete_maps_404(make_client):
    client = make_client(
        lambda request: json_response(404, error_body("verified_number_not_found"))
    )

    with pytest.raises(NotFoundError):
        await make_client.call(client, "verified_numbers.delete", "4915112345678")


async def test_verification_prices_use_the_product_query_and_version(make_client):
    seen = []
    list_body = {
        "version": VERSION,
        "currency": "USD",
        "items": [{"prefix": "49", "method": "sms", "price": "0.05"}],
    }
    changes_body = {
        "version": VERSION,
        "currency": "USD",
        "items": [
            {
                "prefix": "49",
                "method": "sms",
                "kind": "price",
                "direction": "worse",
                "effectiveFrom": "2026-12-10T00:00:00.000Z",
                "old": {"price": "0.05"},
                "new": {"price": "0.06"},
            }
        ],
    }

    def handler(request):
        seen.append(request)
        if request.headers.get("If-None-Match"):
            return httpx.Response(304)
        body = list_body if request.url.path == "/api/v1/pricing" else changes_body
        return json_response(200, body)

    client = make_client(handler)
    prices = await make_client.call(client, "pricing.get_verification_price_list")
    changes = await make_client.call(client, "pricing.get_verification_price_changes")
    current = await make_client.call(client, "pricing.get_verification_price_list", version=VERSION)

    assert isinstance(prices, VerificationPriceList)
    assert prices.items[0].price == "0.05"
    assert isinstance(changes, VerificationPriceChanges)
    new_price = changes.items[0].new
    assert new_price is not None
    assert new_price.price == "0.06"
    assert current is None
    assert seen[0].url.query == b"product=verification"
    assert seen[1].url.path == "/api/v1/pricing/changes"
    assert seen[1].url.query == b"product=verification"
    assert seen[2].headers["If-None-Match"] == f'"{VERSION}"'


async def test_a_leading_plus_is_dropped_from_every_number(make_client):
    seen = []

    def handler(request):
        seen.append(request)
        if request.method == "DELETE":
            return httpx.Response(204)
        if request.url.path.endswith("/methods"):
            return json_response(200, {"items": []})
        if request.url.path.startswith("/api/v1/pricing/numbers/"):
            rate = {
                "perMinute": {"amount": "0.01", "currency": "USD"},
                "firstIncrementSec": 60,
                "nextIncrementSec": 60,
                "prefix": "49",
            }
            return json_response(200, {"number": "4915112345678", "country": "DE", "rate": rate})
        return json_response(200, {"items": [], "nextCursor": None})

    client = make_client(handler)
    await make_client.call(client, "verifications.list_methods", "+4915112345678")
    await make_client.call(client, "verified_numbers.list", phone="+4915112345678")
    await make_client.call(client, "verified_numbers.delete", "+4915112345678")
    await make_client.call(client, "pricing.get_number_price", "+4915112345678")

    assert str(seen[0].url) == f"{BASE_URL}/v1/verifications/methods?phone=4915112345678"
    assert str(seen[1].url) == f"{BASE_URL}/v1/verified-numbers?phone=4915112345678"
    assert seen[2].url.path == "/api/v1/verified-numbers/4915112345678"
    assert seen[3].url.path == "/api/v1/pricing/numbers/4915112345678"
