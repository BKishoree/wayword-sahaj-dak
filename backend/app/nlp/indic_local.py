"""Deterministic Indic Natural Language Processing & Translation Engine (Layer 2).
Supports English, Hindi, Telugu, Tamil, and Kannada with street accents,
colloquial phrasing, and strict preservation of names, numbers, and landmarks.
"""

from __future__ import annotations
import re
from typing import List, Tuple, Optional, Dict
from app.models import Slots, Booking
from app.nlp.dictionaries import (
    SLOT_QUESTIONS,
    RIDER_MISSING_ANSWERS,
    RESCUE_OPTION_TRANSLATIONS,
    RESCUE_OPTION_ALIASES,
    PHRASE_TRANSLATIONS,
    DIGIT_WORDS,
)

# Canonical slot order
SLOT_ORDER = [
    "item",
    "pickupSpot",
    "itemLook",
    "otherItemsNearby",
    "receiverName",
    "receiverPhone",
    "destination",
]

# Common Indian delivery items
KNOWN_ITEMS = [
    "laptop charger", "charger", "laptop", "documents", "document", "medicines", "medicine",
    "keys", "key", "tiffin box", "tiffin", "clothes", "book", "books", "parcel", "packet",
    "glasses", "chashma", "phone", "mobile", "food", "envelope", "files", "file",
    "dawaai", "dastavej", "chaabi", "dabba", "khana", "kapde", "kitaab",
    "mandulu", "thalalu", "pusthakam", "marunthu", "saavi", "puthagam", "aushadhi", "beega"
]

# Common Indian pickup spots
KNOWN_SPOTS = [
    "shoe rack", "main gate", "gate", "door", "front door", "darwaza", "security guard",
    "guard", "reception", "table", "porch", "balcony", "stairs", "lobby", "lift",
    "darwaze ke paas", "gate ke paas", "shoe rack ke upar", "bahar", "table par"
]

# Common packaging / look keywords
LOOK_CONTAINERS = [
    "cover", "bag", "box", "packet", "envelope", "pouch", "folder", "parcel",
    "thaili", "lifafa", "dabba", "sanchi"
]

LOOK_COLORS = [
    "yellow", "blue", "red", "white", "black", "green", "brown", "orange",
    "neela", "peela", "lal", "safed", "kala", "hara", "bhura",
    "neelam", "pasupu", "tella", "karuppu", "manjal", "vella", "haladi", "bili"
]


def extract_phone_number(text: str) -> Optional[str]:
    """Extracts a valid 10-digit Indian phone number (starting with 6, 7, 8, or 9).
    Also supports spaced digits, +91 prefix, and spoken digit words.
    """
    # 1. Check direct 10-digit match
    direct_match = re.search(r'(?:\+91[\-\s]?)?([6-9]\d{9})\b', text)
    if direct_match:
        return direct_match.group(1)

    # 2. Check spaced digits like 9 8 4 7 1 2 3 4 5 6 or 98471 23456
    cleaned = re.sub(r'[\s\-\(\)]', '', text)
    spaced_match = re.search(r'(?:(?:\+91)|0)?([6-9]\d{9})\b', cleaned)
    if spaced_match:
        return spaced_match.group(1)

    # 3. Check spoken digit words
    words = re.findall(r'[a-zA-Z]+', text.lower())
    digits_found = []
    for w in words:
        if w in DIGIT_WORDS:
            digits_found.append(DIGIT_WORDS[w])
    if len(digits_found) >= 10:
        joined = "".join(digits_found)
        phone_m = re.search(r'([6-9]\d{9})', joined)
        if phone_m:
            return phone_m.group(1)

    return None


