import os
import re
import json
import urllib.request
import urllib.parse
from typing import Tuple, List, Optional, Dict
from models import Slots, Booking

TRANSLATION_CACHE: Dict[str, str] = {}

# Live Dynamic Translation via Indic / Google Translate Gateway (with Caching & Instant English Bypass)
def translate_dynamic(text: str, src_lang: str, tgt_lang: str) -> str:
    """Dynamically translates any arbitrary sentence with instant in-memory caching."""
    if not text or not text.strip():
        return text
    if src_lang == tgt_lang or (src_lang == "en" and tgt_lang == "en"):
        return text

    cache_key = f"{src_lang}->{tgt_lang}:{text.strip()}"
    if cache_key in TRANSLATION_CACHE:
        return TRANSLATION_CACHE[cache_key]

    # Map language codes
    lang_map = {
        "en": "en",
        "hi": "hi",
        "te": "te",
        "ta": "ta",
        "kn": "kn"
    }
    sl = lang_map.get(src_lang, "auto")
    tl = lang_map.get(tgt_lang, "en")

    try:
        url = (
            f"https://translate.googleapis.com/translate_a/single?client=gtx"
            f"&sl={sl}&tl={tl}&dt=t&q=" + urllib.parse.quote(text.strip())
        )
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=1.5) as response:
            data = json.loads(response.read().decode("utf-8"))
            if data and data[0]:
                translated = "".join([segment[0] for segment in data[0] if segment and segment[0]]).strip()
                TRANSLATION_CACHE[cache_key] = translated
                return translated
    except Exception as e:
        pass

    # Instant Fallback: preserve original text so nothing is lost or delayed
    TRANSLATION_CACHE[cache_key] = text
    return text


# Unscripted Question Templates in 5 Languages
SLOT_QUESTIONS = {
    "item": {
        "en": "What item are you sending?",
        "hi": "Aap kya bhej rahe hain?",
        "te": "Meeru emi pampisthunnaaru?",
        "ta": "Neengal enna porul anuppugireergal?",
        "kn": "Neevu yava vasthuvannu kalisuthiddeera?"
    },
    "pickupSpot": {
        "en": "Where is the parcel placed?",
        "hi": "Parcel kahan rakha hai?",
        "te": "Parcel ekkada pettaru?",
        "ta": "Parcel enge vaithirukkeergal?",
        "kn": "Parcel elli ittideera?"
    },
    "itemLook": {
        "en": "How can the rider recognize it? Color or bag?",
        "hi": "Rider ise kaise pehchaane? Rang ya cover?",
        "te": "Rider deenni ela gurthinchaali? Rangu leda cover?",
        "ta": "Rider idhai eppadi kandupidipar? Niram alladhu cover?",
        "kn": "Rider idannu hege gurutisabahudu? Banna athava cover?"
    },
    "otherItemsNearby": {
        "en": "Are there any other items nearby?",
        "hi": "Aur koi saamaan paas mein hai?",
        "te": "Daggarlo inka emainaa saamaanlu unnaayaa?",
        "ta": "Pakkathula vera edhavadhu porutkal irukka?",
        "kn": "Hattiradalli bere enaadaru vasthugalu iveya?"
    },
    "receiverName": {
        "en": "Who is the receiver?",
        "hi": "Receiver ka naam kya hai?",
        "te": "Receiver peru enti?",
        "ta": "Receiver peyar enna?",
        "kn": "Receiver hesaru enu?"
    },
    "receiverPhone": {
        "en": "What is the receiver's phone number?",
        "hi": "Receiver ka phone number kya hai?",
        "te": "Receiver phone number cheppandi?",
        "ta": "Receiver-in phone number enna?",
        "kn": "Receiver phone number heyli?"
    },
    "destination": {
        "en": "Where should this be delivered?",
        "hi": "Yeh kahan deliver karna hai? Destination area?",
        "te": "Deenni ekkada deliver cheyaali? Destination area?",
        "ta": "Idhai enge deliver seiyyanum? Destination area?",
        "kn": "Idannu elli deliver maadabeku? Destination area?"
    }
}

