"""Database models and CRUD operations."""

import os
import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, Column, DateTime, String, create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///students.db")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


class Student(Base):
    __tablename__ = "students"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    whatsapp_number = Column(String, unique=True, nullable=False, index=True)
    name = Column(String, nullable=False)
    plan = Column(String, nullable=False)
    active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    expires_at = Column(DateTime, nullable=True)


def init_db(eng=None):
    """Create all tables. Pass a custom engine for testing."""
    target = eng or engine
    Base.metadata.create_all(target)


def get_session(eng=None) -> Session:
    """Get a new DB session. Pass a custom engine for testing."""
    if eng:
        return sessionmaker(bind=eng)()
    return SessionLocal()


def register_student(
    whatsapp_number: str, name: str, plan: str, eng=None
) -> dict:
    """Register a new student. Raises ValueError if duplicate."""
    session = get_session(eng)
    try:
        existing = (
            session.query(Student)
            .filter(Student.whatsapp_number == whatsapp_number)
            .first()
        )
        if existing:
            raise ValueError(f"Student with number {whatsapp_number} already exists")

        student = Student(
            whatsapp_number=whatsapp_number,
            name=name,
            plan=plan,
        )
        session.add(student)
        session.commit()
        return {"success": True, "student_id": student.id}
    finally:
        session.close()


def check_student_access(
    whatsapp_number: str, eng=None
) -> Optional[dict]:
    """Check if a student has active access. Returns None if not found."""
    session = get_session(eng)
    try:
        student = (
            session.query(Student)
            .filter(Student.whatsapp_number == whatsapp_number)
            .first()
        )
        if not student:
            return None

        active = student.active
        # If there's an expiration date and it's in the past, student is inactive
        if student.expires_at and student.expires_at < datetime.now(timezone.utc):
            active = False

        expires_at_str = (
            student.expires_at.isoformat() if student.expires_at else None
        )

        return {
            "active": active,
            "plan": student.plan,
            "expires_at": expires_at_str,
        }
    finally:
        session.close()


