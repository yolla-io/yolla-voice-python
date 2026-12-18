# Changelog

## 0.4.1 - 2026-12-18

- A leading `+` is dropped from phone numbers instead of failing validation: `CreateCallRequest` (`to`, `from_`),
  `CreateVerificationRequest` (`phone`), `pricing.get_number_price()`, `verifications.list_methods()`,
  `verified_numbers.list()` and `iter_all()` (`phone`) and `delete()`.

## 0.4.0 - 2026-12-14

- Added phone verification: `verifications.list_methods()`, `create()`, `get()`, `check()` and `resend()`, and
  `verified_numbers.list()`, `iter_all()` and `delete()` (sync and async). `check()`, `resend()` and `delete()` are
  never retried by the SDK. New models `CreateVerificationRequest`, `ResendVerificationRequest`, `Verification`,
  `VerificationSent`, `VerificationChecked`, `VerificationMethod`, `VerifiedNumber` and the pages
  `VerifiedNumberPage` and `AsyncVerifiedNumberPage`.
- Added `pricing.get_verification_price_list()` and `pricing.get_verification_price_changes()`.
- Added the `verification.verified` and `verification.failed` webhook events, delivered as
  `VerificationVerifiedEvent` and `VerificationFailedEvent`. `PricingEvent.data` has the new `product` field.

## 0.3.0 - 2026-12-02

- Added `pricing.get_price_list()` and `pricing.get_price_changes()` (sync and async) for keeping a
  copy of your prices: the whole price list in force now and every approved upcoming change. Pass
  `version=` to send `If-None-Match`; the methods return `None` when that version is still current
  (`304`). New models `PriceList`, `PriceListItem`, `PriceChanges`, `PriceChange`, and `PricePoint`.
- Added the `pricing.changed` webhook event, delivered as a `PricingEvent` whose `data.version` is
  the new price version.
- Docs and package metadata now say Partner API and partner instead of Reseller API and reseller;
  the contract snapshot is renamed to `openapi/partner-api.yaml` and refreshed. No API changes.
- `GatewayResponse.sip` no longer has `registration_required`: the API never sent it.

## 0.2.0 - 2026-11-27

- Added the `call.billed` webhook event, delivered as a `CallEvent` once per call after `call.completed`
  with the final `price` and `billed_duration`.
- Refreshed the contract snapshot and generated models.

## 0.1.0

Initial release.

- Synchronous `YollaVoice` and asynchronous `AsyncYollaVoice` clients for calls, balance, and number
  pricing, configured by arguments or `YOLLA_API_KEY` and `YOLLA_WEBHOOK_SECRET`.
- Typed Pydantic models generated from the Reseller API contract, with snake_case attributes,
  camelCase wire aliases, and forward-compatible unknown fields and enum values.
- Lazy cursor pagination with `calls.list` pages and `calls.iter_all`.
- Retries with full-jitter exponential backoff and `Retry-After`, per-attempt timeouts in seconds,
  and automatic idempotency keys for `calls.create`.
- Typed errors carrying `status`, `code`, and `request_id`.
- Webhook verification and signing with secret rotation, known and unknown event models, sync and
  async dispatchers, and ASGI and WSGI endpoints.
