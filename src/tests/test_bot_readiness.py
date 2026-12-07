from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from src.bot import telegram_bot


@pytest.mark.asyncio
async def test_ready_command_reports_bot_and_database_ready(monkeypatch):
    pool = SimpleNamespace(fetchval=AsyncMock(return_value=1))
    monkeypatch.setattr(telegram_bot, "get_pool", AsyncMock(return_value=pool))
    message = SimpleNamespace(reply_text=AsyncMock())
    update = SimpleNamespace(message=message)

    await telegram_bot.MelbeteBingoBot().ready_command(update, SimpleNamespace())

    pool.fetchval.assert_awaited_once_with("SELECT 1")
    message.reply_text.assert_awaited_once_with("✅ Bot and database are ready.")


@pytest.mark.asyncio
async def test_ready_command_reports_database_unavailable(monkeypatch):
    monkeypatch.setattr(
        telegram_bot,
        "get_pool",
        AsyncMock(side_effect=RuntimeError("database unavailable")),
    )
    message = SimpleNamespace(reply_text=AsyncMock())
    update = SimpleNamespace(message=message)

    await telegram_bot.MelbeteBingoBot().ready_command(update, SimpleNamespace())

    message.reply_text.assert_awaited_once_with("⚠️ Bot is online, but the database is unavailable.")