CONFIRM_SUMMARY_TEMPLATES = {
    "en": "{recognition}, {item}, {pickup_spot}, for {receiver_name}, {destination}. Is this correct?",
    "hi": "{recognition}, {item}, {pickup_spot}, {receiver_name} ko, {destination}. Sahi hai?",
    "te": "{recognition}, {item}, {pickup_spot}, {receiver_name} ki, {destination}. Saripoyindhaa?",
    "ta": "{recognition}, {item}, {pickup_spot}, {receiver_name} kku, {destination}. Sariyaanadhaa?",
    "kn": "{recognition}, {item}, {pickup_spot}, {receiver_name} ge, {destination}. Sariyaagideya?"
}

MISSING_INFO_RESPONSES = {
    "en": "This is not in the booking.",
    "hi": "Yeh booking mein nahi hai.",
    "te": "Idi booking lo ledu.",
    "ta": "Idhu booking-il illai.",
    "kn": "Idu booking nalli illa."
}

def extract_phone(text: str) -> Optional[str]:
    # Extract any 10-digit mobile number
    clean = re.sub(r'[\s\-]', '', text)
    m = re.search(r'\b[6-9]\d{9}\b', clean)
    if m:
        return m.group(0)
    digits = re.findall(r'\d+', text)
    joined = "".join(digits)
    if len(joined) == 10 and joined[0] in '6789':
        return joined
    return None

