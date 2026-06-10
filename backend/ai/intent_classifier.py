import json
from openai import OpenAI
from backend.config import settings


def _get_client():
    if settings.openai_api_key:
        return OpenAI(api_key=settings.openai_api_key)
    return None


INTENTS = [
    "greeting",
    "inquiry_services",
    "inquiry_price",
    "inquiry_hours",
    "inquiry_location",
    "book_appointment",
    "cancel_appointment",
    "modify_appointment",
    "feedback",
    "chat_human",
    "unknown",
]

INTENT_SYSTEM_PROMPT = """You are an intent classifier for a beauty salon WhatsApp bot.
Analyze the user's message and respond with ONLY a JSON object:
{
  "intent": "one_of_the_intents",
  "confidence": 0.0_to_1.0,
  "extracted_entities": {}
}

Intents:
- greeting: User says hello, hi, salam, etc.
- inquiry_services: User asks about available services
- inquiry_price: User asks about prices of specific services
- inquiry_hours: User asks about working hours
- inquiry_location: User asks about location/address
- book_appointment: User wants to book a new appointment
- cancel_appointment: User wants to cancel an existing appointment
- modify_appointment: User wants to change an existing appointment
- feedback: User wants to give feedback or rating
- chat_human: User insists on speaking to a human
- unknown: Can't determine intent

For book_appointment, modify_appointment and cancel_appointment,
extract entities like service_name, date, time if mentioned.
For inquiry_price, extract service_name if mentioned."""


def classify_intent(message: str) -> dict:
    client = _get_client()
    if not client:
        return _rule_based_classifier(message)

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": INTENT_SYSTEM_PROMPT},
                {"role": "user", "content": message},
            ],
            temperature=0.1,
            max_tokens=150,
            response_format={"type": "json_object"},
        )
        result = json.loads(response.choices[0].message.content)
        if result.get("intent") not in INTENTS:
            result["intent"] = "unknown"
        return result
    except Exception:
        return _rule_based_classifier(message)


def _rule_based_classifier(message: str) -> dict:
    msg = message.strip().lower()

    greetings = ["السلام", "مرحبا", "هلا", "hello", "hi", "صباح", "مساء", "أهلاً", "اهلا"]
    booking = ["حجز", "ابغى", "ابي", "أبي", "أبغى", "book", "موعد", "احجز"]
    cancel = ["إلغاء", "الغاء", "الغي", "ألغي", "cancel"]
    modify = ["تعديل", "اعدل", "غير", "تغيير", "أغير", "بدل", "modify"]
    price = ["سعر", "كم سعر", "price", "cost"]
    services = ["خدمات", "وش عندكم", "ايش عندكم", "الخدمات", "services"]
    hours = ["دوام", "وقت", "ساعة", "متى", "hours", "open"]
    location = ["عنوان", "مكان", "موقع", "فين", "location", "address"]
    feedback = ["تقييم", "رأي", "اقتراح", "شكوى", "feedback", "review"]
    human = ["موظف", "بشري", "human", "كلمني", "مكالمة"]

    if any(w in msg for w in greetings):
        return {"intent": "greeting", "confidence": 0.9, "extracted_entities": {}}
    if any(w in msg for w in feedback):
        return {"intent": "feedback", "confidence": 0.8, "extracted_entities": {}}
    if any(w in msg for w in cancel):
        return {"intent": "cancel_appointment", "confidence": 0.9, "extracted_entities": {}}
    if any(w in msg for w in modify):
        return {"intent": "modify_appointment", "confidence": 0.8, "extracted_entities": {}}
    if any(w in msg for w in booking):
        return {"intent": "book_appointment", "confidence": 0.9, "extracted_entities": {}}
    if any(w in msg for w in human):
        return {"intent": "chat_human", "confidence": 0.9, "extracted_entities": {}}
    if any(w in msg for w in price):
        return {"intent": "inquiry_price", "confidence": 0.8, "extracted_entities": {}}
    if any(w in msg for w in services):
        return {"intent": "inquiry_services", "confidence": 0.9, "extracted_entities": {}}
    if any(w in msg for w in hours):
        return {"intent": "inquiry_hours", "confidence": 0.9, "extracted_entities": {}}
    if any(w in msg for w in location):
        return {"intent": "inquiry_location", "confidence": 0.9, "extracted_entities": {}}

    return {"intent": "unknown", "confidence": 0.3, "extracted_entities": {}}
