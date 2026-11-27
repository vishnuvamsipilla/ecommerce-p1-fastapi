import logging
import re
from http import HTTPStatus

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("uvicorn.error")

# Optional: friendlier labels for column names in error messages
FIELD_LABELS = {
    "user_name": "Username",
    "email": "Email",
}

# Postgres error codes (SQLSTATE)
UNIQUE_VIOLATION = "23505"
FOREIGN_KEY_VIOLATION = "23503"
NOT_NULL_VIOLATION = "23502"
CHECK_VIOLATION = "23514"


def _error(status_code: int, detail: str, **extra) -> JSONResponse:
    """Problem Details body (RFC 9457): type, title, status, detail (+ extras)."""
    return JSONResponse(
        status_code=status_code,
        media_type="application/problem+json",
        content={
            "type": "about:blank",
            "title": HTTPStatus(status_code).phrase,
            "status": status_code,
            "detail": detail,
            **extra,
        },
    )


def _label(column: str | None) -> str:
    return FIELD_LABELS.get(column, column or "Value")


def _key_column(pg_error) -> str | None:
    # detail looks like: 'Key (email)=(a@b.com) already exists.'
    detail = getattr(pg_error, "detail", "") or ""
    match = re.search(r"Key \((\w+)\)=", detail)
    return match.group(1) if match else None


async def integrity_error_handler(_request: Request, exc: IntegrityError):
    # asyncpg's original error is the cause of SQLAlchemy's wrapper; it carries
    # structured fields (sqlstate, detail, column_name) that str(exc.orig) omits.
    pg_error = exc.orig.__cause__ or exc.orig
    sqlstate = getattr(pg_error, "sqlstate", None)

    # Full details stay in the server log, never in the response.
    logger.error("Database integrity error: %s", exc.orig)

    if sqlstate == UNIQUE_VIOLATION:
        return _error(
            status.HTTP_409_CONFLICT,
            f"{_label(_key_column(pg_error))} already exists",
        )

    if sqlstate == FOREIGN_KEY_VIOLATION:
        return _error(
            status.HTTP_400_BAD_REQUEST,
            f"Referenced {_label(_key_column(pg_error))} does not exist",
        )

    if sqlstate == NOT_NULL_VIOLATION:
        column = getattr(pg_error, "column_name", None)
        return _error(status.HTTP_400_BAD_REQUEST, f"{_label(column)} is required")

    if sqlstate == CHECK_VIOLATION:
        return _error(status.HTTP_400_BAD_REQUEST, "Invalid value provided")

    return _error(status.HTTP_400_BAD_REQUEST, "Invalid data")


async def http_exception_handler(_request: Request, exc: StarletteHTTPException):
    # HTTPException(detail=...) -> problem details body
    message = exc.detail if isinstance(exc.detail, str) else "Request failed"
    response = _error(exc.status_code, message)
    if exc.headers:
        response.headers.update(exc.headers)
    return response


async def validation_error_handler(_request: Request, exc: RequestValidationError):
    # Pydantic errors -> one readable message, e.g. "userName: String should have
    # at least 3 characters". The full list is also returned under "errors".
    errors = exc.errors()
    first = errors[0] if errors else {}
    loc = [str(part) for part in first.get("loc", []) if part != "body"]
    field = ".".join(loc)
    msg = first.get("msg", "Invalid request")
    return _error(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        f"{field}: {msg}" if field else msg,
        errors=[
            {
                "field": ".".join(str(p) for p in e.get("loc", []) if p != "body"),
                "message": e.get("msg"),
            }
            for e in errors
        ],
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(IntegrityError, integrity_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
 