def parse_slots_dynamically(raw_text: str, current: Slots, sender_lang: str = "en") -> Slots:
    """
    Truly unscripted, dynamic slot extractor that works on ANY spoken sentence,
    ANY item, ANY address, and ANY recognition cue.
    """
    s = current.model_copy()
    if not raw_text or not raw_text.strip():
        return s

    # 1. Phone number check (language agnostic)
    phone = extract_phone(raw_text)
    if phone:
        s.receiverPhone = phone

    # 2. Get English semantic translation for cross-lingual structural parsing
    text_en = raw_text
    if sender_lang != "en":
        text_en = translate_dynamic(raw_text, sender_lang, "en")
    
    lowered_raw = raw_text.lower()
    lowered_en = text_en.lower()

    # 3. Dynamic Pickup Spot (extracts ANY mentioned location: door, gate, shoe rack, reception, table, floor 3, etc.)
    spot_match = re.search(
        r'(?:near|at|by|on|outside|inside|beside|in front of)\s+(?:the\s+)?([a-zA-Z0-9\s]{3,30}?)(?:,|\.|\band\b|\bhas\b|\bcontains\b|\bit has\b|\bto\b|\bfor\b|$)',
        lowered_en
    )
    if spot_match and not s.pickupSpot:
        candidate_spot = spot_match.group(1).strip()
        if candidate_spot not in ["door", "documents", "it", "box"]:
            s.pickupSpot = candidate_spot.title()
    if not s.pickupSpot:
        # Check native patterns (darwaza, gummam, kadhavu, baagilu, etc.)
        if any(w in lowered_raw for w in ["darwaz", "door", "gummam", "kadhavu", "baagil", "entrance"]):
            s.pickupSpot = "Near the door"
        elif any(w in lowered_raw for w in ["shoe", "rack", "joota", "chappal"]):
            s.pickupSpot = "Near the shoe rack"
        elif any(w in lowered_raw for w in ["reception", "desk", "counter", "security"]):
            s.pickupSpot = "At the reception desk"

    # 4. Dynamic Item (extracts ANY item: charger, medicines, keys, documents, lunchbox, clothes, camera, parcel, etc.)
    item_match = re.search(
        r'(?:contains|inside it|inside is|having|it has|sending|to send|item is)\s+(?:a\s+|an\s+|the\s+)?([a-zA-Z0-9\s]{3,25}?)(?:,|\.|\band\b|\bto\b|\bfor\b|\bin\b|\bat\b|$)',
        lowered_en
    )
    if item_match and not s.item:
        cand_item = item_match.group(1).strip()
        if len(cand_item) > 2 and cand_item not in ["it", "there", "blue", "door"]:
            s.item = cand_item.title()
            
    if not s.item:
        # Check direct nouns in sentence
        for common_noun in ["documents", "document", "charger", "medicines", "medicine", "keys", "key", "tiffin", "lunchbox", "clothes", "laptop", "file", "box", "package"]:
            if common_noun in lowered_en or common_noun in lowered_raw:
                s.item = common_noun.title()
                break

    if not s.item:
        item_fallback = re.search(
            r'(?:there is|there are|has)\s+(?:a\s+|an\s+|the\s+)?([a-zA-Z0-9\s]{3,25}?)(?:,|\.|\band\b|\bto\b|\bfor\b|\bin\b|\bat\b|$)',
            lowered_en
        )
        if item_fallback:
            cand = item_fallback.group(1).strip()
            if cand not in ["it", "there", "door"] and not any(c in cand for c in ["near", "door", "cover", "blue"]):
                s.item = cand.title()

    # 5. Dynamic Item Look / Recognition (color, bag, envelope, box, physical trait)
    look_match = re.search(
        r'\b(blue|red|yellow|green|white|black|brown|pink|orange|neela|lal|peela|hara|safed|kala)\s+([a-zA-Z]{3,15})\b',
        lowered_raw + " " + lowered_en
    )
    if look_match and not s.itemLook:
        s.itemLook = f"{look_match.group(1).title()} {look_match.group(2).title()}"
    elif not s.itemLook:
        container_match = re.search(r'\b(cover|envelope|bag|pouch|box|packet|carton|suitcase|parcel|dabba)\b', lowered_en)
        if container_match:
            s.itemLook = f"{container_match.group(1).title()}"

    # 6. Dynamic Receiver Name (detects any person's name)
    name_match = re.search(
        r'(?:give to|deliver to|send to|hand over to|for|to)\s+([A-Z][a-z]+|[a-z]{3,15})(?:\s+in|\s+at|\s+who|\.|\,|$)',
        text_en
    )
    if name_match and not s.receiverName:
        cand_name = name_match.group(1).strip().title()
        if cand_name.lower() not in ["the", "door", "blue", "documents", "parcel", "him", "her", "someone", "security"]:
            s.receiverName = cand_name
    if not s.receiverName:
        # Direct Hindi/Indic pattern (ko dena / ki ivvali)
        hi_name_m = re.search(r'([a-zA-Z]+)\s+ko\s+(?:dena|deliver)', raw_text)
        if hi_name_m:
            s.receiverName = hi_name_m.group(1).title()

    # 7. Dynamic Destination (ANY city, neighbourhood, colony, road)
    dest_match = re.search(
        r'(?:in|at|destination)\s+([A-Z][a-zA-Z\s]{2,25}?)(?:,|\.|\bfor\b|\bto\b|$)',
        text_en
    )
    if dest_match and not s.destination:
        cand_dest = dest_match.group(1).strip().title()
        if cand_dest.lower() not in ["the", "door", "blue", "cover", "box", "house", "room"]:
            s.destination = cand_dest
    if not s.destination:
        # Check raw text for common Indian locality endings (Hills, Nagar, Layout, Town, City, Street, Road)
        area_m = re.search(r'([a-zA-Z\s]+(?:hills|nagar|layout|town|city|colony|road|gali|street|chowk))', lowered_raw)
        if area_m:
            s.destination = area_m.group(1).strip().title()

    # 8. Dynamic Other Items Nearby
    if any(phrase in lowered_en or phrase in lowered_raw for phrase in ["no other", "nothing else", "none", "only this", "aur koi nahi", "inko em ledu"]):
        s.otherItemsNearby = "None (Only this item)"
    elif any(phrase in lowered_en for phrase in ["nearby", "beside", "next to", "along with"]):
        other_m = re.search(r'(?:nearby|beside it|next to it|along with it)\s+([a-zA-Z0-9\s]{3,25}?)(?:,|\.|$)', lowered_en)
        if other_m:
            s.otherItemsNearby = other_m.group(1).strip().title()

    return s

def get_missing_slots(slots: Slots) -> List[str]:
    all_slots = ["item", "pickupSpot", "itemLook", "otherItemsNearby", "receiverName", "receiverPhone", "destination"]
    return [field for field in all_slots if not getattr(slots, field)]

def get_next_question(missing: List[str], lang: str) -> Optional[str]:
    if not missing:
        return None
    field = missing[0]
    q_dict = SLOT_QUESTIONS.get(field, {})
    return q_dict.get(lang, q_dict.get("en", "Please provide more details."))

def generate_summary(slots: Slots, lang: str = "hi") -> str:
    recognition = slots.itemLook or "Parcel"
    item = slots.item or "Item"
    pickup_spot = slots.pickupSpot or "Doorstep"
    receiver_name = slots.receiverName or "Receiver"
    destination = slots.destination or "Destination"

    template = CONFIRM_SUMMARY_TEMPLATES.get(lang, CONFIRM_SUMMARY_TEMPLATES["en"])
    return template.format(
        recognition=recognition,
        item=item,
        pickup_spot=pickup_spot,
        receiver_name=receiver_name,
        destination=destination
    )

