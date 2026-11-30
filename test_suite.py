import os
import sys
import unittest

# Point to backend directory
BACKEND_DIR = os.path.join(os.path.dirname(__file__), "backend")
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "frontend")
sys.path.insert(0, BACKEND_DIR)

from fastapi.testclient import TestClient
from main import app
from engine import (
    parse_slots_locally, get_missing_slots, get_next_question,
    generate_summary, parse_landmarks, answer_rider_query, translate_rescue
)
from models import Slots, Booking, ReceiverInfo, RiderInfo

client = TestClient(app)

class TestWaywordComprehensiveSuite(unittest.TestCase):
    
    # ==========================================================
    # 1. Indic Language & 7-Slot Extraction Engine Tests
    # ==========================================================
    def test_01_hindi_sender_slot_extraction(self):
        """Verifies Hindi speech extracts 5 slots and leaves 2 missing."""
        text = "Darwaze ke paas neela cover rakha hai, usme documents hain, Banjara Hills mein Priya ko dena hai."
        slots = parse_slots_locally(text, Slots())
        
        self.assertEqual(slots.item, "Documents")
        self.assertEqual(slots.itemLook, "Neela Cover")
        self.assertEqual(slots.pickupSpot, "Darwaze ke paas (Near the door)")
        self.assertEqual(slots.receiverName, "Priya")
        self.assertEqual(slots.destination, "Banjara Hills")
        
        missing = get_missing_slots(slots)
        self.assertIn("receiverPhone", missing)
        self.assertIn("otherItemsNearby", missing)

    def test_02_follow_up_missing_question_generation(self):
        """Verifies the engine generates short missing questions one-by-one."""
        text = "Darwaze ke paas neela cover rakha hai, usme documents hain, Banjara Hills mein Priya ko dena hai."
        slots = parse_slots_locally(text, Slots())
        missing = get_missing_slots(slots)
        
        q_hi = get_next_question(missing, "hi")
        self.assertIsNotNone(q_hi)
        # Should ask for other items nearby
        self.assertIn("saamaan", q_hi)

    def test_03_receiver_landmark_parsing_max_3_steps(self):
        """Verifies receiver input converts into at most 3 numbered steps."""
        text = "Mandir ke peeche, neela gate, doosri gali"
        directions_text, landmarks = parse_landmarks(text)
        
        self.assertLessEqual(len(landmarks), 3)
        self.assertEqual(landmarks[0], "Mandir ke peeche")
        self.assertEqual(landmarks[1], "neela gate")
        self.assertEqual(landmarks[2], "doosri gali")

    # ==========================================================
    # 2. Strict Rider 15-Word Constraint & Safety Tests
    # ==========================================================
    def test_04_rider_qa_15_word_constraint(self):
        """Verifies rider answers never exceed 15 words."""
        b = Booking(
            bookingId="test-1",
            receiver=ReceiverInfo(landmarks=["Mandir ke peeche", "neela gate", "doosri gali"]),
            slots=Slots(item="Documents", pickupSpot="Doorstep", itemLook="Blue cover")
        )
        answer, from_booking, is_missing = answer_rider_query("Neela gate kahan hai?", "hi", b)
        
        self.assertTrue(from_booking)
        self.assertFalse(is_missing)
        words = answer.split()
        self.assertLessEqual(len(words), 15, f"Answer exceeded 15 words: '{answer}' ({len(words)} words)")

    def test_05_rider_missing_detail_strict_rejection(self):
        """Verifies missing details return 'Yeh booking mein nahi hai' and never hallucinate."""
        b = Booking(
            bookingId="test-2",
            receiver=ReceiverInfo(landmarks=["Near the blue gate"]),
            slots=Slots()
        )
        answer, from_booking, is_missing = answer_rider_query("Kaunsi manzil?", "hi", b)
        
        self.assertFalse(from_booking)
        self.assertTrue(is_missing)
        self.assertEqual(answer, "Yeh booking mein nahi hai.")

    # ==========================================================
    # 3. Delivery Rescue Cross-Lingual Translation Tests
    # ==========================================================
    def test_06_delivery_rescue_translation_to_tamil(self):
        """Verifies Hindi rescue voice note translates to Tamil for a Tamil rider while preserving Flat 204."""
        hindi_note = "Main gate band hai, back gate se aao, guard ko Flat 204 bolo"
        tamil_translated = translate_rescue(hindi_note, "hi", "ta")
        
        self.assertIn("Flat 204", tamil_translated, "Flat number must stay verbatim!")
        self.assertIn("gate", tamil_translated)

    def test_07_delivery_rescue_preset_translation(self):
        """Verifies the 4 preset rescue actions map across languages."""
        translated_sec = translate_rescue("security", "en", "hi")
        self.assertIn("Security guard", translated_sec)

    # ==========================================================
    # 4. Full API Lifecycle & OTP Verification
    # ==========================================================
    def test_08_full_api_handover_flow(self):
        """Tests complete lifecycle: create -> turn -> landmarks -> rescue -> OTP verify."""
        # 1. Create booking
        res = client.post("/api/bookings", json={"senderLang": "hi"})
        self.assertEqual(res.status_code, 200)
        b = res.json()
        bid = b["bookingId"]
        otp = b["otp"]

        # 2. Turn with sender details
        client.post(
            f"/api/bookings/{bid}/turn",
            data={"text": "Darwaze ke paas neela cover rakha hai, usme documents hain, Banjara Hills mein Priya ko dena hai."}
        )

        # 3. Supply missing phone number
        client.post(
            f"/api/bookings/{bid}/turn",
            data={"text": "Priya ka phone number 9876543210 hai, aas paas koi saamaan nahi hai"}
        )

        # 4. Receiver gives directions
        res = client.post(
            f"/api/bookings/{bid}/receiver/directions",
            data={"text": "Mandir ke peeche, neela gate, doosri gali", "lang": "te"}
        )
        self.assertEqual(res.status_code, 200)

        # 5. Check BOOKED state & OTP
        res = client.get(f"/api/bookings/{bid}")
        self.assertEqual(res.json()["status"], "BOOKED")
        self.assertEqual(res.json()["rider"]["name"], "Ravi")

        # 6. Verify with incorrect OTP -> fails
        res = client.post(f"/api/bookings/{bid}/otp/verify", json={"otp": "0000"})
        self.assertFalse(res.json()["delivered"])

        # 7. Verify with correct OTP -> completes delivery
        res = client.post(f"/api/bookings/{bid}/otp/verify", json={"otp": otp})
        self.assertTrue(res.json()["delivered"])

        # 8. Check final status
        res = client.get(f"/api/bookings/{bid}")
        self.assertEqual(res.json()["status"], "DELIVERED")

    # ==========================================================
    # 5. Wispr Green Theme CSS Audit
    # ==========================================================
    def test_09_wispr_theme_css_tokens(self):
        """Verifies that index.css contains the Wispr green tokens and >= 56px touch buttons."""
        css_path = os.path.join(FRONTEND_DIR, "src", "index.css")
        self.assertTrue(os.path.exists(css_path), "index.css must exist")
        
        with open(css_path, "r", encoding="utf-8") as f:
            css = f.read()

        # Check Wispr colors
        self.assertIn("#0f1a14", css, "Must include Wispr dark emerald background")
        self.assertIn("#122018", css, "Must include Wispr container background")
        self.assertIn("#16261d", css, "Must include Wispr card background")
        self.assertIn("#233d30", css, "Must include Wispr border color")
        self.assertIn("#10b981", css, "Must include Wispr primary emerald")
        self.assertIn("#ef4444", css, "Must include Wispr ruby rescue color")

        # Check button min-height >= 56px for motorcycle rider gloves
        self.assertIn("56px", css, "Must include 56px touch target sizing")

if __name__ == "__main__":
    unittest.main()