def extract_receiver_name(text: str) -> Optional[str]:
    """Extracts receiver name preserving case and honorifics (e.g. Priya, Sharma ji, Ravi)."""
    # Patterns like: "send to Priya", "deliver to Rajesh Kumar", "give to Ravi"
    patterns = [
        r'(?:send to|deliver to|give to|hand over to|handover to|give it to)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)',
        r'(?:receiver is|receiver name is|for)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)',
        r'([A-Za-z]+(?:\s+ji|\s+garu|\s+sir|\s+madam)?)\s+(?:ko|ki|ke liye|kku|ge|gariki|ku)\s+(?:dena|de do|hand over|deliver|ivvandi|kodunga|kodi)',
    ]
    for pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            name = m.group(1).strip()
            # Ignore false positives
            if name.lower() not in ["the", "my", "this", "home", "door", "send", "give", "flat", "gate", "none"]:
                return name.title() if len(name.split()) == 1 else name

    # Common Indian names heuristic if short text
    common_names = ["priya", "ravi", "rajesh", "sharma ji", "sharmaji", "anita", "suresh", "deepak", "kavita", "rahul", "amit", "sneha", "pooja"]
    words = text.strip().split()
    if len(words) <= 3:
        lower_text = text.strip().lower()
        for name in common_names:
            if name in lower_text:
                return text.strip().title()

    return None


def extract_other_items_nearby(text: str) -> Optional[str]:
    """Detects 'None' / 'Nothing' in English/Hindi/Telugu/Tamil/Kannada or specific nearby items."""
    lower = text.lower()

    # Negation phrases meaning 'None'
    none_markers = [
        "none", "no other items", "nothing else", "no other item", "nothing nearby", "no items",
        "koi aur nahi", "kuch nahi", "bas yahi", "aur kuch nahi", "koi dusra nahi", "kuch aur nahi",
        "inkem ledu", "marokati ledu", "ledu", "idi okkate",
        "veru ethuvum illai", "illai", "ithu mattum thaan",
        "bere enu illa", "illa", "idu maathra", "no"
    ]
    for marker in none_markers:
        if re.search(r'\b' + re.escape(marker) + r'\b', lower):
            return "None"

    # Specific items described nearby
    nearby_match = re.search(r'(?:beside it|nearby|next to it|along with it|aur paas mein|pakkana|arugil)\s+([A-Za-z0-9\s]+?)(?:,|\.|$)', text, re.IGNORECASE)
    if nearby_match:
        res = nearby_match.group(1).strip()
        if len(res) > 2 and res.lower() not in ["none", "nothing", "no"]:
            return res

    return None


def extract_destination(text: str) -> Optional[str]:
    """Extracts destination area, apartment, or address (e.g. Banjara Hills, Flat 204)."""
    # Look for Flat / Apartment / Area indicators
    patterns = [
        r'(?:destination is|deliver at|deliver to|location is|reach|address is)\s+([A-Za-z0-9\s,\-#]+?)(?=(?:phone|\b\d{10}\b|receiver|$))',
        r'((?:Flat\s*\d+|Apt\s*\d+|House\s*\d+|Sector\s*\d+)[A-Za-z0-9\s,\-#]+)',
        r'(?:at|in)\s+([A-Z][a-z0-9]+(?:\s+[A-Z][a-z0-9]+)+(?:,\s*[A-Za-z]+)?)',
    ]
    for pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            dest = m.group(1).strip()
            # Clean up trailing punctuation
            dest = re.sub(r'[,.\s]+$', '', dest)
            if len(dest) > 3 and dest.lower() not in ["the door", "the home", "reception", "gate", "none"]:
                return dest

    # Check for well-known Indian localities
    localities = [
        "banjara hills", "jubilee hills", "gachibowli", "hitech city", "madhapur", "kondapur",
        "koramangala", "indiranagar", "hsr layout", "whitefield", "jayanagar", "mg road",
        "t nagar", "anna nagar", "velachery", "adyar", "mylapore",
        "andheri", "bandra", "powai", "juhu", "worli", "dadar", "connaught place", "rohini"
    ]
    lower = text.lower()
    for loc in localities:
        if loc in lower:
            # Look around locality for flat or number
            flat_m = re.search(r'(Flat\s*\d+[,\s]+)?' + re.escape(loc), text, re.IGNORECASE)
            if flat_m:
                return flat_m.group(0).strip().title()
            return loc.title()

    return None


