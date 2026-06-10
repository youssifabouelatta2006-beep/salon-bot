import json
import os
import datetime
from sqlalchemy.orm import Session

from backend.models import Customer, Appointment, Feedback
from backend.config import settings

SALON_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "salon_data")


def _load_json(filename: str) -> dict | list:
    path = os.path.join(SALON_DATA_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_or_create_customer(db: Session, phone: str) -> Customer:
    customer = db.query(Customer).filter(Customer.phone == phone).first()
    if not customer:
        customer = Customer(phone=phone, conversation_state={})
        db.add(customer)
        db.commit()
        db.refresh(customer)
    return customer


def get_services() -> list[dict]:
    return [s for s in _load_json("services.json") if s.get("available", True)]


def find_service_by_name(name_hint: str) -> dict | None:
    services = get_services()
    for s in services:
        if s["name"] in name_hint or name_hint in s["name"]:
            return s
    for s in services:
        if any(word in s["name"] for word in name_hint.split()):
            return s
    return None


def find_service_by_id(service_id: int) -> dict | None:
    services = get_services()
    for s in services:
        if s["id"] == service_id:
            return s
    return None


def create_appointment(
    db: Session,
    customer_phone: str,
    customer_name: str,
    service_id: int,
    date: str,
    time: str,
) -> Appointment:
    service = find_service_by_id(service_id)
    if not service:
        service = get_services()[0]

    appointment = Appointment(
        customer_phone=customer_phone,
        customer_name=customer_name,
        service_id=service_id,
        service_name=service["name"],
        service_price=service["price"],
        date=date,
        time=time,
        duration_minutes=service["duration_minutes"],
        status="confirmed",
    )
    db.add(appointment)
    db.commit()
    db.refresh(appointment)
    return appointment


def get_upcoming_appointments(db: Session, customer_phone: str) -> list[Appointment]:
    today = datetime.date.today().isoformat()
    return (
        db.query(Appointment)
        .filter(
            Appointment.customer_phone == customer_phone,
            Appointment.status == "confirmed",
            Appointment.date >= today,
        )
        .order_by(Appointment.date, Appointment.time)
        .all()
    )


def cancel_appointment(db: Session, appointment_id: int) -> bool:
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if appointment:
        appointment.status = "cancelled"
        db.commit()
        return True
    return False


def save_feedback(
    db: Session,
    customer_phone: str,
    appointment_id: int,
    rating: int,
    comment: str = "",
) -> Feedback:
    feedback = Feedback(
        customer_phone=customer_phone,
        appointment_id=appointment_id,
        rating=rating,
        comment=comment,
    )
    db.add(feedback)
    db.commit()
    db.refresh(feedback)
    return feedback


def get_appointments_needing_reminder_24h(db: Session) -> list[Appointment]:
    tomorrow = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
    return (
        db.query(Appointment)
        .filter(
            Appointment.status == "confirmed",
            Appointment.date == tomorrow,
            Appointment.reminder_24h_sent == False,
        )
        .all()
    )


def get_appointments_needing_reminder_2h(db: Session) -> list[Appointment]:
    today = datetime.date.today().isoformat()
    now = datetime.datetime.now()
    target_time = (now + datetime.timedelta(hours=2)).strftime("%H:%M")
    return (
        db.query(Appointment)
        .filter(
            Appointment.status == "confirmed",
            Appointment.date == today,
            Appointment.time <= target_time,
            Appointment.reminder_2h_sent == False,
        )
        .all()
    )


def get_appointments_needing_feedback(db: Session) -> list[Appointment]:
    today = datetime.date.today().isoformat()
    return (
        db.query(Appointment)
        .filter(
            Appointment.status == "confirmed",
            Appointment.date <= today,
            Appointment.feedback_sent == False,
        )
        .all()
    )


def get_all_upcoming_appointments(db: Session) -> list[Appointment]:
    today = datetime.date.today().isoformat()
    return (
        db.query(Appointment)
        .filter(Appointment.status == "confirmed", Appointment.date >= today)
        .order_by(Appointment.date, Appointment.time)
        .all()
    )
