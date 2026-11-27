"""Reference implementation of the central error system (generalised from a production codebase).

Split into files as marked. Package name `myapp`. Python 3.12+.
"""

# ═════════════════════════ shared/errors.py  (stdlib only) ═════════════════════════
from __future__ import annotations

from enum import StrEnum
from typing import Any


class Severity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


def _valid_retry_after(value: Any) -> int | None:
    """Accept only bounded integer seconds; bools, strings and unbounded values are invalid."""
    if type(value) is int and 1 <= value <= 86_400:
        return value
    return None


_PROBLEM_RESERVED_FIELDS = frozenset({
    "type", "title", "status", "detail", "instance", "code", "request_id", "timestamp", "errors",
})


class DomainError(Exception):
    code = "DOMAIN_ERROR"
    # Static, reviewed client-safe fallback. Dynamic `detail` is internal and never returned by default.
    default_detail = "The operation violates a business rule."
    severity = Severity.INFO
    public_extra_keys: frozenset[str] = frozenset()   # may reach the CLIENT (extension members only)
    log_extra_keys: frozenset[str] = frozenset()      # may reach OUR LOG (never the client)

    def __init__(self, detail: str | None = None, **extra: Any) -> None:
        self.detail = detail if detail is not None else self.default_detail
        self.extra = extra
        super().__init__(self.detail)

    @property
    def public_extra(self) -> dict[str, Any]:
        # An allow-list is necessary, but never let extensions replace RFC 9457/core fields either.
        safe = {k: v for k, v in self.extra.items()
                if k in self.public_extra_keys and k not in _PROBLEM_RESERVED_FIELDS}
        if "retry_after" in safe and _valid_retry_after(safe["retry_after"]) is None:
            safe.pop("retry_after")
        return safe

    @property
    def log_extra(self) -> dict[str, Any]:
        return {k: v for k, v in self.extra.items() if k in self.log_extra_keys}


class NotFound(DomainError): code = "NOT_FOUND"; default_detail = "The requested resource was not found."
class Conflict(DomainError): code = "CONFLICT"; default_detail = "The resource already exists."
class Forbidden(DomainError): code = "FORBIDDEN"; default_detail = "You are not allowed to do this."; severity = Severity.WARNING
class Unauthorized(DomainError): code = "UNAUTHORIZED"; default_detail = "Authentication required."
class InvalidInput(DomainError): code = "INVALID_INPUT"; default_detail = "The supplied data violates a rule."
class DependencyUnavailable(DomainError):
    code = "DEPENDENCY_UNAVAILABLE"; default_detail = "A required dependency is temporarily unavailable."; severity = Severity.ERROR
class RateLimited(DomainError):
    code = "RATE_LIMITED"; default_detail = "Too many requests, try later."; severity = Severity.WARNING
    public_extra_keys = frozenset({"retry_after"})


# ═════════════════════════ platform/errors/classify.py ═════════════════════════
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from http import HTTPStatus

INTERNAL_ERROR_CODE = "INTERNAL_ERROR"
INTERNAL_ERROR_MESSAGE = "An unexpected error occurred"
VALIDATION_ERROR_CODE = "VALIDATION_ERROR"
RETRY_AFTER_SECONDS = 5

_STATUS_BY_CATEGORY: dict[type[DomainError], int] = {
    NotFound: 404, Conflict: 409, Forbidden: 403, Unauthorized: 401,
    InvalidInput: 422, DependencyUnavailable: 503, RateLimited: 429,
}


@dataclass(frozen=True, slots=True)
class ErrorInfo:
    code: str
    http_status: int
    severity: Severity
    public_message: str                      # NEVER built from dynamic exception text
    public_extra: Mapping[str, Any] = field(default_factory=dict)
    expected: bool = True                    # False = a bug
    retry_after: int | None = None

    @property
    def title(self) -> str:
        return HTTPStatus(self.http_status).phrase


def classify(exc: BaseException) -> ErrorInfo:
    """The single decision point: ANY exception -> how we treat it. Used by HTTP, WebSocket and jobs."""
    if isinstance(exc, DomainError):
        status = next((s for cat, s in _STATUS_BY_CATEGORY.items() if isinstance(exc, cat)), None)
        if status is None:  # an unregistered error type is a programming/configuration defect, not client input
            return ErrorInfo(INTERNAL_ERROR_CODE, 500, Severity.ERROR, INTERNAL_ERROR_MESSAGE, {}, False)
        retry = RETRY_AFTER_SECONDS if status == 503 else _valid_retry_after(exc.extra.get("retry_after")) if status == 429 else None
        # `exc.detail` may contain user data, secrets or implementation details; use reviewed static text only.
        return ErrorInfo(exc.code, status, exc.severity, exc.default_detail, exc.public_extra, True, retry)
    return ErrorInfo(INTERNAL_ERROR_CODE, 500, Severity.ERROR, INTERNAL_ERROR_MESSAGE, {}, False)


