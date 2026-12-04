import re
import time
import traceback
import uuid
import os
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routes.auth import router as auth_router
from app.db.database import Base, create_database
from app.db import models  # noqa: F401
from app.logging_config import configure_logging, get_logger, safe_device_id
from app.routes.devices import router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError

_SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
logger = get_logger(__name__)


def create_app(database_url: str | None = None) -> FastAPI:
    database_url = database_url or os.environ.get("DATABASE_URL", "sqlite:///./netpulse.db")
    engine, session_factory = create_database(database_url)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        configure_logging()
        application.state.settings = get_settings()
        Base.metadata.create_all(bind=engine)
        yield
        engine.dispose()

    application = FastAPI(title="NetPulse", version="1.0.0", lifespan=lifespan)
    application.state.engine = engine
    application.state.session_factory = session_factory
    application.include_router(router)
    application.include_router(auth_router)

    @application.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if request.url.path not in {"/health", "/docs", "/openapi.json", "/redoc"}:
            response.headers["Cache-Control"] = "no-store"
        return response

    @application.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [{"loc": error["loc"], "msg": error["msg"], "type": error["type"]} for error in exc.errors()]
        return JSONResponse(status_code=422, content={"detail": errors})

    @application.middleware("http")
    async def request_tracing(request: Request, call_next):
        structlog.contextvars.clear_contextvars()
        supplied_id = request.headers.get("X-Request-ID", "")
        request_id = supplied_id if _SAFE_REQUEST_ID.fullmatch(supplied_id) else uuid.uuid4().hex
        request.state.request_id = request_id
        structlog.contextvars.bind_contextvars(request_id=request_id)
        started = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            response.headers["X-Request-ID"] = request_id
            return response
        except Exception as exc:
            logger.error(
                "request_failed",
                exception_type=type(exc).__name__,
                stack_trace=[
                    {
                        "file": frame.filename.rsplit("/", 1)[-1],
                        "line": frame.lineno,
                        "function": frame.name,
                    }
                    for frame in traceback.extract_tb(exc.__traceback__)
                ],
            )
            raise
        finally:
            route = request.scope.get("route")
            path = getattr(route, "path", request.url.path)
            logger.info(
                "request_completed",
                method=request.method,
                path=path,
                status_code=status_code,
                duration_ms=round((time.perf_counter() - started) * 1000, 3),
            )
            structlog.contextvars.clear_contextvars()

    @application.exception_handler(DeviceNotFoundError)
    async def device_not_found(_: Request, exc: DeviceNotFoundError) -> JSONResponse:
        logger.warning("device_not_found", error_type=type(exc).__name__, device_id=safe_device_id(exc.device_id))
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @application.exception_handler(DeviceAlreadyExistsError)
    async def device_already_exists(_: Request, exc: DeviceAlreadyExistsError) -> JSONResponse:
        logger.warning(
            "device_already_exists",
            error_type=type(exc).__name__,
            device_id=safe_device_id(exc.device_id),
        )
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @application.exception_handler(Exception)
    async def unexpected_error(request: Request, _: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
            headers={
                "X-Request-ID": request.state.request_id,
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "Referrer-Policy": "strict-origin-when-cross-origin",
                "Cache-Control": "no-store",
            },
        )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(filter(None, (origin.strip() for origin in os.environ.get(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")))),
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        expose_headers=["X-Request-ID"],
        allow_credentials=False,
    )
    return application


app = create_app()
