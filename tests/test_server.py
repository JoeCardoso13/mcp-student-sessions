"""Tests for MCP Student Sessions — models, DB, and tool integration."""

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine

from models import (
    RegisterStudentInput,
    CheckStudentAccessInput,
)
from db import (
    init_db,
    register_student,
    check_student_access,
)
from server import (
    register_student as tool_register,
    check_student_access as tool_check,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def db_engine():
    """In-memory SQLite engine, fresh per test."""
    eng = create_engine("sqlite:///:memory:")
    init_db(eng)
    yield eng
    eng.dispose()


# ---------------------------------------------------------------------------
# 1. Model validation tests
# ---------------------------------------------------------------------------

class TestRegisterStudentInput:
    def test_valid_input(self):
        m = RegisterStudentInput(
            whatsapp_number="+5531999999999", name="Maria", plan="free"
        )
        assert m.whatsapp_number == "+5531999999999"
        assert m.name == "Maria"
        assert m.plan == "free"

    def test_valid_plans(self):
        for plan in ("free", "basic", "premium"):
            m = RegisterStudentInput(
                whatsapp_number="+5531999999999", name="Test", plan=plan
            )
            assert m.plan == plan

    def test_invalid_plan(self):
        with pytest.raises(ValidationError):
            RegisterStudentInput(
                whatsapp_number="+5531999999999", name="Test", plan="enterprise"
            )

    def test_invalid_whatsapp_no_plus(self):
        with pytest.raises(ValidationError):
            RegisterStudentInput(
                whatsapp_number="5531999999999", name="Test", plan="free"
            )

    def test_invalid_whatsapp_starts_with_zero(self):
        with pytest.raises(ValidationError):
            RegisterStudentInput(
                whatsapp_number="+0531999999999", name="Test", plan="free"
            )

    def test_invalid_whatsapp_too_short(self):
        with pytest.raises(ValidationError):
            RegisterStudentInput(
                whatsapp_number="+", name="Test", plan="free"
            )

    def test_invalid_whatsapp_letters(self):
        with pytest.raises(ValidationError):
            RegisterStudentInput(
                whatsapp_number="+55abc", name="Test", plan="free"
            )

    def test_empty_name(self):
        with pytest.raises(ValidationError):
            RegisterStudentInput(
                whatsapp_number="+5531999999999", name="", plan="free"
            )

    def test_whitespace_only_name(self):
        with pytest.raises(ValidationError):
            RegisterStudentInput(
                whatsapp_number="+5531999999999", name="   ", plan="free"
            )

    def test_name_stripped(self):
        m = RegisterStudentInput(
            whatsapp_number="+5531999999999", name="  Maria  ", plan="free"
        )
        assert m.name == "Maria"


class TestCheckStudentAccessInput:
    def test_valid(self):
        m = CheckStudentAccessInput(whatsapp_number="+5531999999999")
        assert m.whatsapp_number == "+5531999999999"

    def test_invalid(self):
        with pytest.raises(ValidationError):
            CheckStudentAccessInput(whatsapp_number="not-a-number")


# ---------------------------------------------------------------------------
# 2. DB operation tests
# ---------------------------------------------------------------------------

class TestDBOperations:
    def test_register_and_check(self, db_engine):
        result = register_student("+5531999999999", "Maria", "basic", eng=db_engine)
        assert result["success"] is True
        assert result["student_id"]

        access = check_student_access("+5531999999999", eng=db_engine)
        assert access is not None
        assert access["active"] is True
        assert access["plan"] == "basic"
        assert access["expires_at"] is None

    def test_duplicate_registration(self, db_engine):
        register_student("+5531999999999", "Maria", "free", eng=db_engine)
        with pytest.raises(ValueError, match="already exists"):
            register_student("+5531999999999", "Maria Again", "premium", eng=db_engine)

    def test_check_nonexistent_student(self, db_engine):
        result = check_student_access("+5500000000000", eng=db_engine)
        assert result is None


# ---------------------------------------------------------------------------
# 3. Tool integration tests
# ---------------------------------------------------------------------------

class TestToolIntegration:
    def test_register_then_check(self, db_engine, monkeypatch):
        """End-to-end: register via tool, then check access via tool."""
        # Patch the db module used by server.py to use our test engine
        import db as db_module
        monkeypatch.setattr(db_module, "engine", db_engine)
        monkeypatch.setattr(
            db_module, "SessionLocal", __import__("sqlalchemy.orm", fromlist=["sessionmaker"]).sessionmaker(bind=db_engine)
        )

        result = tool_register("+5531888888888", "João", "premium")
        assert result["success"] is True
        assert "student_id" in result

        access = tool_check("+5531888888888")
        assert access["active"] is True
        assert access["plan"] == "premium"

    def test_register_invalid_number(self):
        result = tool_register("bad-number", "Test", "free")
        assert result["success"] is False
        assert "error" in result

    def test_register_invalid_plan(self):
        result = tool_register("+5531999999999", "Test", "enterprise")
        assert result["success"] is False
        assert "error" in result

    def test_check_invalid_number(self):
        result = tool_check("bad-number")
        assert result["active"] is False
        assert result["plan"] == "none"
        assert "error" in result

    def test_check_unknown_student(self, db_engine, monkeypatch):
        import db as db_module
        monkeypatch.setattr(db_module, "engine", db_engine)
        monkeypatch.setattr(
            db_module, "SessionLocal", __import__("sqlalchemy.orm", fromlist=["sessionmaker"]).sessionmaker(bind=db_engine)
        )

        result = tool_check("+5500000000000")
        assert result["active"] is False
        assert result["plan"] == "none"
        assert result["expires_at"] is None

