"""结构化日志与安全响应头。

日志一行一个 JSON，带 request_id，方便线上按一次请求串起来排查。
IP 只记前两段，避免日志里堆真实地址。
"""
import json
import logging
import time
import uuid

ACCESS_LOGGER = logging.getLogger("cet.access")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        for field in ("rid", "method", "path", "status", "ms", "client"):
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def setup_logging(level: int = logging.INFO) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)
    # 请求日志由中间件输出，关掉 uvicorn 自带的重复一行
    logging.getLogger("uvicorn.access").disabled = True


def mask_ip(ip: str | None) -> str:
    if not ip:
        return "-"
    if ":" in ip:
        return ":".join(ip.split(":")[:2]) + ":*"
    parts = ip.split(".")
    if len(parts) == 4:
        return f"{parts[0]}.{parts[1]}.*.*"
    return "*"


class RequestLogMiddleware:
    """记录每个请求的耗时与状态码，并往响应里塞 X-Request-ID。

    用纯 ASGI 实现而不是 BaseHTTPMiddleware：后者会把响应包一层，
    SSE 流式输出有被缓冲的风险。
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        rid = uuid.uuid4().hex[:12]
        scope.setdefault("state", {})["request_id"] = rid
        start = time.perf_counter()
        status = {"code": 0}

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                status["code"] = message["status"]
                headers = message.setdefault("headers", [])
                headers.append((b"x-request-id", rid.encode()))
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        except Exception:
            ACCESS_LOGGER.exception(
                "request failed",
                extra={
                    "rid": rid,
                    "method": scope.get("method"),
                    "path": scope.get("path"),
                    "status": 500,
                    "ms": round((time.perf_counter() - start) * 1000, 1),
                    "client": mask_ip((scope.get("client") or ("",))[0]),
                },
            )
            raise
        else:
            path = scope.get("path") or ""
            # 静态资源太多太吵，只记接口和页面
            if not path.startswith("/assets/"):
                ACCESS_LOGGER.info(
                    "request",
                    extra={
                        "rid": rid,
                        "method": scope.get("method"),
                        "path": path,
                        "status": status["code"],
                        "ms": round((time.perf_counter() - start) * 1000, 1),
                        "client": mask_ip((scope.get("client") or ("",))[0]),
                    },
                )


BASE_HEADERS = [
    ("X-Content-Type-Options", "nosniff"),
    ("X-Frame-Options", "SAMEORIGIN"),
    ("Referrer-Policy", "strict-origin-when-cross-origin"),
    ("Permissions-Policy", "camera=(), microphone=(), geolocation=()"),
]

# 生产环境才下发：Vite 开发服务器需要 eval、内联脚本，加了会白屏
CSP = "; ".join(
    [
        "default-src 'self'",
        "script-src 'self'",
        "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data: blob:",
        "font-src 'self' data:",
        "connect-src 'self'",
        "media-src 'self' blob:",
        "frame-src 'self' blob:",
        "object-src 'self' blob:",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'self'",
    ]
)


class SecurityHeadersMiddleware:
    def __init__(self, app, with_csp: bool = False):
        self.app = app
        self.with_csp = with_csp

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = list(BASE_HEADERS)
        if self.with_csp:
            headers.append(("Content-Security-Policy", CSP))

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                existing = {key.lower() for key, _ in message.get("headers") or []}
                bucket = message.setdefault("headers", [])
                for key, value in headers:
                    if key.lower().encode() not in existing:
                        bucket.append((key.encode(), value.encode()))
            await send(message)

        await self.app(scope, receive, send_wrapper)