def extract_item(text: str) -> Optional[str]:
    """Extracts the item to be sent."""
    lower = text.lower()

    # 1. Check known items
    for item in KNOWN_ITEMS:
        if re.search(r'\b' + re.escape(item) + r'\b', lower):
            # Normalize common names
            if item in ["laptop charger", "charger"]: return "Laptop charger"
            if item in ["documents", "document", "dastavej"]: return "Documents"
            if item in ["medicines", "medicine", "dawaai", "mandulu", "marunthu", "aushadhi"]: return "Medicines"
            if item in ["keys", "key", "chaabi", "saavi", "beega"]: return "Keys"
            if item in ["tiffin box", "tiffin", "dabba"]: return "Tiffin box"
            if item in ["clothes", "kapde"]: return "Clothes"
            if item in ["book", "books", "kitaab", "pusthakam", "puthagam", "pusthaka"]: return "Book"
            return item.capitalize()

    # 2. Check phrase patterns
    patterns = [
        r'(?:send|sending|contains|carrying|bhejna hai|pampali|anuppanum|kalisabeku)\s+([A-Za-z0-9\s]+?)(?=\s+(?:kept|near|next to|outside|at|to|in a|with|,|\.|$))',
        r'(?:i want to send|please pick up|parcel contains)\s+([A-Za-z0-9\s]{3,25})',
    ]
    for pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            item = m.group(1).strip()
            if item.lower() not in ["a", "an", "the", "this", "my", "some"]:
                return item.capitalize()

    return None


def extract_pickup_spot(text: str) -> Optional[str]:
    """Extracts exact pickup spot."""
    patterns = [
        r'(?:kept on|kept at|kept in|kept near|near the|near|outside the|outside|next to|at the|on the)\s+([A-Za-z0-9\s]+?)(?=(?:,|\.|\s+(?:white|black|blue|yellow|in a|looks like|with|to|phone|$)))',
        r'([A-Za-z0-9\s]+?\s+(?:shoe rack|main gate|door|reception|table|guard|balcony|porch))',
        r'([A-Za-z0-9\s]+?\s+(?:ke paas|ke upar|par|daggara|meeda|arugil|hattira|mele))',
    ]
    for pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            spot = m.group(1).strip()
            if len(spot) > 2 and spot.lower() not in ["the", "my", "this", "flat"]:
                return spot

    lower = text.lower()
    for spot in KNOWN_SPOTS:
        if spot in lower:
            return spot.capitalize()

    return None


def extract_item_look(text: str) -> Optional[str]:
    """Extracts how to recognise the item (e.g. 'yellow envelope with red ribbon', 'blue cover')."""
    # Matches patterns like "yellow envelope with red ribbon", "in a blue cover", "neela cover"
    pattern = r'(?:in a|looks like|recognise it by|in)?\s*([A-Za-z0-9\s]+?\s+(?:cover|bag|box|packet|envelope|pouch|folder|thaili|lifafa|dabba|sanchi))(?:\s+with\s+[A-Za-z0-9\s]+?)?(?=(?:,|\.|\s+(?:to|phone|$)))'
    m = re.search(pattern, text, re.IGNORECASE)
    if m:
        look = m.group(0).strip()
        # Clean leading words
        look = re.sub(r'^(?:in a|in|looks like)\s+', '', look, flags=re.IGNORECASE).strip()
        if len(look) > 2:
            return look

    # Check color + container combinations
    lower = text.lower()
    for color in LOOK_COLORS:
        for container in LOOK_CONTAINERS:
            combo = f"{color} {container}"
            if combo in lower:
                return combo

    return None