def describe_validation(errors: Sequence[Mapping[str, Any]]) -> list[dict[str, str]]:
    """Return bounded locations and generic messages; custom validator text can echo submitted secrets."""
    safe: list[dict[str, str]] = []
    for error in errors:
        parts: list[str] = []
        for part in error.get("loc", ()):
            value = str(part)
            if value.isdecimal():
                parts.append(value[:8])
            elif re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]{0,63}", value, re.ASCII):
                parts.append(value)
            else:
                parts.append("field")
        safe.append({"loc": ".".join(parts)[:160], "msg": "Invalid value"})
    return safe


# ═════════════════════════ platform/context.py ═════════════════════════
import contextvars
import ipaddress
import re
import secrets
from collections.abc import Iterable

_request_id: contextvars.ContextVar[str | None] = contextvars.ContextVar("request_id", default=None)
_traceparent: contextvars.ContextVar[str | None] = contextvars.ContextVar("traceparent", default=None)
_actor_holder: contextvars.ContextVar[dict[str, str | None] | None] = contextvars.ContextVar("actor_holder", default=None)
_VALID_ID = re.compile(r"^[A-Za-z0-9._-]{8,64}$", re.ASCII)
_VALID_TRACEPARENT = re.compile(r"^[0-9a-f]{2}-[0-9a-f]{32}-[0-9a-f]{16}-[0-9a-f]{2}$", re.ASCII)


def new_request_id(incoming: str | None = None, *, trusted_proxy: bool = False) -> str:
    """Use a supplied ID only when the caller has already established a trusted-proxy boundary."""
    return incoming if trusted_proxy and incoming and _VALID_ID.fullmatch(incoming) else secrets.token_hex(16)


def get_request_id() -> str | None:
    return _request_id.get()


def get_traceparent() -> str | None:
    """Return separately validated W3C trace context; it is never used as a request/correlation ID."""
    return _traceparent.get()


class RequestContextMiddleware:
    """Pure ASGI correlation middleware; configure only the exact trusted proxy IPs/CIDRs.

    With no trusted proxies (the safe default), inbound X-Request-ID is ignored and replaced.
    Enable trusted proxies only when `scope.client` is verified to contain the raw immediate peer;
    server/proxy middleware may rewrite it from forwarded headers. Test the deployed middleware order.
    A traceparent header is kept in its own context and is not trusted as an identity or request ID.
    """
    def __init__(self, app: Any, *, trusted_proxies: Iterable[str] = ()) -> None:
        self.app = app
        self.trusted_networks = tuple(ipaddress.ip_network(value, strict=False) for value in trusted_proxies)

    def _trusted_peer(self, scope: Mapping[str, Any]) -> bool:
        client = scope.get("client")
        if not client or not client[0]:
            return False
        try:
            address = ipaddress.ip_address(client[0])
        except ValueError:
            return False
        if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
            address = address.ipv4_mapped
        return any(address.version == network.version and address in network for network in self.trusted_networks)

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope["type"] not in {"http", "websocket"}:
            await self.app(scope, receive, send)
            return

        raw_headers = scope.get("headers", ())
        request_id_values = [value for name, value in raw_headers if name.lower() == b"x-request-id"]
        incoming_id = None
        if self._trusted_peer(scope) and len(request_id_values) == 1:
            try:
                incoming_id = request_id_values[0].decode("ascii")
            except UnicodeDecodeError:
                pass
        trace_values = [value for name, value in raw_headers if name.lower() == b"traceparent"]
        traceparent = None
        if len(trace_values) == 1:
            try:
                candidate = trace_values[0].decode("ascii")
                if _VALID_TRACEPARENT.fullmatch(candidate):
                    traceparent = candidate
            except UnicodeDecodeError:
                pass

        request_id = new_request_id(incoming_id, trusted_proxy=self._trusted_peer(scope))
        scope["request_id"] = request_id
        scope["traceparent"] = traceparent
        holder: dict[str, str | None] = {}
        request_token = _request_id.set(request_id)
        trace_token = _traceparent.set(traceparent)
        actor_token = _actor_holder.set(holder)

        async def send_with_request_id(message: dict[str, Any]) -> None:
            if scope["type"] == "http" and message.get("type") == "http.response.start":
                headers = [(name, value) for name, value in message.get("headers", ())
                           if name.lower() != b"x-request-id"]
                headers.append((b"x-request-id", request_id.encode("ascii")))
                message = {**message, "headers": headers}
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        finally:
            _actor_holder.reset(actor_token)
            _traceparent.reset(trace_token)
            _request_id.reset(request_token)