def parse_landmarks(text: str) -> Tuple[str, List[str]]:
    """Splits receiver's unscripted landmark description into up to 3 clean steps."""
    raw_parts = [p.strip() for p in re.split(r'[,;.\n]+|\band\b|\baur\b|\bmariyu\b', text) if p.strip()]
    landmarks = raw_parts[:3] if raw_parts else [text.strip()]
    directions_text = ", ".join(landmarks)
    return directions_text, landmarks

def answer_rider_query(query: str, lang: str, booking: Booking) -> Tuple[str, bool, bool]:
    """
    Answers rider queries strictly from booking context in 15 words or fewer.
    If missing, returns 'Yeh booking mein nahi hai' and sets isMissing=True.
    """
    q_lowered = query.lower()

    # Check for missing details (e.g. floor, flat number, gate code)
    missing_triggers = ["manzil", "floor", "flour", "which floor", "kaunsi manzil", "ye floor", "flat number", "flat kaunsa", "lift"]
    if any(mt in q_lowered for mt in missing_triggers):
        ans = MISSING_INFO_RESPONSES.get(lang, MISSING_INFO_RESPONSES["en"])
        return ans, False, True

    # Landmark query
    if any(k in q_lowered for k in ["gate", "mandir", "temple", "gali", "lane", "kahan", "where", "ekkada", "enge", "elli"]):
        if booking.receiver.landmarks:
            combined = ", ".join(booking.receiver.landmarks)
            words = combined.split()
            if len(words) > 15:
                combined = " ".join(words[:15]) + "."
            # Translate to rider language if needed
            translated_ans = translate_dynamic(combined, booking.receiver.lang, lang)
            t_words = translated_ans.split()
            if len(t_words) > 15:
                translated_ans = " ".join(t_words[:15]) + "."
            return translated_ans, True, False

    # Item query
    if any(k in q_lowered for k in ["item", "kya", "what", "packet", "parcel", "colour", "look"]):
        item = booking.slots.item or "Parcel"
        look = booking.slots.itemLook or ""
        spot = booking.slots.pickupSpot or "pickup spot"
        ans = f"{look} {item} at {spot}.".strip()
        ans_translated = translate_dynamic(ans, "en", lang)
        words = ans_translated.split()
        return " ".join(words[:15]), True, False

    # Default fallback: First landmark from booking, strictly <= 15 words
    if booking.receiver.landmarks:
        first_step = booking.receiver.landmarks[0]
        step_translated = translate_dynamic(first_step, booking.receiver.lang, lang)
        words = step_translated.split()
        return " ".join(words[:15]), True, False

    return MISSING_INFO_RESPONSES.get(lang, MISSING_INFO_RESPONSES["en"]), False, True

def translate_rescue_live(text: str, from_lang: str, to_lang: str) -> str:
    """Translates rescue messages dynamically while preserving flat numbers and names."""
    if not text:
        return text
    if from_lang == to_lang:
        return text

    # Standard presets translated cleanly
    preset_labels = {
        "LEAVE_WITH_SECURITY": "Leave with security or security guard at reception.",
        "GIVE_TO_NEIGHBOUR": "Give to neighbour.",
        "WAIT_5_MIN": "Please wait 5 minutes, I am coming down right away.",
        "NEW_LOCATION": "Please bring to new drop location across the street."
    }
    input_text = preset_labels.get(text, text)

    flat_matches = re.findall(r'\bFlat\s+\d+\b', input_text, re.IGNORECASE)

    # Use real dynamic translation
    translated = translate_dynamic(input_text, from_lang, to_lang)

    # Ensure verbatim preservation of critical numbers and flat designations
    for fm in flat_matches:
        digits = re.search(r'\d+', fm).group(0)
        # Check if digits exist but word was translated (e.g. 204 பிளாட், 204 फ्लैट)
        pattern = rf'\b{digits}\s*(?:பிளாட்|flat|फ्लेट|फ्लैट|ఫ్లాట్|ಫ್ಲಾಟ್)\b'
        if re.search(pattern, translated, re.IGNORECASE):
            translated = re.sub(pattern, f"Flat {digits}", translated, flags=re.IGNORECASE)
        elif f"Flat {digits}" not in translated and fm not in translated:
            translated = f"{translated} (Flat {digits})"

    return translated

