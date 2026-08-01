"""Response helper functions for consistent API responses."""

from typing import Any

from fastapi.responses import JSONResponse


def success_response(data: Any = None, message: str = "Success", status_code: int = 200) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"success": True, "message": message, "data": data})


def created_response(data: Any = None, message: str = "Created successfully") -> JSONResponse:
    return JSONResponse(status_code=201, content={"success": True, "message": message, "data": data})


def no_content_response() -> JSONResponse:
    return JSONResponse(status_code=204, content=None)
