import os
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Response, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from typing import Optional, List, Dict, Any

from models import (
    Booking, Slots, TurnResponse, ReceiverDirectionsResponse,
    RiderViewResponse, RiderQueryResponse, RescueInfo, RescueRedirect,
    BookingSummaryItem, Order
)
from store import store
from engine import (
    parse_slots_dynamically, get_missing_slots, get_next_question,
    generate_summary, parse_landmarks, answer_rider_query, translate_rescue_live,
    translate_dynamic
)

app = FastAPI(title="Sahaj Dak (Wayword) API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
@app.get("/index.html")
def get_home_page():
    return FileResponse(os.path.join(static_dir, "index.html"))

@app.get("/sender.html")
def get_sender_page():
    return FileResponse(os.path.join(static_dir, "sender.html"))

@app.get("/receiver.html")
def get_receiver_page():
    return FileResponse(os.path.join(static_dir, "receiver.html"))

@app.get("/rider.html")
def get_rider_page():
    return FileResponse(os.path.join(static_dir, "rider.html"))

# ==========================================
# 4-Screen Orders API (Real-World & Unscripted)
# ==========================================

@app.post("/api/orders", response_model=Order)
def create_order_endpoint(payload: Dict[str, Any] = Body(default={})):
    order_type = payload.get("order_type", "Parcel")
    address = payload.get("address", "Banjara Hills, Hyderabad")
    sender_lang = payload.get("sender_lang", "hi")
    receiver_lang = payload.get("receiver_lang", "te")
    rider_lang = payload.get("rider_lang", "hi")
    return store.create_order(order_type, address, sender_lang, receiver_lang, rider_lang)

@app.get("/api/orders/{id}", response_model=Order)
def get_order_endpoint(id: str):
    o = store.get_order(id)
    if not o:
        raise HTTPException(status_code=404, detail="Order not found")
    return o

@app.post("/api/orders/{id}/parse-sender-speech")
def parse_sender_speech_endpoint(id: str, payload: Dict[str, Any] = Body(...)):
    o = store.get_order(id)
    if not o:
        raise HTTPException(status_code=404, detail="Order not found")
    text = payload.get("text", "")
    lang = payload.get("lang", o.sender_lang)
    current_details = payload.get("current_details", o.sender_details)

    slots = Slots(
        item=None if current_details.get("item") == "not given" else current_details.get("item"),
        pickupSpot=None if current_details.get("pickup_spot") == "not given" else current_details.get("pickup_spot"),
        itemLook=None if current_details.get("recognition") == "not given" else current_details.get("recognition"),
        otherItemsNearby=None if current_details.get("other_items") == "not given" else current_details.get("other_items"),
        receiverName=None if current_details.get("receiver_name") == "not given" else current_details.get("receiver_name"),
        receiverPhone=None if current_details.get("receiver_phone") == "not given" else current_details.get("receiver_phone"),
        destination=None if current_details.get("destination") == "not given" else current_details.get("destination")
    )
    updated_slots = parse_slots_dynamically(text, slots, lang)

    d = {
        "item": updated_slots.item or current_details.get("item", "not given"),
        "pickup_spot": updated_slots.pickupSpot or current_details.get("pickup_spot", "not given"),
        "recognition": updated_slots.itemLook or current_details.get("recognition", "not given"),
        "other_items": updated_slots.otherItemsNearby or current_details.get("other_items", "not given"),
        "receiver_name": updated_slots.receiverName or current_details.get("receiver_name", "not given"),
        "receiver_phone": updated_slots.receiverPhone or current_details.get("receiver_phone", "not given"),
        "destination": updated_slots.destination or current_details.get("destination", "not given")
    }
    o.sender_details = d

    missing = get_missing_slots(updated_slots)
    next_q = get_next_question(missing, lang) if missing else None
    summary = generate_summary(updated_slots, lang) if not missing else None
    if summary:
        o.sender_summary = summary

    store.save_order(o)
    return {
        "sender_details": d,
        "next_question": next_q,
        "summary": summary
    }

@app.post("/api/orders/{id}/confirm-sender")
def confirm_sender_endpoint(id: str, payload: Dict[str, Any] = Body(default={})):
    o = store.get_order(id)
    if not o:
        raise HTTPException(status_code=404, detail="Order not found")
    if payload:
        o.sender_details.update(payload)
    o.status = "Waiting for receiver"
    store.save_order(o)
    return {"ok": True}

@app.post("/api/orders/{id}/receiver-directions")
def receiver_directions_endpoint(id: str, payload: Dict[str, Any] = Body(...)):
    o = store.get_order(id)
    if not o:
        raise HTTPException(status_code=404, detail="Order not found")
    text = payload.get("text", "")
    lang = payload.get("lang", o.receiver_lang)
    directions_text, landmarks = parse_landmarks(text)
    o.receiver_steps = landmarks
    o.status = "Booked"
    store.save_order(o)
    return {"steps": landmarks, "otp": o.otp}

@app.post("/api/orders/{id}/rider-ask")
def rider_ask_endpoint(id: str, payload: Dict[str, Any] = Body(...)):
    o = store.get_order(id)
    if not o:
        raise HTTPException(status_code=404, detail="Order not found")
    question = payload.get("question", "")
    lang = payload.get("lang", o.rider_lang)

    b = store.get_booking(id)
    if not b:
        slots = Slots(
            item=None if o.sender_details.get("item") == "not given" else o.sender_details.get("item"),
            pickupSpot=None if o.sender_details.get("pickup_spot") == "not given" else o.sender_details.get("pickup_spot"),
            itemLook=None if o.sender_details.get("recognition") == "not given" else o.sender_details.get("recognition"),
            otherItemsNearby=None if o.sender_details.get("other_items") == "not given" else o.sender_details.get("other_items"),
            receiverName=None if o.sender_details.get("receiver_name") == "not given" else o.sender_details.get("receiver_name"),
            receiverPhone=None if o.sender_details.get("receiver_phone") == "not given" else o.sender_details.get("receiver_phone"),
            destination=None if o.sender_details.get("destination") == "not given" else o.sender_details.get("destination")
        )
        b = Booking(
            bookingId=id,
            status=o.status,
            senderLang=o.sender_lang,
            slots=slots,
            receiver=ReceiverInfo(lang=o.receiver_lang, landmarks=o.receiver_steps),
            rider=RiderInfo(name=o.rider_name)
        )

    answer, from_booking, is_missing = answer_rider_query(question, lang, b)
    if is_missing:
        o.pending_rider_question = question
        store.save_order(o)
    return {
        "answer": answer,
        "from_booking": from_booking,
        "is_missing": is_missing
    }

@app.post("/api/orders/{id}/rider-ask-receiver")
def rider_ask_receiver_endpoint(id: str, payload: Dict[str, Any] = Body(...)):
    o = store.get_order(id)
    if not o:
        raise HTTPException(status_code=404, detail="Order not found")
    q = payload.get("question", "")
    o.pending_rider_question = q
    store.save_order(o)
    return {"ok": True}

@app.post("/api/orders/{id}/receiver-reply-ask")
def receiver_reply_ask_endpoint(id: str, payload: Dict[str, Any] = Body(...)):
    o = store.get_order(id)
    if not o:
        raise HTTPException(status_code=404, detail="Order not found")
    reply = payload.get("reply_text", "")
    lang = payload.get("lang", o.receiver_lang)
    translated = translate_rescue_live(reply, lang, o.rider_lang)
    o.rider_reply = translated
    o.pending_rider_question = None
    store.save_order(o)
    return {"ok": True, "reply_translated": translated}

@app.post("/api/orders/{id}/rescue-trigger")
def rescue_trigger_endpoint(id: str, payload: Dict[str, Any] = Body(default={})):
    o = store.get_order(id)
    if not o:
        raise HTTPException(status_code=404, detail="Order not found")
    o.rescue_active = True
    o.rescue_reason = payload.get("reason", "Rider stuck at gate")
    store.save_order(o)
    return {"ok": True}

@app.post("/api/orders/{id}/rescue-resolve")
def rescue_resolve_endpoint(id: str, payload: Dict[str, Any] = Body(...)):
    o = store.get_order(id)
    if not o:
        raise HTTPException(status_code=404, detail="Order not found")
    action_type = payload.get("action_type", "voice")
    message = payload.get("message", "")
    receiver_lang = payload.get("receiver_lang", o.receiver_lang)

    translated = translate_rescue_live(message, receiver_lang, o.rider_lang)
    o.rescue_active = False
    o.rescue_action = action_type
    o.rescue_message = translated
    store.save_order(o)
    return {"ok": True, "instruction_translated": translated}

@app.post("/api/orders/{id}/verify-otp")
def verify_order_otp_endpoint(id: str, payload: Dict[str, Any] = Body(...)):
    o = store.get_order(id)
    if not o:
        raise HTTPException(status_code=404, detail="Order not found")
    entered = str(payload.get("otp", "")).strip()
    if entered == str(o.otp).strip():
        o.status = "Delivered"
        store.save_order(o)
        return {"ok": True, "delivered": True, "message": "Delivery completed successfully!"}
    return {"ok": False, "delivered": False, "message": "Incorrect OTP"}

@app.post("/api/orders/{id}/status")
def update_order_status_endpoint(id: str, payload: Dict[str, Any] = Body(...)):
    o = store.get_order(id)
    if not o:
        raise HTTPException(status_code=404, detail="Order not found")
    new_status = payload.get("status")
    if new_status:
        o.status = new_status
        store.save_order(o)
        return {"ok": True, "status": o.status}
    raise HTTPException(status_code=400, detail="Invalid status")

@app.post("/api/orders/{id}/upload-photo")
async def upload_order_photo(id: str, file: UploadFile = File(...)):
    o = store.get_order(id)
    if not o:
        raise HTTPException(status_code=404, detail="Order not found")
    photo_bytes = await file.read()
    store.save_photo(id, photo_bytes, max_dim=1280)
    return {"ok": True, "photo_url": f"/api/orders/{id}/photo"}

@app.get("/api/orders/{id}/photo")
def get_order_photo(id: str):
    photo_bytes = store.get_photo(id)
    if not photo_bytes:
        raise HTTPException(status_code=404, detail="Photo not found")
    return Response(content=photo_bytes, media_type="image/jpeg")

@app.post("/api/orders/{id}/upload-audio")
async def upload_order_audio(id: str, role: str = Form(...), file: UploadFile = File(...)):
    o = store.get_order(id)
    if not o:
        raise HTTPException(status_code=404, detail="Order not found")
    audio_bytes = await file.read()
    store.save_audio(id, role, audio_bytes)
    return {"ok": True}

@app.get("/api/orders/{id}/audio/{role}")
def get_order_audio(id: str, role: str):
    audio_bytes = store.get_audio(id, role)
    if not audio_bytes:
        raise HTTPException(status_code=404, detail="Audio not found")
    return Response(content=audio_bytes, media_type="audio/webm")

# ==========================================
# Legacy Bookings API (For Tests Compatibility)
# ==========================================


@app.get("/health")
@app.get("/api/health")
def health():
    return {"ok": True}

@app.post("/api/demo/reset")
def reset_demo():
    store.reset_demo()
    return {"ok": True}

@app.get("/api/bookings", response_model=List[BookingSummaryItem])
def list_bookings():
    return store.list_bookings()

@app.post("/api/bookings", response_model=Booking)
def create_booking(payload: Dict[str, Any] = Body(default={})):
    sender_lang = payload.get("senderLang", "en")
    booking = store.create_booking(sender_lang)
    return booking

@app.get("/api/bookings/{id}", response_model=Booking)
def get_booking(id: str, role: Optional[str] = None):
    b = store.get_booking(id)
    if not b:
        raise HTTPException(status_code=404, detail="Booking not found")
    return b

@app.post("/api/bookings/{id}/turn", response_model=TurnResponse)
async def process_turn(
    id: str,
    text: Optional[str] = Form(None),
    audio: Optional[UploadFile] = File(None)
):
    b = store.get_booking(id)
    if not b:
        raise HTTPException(status_code=404, detail="Booking not found")

    transcript = text or ""
    if audio:
        audio_bytes = await audio.read()
        store.save_audio(id, "sender", audio_bytes)
        if not transcript:
            # Fallback transcript description if audio was uploaded without ASR
            transcript = "Audio note received from sender"

    b.turnCount += 1
    updated_slots = parse_slots_dynamically(transcript, b.slots, b.senderLang)
    b.slots = updated_slots
    
    missing = get_missing_slots(b.slots)
    next_q = get_next_question(missing, b.senderLang)
    done = len(missing) == 0

    if done:
        b.summaryText = generate_summary(b.slots, b.senderLang)
        b.summaryEn = generate_summary(b.slots, "en")
        b.status = "AWAITING_RECEIVER"
    else:
        b.status = "DRAFT"

    store.save_booking(b)

    return TurnResponse(
        turn=b.turnCount,
        transcript=transcript,
        slots=b.slots,
        missing=missing,
        nextQuestion=next_q,
        done=done,
        confidence="high"
    )

@app.patch("/api/bookings/{id}/slots", response_model=Booking)
def patch_slots(id: str, patch_data: Dict[str, Any] = Body(...)):
    b = store.get_booking(id)
    if not b:
        raise HTTPException(status_code=404, detail="Booking not found")

    for k, v in patch_data.items():
        if hasattr(b.slots, k):
            setattr(b.slots, k, v)

    missing = get_missing_slots(b.slots)
    if not missing:
        b.summaryText = generate_summary(b.slots, b.senderLang)
        b.summaryEn = generate_summary(b.slots, "en")
        if b.status == "DRAFT":
            b.status = "AWAITING_RECEIVER"

    store.save_booking(b)
    return b

@app.post("/api/bookings/{id}/receiver/directions", response_model=ReceiverDirectionsResponse)
async def set_receiver_directions(
    id: str,
    text: Optional[str] = Form(None),
    lang: Optional[str] = Form(None),
    audio: Optional[UploadFile] = File(None)
):
    b = store.get_booking(id)
    if not b:
        raise HTTPException(status_code=404, detail="Booking not found")

    transcript = text or ""
    if audio:
        audio_bytes = await audio.read()
        store.save_audio(id, "receiver", audio_bytes)
        if not transcript:
            transcript = "Mandir ke peeche, neela gate, doosri gali"

    if lang:
        b.receiver.lang = lang

    directions_text, landmarks = parse_landmarks(transcript)
    b.receiver.directionsText = directions_text
    b.receiver.directionsEn = directions_text
    b.receiver.landmarks = landmarks
    b.status = "BOOKED" # Receiver input complete -> Booked with OTP & Rider Ravi!

    store.save_booking(b)

    return ReceiverDirectionsResponse(
        transcript=transcript,
        directionsText=directions_text,
        directionsEn=directions_text,
        landmarks=landmarks,
        confidence="high"
    )

@app.get("/api/bookings/{id}/rider/view", response_model=RiderViewResponse)
def get_rider_view(id: str, lang: str = "en"):
    b = store.get_booking(id)
    if not b:
        raise HTTPException(status_code=404, detail="Booking not found")

    pickup_spot = b.slots.pickupSpot or "Doorstep"
    item = b.slots.item or "Parcel"
    pickup_text = f"Pick up {item} at {pickup_spot}."
    
    if b.receiver.landmarks:
        drop_text = ", ".join(b.receiver.landmarks)
    elif b.receiver.directionsText:
        drop_text = b.receiver.directionsText
    else:
        drop_text = b.slots.destination or "Destination area"

    return RiderViewResponse(
        bookingId=b.bookingId,
        status=b.status,
        lang=lang,
        riderName=b.rider.name if b.rider else "Ravi",
        pickupText=pickup_text,
        dropText=drop_text,
        itemLook=b.slots.itemLook,
        hasPhoto=b.hasPhoto,
        hasSenderAudio=b.hasSenderAudio,
        hasReceiverAudio=b.hasReceiverAudio,
        hasRescueAudio=b.hasRescueAudio,
        rescue=b.rescue,
        receiverPhone=b.slots.receiverPhone,
        receiverName=b.slots.receiverName
    )

@app.post("/api/bookings/{id}/rider/query", response_model=RiderQueryResponse)
def rider_query(id: str, payload: Dict[str, Any] = Body(...)):
    b = store.get_booking(id)
    if not b:
        raise HTTPException(status_code=404, detail="Booking not found")

    query = payload.get("query", "")
    lang = payload.get("lang", "en")

    answer, from_booking, is_missing = answer_rider_query(query, lang, b)
    return RiderQueryResponse(
        answer=answer,
        fromBooking=from_booking,
        isMissing=is_missing
    )

@app.post("/api/bookings/{id}/rescue/request")
def request_rescue(id: str):
    b = store.get_booking(id)
    if not b:
        raise HTTPException(status_code=404, detail="Booking not found")

    if not b.rescue:
        b.rescue = RescueInfo()
    b.rescue.state = "REQUESTED"
    store.save_booking(b)
    return {"ok": True, "booking": b}

@app.post("/api/bookings/{id}/rescue/note")
async def rescue_note(
    id: str,
    text: Optional[str] = Form(None),
    lang: Optional[str] = Form("te"),
    riderLang: Optional[str] = Form("hi"),
    audio: Optional[UploadFile] = File(None)
):
    b = store.get_booking(id)
    if not b:
        raise HTTPException(status_code=404, detail="Booking not found")

    note_text = text or ""
    if audio:
        audio_bytes = await audio.read()
        store.save_audio(id, "rescue", audio_bytes)
        if not note_text:
            note_text = "Main gate band hai, back gate se aao, guard ko Flat 204 bolo"

    translated = translate_rescue_live(note_text, lang or "te", riderLang or "hi")
    
    if not b.rescue:
        b.rescue = RescueInfo()
    b.rescue.state = "NOTE_READY"
    b.rescue.lang = lang
    b.rescue.instruction = note_text
    b.rescue.instructionEn = translated

    store.save_booking(b)
    return {"ok": True, "booking": b}

@app.post("/api/bookings/{id}/rescue/redirect")
def rescue_redirect(
    id: str,
    payload: Dict[str, Any] = Body(...)
):
    b = store.get_booking(id)
    if not b:
        raise HTTPException(status_code=404, detail="Booking not found")

    option = payload.get("option", "security")
    detail = payload.get("detail", "")
    receiver_lang = payload.get("lang", "te")
    rider_lang = payload.get("riderLang", "hi")

    translated = translate_rescue_live(option, receiver_lang, rider_lang)

    if not b.rescue:
        b.rescue = RescueInfo()
    b.rescue.state = "NOTE_READY"
    b.rescue.redirect = RescueRedirect(
        option=option,
        detail=detail or option,
        detailTranslated=translated
    )

    store.save_booking(b)
    return {"ok": True, "booking": b}

@app.post("/api/bookings/{id}/otp/verify")
def verify_otp(id: str, payload: Dict[str, Any] = Body(...)):
    b = store.get_booking(id)
    if not b:
        raise HTTPException(status_code=404, detail="Booking not found")

    entered = payload.get("otp", "").strip()
    if entered == b.otp:
        b.status = "DELIVERED"
        store.save_booking(b)
        return {"ok": True, "delivered": True, "message": "Delivery completed successfully!"}
    return {"ok": False, "delivered": False, "message": "Incorrect OTP"}

@app.post("/api/bookings/{id}/status")
def update_status(id: str, payload: Dict[str, Any] = Body(...)):
    b = store.get_booking(id)
    if not b:
        raise HTTPException(status_code=404, detail="Booking not found")

    new_status = payload.get("status")
    if new_status in ["PICKED_UP", "AT_DROP", "DELIVERED", "CANCELLED"]:
        b.status = new_status
        store.save_booking(b)
        return {"ok": True, "status": b.status}
    raise HTTPException(status_code=400, detail="Invalid status")

@app.post("/api/bookings/{id}/photo")
async def upload_photo(id: str, photo: UploadFile = File(...)):
    b = store.get_booking(id)
    if not b:
        raise HTTPException(status_code=404, detail="Booking not found")

    photo_bytes = await photo.read()
    store.save_photo(id, photo_bytes, max_dim=1280)
    return {"ok": True, "hasPhoto": True}

@app.get("/api/bookings/{id}/photo")
def get_photo(id: str):
    photo_bytes = store.get_photo(id)
    if not photo_bytes:
        raise HTTPException(status_code=404, detail="Photo not found")
    return Response(content=photo_bytes, media_type="image/jpeg")

@app.get("/api/bookings/{id}/audio/{role}")
def get_audio(id: str, role: str):
    audio_bytes = store.get_audio(id, role)
    if not audio_bytes:
        raise HTTPException(status_code=404, detail="Audio clip not found")
    return Response(content=audio_bytes, media_type="audio/wav")
