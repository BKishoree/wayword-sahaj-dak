from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

class Slots(BaseModel):
    item: Optional[str] = None
    pickupSpot: Optional[str] = None
    itemLook: Optional[str] = None
    otherItemsNearby: Optional[str] = None
    receiverName: Optional[str] = None
    receiverPhone: Optional[str] = None
    destination: Optional[str] = None

class ReceiverInfo(BaseModel):
    lang: str = "te"
    directionsText: Optional[str] = None
    directionsEn: Optional[str] = None
    landmarks: List[str] = []

class RiderInfo(BaseModel):
    name: str = "Ravi"

class RescueRedirect(BaseModel):
    option: str # security, neighbour, wait, new_location
    detail: Optional[str] = None
    detailTranslated: Optional[str] = None

class RescueInfo(BaseModel):
    state: str = "NONE" # NONE, REQUESTED, NOTE_READY
    lang: Optional[str] = None
    instruction: Optional[str] = None
    instructionEn: Optional[str] = None
    redirect: Optional[RescueRedirect] = None

class Booking(BaseModel):
    bookingId: str
    status: str = "DRAFT" # DRAFT, AWAITING_RECEIVER, AWAITING_CONFIRM, BOOKED, PICKED_UP, AT_DROP, DELIVERED
    senderLang: str = "en"
    slots: Slots = Field(default_factory=Slots)
    turnCount: int = 0
    receiver: ReceiverInfo = Field(default_factory=ReceiverInfo)
    summaryText: Optional[str] = None
    summaryEn: Optional[str] = None
    rider: Optional[RiderInfo] = Field(default_factory=RiderInfo)
    otp: Optional[str] = None
    hasPhoto: bool = False
    hasSenderAudio: bool = False
    hasReceiverAudio: bool = False
    hasRescueAudio: bool = False
    rescue: Optional[RescueInfo] = Field(default_factory=RescueInfo)

class BookingSummaryItem(BaseModel):
    bookingId: str
    status: str
    receiverName: Optional[str] = None
    item: Optional[str] = None

class TurnResponse(BaseModel):
    turn: int
    transcript: str
    slots: Slots
    missing: List[str]
    nextQuestion: Optional[str]
    done: bool
    confidence: str = "high"

class ReceiverDirectionsResponse(BaseModel):
    transcript: str
    directionsText: str
    directionsEn: str
    landmarks: List[str]
    confidence: str = "high"

class RiderViewResponse(BaseModel):
    bookingId: str
    status: str
    lang: str
    riderName: str
    pickupText: str
    dropText: str
    itemLook: Optional[str] = None
    hasPhoto: bool = False
    hasSenderAudio: bool = False
    hasReceiverAudio: bool = False
    hasRescueAudio: bool = False
    rescue: Optional[RescueInfo] = None
    receiverPhone: Optional[str] = None
    receiverName: Optional[str] = None

class RiderQueryResponse(BaseModel):
    answer: str
    fromBooking: bool
    isMissing: bool = False

class RescueResponse(BaseModel):
    ok: bool
    booking: Booking

class Order(BaseModel):
    id: str
    order_type: str = "Parcel"
    address: str = "Banjara Hills, Hyderabad"
    status: str = "Draft"
    sender_lang: str = "hi"
    receiver_lang: str = "te"
    rider_lang: str = "hi"
    sender_details: Dict[str, str] = Field(default_factory=lambda: {
        "item": "not given",
        "pickup_spot": "not given",
        "recognition": "not given",
        "other_items": "not given",
        "receiver_name": "not given",
        "receiver_phone": "not given",
        "destination": "not given"
    })
    sender_summary: Optional[str] = None
    receiver_steps: List[str] = Field(default_factory=list)
    otp: str = "4829"
    rescue_active: bool = False
    rescue_reason: Optional[str] = None
    rescue_action: Optional[str] = None
    rescue_message: Optional[str] = None
    pending_rider_question: Optional[str] = None
    rider_reply: Optional[str] = None
    has_sender_audio: bool = False
    has_receiver_audio: bool = False
    has_rescue_audio: bool = False
    photo_url: Optional[str] = None
    rider_name: str = "Ravi"

