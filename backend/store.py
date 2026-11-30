import os
import threading
import uuid
import random
from typing import Dict, List, Optional
from PIL import Image

from models import Booking, Slots, ReceiverInfo, RiderInfo, RescueInfo, BookingSummaryItem, Order

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

class BookingStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._counter = 0
        self._bookings: Dict[str, Booking] = {}
        self._orders: Dict[str, Order] = {}
        self._audio_store: Dict[str, Dict[str, bytes]] = {} # id -> role -> bytes
        self._photo_store: Dict[str, bytes] = {} # id -> bytes

    def reset_demo(self):
        with self._lock:
            self._bookings.clear()
            self._orders.clear()
            self._audio_store.clear()
            self._photo_store.clear()
            self._counter = 0

    def create_order(
        self,
        order_type: str = "Parcel",
        address: str = "Banjara Hills, Hyderabad",
        sender_lang: str = "hi",
        receiver_lang: str = "te",
        rider_lang: str = "hi"
    ) -> Order:
        with self._lock:
            self._counter += 1
            order_id = f"WAY-{random.randint(1000, 9999)}"
            otp_code = str(random.randint(1000, 9999))
            
            # Instant-Booked for Food / Groceries / Bike-taxi
            if order_type in ["Food", "Groceries", "Bike-taxi"]:
                status = "Booked"
                sender_details = {
                    "item": f"{order_type} delivery",
                    "pickup_spot": "Store / Restaurant pickup point",
                    "recognition": f"{order_type} packaging",
                    "other_items": "None",
                    "receiver_name": "Priya",
                    "receiver_phone": "9876543210",
                    "destination": address
                }
                receiver_steps = [
                    "Near main gate entrance",
                    "Take lift to 2nd floor",
                    "Door on the left side"
                ]
            else:
                status = "Draft"
                sender_details = {
                    "item": "not given",
                    "pickup_spot": "not given",
                    "recognition": "not given",
                    "other_items": "not given",
                    "receiver_name": "not given",
                    "receiver_phone": "not given",
                    "destination": address
                }
                receiver_steps = []

            order = Order(
                id=order_id,
                order_type=order_type,
                address=address,
                status=status,
                sender_lang=sender_lang,
                receiver_lang=receiver_lang,
                rider_lang=rider_lang,
                sender_details=sender_details,
                receiver_steps=receiver_steps,
                otp=otp_code,
                rider_name="Ravi"
            )
            self._orders[order_id] = order

            # Also create corresponding Booking representation
            slots = Slots(
                item=None if sender_details["item"] == "not given" else sender_details["item"],
                pickupSpot=None if sender_details["pickup_spot"] == "not given" else sender_details["pickup_spot"],
                itemLook=None if sender_details["recognition"] == "not given" else sender_details["recognition"],
                otherItemsNearby=None if sender_details["other_items"] == "not given" else sender_details["other_items"],
                receiverName=None if sender_details["receiver_name"] == "not given" else sender_details["receiver_name"],
                receiverPhone=None if sender_details["receiver_phone"] == "not given" else sender_details["receiver_phone"],
                destination=address
            )
            b = Booking(
                bookingId=order_id,
                status="BOOKED" if status == "Booked" else "DRAFT",
                senderLang=sender_lang,
                slots=slots,
                receiver=ReceiverInfo(lang=receiver_lang, landmarks=receiver_steps),
                rider=RiderInfo(name="Ravi"),
                otp=otp_code
            )
            self._bookings[order_id] = b

            return order

    def get_order(self, order_id: str) -> Optional[Order]:
        with self._lock:
            order = self._orders.get(order_id)
            if not order and order_id in self._bookings:
                # Synthesize Order from Booking
                b = self._bookings[order_id]
                order = Order(
                    id=b.bookingId,
                    order_type="Parcel",
                    address=b.slots.destination or "Destination area",
                    status="Delivered" if b.status == "DELIVERED" else ("Booked" if b.status == "BOOKED" else ("Awaiting receiver" if b.status == "AWAITING_RECEIVER" else "Draft")),
                    sender_lang=b.senderLang,
                    receiver_lang=b.receiver.lang,
                    rider_lang="hi",
                    sender_details={
                        "item": b.slots.item or "not given",
                        "pickup_spot": b.slots.pickupSpot or "not given",
                        "recognition": b.slots.itemLook or "not given",
                        "other_items": b.slots.otherItemsNearby or "not given",
                        "receiver_name": b.slots.receiverName or "not given",
                        "receiver_phone": b.slots.receiverPhone or "not given",
                        "destination": b.slots.destination or "not given",
                    },
                    sender_summary=b.summaryText,
                    receiver_steps=b.receiver.landmarks,
                    otp=b.otp or "4829",
                    has_sender_audio=b.hasSenderAudio,
                    has_receiver_audio=b.hasReceiverAudio,
                    has_rescue_audio=b.hasRescueAudio,
                    photo_url=f"/api/orders/{b.bookingId}/photo" if b.hasPhoto else None,
                    rider_name=b.rider.name if b.rider else "Ravi"
                )
                self._orders[order_id] = order
            return order

    def save_order(self, order: Order):
        with self._lock:
            self._orders[order.id] = order
            # Mirror into Booking
            b = self._bookings.get(order.id)
            if b:
                if order.status == "Delivered": b.status = "DELIVERED"
                elif order.status == "Booked": b.status = "BOOKED"
                elif order.status == "Picked up": b.status = "PICKED_UP"
                elif order.status == "At drop": b.status = "AT_DROP"
                elif order.status == "Awaiting receiver": b.status = "AWAITING_RECEIVER"
                if order.sender_details:
                    b.slots.item = None if order.sender_details.get("item") == "not given" else order.sender_details.get("item")
                    b.slots.pickupSpot = None if order.sender_details.get("pickup_spot") == "not given" else order.sender_details.get("pickup_spot")
                    b.slots.itemLook = None if order.sender_details.get("recognition") == "not given" else order.sender_details.get("recognition")
                    b.slots.otherItemsNearby = None if order.sender_details.get("other_items") == "not given" else order.sender_details.get("other_items")
                    b.slots.receiverName = None if order.sender_details.get("receiver_name") == "not given" else order.sender_details.get("receiver_name")
                    b.slots.receiverPhone = None if order.sender_details.get("receiver_phone") == "not given" else order.sender_details.get("receiver_phone")
                    b.slots.destination = None if order.sender_details.get("destination") == "not given" else order.sender_details.get("destination")
                if order.receiver_steps:
                    b.receiver.landmarks = order.receiver_steps
                    b.receiver.directionsText = ", ".join(order.receiver_steps)


    def list_bookings(self) -> List[BookingSummaryItem]:
        with self._lock:
            items = []
            for b in self._bookings.values():
                items.append(BookingSummaryItem(
                    bookingId=b.bookingId,
                    status=b.status,
                    receiverName=b.slots.receiverName,
                    item=b.slots.item
                ))
            return items

    def create_booking(self, sender_lang: str = "en") -> Booking:
        with self._lock:
            self._counter += 1
            bid = f"b-{self._counter}"
            booking = Booking(
                bookingId=bid,
                status="DRAFT",
                senderLang=sender_lang,
                slots=Slots(), # Completely blank, unscripted
                turnCount=0,
                receiver=ReceiverInfo(lang="te" if sender_lang != "te" else "hi"),
                rider=RiderInfo(name="Ravi"),
                otp=str(random.randint(1000, 9999)),
                rescue=RescueInfo()
            )
            self._bookings[bid] = booking
            return booking

    def get_booking(self, booking_id: str) -> Optional[Booking]:
        with self._lock:
            return self._bookings.get(booking_id)

    def save_booking(self, booking: Booking):
        with self._lock:
            self._bookings[booking.bookingId] = booking

    def save_audio(self, booking_id: str, role: str, audio_bytes: bytes):
        with self._lock:
            if booking_id not in self._audio_store:
                self._audio_store[booking_id] = {}
            self._audio_store[booking_id][role] = audio_bytes
            
            b = self._bookings.get(booking_id)
            if b:
                if role == "sender":
                    b.hasSenderAudio = True
                elif role == "receiver":
                    b.hasReceiverAudio = True
                elif role == "rescue":
                    b.hasRescueAudio = True
            
            o = self._orders.get(booking_id)
            if o:
                if role == "sender":
                    o.has_sender_audio = True
                elif role == "receiver":
                    o.has_receiver_audio = True
                elif role == "rescue":
                    o.has_rescue_audio = True

    def get_audio(self, booking_id: str, role: str) -> Optional[bytes]:
        with self._lock:
            return self._audio_store.get(booking_id, {}).get(role)

    def save_photo(self, booking_id: str, photo_bytes: bytes, max_dim: int = 1280):
        temp_in = os.path.join(UPLOAD_DIR, f"temp_{uuid.uuid4().hex}.jpg")
        temp_out = os.path.join(UPLOAD_DIR, f"photo_{booking_id}.jpg")
        with open(temp_in, "wb") as f:
            f.write(photo_bytes)
        
        try:
            with Image.open(temp_in) as img:
                img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
                img.save(temp_out, format="JPEG", quality=85)
            with open(temp_out, "rb") as f:
                compressed_bytes = f.read()
        except Exception as e:
            print(f"Error compressing image: {e}")
            compressed_bytes = photo_bytes
        finally:
            if os.path.exists(temp_in):
                os.remove(temp_in)
            if os.path.exists(temp_out):
                os.remove(temp_out)

        with self._lock:
            self._photo_store[booking_id] = compressed_bytes
            b = self._bookings.get(booking_id)
            if b:
                b.hasPhoto = True
            o = self._orders.get(booking_id)
            if o:
                o.photo_url = f"/api/orders/{booking_id}/photo"

    def get_photo(self, booking_id: str) -> Optional[bytes]:
        with self._lock:
            return self._photo_store.get(booking_id)

store = BookingStore()
