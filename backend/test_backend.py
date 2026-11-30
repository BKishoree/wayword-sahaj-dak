import unittest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

class TestSahajDakBackend(unittest.TestCase):
    def test_01_health(self):
        res = client.get("/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"ok": True})

    def test_02_create_and_turn(self):
        # 1. Create booking
        res = client.post("/api/bookings", json={"senderLang": "hi"})
        self.assertEqual(res.status_code, 200)
        data = res.json()
        bid = data["bookingId"]
        self.assertTrue(bid.startswith("b-"))

        # 2. Process turn (natural speech with 5 slots)
        speech_text = "Darwaze ke paas neela cover rakha hai, usme documents hain, Banjara Hills mein Priya ko dena hai."
        res = client.post(f"/api/bookings/{bid}/turn", data={"text": speech_text})
        self.assertEqual(res.status_code, 200)
        turn_data = res.json()
        slots = turn_data["slots"]
        self.assertEqual(slots["item"], "Documents")
        self.assertEqual(slots["itemLook"], "Neela Cover")
        self.assertEqual(slots["receiverName"], "Priya")
        self.assertEqual(slots["destination"], "Banjara Hills")
        self.assertIn("receiverPhone", turn_data["missing"])
        self.assertFalse(turn_data["done"])

        # 3. Supply missing phone number
        res = client.post(f"/api/bookings/{bid}/turn", data={"text": "Priya ka phone number 9876543210 hai aur aas paas aur koi nahi"})
        self.assertEqual(res.status_code, 200)
        turn2 = res.json()
        self.assertEqual(turn2["slots"]["receiverPhone"], "9876543210")
        self.assertTrue(turn2["done"])

        # 4. Check status advanced to AWAITING_RECEIVER
        res = client.get(f"/api/bookings/{bid}")
        self.assertEqual(res.status_code, 200)
        b = res.json()
        self.assertEqual(b["status"], "AWAITING_RECEIVER")
        self.assertIsNotNone(b["summaryText"])

    def test_03_receiver_directions_and_booking(self):
        # Create fresh booking
        res = client.post("/api/bookings", json={"senderLang": "te"})
        bid = res.json()["bookingId"]

        # Receiver provides landmark directions
        res = client.post(
            f"/api/bookings/{bid}/receiver/directions",
            data={"text": "Mandir ke peeche, neela gate, doosri gali", "lang": "te"}
        )
        self.assertEqual(res.status_code, 200)
        rec_data = res.json()
        self.assertEqual(len(rec_data["landmarks"]), 3)

        # Check booking is now BOOKED with rider Ravi
        res = client.get(f"/api/bookings/{bid}")
        b = res.json()
        self.assertEqual(b["status"], "BOOKED")
        self.assertEqual(b["rider"]["name"], "Ravi")
        self.assertIsNotNone(b["otp"])

    def test_04_rider_query_15_words(self):
        res = client.post("/api/bookings", json={"senderLang": "hi"})
        bid = res.json()["bookingId"]
        client.post(
            f"/api/bookings/{bid}/receiver/directions",
            data={"text": "Mandir ke peeche, neela gate, doosri gali", "lang": "hi"}
        )

        # 1. Ask known landmark question
        res = client.post(
            f"/api/bookings/{bid}/rider/query",
            json={"query": "Neela gate kahan hai?", "lang": "hi"}
        )
        self.assertEqual(res.status_code, 200)
        ans_data = res.json()
        self.assertTrue(ans_data["fromBooking"])
        words = ans_data["answer"].split()
        self.assertLessEqual(len(words), 15) # Must be <= 15 words!

        # 2. Ask unknown/missing question ("Kaunsi manzil?")
        res = client.post(
            f"/api/bookings/{bid}/rider/query",
            json={"query": "Kaunsi manzil?", "lang": "hi"}
        )
        self.assertEqual(res.status_code, 200)
        missing_ans = res.json()
        self.assertFalse(missing_ans["fromBooking"])
        self.assertTrue(missing_ans["isMissing"])
        self.assertEqual(missing_ans["answer"], "Yeh booking mein nahi hai.")

    def test_05_rescue_flow_and_otp(self):
        res = client.post("/api/bookings", json={"senderLang": "hi"})
        b_data = res.json()
        bid = b_data["bookingId"]
        otp = b_data["otp"]

        # Rider triggers rescue
        res = client.post(f"/api/bookings/{bid}/rescue/request")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["booking"]["rescue"]["state"], "REQUESTED")

        # Receiver provides rescue note (e.g. "Main gate band hai, back gate se aao, guard ko Flat 204 bolo")
        # translated to Tamil for Tamil rider
        res = client.post(
            f"/api/bookings/{bid}/rescue/note",
            data={"text": "Main gate band hai, back gate se aao, guard ko Flat 204 bolo", "lang": "hi", "riderLang": "ta"}
        )
        self.assertEqual(res.status_code, 200)
        rescue_b = res.json()["booking"]["rescue"]
        self.assertEqual(rescue_b["state"], "NOTE_READY")
        self.assertIn("Flat 204", rescue_b["instructionEn"]) # Numbers preserved

        # Verify OTP
        res = client.post(f"/api/bookings/{bid}/otp/verify", json={"otp": otp})
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.json()["delivered"])

        # Check status is DELIVERED
        res = client.get(f"/api/bookings/{bid}")
        self.assertEqual(res.json()["status"], "DELIVERED")

if __name__ == "__main__":
    unittest.main()
