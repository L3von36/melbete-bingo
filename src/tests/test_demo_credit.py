from unittest.mock import AsyncMock
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from src.bot import telegram_bot
from src.api.routers import wallet as wallet_router
from src.core.config import settings
from src.services.room_service import RoomService


@pytest.mark.asyncio
@pytest.mark.parametrize(("demo_mode", "app_env"), [(False, "development"), (True, "production")])
async def test_demo_credit_endpoint_is_unavailable_when_disabled(monkeypatch, demo_mode, app_env):
    monkeypatch.setattr(settings, "demo_mode", demo_mode)
    monkeypatch.setattr(settings, "app_env", app_env)
    monkeypatch.setattr(wallet_router, "_require_player_identity", AsyncMock())

    with pytest.raises(HTTPException) as error:
        await wallet_router.add_demo_credit("player-1")

    assert error.value.status_code == 404


@pytest.mark.asyncio
async def test_demo_credit_endpoint_grants_only_when_enabled(monkeypatch):
    monkeypatch.setattr(settings, "demo_mode", True)
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(wallet_router, "_require_player_identity", AsyncMock())
    monkeypatch.setattr(wallet_router, "_reject_if_banned", AsyncMock())
    monkeypatch.setattr(wallet_router, "enforce_rate_limit", lambda *args: None)

    class DemoWalletService:
        async def grant_demo_credit(self, player_id, amount):
            return type("Transaction", (), {"id": "demo-1", "amount": amount})()

    monkeypatch.setattr(wallet_router, "get_wallet_service", lambda: DemoWalletService())

    result = await wallet_router.add_demo_credit(
        "player-1",
        {
            "amount": 2750,
            "fake_phone_number": "not-a-real-phone",
            "fake_transaction_reference": "FAKE-REF",
        },
    )

    assert result["amount"] == 2750
    assert result["transaction_id"] == "demo-1"
    assert result["withdrawable"] is False
    wallet_router._require_player_identity.assert_awaited_once()
    wallet_router._reject_if_banned.assert_awaited_once_with("player-1")


@pytest.mark.asyncio
async def test_demo_credit_rejects_missing_fake_payment_details(monkeypatch):
    monkeypatch.setattr(settings, "demo_mode", True)
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(wallet_router, "_require_player_identity", AsyncMock())

    with pytest.raises(HTTPException) as error:
        await wallet_router.add_demo_credit(
            "player-1",
            {"amount": 500, "fake_phone_number": "", "fake_transaction_reference": "FAKE"},
        )

    assert error.value.status_code == 400


def test_demo_room_is_separate_and_only_available_outside_production(monkeypatch):
    monkeypatch.setattr(settings, "demo_mode", True)
    monkeypatch.setattr(settings, "app_env", "development")
    assert RoomService.available_tracks() == ("real_10", "bonus")
    bonus_settings = type(
        "Settings",
        (),
        {"stake_amount_bonus": 10, "bot_enabled_bonus": False, "max_bots_bonus": 0},
    )()
    assert RoomService()._track_settings(bonus_settings, "bonus")["funding_mode"] == "bonus_only"

    monkeypatch.setattr(settings, "app_env", "production")
    assert RoomService.available_tracks() == ("real_10",)


@pytest.mark.asyncio
async def test_bot_menu_opens_app_directly_and_offers_demo_topup(monkeypatch):
    monkeypatch.setattr(settings, "demo_mode", True)
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(settings, "public_base_url", "https://eskibet.example")

    class Wallets:
        async def get_or_create_wallet(self, player_id):
            return SimpleNamespace(balance=0, bonus_balance=0, won_balance=0)

    class Admin:
        async def get_settings(self):
            return SimpleNamespace(stake_amount=10)

    bot = telegram_bot.MelbeteBingoBot()
    bot._wallets = Wallets()
    bot._admin_service = Admin()
    reply_text = AsyncMock()
    update = SimpleNamespace(message=SimpleNamespace(reply_text=reply_text))
    player = SimpleNamespace(id="tg_123", payment_name=None, display_name="Test")

    await bot._send_main_menu(update, player)

    keyboard = reply_text.call_args.kwargs["reply_markup"].inline_keyboard
    buttons = [button for row in keyboard for button in row]
    assert buttons[0].web_app.url == "https://eskibet.example/app"
    assert any(button.callback_data == "demo_credit" for button in buttons)


@pytest.mark.asyncio
async def test_bot_demo_topup_grants_play_only_credit_and_open_button(monkeypatch):
    monkeypatch.setattr(settings, "demo_mode", True)
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(settings, "public_base_url", "https://eskibet.example")
    rate_limit = AsyncMock()
    monkeypatch.setattr(telegram_bot, "enforce_rate_limit", rate_limit)

    class Players:
        async def get_by_telegram_id(self, telegram_id):
            return SimpleNamespace(id="tg_123", registration_state="complete", is_banned=False)

    transaction = SimpleNamespace(amount=1000, balance_after=1000)

    class Wallets:
        async def grant_demo_credit(self, player_id):
            return transaction

    bot = telegram_bot.MelbeteBingoBot()
    bot._players = Players()
    bot._wallets = Wallets()
    reply_text = AsyncMock()
    update = SimpleNamespace(
        from_user=SimpleNamespace(id=123),
        message=SimpleNamespace(reply_text=reply_text),
    )

    await bot.demo_credit_command(update, None)

    rate_limit.assert_called_once_with("demo_credit", "tg_123")
    assert "cannot be withdrawn" in reply_text.call_args.args[0]
    button = reply_text.call_args.kwargs["reply_markup"].inline_keyboard[0][0]
    assert button.web_app.url == "https://eskibet.example/bingo?track=bonus"
