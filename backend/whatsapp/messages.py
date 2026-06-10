from twilio.rest import Client
from backend.config import settings

_twilio_client = None


def _get_client() -> Client | None:
    global _twilio_client
    if _twilio_client:
        return _twilio_client
    if settings.twilio_account_sid and settings.twilio_auth_token:
        _twilio_client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
        return _twilio_client
    return None


def send_whatsapp_message(to: str, body: str) -> bool:
    client = _get_client()
    if not client:
        print(f"[MOCK] WhatsApp to {to}: {body}")
        return True

    try:
        from_number = f"whatsapp:{settings.twilio_whatsapp_number}"
        to_number = f"whatsapp:{to}"
        client.messages.create(body=body, from_=from_number, to=to_number)
        return True
    except Exception as e:
        print(f"[WHATSAPP ERROR] {e}")
        return False
