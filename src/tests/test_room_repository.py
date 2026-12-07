import pytest

from src.repositories import base
from src.repositories.room_repository import RoomRepository


class FakeTransaction:
    def __init__(self, events):
        self.events = events

    async def __aenter__(self):
        self.events.append("transaction_started")

    async def __aexit__(self, exc_type, exc, traceback):
        self.events.append("transaction_finished")


class FakeConnection:
    def __init__(self, events):
        self.events = events

    def transaction(self):
        return FakeTransaction(self.events)

    async def execute(self, query, *args):
        self.events.append((query, args))


class FakeAcquire:
    def __init__(self, connection, events):
        self.connection = connection
        self.events = events

    async def __aenter__(self):
        self.events.append("connection_acquired")
        return self.connection

    async def __aexit__(self, exc_type, exc, traceback):
        self.events.append("connection_released")


class FakePool:
    def __init__(self, events):
        self.events = events

    def acquire(self):
        return FakeAcquire(FakeConnection(self.events), self.events)


@pytest.mark.asyncio
async def test_exclusive_room_lock_uses_transaction_scoped_advisory_lock(monkeypatch):
    events = []
    pool = FakePool(events)

    async def get_pool():
        return pool

    monkeypatch.setattr(base, "get_pool", get_pool)

    async with RoomRepository().exclusive_room_lock("room-123"):
        assert events == [
            "connection_acquired",
            "transaction_started",
            (
                "SELECT pg_advisory_xact_lock(hashtext($1))",
                ("bingo-room:room-123",),
            ),
        ]

    assert events[-2:] == ["transaction_finished", "connection_released"]
