"""Headless PyCRDT client that streams tokens into a shared Yjs document."""

import asyncio
from typing import AsyncIterator

from pycrdt import Doc, Text
from pycrdt_websocket import WebsocketProvider
from websockets import connect


class CRDTManager:
    def __init__(
        self, room_name: str = "agent-sync-room", ws_url: str = "ws://localhost:8001"
    ):
        self.room_name = room_name
        self.ws_url = f"{ws_url}/{room_name}"
        self.ydoc = Doc()
        self.shared_text = self.ydoc.get("default", type=Text)

    async def stream_text(self, token_generator: AsyncIterator[str], agent_name: str = "AI_Writer") -> None:
        print(f"[{agent_name}] Connecting to {self.ws_url}...")
        websocket = None
        last_error = None
        for attempt in range(1, 6):
            try:
                websocket = await connect(self.ws_url)
                break
            except OSError as error:
                last_error = error
                if attempt == 5:
                    raise
                await asyncio.sleep(0.3 * attempt)

        if websocket is None:
            raise last_error if last_error else RuntimeError("Unable to connect to CRDT server.")

        try:
            async with WebsocketProvider(self.ydoc, websocket):
                with self.ydoc.transaction():
                    self.shared_text += f"\n\n[{agent_name}]: "
                await asyncio.sleep(0.05)

                async for token in token_generator:
                    with self.ydoc.transaction():
                        self.shared_text += token
                    await asyncio.sleep(0.02)
        finally:
            await websocket.close()

        print(f"[{agent_name}] Finished streaming.")
