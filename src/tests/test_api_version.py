import json

import pytest

from src.api.main import APP_VERSION, health_check


@pytest.mark.asyncio
async def test_health_reports_current_app_version_without_caching():
    response = await health_check()

    assert json.loads(response.body)["version"] == APP_VERSION
    assert response.headers["cache-control"] == "no-store"