def extract_slots_local(text: str, current_slots: Slots) -> Slots:
    """Extracts all 7 slots deterministically from input text."""
    updated = current_slots.model_copy()

    # 1. Phone number (highest precision)
    phone = extract_phone_number(text)
    if phone:
        updated.receiverPhone = phone

    # 2. Other items nearby
    if not updated.otherItemsNearby:
        nearby = extract_other_items_nearby(text)
        if nearby:
            updated.otherItemsNearby = nearby

    # 3. Receiver Name
    if not updated.receiverName:
        name = extract_receiver_name(text)
        if name:
            updated.receiverName = name

    # 4. Destination
    if not updated.destination:
        dest = extract_destination(text)
        if dest:
            updated.destination = dest

    # 5. Item
    if not updated.item:
        item = extract_item(text)
        if item:
            updated.item = item

    # 6. Pickup Spot
    if not updated.pickupSpot:
        spot = extract_pickup_spot(text)
        if spot:
            updated.pickupSpot = spot

    # 7. Item Look
    if not updated.itemLook:
        look = extract_item_look(text)
        if look:
            updated.itemLook = look

    # Fallback: if only one slot is missing and user inputs a direct answer
    missing = get_missing_slots(updated)
    clean_text = text.strip()
    if len(missing) == 1:
        single_slot = missing[0]
        if single_slot == "item" and not updated.item:
            updated.item = clean_text
        elif single_slot == "pickupSpot" and not updated.pickupSpot:
            updated.pickupSpot = clean_text
        elif single_slot == "itemLook" and not updated.itemLook:
            updated.itemLook = clean_text
        elif single_slot == "otherItemsNearby" and not updated.otherItemsNearby:
            updated.otherItemsNearby = clean_text if clean_text.lower() not in ["no", "none", "kuch nahi"] else "None"
        elif single_slot == "receiverName" and not updated.receiverName and not re.search(r'\d{5,}', clean_text):
            updated.receiverName = clean_text.title()
        elif single_slot == "receiverPhone" and not updated.receiverPhone:
            digits = re.sub(r'\D', '', clean_text)
            if len(digits) == 10:
                updated.receiverPhone = digits
        elif single_slot == "destination" and not updated.destination:
            updated.destination = clean_text
    elif not updated.item and len(clean_text) > 2 and not re.search(r'\d{5,}', clean_text):
        # Initial turn where user just states the item: "Laptop charger"
        updated.item = clean_text.capitalize()

    return updated


def get_missing_slots(slots: Slots) -> List[str]:
    """Returns list of missing slot names in order."""
    missing = []
    for slot_name in SLOT_ORDER:
        val = getattr(slots, slot_name)
        if not val or str(val).strip() == "":
            missing.append(slot_name)
    return missing


def get_slot_question(slot: str, lang: str = "en") -> str:
    """Returns the question for a given missing slot in the specified language."""
    lang_dict = SLOT_QUESTIONS.get(lang, SLOT_QUESTIONS["en"])
    return lang_dict.get(slot, f"Please provide details for {slot}.")


def extract_landmark_directions(text: str) -> Tuple[List[str], str, str]:
    """Extracts up to 3 landmark steps from receiver directions.
    Returns (landmarks, directions_text, directions_en).
    """
    clean = text.strip()
    # Split by common sentence or step dividers
    dividers = r'[,;\.\n]+|\s+(?:then|fir|phir|tarvata|aduthu|aamele|and then|and)\s+'
    parts = [p.strip() for p in re.split(dividers, clean, flags=re.IGNORECASE) if len(p.strip()) > 3]

    landmarks = parts[:3] if parts else [clean]
    directions_text = clean
    directions_en = translate_indic_local(clean, target_lang="en")

    return landmarks, directions_text, directions_en


def translate_indic_local(text: str, target_lang: str, source_lang: str = "en") -> str:
    """Local deterministic translation preserving names, numbers, and landmarks verbatim.
    Supports en, hi, te, ta, kn.
    """
    if not text or target_lang == source_lang:
        return text

    target_lang = target_lang if target_lang in PHRASE_TRANSLATIONS else "en"
    if target_lang == "en":
        # Translate to English: if text is Hindi/mixed, translate common structures
        translated = text
        # Common translations
        replacements = [
            (r'\bmain gate band hai\b', 'Main gate is closed'),
            (r'\bback gate se aao\b', 'come from back gate'),
            (r'\bguard ko\b', 'tell guard'),
            (r'\bbolo\b', 'tell'),
            (r'\blift se\b', 'take lift to'),
            (r'\bmanzil\b', 'floor'),
            (r'\bdarwaze ke paas\b', 'near the door'),
            (r'\bshoe rack ke upar\b', 'on the shoe rack'),
            (r'\bkoi aur nahi\b', 'None'),
            (r'\bkuch nahi\b', 'None'),
        ]
        for pattern, repl in replacements:
            translated = re.sub(pattern, repl, translated, flags=re.IGNORECASE)
        return translated

    # Translating from English (or mixed) to target Indic language
    dict_map = PHRASE_TRANSLATIONS.get(target_lang, {})

    # Check whole-sentence matches first
    if text in dict_map:
        return dict_map[text]

    result = text
    # Replace key phrases while preserving names, numbers, landmarks
    for en_phrase, indic_phrase in dict_map.items():
        if en_phrase.lower() in result.lower():
            result = re.sub(re.escape(en_phrase), indic_phrase, result, flags=re.IGNORECASE)

    return result


