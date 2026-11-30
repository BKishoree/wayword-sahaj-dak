from __future__ import annotations
from typing import List, Optional, Literal
from pydantic import BaseModel, Field


BookingStatus = Literal[
    "DRAFT",
    "AWAITING_RECEIVER",
    "AWAITING_CONFIRM",
    "BOOKED",
    "PICKED_UP",
    "AT_DROP",
    "DELIVERED",
    "CANCELLED",
]


class Slots(BaseModel):
    item: Optional[str] = None
    pickupSpot: Optional[str] = None
    itemLook: Optional[str] = None
    otherItemsNearby: Optional[str] = None
    receiverName: Optional[str] = None
    receiverPhone: Optional[str] = None
    destination: Optional[str] = None


class ReceiverInfo(BaseModel):
    lang: str = "en"
    directionsText: Optional[str] = None
    directionsEn: Optional[str] = None
    landmarks: List[str] = Field(default_factory=list)


class RiderInfo(BaseModel):
    name: str = "Ravi"


class RescueRedirect(BaseModel):
    option: str
    detail: Optional[str] = None
    detailTranslated: Optional[str] = None


class RescueInfo(BaseModel):
    state: Literal["NONE", "REQUESTED", "NOTE_READY"] = "NONE"
    lang: Optional[str] = None
    instruction: Optional[str] = None
    instructionEn: Optional[str] = None
    redirect: Optional[RescueRedirect] = None


class Booking(BaseModel):
    bookingId: str
    status: BookingStatus = "DRAFT"
    senderLang: str = "en"
    slots: Slots = Field(default_factory=Slots)
    turnCount: int = 0
    receiver: ReceiverInfo = Field(default_factory=ReceiverInfo)
    summaryText: Optional[str] = None
    summaryEn: Optional[str] = None
    rider: Optional[RiderInfo] = None
    otp: Optional[str] = None
    hasPhoto: bool = False
    hasSenderAudio: bool = False
    hasReceiverAudio: bool = False
    hasRescueAudio: bool = False
    rescue: Optional[RescueInfo] = Field(default_factory=RescueInfo)


class BookingSummaryItem(BaseModel):
    bookingId: str
    status: BookingStatus
    receiverName: Optional[str] = None
    item: Optional[str] = None


class CreateBookingRequest(BaseModel):
    senderLang: Optional[str] = "en"


class TurnResponse(BaseModel):
    turn: int
    transcript: str
    slots: Slots
    missing: List[str]
    nextQuestion: Optional[str] = None
    done: bool
    confidence: Literal["high", "low"] = "high"


class PatchSlotsRequest(BaseModel):
    item: Optional[str] = None
    pickupSpot: Optional[str] = None
    itemLook: Optional[str] = None
    otherItemsNearby: Optional[str] = None
    receiverName: Optional[str] = None
    receiverPhone: Optional[str] = None
    destination: Optional[str] = None


class ReceiverDirectionsResponse(BaseModel):
    transcript: str
    directionsText: str
    directionsEn: str
    landmarks: List[str]
    confidence: Literal["high", "low"] = "high"


class ConfirmBookingRequest(BaseModel):
    confirmed: bool


class RiderViewRescueRedirect(BaseModel):
    option: str
    detailTranslated: str = ""


class RiderViewRescue(BaseModel):
    state: str
    instructionText: str
    instructionEn: str
    hasAudio: bool = False
    redirect: Optional[RiderViewRescueRedirect] = None


class RiderViewResponse(BaseModel):
    bookingId: str
    status: BookingStatus
    lang: str
    riderName: str
    pickupText: str
    dropText: str
    receiverName: str
    canCallReceiver: bool = True
    senderLang: Optional[str] = None
    receiverLang: Optional[str] = None
    hasPhoto: bool = False
    hasSenderAudio: bool = False
    hasReceiverAudio: bool = False
    rescue: Optional[RiderViewRescue] = None


class RiderAskResponse(BaseModel):
    question: str
    answerText: str
    answerEn: str
    answeredFromBooking: bool
    canAskReceiver: bool = True


class CallReceiverResponse(BaseModel):
    simulated: bool = True
    receiverName: str
    receiverPhone: str


class DeliverRequest(BaseModel):
    otp: Optional[str] = None
    handedOverVia: Optional[str] = None


class RescueNoteResponse(BaseModel):
    transcript: str
    instruction: str
    instructionEn: str
    confidence: Literal["high", "low"] = "high"


class RescueRedirectRequest(BaseModel):
    option: str
    detail: Optional[str] = ""


class StatusUpdateRequest(BaseModel):
    status: BookingStatus


class ApiErrorDetail(BaseModel):
    code: Literal["BOOKING_NOT_FOUND", "BAD_AUDIO", "AI_FAILED", "BAD_REQUEST", "WRONG_STATE"]
    message: str


class ApiErrorResponse(BaseModel):
    error: ApiErrorDetail
