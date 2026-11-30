"""Multilingual dictionary, questions, rescue presets, and localized strings for Wayword (Sahaj Dak).
Supported languages: en (English), hi (Hindi), te (Telugu), ta (Tamil), kn (Kannada)
"""

SUPPORTED_LANGUAGES = ["en", "hi", "te", "ta", "kn"]

SLOT_QUESTIONS = {
    "en": {
        "item": "What item would you like to send?",
        "pickupSpot": "Where is the item kept for pickup?",
        "itemLook": "How can the rider recognise your item?",
        "otherItemsNearby": "Are there other items or bags kept nearby?",
        "receiverName": "Who should receive this delivery?",
        "receiverPhone": "What is the receiver's 10-digit phone number?",
        "destination": "Where should this be delivered?",
    },
    "hi": {
        "item": "आप क्या भेजना चाहते हैं?",
        "pickupSpot": "सामान कहाँ रखा हुआ है?",
        "itemLook": "राइडर सामान को कैसे पहचानेगा?",
        "otherItemsNearby": "क्या आस-पास कोई और सामान भी रखा है?",
        "receiverName": "यह सामान किसे देना है?",
        "receiverPhone": "उनका 10-अंकों का फोन नंबर क्या है?",
        "destination": "यह कहाँ डिलीवर करना है?",
    },
    "te": {
        "item": "మీరు ఏమి పంపాలి అనుకుంటున్నారు?",
        "pickupSpot": "వస్తువు పికప్ కోసం ఎక్కడ ఉంచబడింది?",
        "itemLook": "రైడర్ మీ వస్తువును ఎలా గుర్తించాలి?",
        "otherItemsNearby": "దగ్గర్లో వేరే వస్తువులు లేదా బ్యాగులు ఏమైనా ఉన్నాయా?",
        "receiverName": "ఈ డెలివరీ ఎవరికి ఇవ్వాలి?",
        "receiverPhone": "వారి 10 అంకెల ఫోన్ నంబర్ ఏమిటి?",
        "destination": "ఇది ఎక్కడ డెలివరీ చేయాలి?",
    },
    "ta": {
        "item": "நீங்கள் என்ன அனுப்ப விரும்புகிறீர்கள்?",
        "pickupSpot": "பார்சல் எங்கே வைக்கப்பட்டுள்ளது?",
        "itemLook": "ரைடர் பார்சலை எப்படி அடையாளம் காண்பார்?",
        "otherItemsNearby": "அருகில் வேறு ஏதேனும் பார்சல்கள் உள்ளதா?",
        "receiverName": "இதை யாரிடம் டெலிவரி செய்ய வேண்டும்?",
        "receiverPhone": "அவர்களின் 10 இலக்க தொலைபேசி எண் என்ன?",
        "destination": "இதை எங்கே டெலிவரி செய்ய வேண்டும்?",
    },
    "kn": {
        "item": "ನೀವು ಏನು ಕಳುಹಿಸಲು ಬಯಸುತ್ತೀರಿ?",
        "pickupSpot": "ವಸ್ತು ಪಿಕಪ್ ಮಾಡಲು ಎಲ್ಲಿ ಇಡಲಾಗಿದೆ?",
        "itemLook": "ರೈಡರ್ ವಸ್ತುವನ್ನು ಹೇಗೆ ಗುರುತಿಸಬೇಕು?",
        "otherItemsNearby": "ಹತ್ತಿರದಲ್ಲಿ ಬೇರೆ ವಸ್ತುಗಳು ಅಥವಾ ಬ್ಯಾಗ್‌ಗಳು ಇವೆಯಾ?",
        "receiverName": "ಇದನ್ನು ಯಾರಿಗೆ ನೀಡಬೇಕು?",
        "receiverPhone": "ಅವರ 10 ಅಂಕಿಯ ಫೋನ್ ಸಂಖ್ಯೆ ಏನು?",
        "destination": "ಇದನ್ನು ಎಲ್ಲಿಗೆ ತಲುಪಿಸಬೇಕು?",
    },
}

