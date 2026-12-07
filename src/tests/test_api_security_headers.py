import pytest
from starlette.requests import Request
from starlette.responses import Response

from src.api.main import security_headers


def _request(path: str) -> Request:
    return Request({
        "type": "http",
        "method": "GET",
        "scheme": "https",
        "path": path,
        "query_string": b"",
        "headers": [],
        "server": ("example.com", 443),
        "client": ("127.0.0.1", 12345),
        "http_version": "1.1",
    })


@pytest.mark.asyncio
@pytest.mark.parametrize("path", ["/app", "/bingo", "/admin", "/agent"])
async def test_telegram_web_apps_can_be_embedded_by_telegram(path):
    async def call_next(request):
        return Response()

    response = await security_headers(_request(path), call_next)

    assert "X-Frame-Options" not in response.headers
    assert "frame-ancestors https://telegram.org https://*.telegram.org" in response.headers["Content-Security-Policy"]


@pytest.mark.asyncio
async def test_non_web_app_routes_cannot_be_framed():
    async def call_next(request):
        return Response()

    response = await security_headers(_request("/api/health"), call_next)

    assert response.headers["X-Frame-Options"] == "DENY"
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]
