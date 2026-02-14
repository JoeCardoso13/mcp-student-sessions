"""MCP server for student session management."""

from mcp.server.fastmcp import FastMCP
from pydantic import ValidationError

from db import (
    init_db,
    register_student as db_register,
    check_student_access as db_check,
)
from models import (
    RegisterStudentInput,
    CheckStudentAccessInput,
)

mcp = FastMCP("Student Sessions")

init_db()


@mcp.tool()
def register_student(whatsapp_number: str, name: str, plan: str) -> dict:
    """Register a new student for the English tutoring service.

    Args:
        whatsapp_number: Student's WhatsApp number in E.164 format (e.g. +5531999999999)
        name: Student's name
        plan: Subscription plan — one of "free", "basic", or "premium"
    """
    try:
        validated = RegisterStudentInput(
            whatsapp_number=whatsapp_number, name=name, plan=plan
        )
    except ValidationError as e:
        return {"success": False, "error": str(e)}

    try:
        return db_register(validated.whatsapp_number, validated.name, validated.plan)
    except ValueError as e:
        return {"success": False, "error": str(e)}


@mcp.tool()
def check_student_access(whatsapp_number: str) -> dict:
    """Check whether a student has active access to the tutoring service.

    Args:
        whatsapp_number: Student's WhatsApp number in E.164 format (e.g. +5531999999999)
    """
    try:
        validated = CheckStudentAccessInput(whatsapp_number=whatsapp_number)
    except ValidationError as e:
        return {"active": False, "plan": "none", "expires_at": None, "error": str(e)}

    result = db_check(validated.whatsapp_number)
    if result is None:
        return {"active": False, "plan": "none", "expires_at": None}
    return result


if __name__ == "__main__":
    mcp.run(transport="stdio")