RIDER_MISSING_ANSWERS = {
    "en": "This is not in the booking. You can call the receiver.",
    "hi": "Yeh booking mein nahi hai. Receiver ko call karein.",
    "te": "ఈ వివరాలు బుకింగ్‌లో లేవు. రిసీవర్‌కు కాల్ చేయవచ్చు.",
    "ta": "இது முன்பதிவில் இல்லை. பெறுநரை அழைக்கலாம்.",
    "kn": "ಇದು ಬುಕಿಂಗ್‌ನಲ್ಲಿ ಇಲ್ಲ. ರಿಸೀವರ್‌ಗೆ ಕರೆ ಮಾಡಬಹುದು.",
}

RESCUE_OPTION_TRANSLATIONS = {
    "LEAVE_WITH_SECURITY": {
        "en": "Leave with security guard",
        "hi": "सिक्योरिटी गार्ड के पास छोड़ दें",
        "te": "సెక్యూరిటీ వద్ద ఇవ్వండి",
        "ta": "பாதுகாவலரிடம் கொடுக்கவும்",
        "kn": "ಸೆಕ್ಯುರಿಟಿ ಬಳಿ ಕೊಡಿ",
    },
    "GIVE_TO_NEIGHBOUR": {
        "en": "Give to neighbour",
        "hi": "पड़ोसी को दे दें",
        "te": "పక్కింటి వారికి ఇవ్వండి",
        "ta": "அண்டை வீட்டாருக்கு கொடுக்கவும்",
        "kn": "ನೆರೆಹೊರೆಯವರಿಗೆ ಕೊಡಿ",
    },
    "WAIT_5_MIN": {
        "en": "Wait 5 minutes",
        "hi": "5 मिनट इंतज़ार करें, आ रहे हैं",
        "te": "5 నిమిషాలు వేచి ఉండండి",
        "ta": "5 நிமிடங்கள் காத்திருக்கவும்",
        "kn": "5 ನಿಮಿಷ ಕಾಯಿರಿ",
    },
    "NEW_LOCATION": {
        "en": "New drop location",
        "hi": "नई जगह पर आएं",
        "te": "కొత్త లొకేషన్ కు రండి",
        "ta": "புதிய இடத்திற்கு வரவும்",
        "kn": "ಹೊಸ ಸ್ಥಳಕ್ಕೆ ಬನ್ನಿ",
    },
}

# Synonyms for mapping short rescue options
RESCUE_OPTION_ALIASES = {
    "security": "LEAVE_WITH_SECURITY",
    "guard": "LEAVE_WITH_SECURITY",
    "leave_with_security": "LEAVE_WITH_SECURITY",
    "neighbour": "GIVE_TO_NEIGHBOUR",
    "neighbor": "GIVE_TO_NEIGHBOUR",
    "give_to_neighbour": "GIVE_TO_NEIGHBOUR",
    "wait": "WAIT_5_MIN",
    "wait_5_min": "WAIT_5_MIN",
    "5min": "WAIT_5_MIN",
    "new_location": "NEW_LOCATION",
    "new_drop_location": "NEW_LOCATION",
    "location": "NEW_LOCATION",
}

