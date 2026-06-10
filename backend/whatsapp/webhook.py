import json
import os
from sqlalchemy.orm import Session

from backend.database import SessionLocal
from backend.models import Customer, Appointment
from backend.ai.intent_classifier import classify_intent
from backend.ai.rag_engine import generate_response
from backend.booking.manager import (
    get_or_create_customer,
    get_services,
    get_upcoming_appointments,
    cancel_appointment,
    find_service_by_id,
    find_service_by_name,
    create_appointment,
    save_feedback,
)
from backend.whatsapp.messages import send_whatsapp_message
from backend.config import settings

_last_mock_response: str = ""


def get_last_mock_response() -> str:
    return _last_mock_response


def handle_incoming_message(from_number: str, message_body: str):
    db = SessionLocal()
    try:
        customer = get_or_create_customer(db, from_number)
        state = dict(customer.conversation_state or {})
        history = list(state.get("history", []))
        step = state.get("step")

        if step and step in STEP_HANDLERS:
            handler = STEP_HANDLERS[step]
            response, new_state = handler(message_body, customer, state, db)
        else:
            intent_data = classify_intent(message_body)
            intent = intent_data.get("intent", "unknown")
            handler = INTENT_HANDLERS.get(intent, handle_unknown)
            response, new_state = handler(message_body, customer, state, db)

        if response:
            history.append({"role": "user", "content": message_body})
            history.append({"role": "assistant", "content": response})
            new_state["history"] = history[-20:]
            customer.conversation_state = new_state
            customer.last_interaction = __import__("datetime").datetime.utcnow()
            db.commit()
            global _last_mock_response
            _last_mock_response = response
            send_whatsapp_message(from_number, response)
    finally:
        db.close()


def handle_greeting(message: str, customer: Customer, state: dict, db: Session):
    info_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
        "salon_data/business_info.json",
    )
    with open(info_path, encoding="utf-8") as f:
        info = json.load(f)
    return info["welcome_message"], {**state, "step": None, "booking_data": {}}


def handle_inquiry_services(message: str, customer: Customer, state: dict, db: Session):
    services = get_services()
    lines = ["✨ الخدمات المتوفرة:\n"]
    for s in services:
        lines.append(f"• {s['name']} — {s['price']} ريال ({s['duration_minutes']} دقيقة)")
    lines.append('\nأكتب اسم الخدمة عشان التفاصيل أو "حجز" للحجز ✨')
    return "\n".join(lines), {**state, "step": "showing_services", "booking_data": {}}


def handle_inquiry_price(message: str, customer: Customer, state: dict, db: Session):
    response = generate_response(message)
    return response, {**state, "step": None}


def handle_inquiry_hours(message: str, customer: Customer, state: dict, db: Session):
    return (
        f"🕐 أوقات العمل:\n{settings.salon_work_days}: {settings.salon_work_hours}\nالجمعة: إجازة\n\nنتشرف بزيارتك 💫",
        {**state, "step": None},
    )


def handle_inquiry_location(message: str, customer: Customer, state: dict, db: Session):
    return (
        f"📍 {settings.salon_address}\n\nفيه مواقف متوفرة أمام الصالون. إذا احتجتي مساعدة بالوصول، أرسلي مساعدة 🚗",
        {**state, "step": None},
    )


def handle_book_appointment(message: str, customer: Customer, state: dict, db: Session):
    services = get_services()
    lines = ["🗓️ حلو! خلينا نبدأ الحجز.\n\nاختاري الخدمة:\n"]
    for i, s in enumerate(services, 1):
        lines.append(f"{i}. {s['name']} ({s['price']} ر.س)")
    lines.append("\nأرسلي رقم الخدمة أو اسمها:")
    return "\n".join(lines), {
        **state,
        "step": "booking_select_service",
        "booking_data": {"services": [s["id"] for s in services]},
    }


def handle_cancel_appointment(message: str, customer: Customer, state: dict, db: Session):
    appointments = get_upcoming_appointments(db, customer.phone)
    if not appointments:
        return "ما عندك أي مواعيد قادمة للإلغاء ✅", {**state, "step": None, "booking_data": {}}

    lines = ["⚠️ مواعيدك القادمة:\n"]
    for a in appointments:
        lines.append(f"• {a.service_name} — {a.date} الساعة {a.time} (رقم {a.id})")
    lines.append("\nأرسلي رقم الموعد اللي تبغين تلغينه:")
    return "\n".join(lines), {
        **state,
        "step": "select_cancel",
        "booking_data": {},
    }


