import asyncio
from collections.abc import Awaitable, Callable

from infrastructure.output.postgresql.database.session import engine


async def listen_for_notifications(
    channel: str,
    process_pending: Callable[[asyncio.Event, asyncio.Event], Awaitable[None]],
) -> None:
    wake = asyncio.Event()
    disconnected = asyncio.Event()

    def on_notification(*_args):
        wake.set()

    def on_disconnect(_connection):
        disconnected.set()
        wake.set()

    async with engine.connect() as connection:
        raw = await connection.get_raw_connection()
        listener = raw.driver_connection
        listener.add_termination_listener(on_disconnect)
        try:
            await listener.add_listener(channel, on_notification)
            # Read persisted work after subscribing, including after reconnects.
            await process_pending(wake, disconnected)
        finally:
            listener.remove_termination_listener(on_disconnect)
            if not listener.is_closed():
                await listener.remove_listener(channel, on_notification)
