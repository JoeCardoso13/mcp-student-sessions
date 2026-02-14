"""Pydantic models for input/output validation — the security boundary."""

import re
from typing import Literal, Optional

from pydantic import BaseModel, field_validator

E164_PATTERN = re.compile(r"^\+[1-9]\d{1,14}$")


class RegisterStudentInput(BaseModel):
    whatsapp_number: str
    name: str
    plan: Literal["free", "basic", "premium"]

    @field_validator("whatsapp_number")
    @classmethod
    def validate_whatsapp_number(cls, v: str) -> str:
        if not E164_PATTERN.match(v):
            raise ValueError(
                f"Invalid WhatsApp number: {v!r}. Must be E.164 format (e.g. +5531999999999)"
            )
        return v

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Name cannot be empty")
        return v


class RegisterStudentOutput(BaseModel):
    success: bool
    student_id: str


class CheckStudentAccessInput(BaseModel):
    whatsapp_number: str

    @field_validator("whatsapp_number")
    @classmethod
    def validate_whatsapp_number(cls, v: str) -> str:
        if not E164_PATTERN.match(v):
            raise ValueError(
                f"Invalid WhatsApp number: {v!r}. Must be E.164 format (e.g. +5531999999999)"
            )
        return v


class CheckStudentAccessOutput(BaseModel):
    active: bool
    plan: str
    expires_at: Optional[str] = None
