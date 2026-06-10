from apscheduler.schedulers.background import BackgroundScheduler

from backend.database import SessionLocal
from backend.booking.manager import (
    get_appointments_needing_reminder_24h,
    get_appointments_needing_reminder_2h,
    get_appointments_needing_feedback,
)
from backend.whatsapp.messages import send_whatsapp_message
from backend.config import settings

scheduler = BackgroundScheduler()


def check_reminders_24h():
    db = SessionLocal()
    try:
        appointments = get_appointments_needing_reminder_24h(db)
        for apt in appointments:
            msg = (
                f"🔔 تذكير بموعدك في {settings.salon_name} 💫\n\n"
                f"مرحباً {apt.customer_name or 'عزيزتي'} ✨\n"
                f"موعدك بكرة {apt.date} الساعة {apt.time}\n"
                f"الخدمة: {apt.service_name}\n"
                f"المدة: {apt.duration_minutes} دقيقة\n"
                f"📍 {settings.salon_address}\n\n"
                f"إذا احتجتي تغيير أو إلغاء، ردي على هذي الرسالة.\n"
                f"نتشرف بزيارتك 🤍"
            )
            if send_whatsapp_message(apt.customer_phone, msg):
                apt.reminder_24h_sent = True
        db.commit()
    finally:
        db.close()


def check_reminders_2h():
    db = SessionLocal()
    try:
        appointments = get_appointments_needing_reminder_2h(db)
        for apt in appointments:
            msg = (
                f"⏰ تذكير باقي ساعتين على موعدك!\n\n"
                f"{apt.customer_name or 'عزيزتي'}، موعدك النهاردة الساعة {apt.time}\n"
                f"الخدمة: {apt.service_name}\n"
                f"📍 {settings.salon_address}\n\n"
                f"مستنيينك 💕"
            )
            if send_whatsapp_message(apt.customer_phone, msg):
                apt.reminder_2h_sent = True
        db.commit()
    finally:
        db.close()


def check_feedback():
    db = SessionLocal()
    try:
        appointments = get_appointments_needing_feedback(db)
        for apt in appointments:
            msg = (
                f"💫 شكراً لزيارتك {settings.salon_name}!\n\n"
                f"نتمنى أن الخدمة كانت على مستوى توقعاتك 🤍\n\n"
                f"تقييمك يهمنا:\n"
                f"⭐ ممتاز\n👍 جيد\n😐 مقبول\n👎 سيء\n\n"
                f"أو ردي بتعليق ✍️"
            )
            if send_whatsapp_message(apt.customer_phone, msg):
                apt.feedback_sent = True
        db.commit()
    finally:
        db.close()


def start_scheduler():
    scheduler.add_job(check_reminders_24h, "interval", hours=6, id="reminder_24h")
    scheduler.add_job(check_reminders_2h, "interval", minutes=30, id="reminder_2h")
    scheduler.add_job(check_feedback, "interval", hours=3, id="feedback_check")
    scheduler.start()
