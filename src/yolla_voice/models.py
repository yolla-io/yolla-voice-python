from pydantic import field_validator

from ._models.numbers import strip_plus
from ._models.open_enum import OpenEnum
from .generated.models import (
    Balance,
    BalanceEvent,
    Call,
    CallEvent,
    CallStatus,
    CheckVerificationRequest,
    CreateCallResponse,
    DeliveryStatus,
    EndReason,
    ErrorBody,
    ErrorResponse,
    EventEnvelope,
    FinalStats,
    GatewayRequest,
    GatewayResponse,
    GetVerificationMethodsResponse,
    IntervalStats,
    ListCallsResponse,
    ListVerifiedNumbersResponse,
    Money,
    NumberPrice,
    PriceChange,
    PriceChanges,
    PriceList,
    PriceListItem,
    PricePoint,
    PricingEvent,
    Product,
    QualityEvent,
    QualitySummary,
    Rate,
    Reason,
    ResendVerificationRequest,
    Source,
    Status,
    TestEvent,
    Verification,
    VerificationAttempt,
    VerificationChecked,
    VerificationEventData,
    VerificationFailedEvent,
    VerificationMethod,
    VerificationMethodName,
    VerificationPriceChange,
    VerificationPriceChanges,
    VerificationPriceList,
    VerificationPriceListItem,
    VerificationPricePoint,
    VerificationSent,
    VerificationVerifiedEvent,
    VerifiedNumber,
)
from .generated.models import CreateCallRequest as _CreateCallRequest
from .generated.models import CreateVerificationRequest as _CreateVerificationRequest


class CreateCallRequest(_CreateCallRequest):
    """The body of ``calls.create()``. A leading ``+`` of ``to`` and ``from_`` is dropped."""

    _strip_plus = field_validator("to", "from_", mode="before")(strip_plus)


class CreateVerificationRequest(_CreateVerificationRequest):
    """The body of ``verifications.create()``. A leading ``+`` of ``phone`` is dropped."""

    _strip_plus = field_validator("phone", mode="before")(strip_plus)


CallList = ListCallsResponse
VerificationStatus = Status
VerificationSource = Source
VerificationFailureReason = Reason
VerificationDeliveryStatus = DeliveryStatus
PricingProduct = Product

__all__ = [
    "Balance",
    "BalanceEvent",
    "Call",
    "CallEvent",
    "CallList",
    "CallStatus",
    "CheckVerificationRequest",
    "CreateCallRequest",
    "CreateCallResponse",
    "CreateVerificationRequest",
    "EndReason",
    "ErrorBody",
    "ErrorResponse",
    "EventEnvelope",
    "FinalStats",
    "GatewayRequest",
    "GatewayResponse",
    "GetVerificationMethodsResponse",
    "IntervalStats",
    "ListVerifiedNumbersResponse",
    "Money",
    "NumberPrice",
    "OpenEnum",
    "PriceChange",
    "PriceChanges",
    "PriceList",
    "PriceListItem",
    "PricePoint",
    "PricingEvent",
    "PricingProduct",
    "QualityEvent",
    "QualitySummary",
    "Rate",
    "ResendVerificationRequest",
    "TestEvent",
    "Verification",
    "VerificationAttempt",
    "VerificationChecked",
    "VerificationDeliveryStatus",
    "VerificationEventData",
    "VerificationFailedEvent",
    "VerificationFailureReason",
    "VerificationMethod",
    "VerificationMethodName",
    "VerificationPriceChange",
    "VerificationPriceChanges",
    "VerificationPriceList",
    "VerificationPriceListItem",
    "VerificationPricePoint",
    "VerificationSent",
    "VerificationSource",
    "VerificationStatus",
    "VerificationVerifiedEvent",
    "VerifiedNumber",
]
