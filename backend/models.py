import datetime
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, Float, JSON
from backend.database import Base


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    phone = Column(String(20), unique=True, index=True, nullable=False)
    name = Column(String(100), default="")
    language = Column(String(10), default="ar")
    conversation_state = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    last_interaction = Column(DateTime, default=datetime.datetime.utcnow)


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)
    customer_phone = Column(String(20), index=True, nullable=False)
    customer_name = Column(String(100), default="")
    service_id = Column(Integer, nullable=False)
    service_name = Column(String(100), nullable=False)
    service_price = Column(Float, default=0)
    date = Column(String(20), nullable=False)
    time = Column(String(10), nullable=False)
    duration_minutes = Column(Integer, default=60)
    status = Column(String(20), default="confirmed")
    notes = Column(Text, default="")
    google_event_id = Column(String(200), default="")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    reminder_24h_sent = Column(Boolean, default=False)
    reminder_2h_sent = Column(Boolean, default=False)
    feedback_sent = Column(Boolean, default=False)


class Feedback(Base):
    __tablename__ = "feedbacks"

    id = Column(Integer, primary_key=True, index=True)
    customer_phone = Column(String(20), index=True, nullable=False)
    appointment_id = Column(Integer, nullable=False)
    rating = Column(Integer)
    comment = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