# Common phrase translations for templates and directions
PHRASE_TRANSLATIONS = {
    "hi": {
        "Pickup": "पिकअप",
        "Collect": "कलेक्ट करें",
        "Drop": "ड्रॉप",
        "Deliver to": "को डिलीवर करें",
        "at": "पर",
        "Look": "पहचान",
        "Nearby": "आस-पास",
        "None": "कोई नहीं",
        "Receiver": "पाने वाला",
        "Confirm?": "कन्फर्म करें?",
        "Main gate is closed, come from back gate, tell guard Flat 204": "मेन गेट बंद है, बैक गेट से आओ, गार्ड को फ्लैट 204 बोलो",
        "I am stuck at the gate": "मैं गेट पर अटका हूँ",
    },
    "te": {
        "Pickup": "పికప్",
        "Collect": "తీసుకోండి",
        "Drop": "డ్రాప్",
        "Deliver to": "కి డెలివరీ చేయండి",
        "at": "వద్ద",
        "Look": "గుర్తు",
        "Nearby": "దగ్గరలో",
        "None": "ఏమీ లేదు",
        "Receiver": "రిసీవర్",
        "Confirm?": "ధృవీకరించాలా?",
        "Main gate is closed, come from back gate, tell guard Flat 204": "మెయిన్ గేట్ మూసి ఉంది, వెనుక గేట్ నుండి రండి, గార్డుకు ఫ్లాట్ 204 చెప్పండి",
        "I am stuck at the gate": "నేను గేట్ వద్ద ఆగిపోయాను",
    },
    "ta": {
        "Pickup": "பிக்கப்",
        "Collect": "எடுக்கவும்",
        "Drop": "டெலிவரி",
        "Deliver to": "இடம் ஒப்படைக்கவும்",
        "at": "இல்",
        "Look": "அடையாளம்",
        "Nearby": "அருகில்",
        "None": "எதுவும் இல்லை",
        "Receiver": "பெறுநர்",
        "Confirm?": "உறுதிப்படுத்துவதா?",
        "Main gate is closed, come from back gate, tell guard Flat 204": "மெயின் கேட் மூடப்பட்டுள்ளது, பின் கேட் வழியாக வாருங்கள், காவலாளியிடம் பிளாட் 204 சொல்லுங்கள்",
        "I am stuck at the gate": "நான் கேட்டில் காத்திருக்கிறேன்",
    },
    "kn": {
        "Pickup": "ಪಿಕಪ್",
        "Collect": "ತೆಗೆದುಕೊಳ್ಳಿ",
        "Drop": "ಡ್ರಾಪ್",
        "Deliver to": "ಅವರಿಗೆ ತಲುಪಿಸಿ",
        "at": "ಬಳಿ",
        "Look": "ಗುರುತು",
        "Nearby": "ಹತ್ತಿರದಲ್ಲಿ",
        "None": "ಏನೂ ಇಲ್ಲ",
        "Receiver": "ರಿಸೀವರ್",
        "Confirm?": "ದೃಢೀಕರಿಸುವುದೇ?",
        "Main gate is closed, come from back gate, tell guard Flat 204": "ಮುಖ್ಯ ಗೇಟ್ ಮುಚ್ಚಿದೆ, ಹಿಂದಿನ ಗೇಟ್‌ನಿಂದ ಬನ್ನಿ, ಗಾರ್ಡ್‌ಗೆ ಫ್ಲ್ಯಾಟ್ 204 ಹೇಳಿ",
        "I am stuck at the gate": "ನಾನು ಗೇಟ್ ಬಳಿ ಸಿಲುಕಿದ್ದೇನೆ",
    },
}

DIGIT_WORDS = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
    "shunya": "0", "ek": "1", "do": "2", "teen": "3", "char": "4",
    "paanch": "5", "chhe": "6", "saat": "7", "aath": "8", "nau": "9",
    "sonna": "0", "onnu": "1", "rendu": "2", "moonu": "3", "naalu": "4",
    "anju": "5", "aaru": "6", "ezhu": "7", "ettu": "8", "ombodhu": "9",
    "okati": "1", "moodu": "3", "aidu": "5", "aaru_te": "6", "edu": "7",
    "enimidi": "8", "tommidi": "9",
    "ondu": "1", "eradu": "2", "mooru": "3", "naalku": "4", "aaydu": "5",
    "aaru_kn": "6", "elu": "7", "entu": "8", "ombattu": "9",
}