def answer_rider_query_local(query: str, booking: Booking, rider_lang: str = "en") -> Tuple[str, str, bool]:
    """Answers rider query in ONE sentence of 15 words or fewer strictly from booking data.
    If missing (e.g. 'Kaunsi manzil?'), returns 'Yeh booking mein nahi hai' and canAskReceiver=True.
    Returns (answer_text, answer_en, answered_from_booking).
    """
    q_lower = query.strip().lower()

    # 1. Pickup spot query
    if any(k in q_lower for k in ["spot", "pickup", "kept", "pick", "kahan rakha", "kahan se", "ekkada"]):
        if booking.slots.pickupSpot:
            ans_en = f"Pickup spot is {booking.slots.pickupSpot}."
            ans_text = translate_indic_local(ans_en, target_lang=rider_lang)
            return ans_text, ans_en, True

    # 2. Item or Recognition query
    if any(k in q_lower for k in ["item", "look", "color", "colour", "parcel", "recognise", "pehechan", "kaisa dikhta"]):
        item = booking.slots.item or "parcel"
        look = f" ({booking.slots.itemLook})" if booking.slots.itemLook else ""
        ans_en = f"Collect {item}{look}."
        ans_text = translate_indic_local(ans_en, target_lang=rider_lang)
        return ans_text, ans_en, True

    # 3. Nearby items query
    if any(k in q_lower for k in ["nearby", "other", "aur saman", "pass mein", "daggara"]):
        nearby = booking.slots.otherItemsNearby or "None"
        ans_en = f"Other items nearby: {nearby}."
        ans_text = translate_indic_local(ans_en, target_lang=rider_lang)
        return ans_text, ans_en, True

    # 4. Destination / directions / landmark query
    if any(k in q_lower for k in ["direction", "landmark", "gate", "reach", "rasta", "kahan jana", "drop", "flat", "address"]):
        dirs = booking.receiver.directionsText or booking.slots.destination
        if dirs:
            ans_en = f"Directions: {dirs}."
            ans_text = translate_indic_local(ans_en, target_lang=rider_lang)
            return ans_text, ans_en, True

    # 5. Receiver name / phone query
    if any(k in q_lower for k in ["receiver", "kise dena", "who to deliver", "phone", "number"]):
        name = booking.slots.receiverName or "Receiver"
        phone = booking.slots.receiverPhone or "on file"
        ans_en = f"Deliver to {name}, phone {phone}."
        ans_text = translate_indic_local(ans_en, target_lang=rider_lang)
        return ans_text, ans_en, True

    # Missing from booking! Strict constraint:
    # Must answer "Yeh booking mein nahi hai" (or rider lang) and offer receiver call.
    ans_text = RIDER_MISSING_ANSWERS.get(rider_lang, RIDER_MISSING_ANSWERS["hi"])
    ans_en = RIDER_MISSING_ANSWERS["en"]
    return ans_text, ans_en, False


def process_rescue_note_local(note_text: str, receiver_lang: str = "hi", rider_lang: str = "en") -> Tuple[str, str, str]:
    """Processes rescue note from receiver, extracting instructions and translating to rider language."""
    clean = note_text.strip()
    instruction_en = translate_indic_local(clean, target_lang="en", source_lang=receiver_lang)
    instruction_rider = translate_indic_local(instruction_en, target_lang=rider_lang, source_lang="en")
    return clean, instruction_en, instruction_rider


def translate_rescue_redirect_local(option_key: str, detail: str = "", rider_lang: str = "en") -> Tuple[str, str]:
    """Translates rescue redirect preset and user details into rider's language."""
    canonical_key = RESCUE_OPTION_ALIASES.get(option_key.lower(), option_key)
    opts = RESCUE_OPTION_TRANSLATIONS.get(canonical_key, {})
    option_translated = opts.get(rider_lang, opts.get("en", canonical_key))

    detail_translated = ""
    if detail:
        detail_translated = translate_indic_local(detail, target_lang=rider_lang)

    combined = f"{option_translated}: {detail_translated}" if detail_translated else option_translated
    return canonical_key, combined
