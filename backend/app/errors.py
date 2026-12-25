"""One error shape for the whole API: {"error": {"code", "message", "details"}}."""

import logging
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException

logger = logging.getLogger(__name__)


class ErrorBody(BaseModel):
    code: str = Field(min_length=1)
    message: str = Field(min_length=1)
    details: dict[str, Any] = {}


class ErrorResponse(BaseModel):
    error: ErrorBody


# Shown in the API docs of every route.
ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    400: {"model": ErrorResponse, "description": "Invalid input"},
    404: {"model": ErrorResponse, "description": "Not found"},
    422: {"model": ErrorResponse, "description": "Valid input outside the supported domain"},
    500: {"model": ErrorResponse, "description": "Unexpected error"},
}


class ApiError(Exception):
    """Raise this in a route to send a clear error to the user."""

    def __init__(self, status: int, code: str, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.status = status
        self.body = ErrorBody(code=code, message=message, details=details or {})


def not_built_yet(task: str) -> ApiError:
    """Placeholder for a route whose owner has not built it. Never return example data instead."""
    return ApiError(501, "not_built_yet", "This route is not built yet.", {"task": task})


def _respond(status: int, body: ErrorBody, headers: Any = None) -> JSONResponse:
    return JSONResponse(ErrorResponse(error=body).model_dump(), status_code=status, headers=headers)


async def _api_error(_: Request, error: ApiError) -> JSONResponse:
    return _respond(error.status, error.body)


async def _http_error(_: Request, error: HTTPException) -> JSONResponse:
    # Errors from the framework itself, such as an unknown address or a wrong method.
    code = HTTPStatus(error.status_code).phrase.lower().replace(" ", "_")
    return _respond(error.status_code, ErrorBody(code=code, message=str(error.detail)), error.headers)


async def _invalid_input(_: Request, error: RequestValidationError) -> JSONResponse:
    # Name the wrong fields, but do not repeat the submitted values.
    fields = [{"field": ".".join(map(str, item["loc"])), "problem": item["msg"]} for item in error.errors()]
    return _respond(400, ErrorBody(code="invalid_input", message="The request is not valid.", details={"fields": fields}))


async def _unexpected(_: Request, error: Exception) -> JSONResponse:
    # The log keeps the cause. The user must not see file paths or code.
    logger.error("Unexpected error", exc_info=error)
    return _respond(500, ErrorBody(code="internal_error", message="Something went wrong on the server."))


def add_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApiError, _api_error)
    app.add_exception_handler(HTTPException, _http_error)
    app.add_exception_handler(RequestValidationError, _invalid_input)
    app.add_exception_handler(Exception, _unexpected)
