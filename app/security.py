"""HTTP protection shared by API responses, including rejected requests."""
from fastapi.responses import JSONResponse
from starlette.datastructures import MutableHeaders

from app.config import get_settings


def security_headers():
    headers = {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=(self)",
        # Restrict embedding/plugins without breaking development Swagger scripts.
        "Content-Security-Policy": "base-uri 'self'; object-src 'none'; frame-ancestors 'none'; form-action 'self'",
    }
    if get_settings().app_env == "production":
        # Browsers honor this only over HTTPS. No preload/subdomain commitment.
        headers["Strict-Transport-Security"] = "max-age=31536000"
    return headers


class SecurityMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def secured_send(message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for key, value in security_headers().items():
                    headers[key] = value
            await send(message)

        path = scope["path"].rstrip("/")
        if get_settings().app_env == "production" and (
            path in {"/docs", "/redoc", "/openapi.json"} or path.startswith("/docs/")
        ):
            response = JSONResponse({"detail": "Not Found"}, status_code=404)
            return await response(scope, receive, secured_send)
        await self.app(scope, receive, secured_send)