def handle_modify_appointment(message: str, customer: Customer, state: dict, db: Session):
    appointments = get_upcoming_appointments(db, customer.phone)
    if not appointments:
        return "ما عندك أي مواعيد قادمة للتعديل ✅", {**state, "step": None, "booking_data": {}}

    lines = ["✏️ مواعيدك القادمة:\n"]
    for a in appointments:
        lines.append(f"• {a.service_name} — {a.date} الساعة {a.time} (رقم {a.id})")
    lines.append('\nللحين مافيه تعديل آلي كامل، راح يحولك لأحد الموظفين.')
    lines.append("أكتبي 'موظف' عشان ننقلك للبشر 👤")
    return "\n".join(lines), {**state, "step": "modify_redirect"}


def handle_feedback(message: str, customer: Customer, state: dict, db: Session):
    return (
        "💫 تقييمك يهمنا!\n"
        "كيف كانت تجربتك مع صالون glowy؟\n\n"
        "⭐ ممتاز\n👍 جيد\n😐 مقبول\n👎 سيء\n\n"
        "أو أكتبي تعليقك ✍️",
        {**state, "step": "feedback_collect", "booking_data": {}},
    )


def handle_chat_human(message: str, customer: Customer, state: dict, db: Session):
    return (
        "👤 جاري تحويلك لأحد الموظفين...\n"
        "دقيقة من فضلك وسيتم الرد عليك مباشرة.\n\n"
        f"رقم المتابعة: #{customer.id}",
        {**state, "step": "transferred_to_human"},
    )


def handle_unknown(message: str, customer: Customer, state: dict, db: Session):
    response = generate_response(message, state)
    return response, {**state, "step": None}


STEP_HANDLERS = {}


def step_booking_select_service(message: str, customer: Customer, state: dict, db: Session):
    booking_data = dict(state.get("booking_data", {}))

    sid = None
    if message.strip().isdigit():
        idx = int(message.strip()) - 1
        services = get_services()
        if 0 <= idx < len(services):
            sid = services[idx]["id"]
            booking_data["service_name"] = services[idx]["name"]
    else:
        found = find_service_by_name(message)
        if found:
            sid = found["id"]
            booking_data["service_name"] = found["name"]

    if sid:
        booking_data["service_id"] = sid
        today = __import__("datetime").datetime.now().strftime("%Y-%m-%d")
        return (
            f"🔹 تم اختيار الخدمة ✓\n\n"
            f"اختاري اليوم المناسب:\n📅"
            f"\nاليوم: {today}"
            f"\n- بكرة\n- بعد بكرة\n\nأو أرسلي التاريخ بالصيغة: 2026-06-15",
            {**state, "step": "booking_select_date", "booking_data": booking_data},
        )

    services = get_services()
    lines = ["عذراً، ما فهمت اسم الخدمة. اختاري من القائمة:\n"]
    for i, s in enumerate(services, 1):
        lines.append(f"{i}. {s['name']} ({s['price']} ر.س)")
    return "\n".join(lines), {**state, "step": "booking_select_service", "booking_data": booking_data}


def step_booking_select_date(message: str, customer: Customer, state: dict, db: Session):
    booking_data = dict(state.get("booking_data", {}))

    date_map = {
        "اليوم": __import__("datetime").datetime.now().strftime("%Y-%m-%d"),
        "بكرة": (__import__("datetime").datetime.now() + __import__("datetime").timedelta(days=1)).strftime("%Y-%m-%d"),
        "بعد بكرة": (__import__("datetime").datetime.now() + __import__("datetime").timedelta(days=2)).strftime("%Y-%m-%d"),
    }

    date = date_map.get(message.strip(), message.strip())
    booking_data["date"] = date

    return (
        "🔹 تم اختيار التاريخ ✓\n\n"
        "اختاري الوقت المناسب:\n🕐 الأوقات المتاحة:\n"
        "10:00 صباحاً\n11:00 صباحاً\n11:30 صباحاً\n"
        "1:00 ظهراً\n2:00 عصراً\n4:00 عصراً\n5:00 مساءً\n7:00 مساءً\n\n"
        "أرسلي الوقت:",
        {**state, "step": "booking_select_time", "booking_data": booking_data},
    )


def step_booking_select_time(message: str, customer: Customer, state: dict, db: Session):
    booking_data = dict(state.get("booking_data", {}))
    booking_data["time"] = message.strip()

    service_id = booking_data.get("service_id", 1)
    service = find_service_by_id(service_id)

    appointment = create_appointment(
        db=db,
        customer_phone=customer.phone,
        customer_name=customer.name or "عميلة",
        service_id=service_id,
        date=booking_data["date"],
        time=booking_data["time"],
    )

    service_name = service["name"] if service else appointment.service_name
    service_price = service["price"] if service else appointment.service_price
    duration = service["duration_minutes"] if service else appointment.duration_minutes

    response = (
        f"✅ تم تأكيد حجزك!\n"
        f"الخدمة: {service_name}\n"
        f"التاريخ: {appointment.date}\n"
        f"الوقت: {appointment.time}\n"
        f"المدة: {duration} دقيقة\n"
        f"السعر: {service_price} ريال\n\n"
        f"راح نرسل لك تذكير قبل الموعد 💕\n"
        f"إذا احتجتي تعديل أو إلغاء، ردي على هذي الرسالة."
    )

    return response, {"step": None, "booking_data": {}, "history": state.get("history", [])}