def set_actor(uid: str | None, role: str | None = None) -> None:
    holder = _actor_holder.get()                 # mutable holder created by the middleware (see log notes)
    if holder is not None:
        holder.update(uid=uid, role=role)


def get_actor() -> tuple[str | None, str | None]:
    holder = _actor_holder.get() or {}
    return holder.get("uid"), holder.get("role")


# ═════════════════════════ platform/errors/reporting.py  (PATH 1: for us) ═════════════════════════
import logging

logger = logging.getLogger("app.errors")
_LEVELS = {Severity.INFO: logging.INFO, Severity.WARNING: logging.WARNING, Severity.ERROR: logging.ERROR}


def _summary(exc: BaseException) -> str:
    """A safe default: exception messages and causes may contain credentials or submitted data."""
    return type(exc).__name__


def report(exc: BaseException, info: ErrorInfo, *, channel: str,
           context: Mapping[str, Any] | None = None) -> None:
    """Log a safe classification once; route any detailed diagnostics through a separately redacted sink."""
    if getattr(exc, "_reported", False):
        return                                   # an inner boundary already logged it
    try:
        exc._reported = True                     # type: ignore[attr-defined]
    except AttributeError:
        pass
    level = _LEVELS[info.severity]
    # Only allow bounded, static request metadata. Never log raw paths, actor values,
    # DomainError details, arbitrary context, or exception text from this reference.
    ctx: dict[str, str] = {}
    supplied = context or {}
    method = supplied.get("method")
    route = supplied.get("route")
    if isinstance(method, str) and re.fullmatch(r"[A-Z]{3,10}", method, re.ASCII):
        ctx["method"] = method
    if isinstance(route, str) and re.fullmatch(r"[A-Za-z0-9_./{}:-]{1,160}", route, re.ASCII):
        ctx["route"] = route
    message = f"{channel} {info.code} exception={_summary(exc)}"
    fields = {"error_code": info.code, "error_channel": channel, "error_expected": info.expected,
              "error_status": info.http_status, "request_id": get_request_id(),
              **{f"ctx_{k}": v for k, v in ctx.items()}}
    # Do not pass exc_info here: exception strings/tracebacks are not redacted by logging.
    logger.log(level, message, extra=fields)


# ═════════════════════════ platform/errors/problem.py  (PATH 2: for the client, RFC 9457) ═════════════════════════
from datetime import UTC, datetime

PROBLEM_MEDIA_TYPE = "application/problem+json"
_SAFE_EXTENSION_KEY = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$", re.ASCII)


def _safe_extensions(values: Mapping[str, Any] | None, *, allowed: frozenset[str] | None = None) -> dict[str, Any]:
    if not values:
        return {}
    safe: dict[str, Any] = {}
    for key, value in values.items():
        if not isinstance(key, str) or not _SAFE_EXTENSION_KEY.fullmatch(key):
            continue
        if key in _PROBLEM_RESERVED_FIELDS and not (allowed is not None and key in allowed):
            continue
        if allowed is not None and key not in allowed:
            continue
        if key == "retry_after" and _valid_retry_after(value) is None:
            continue
        safe[key] = value
    return safe


def problem_body(info: ErrorInfo, *, request_id: str | None, instance: str, type_base_url: str | None = None,
                 extra: Mapping[str, Any] | None = None) -> dict[str, Any]:
    body: dict[str, Any] = {
        "type": f"{type_base_url.rstrip('/')}/{info.code.lower().replace('_', '-')}" if type_base_url else "about:blank",
        "title": info.title, "status": info.http_status, "detail": info.public_message, "instance": instance,
        "code": info.code, "request_id": request_id, "timestamp": datetime.now(UTC).isoformat(),
    }
    # Only safe extension members are merged; canonical RFC 9457 fields can never be overwritten.
    body.update(_safe_extensions(info.public_extra))
    body.update(_safe_extensions(extra, allowed=frozenset({"errors"})))
    return body


# ═════════════════════════ platform/errors/http.py ═════════════════════════
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

