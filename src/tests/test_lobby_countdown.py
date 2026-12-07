from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from src.api import main


@pytest.mark.asyncio
async def test_duplicate_lobby_countdown_start_is_treated_as_success(monkeypatch):
    room_id = "room-1"
    room = SimpleNamespace(
        state="waiting",
        countdown_started_at=datetime.now(timezone.utc) - timedelta(seconds=31),
        countdown_seconds=30,
    )

    class RoomServiceStub:
        async def get_room(self, requested_room_id):
            assert requested_room_id == room_id
            return room

    async def acquire(_name, _ttl):
        return True

    async def release(_name):
        return None

    async def broadcast(_room_id, _message):
        return None

    async def start_already_started_round(requested_room_id):
        assert requested_room_id == room_id
        assert room_id in main._active_lobby_timers
        room.state = "running"
        raise main.InvalidStateError("Game already started")

    monkeypatch.setattr(main.loop_lock, "try_acquire", acquire)
    monkeypatch.setattr(main.loop_lock, "release", release)
    monkeypatch.setattr(main.manager, "broadcast", broadcast)
    monkeypatch.setattr(main, "get_room_service", RoomServiceStub)
    monkeypatch.setattr(main, "start_round_and_announce", start_already_started_round)
    main._active_lobby_timers.add(room_id)

    try:
        await main.lobby_countdown_task(room_id)
        assert room.state == "running"
        assert room_id not in main._active_lobby_timers
    finally:
        main._active_lobby_timers.discard(room_id)