def step_select_cancel(message: str, customer: Customer, state: dict, db: Session):
    if message.strip().isdigit():
        appt_id = int(message.strip())
        cancelled = cancel_appointment(db, appt_id)
        if cancelled:
            return "✅ تم إلغاء الموعد بنجاح.\nإذا حبيتي تحجزين موعد جديد في أي وقت، احنا هنا 💕", {
                **state,
                "step": None,
                "cancelling_id": None,
            }

    appointments = get_upcoming_appointments(db, customer.phone)
    if not appointments:
        return "ما عندك أي مواعيد قادمة ✅", {**state, "step": None}

    if state.get("step") == "confirm_cancel":
        if any(w in message for w in ["تأكيد", "نعم", "ايوه", "confirm"]):
            appt_id = state.get("cancelling_id")
            if appt_id and cancel_appointment(db, appt_id):
                return "✅ تم إلغاء الموعد بنجاح.", {**state, "step": None, "cancelling_id": None}
        return "تم إلغاء عملية الإلغاء ✅", {**state, "step": None, "cancelling_id": None}

    lines = ["⚠️ مواعيدك القادمة:\n"]
    for a in appointments:
        lines.append(f"• {a.id}. {a.service_name} — {a.date} الساعة {a.time}")
    lines.append("\nأرسلي رقم الموعد اللي تبغين تلغينه:")
    return "\n".join(lines), {**state, "step": "select_cancel"}


def step_feedback_collect(message: str, customer: Customer, state: dict, db: Session):
    rating_map = {
        "⭐": 5, "👍": 4, "😐": 3, "👎": 1,
        "ممتاز": 5, "جيد": 4, "مقبول": 3, "سيء": 1,
        "5": 5, "4": 4, "3": 3, "2": 2, "1": 1,
    }

    rating = rating_map.get(message.strip())
    if rating:
        last_appt = (
            db.query(Appointment)
            .filter(Appointment.customer_phone == customer.phone)
            .order_by(Appointment.id.desc())
            .first()
        )
        if last_appt:
            save_feedback(db, customer.phone, last_appt.id, rating, "")
        return f"شكراً لتقييمك! ❤️\n{rating} / 5\nنتمنى نشوفك مرة ثانية ✨", {**state, "step": None}

    last_appt = (
        db.query(Appointment)
        .filter(Appointment.customer_phone == customer.phone)
        .order_by(Appointment.id.desc())
        .first()
    )
    if last_appt:
        save_feedback(db, customer.phone, last_appt.id, 0, message)
    return "شكراً لمشاركتنا رأيك! ❤️ تقييمك يساعدنا نكون أفضل ✨", {**state, "step": None}


def step_showing_services(message: str, customer: Customer, state: dict, db: Session):
    if "حجز" in message or "book" in message.lower():
        return handle_book_appointment(message, customer, state, db)
    found = find_service_by_name(message)
    if found:
        return (
            f"💰 {found['name']}\n"
            f"السعر: {found['price']} ريال\n"
            f"المدة: {found['duration_minutes']} دقيقة\n"
            f"{'يحتاج عربون: ' + str(found.get('deposit_amount', 0)) + ' ريال' if found.get('requires_deposit') else ''}\n\n"
            "تحبين تحجزين؟ 😊",
            {**state, "step": None},
        )
    response = generate_response(message, state)
    return response, {**state, "step": None}


STEP_HANDLERS = {
    "booking_select_service": step_booking_select_service,
    "booking_select_date": step_booking_select_date,
    "booking_select_time": step_booking_select_time,
    "select_cancel": step_select_cancel,
    "confirm_cancel": step_select_cancel,
    "feedback_collect": step_feedback_collect,
    "showing_services": step_showing_services,
}


INTENT_HANDLERS = {
    "greeting": handle_greeting,
    "inquiry_services": handle_inquiry_services,
    "inquiry_price": handle_inquiry_price,
    "inquiry_hours": handle_inquiry_hours,
    "inquiry_location": handle_inquiry_location,
    "book_appointment": handle_book_appointment,
    "cancel_appointment": handle_cancel_appointment,
    "modify_appointment": handle_modify_appointment,
    "feedback": handle_feedback,
    "chat_human": handle_chat_human,
    "unknown": handle_unknown,
}
