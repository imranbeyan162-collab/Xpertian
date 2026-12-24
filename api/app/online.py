# api/app/online.py
"""All of Xpertia as one program with one address: the website, and the API under /api.

This is what runs online. On your own computer the two run apart, see README.md.
"""
import os
from pathlib import Path

from starlette.applications import Starlette
from starlette.datastructures import MutableHeaders
from starlette.middleware import Middleware
from starlette.middleware.gzip import GZipMiddleware
from starlette.responses import Response
from starlette.routing import Mount
from starlette.staticfiles import StaticFiles
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.main import app as api

# Where `npm run build` puts the finished website
WEBSITE = Path(os.getenv("WEBSITE_DIR") or Path(__file__).resolve().parents[2] / "web" / "out")

SAFE_HEADERS = {
    # Nobody can put our pages inside their own website to trick people into clicking
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    # Other websites never see the address you came from, because invite links are secret
    "Referrer-Policy": "same-origin",
    # Browsers remember to always use the locked connection
    "Strict-Transport-Security": "max-age=31536000",
}


class SafeHeaders:
    """Adds the headers above to every answer, and keeps answers of the API out of every cache."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_safely(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for name, value in SAFE_HEADERS.items():
                    headers.setdefault(name, value)
                headers.setdefault("Cache-Control", "no-store")
            await send(message)

        await self.app(scope, receive, send_safely)


class Website(StaticFiles):
    """The finished website. The page /login is the file login.html."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        is_page = path != "." and not Path(path).suffix
        response = await super().get_response(f"{path}.html" if is_page else path, scope)
        # Files in _next/static get a new name whenever they change. Everything else is asked for again.
        forever = Path(path).parts[:2] == ("_next", "static") and response.status_code in (200, 304)
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable" if forever else "no-cache"
        return response


app = Starlette(
    routes=[
        Mount("/api", app=api),
        # Smaller files, so pages open faster on a phone
        Mount("/", app=Website(directory=WEBSITE, html=True), middleware=[Middleware(GZipMiddleware)]),
    ],
    middleware=[Middleware(SafeHeaders)],
)