_HEADER_NAME = re.compile(r"^[!#$%&'*+.^_`|~0-9A-Za-z-]+$", re.ASCII)
_BLOCKED_RESPONSE_HEADERS = frozenset({
    "connection", "content-length", "content-type", "keep-alive", "transfer-encoding", "upgrade",
    "trailer", "x-request-id",
})


def _safe_status(status: Any) -> int | None:
    if type(status) is not int or not 200 <= status <= 599 or status in {204, 205, 304}:
        return None                         # not suitable for a JSON problem response
    try:
        HTTPStatus(status)
    except ValueError:
        return None
    return status


def _safe_exception_headers(headers: Mapping[str, Any] | None) -> dict[str, str]:
    """Keep legitimate framework headers, rejecting invalid names, injection and framing overrides."""
    safe: dict[str, str] = {}
    for name, value in (headers or {}).items():
        if not isinstance(name, str) or not _HEADER_NAME.fullmatch(name):
            continue
        if name.lower() in _BLOCKED_RESPONSE_HEADERS or not isinstance(value, str) or len(value) > 8192:
            continue
        if any((ord(char) < 32 and char != "\t") or ord(char) == 127 for char in value):
            continue
        try:
            value.encode("latin-1")
        except UnicodeEncodeError:
            continue
        if name.lower() == "retry-after":
            if not value.isascii() or not value.isdecimal() or len(value) > 5:
                continue
            if _valid_retry_after(int(value)) is None:
                continue
        safe[name] = value
    return safe


def register_error_handlers(app: FastAPI, *, type_base_url: str | None = None) -> None:
    def respond(request: Request, exc: BaseException, info: ErrorInfo, *, summary: str | None = None,
                extra: Mapping[str, Any] | None = None, response_headers: Mapping[str, Any] | None = None) -> JSONResponse:
        candidate_id = request.scope.get("request_id")
        request_id = candidate_id if isinstance(candidate_id, str) and _VALID_ID.fullmatch(candidate_id) else None
        route = request.scope.get("route")
        route_template = getattr(route, "path", "unmatched")
        report(exc, info, channel="http", context={"method": request.method, "route": route_template})
        headers = _safe_exception_headers(response_headers)
        if request_id:
            headers["X-Request-ID"] = request_id
        # Do not assert Bearer (or any scheme) globally; auth adapters may supply their own challenge.
        if info.retry_after is not None and _valid_retry_after(info.retry_after) is not None:
            headers["Retry-After"] = str(info.retry_after)
        return JSONResponse(problem_body(info, request_id=request_id, instance=request.url.path,
                                         type_base_url=type_base_url, extra=extra),
                            status_code=info.http_status, headers=headers, media_type=PROBLEM_MEDIA_TYPE)

    @app.exception_handler(DomainError)
    async def _domain(request: Request, exc: DomainError) -> JSONResponse:
        return respond(request, exc, classify(exc))

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        info = ErrorInfo(VALIDATION_ERROR_CODE, 422, Severity.INFO, "The request data is not valid")
        locs = describe_validation(exc.errors())
        return respond(request, exc, info, extra={"errors": locs})

    @app.exception_handler(StarletteHTTPException)
    async def _framework(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        status = _safe_status(exc.status_code)
        if status is None:
            return respond(request, exc, classify(exc))
        info = ErrorInfo(f"HTTP_{status}", status, Severity.INFO, HTTPStatus(status).phrase)
        return respond(request, exc, info, response_headers=exc.headers)

    @app.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception) -> JSONResponse:
        return respond(request, exc, classify(exc))      # generic body + request_id; this reference omits raw tracebacks


# ═════════════════════════ WebSocket (same classifier, frame instead of response) ═════════════════════════
def ws_error_frame(exc: BaseException, request_id: str | None) -> dict[str, Any]:
    info = classify(exc)
    report(exc, info, channel="ws")
    return {"status": "error", "error_code": info.code, "detail": info.public_message, "request_id": request_id}


# ═════════════════════════ error-code uniqueness test (tests/architecture/test_error_catalog.py) ═════════════════════════
def all_subclasses(cls: type) -> set[type]:
    out: set[type] = set()
    for sub in cls.__subclasses__():
        out |= {sub} | all_subclasses(sub)
    return out


def test_every_error_code_is_unique():          # import every module's errors first (conftest or explicit imports)
    seen: dict[str, type] = {}
    for cls in all_subclasses(DomainError):
        code = cls.code
        if code in seen and seen[code] is not cls and cls.__mro__[1] is not seen[code]:
            raise AssertionError(f"duplicate error code {code}: {seen[code]} and {cls}")
        seen[code] = cls
