"""FastAPI REST API plus a standalone PyCRDT WebSocket server.

The CRDT WebSocket runs natively on port 8001 via `websockets.serve`, while
FastAPI serves the REST surface on port 8000. The ASGI mount approach has been
removed so each protocol owns its own port and lifecycle.
"""

import asyncio
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pycrdt_websocket import WebsocketServer
from pydantic import BaseModel
from websockets import serve

from agents import run_writer_agent


CRDT_HOST = "0.0.0.0"
CRDT_PORT = 8001

websocket_server = WebsocketServer(auto_clean_rooms=False)


async def run_crdt_server() -> None:
    """Run the native PyCRDT WebSocket server until the task is cancelled."""
    async with websocket_server:
        async with serve(websocket_server.serve, CRDT_HOST, CRDT_PORT):
            print(
                f"[CRDT] WebSocket server listening on ws://{CRDT_HOST}:{CRDT_PORT}"
            )
            await asyncio.Future()


@asynccontextmanager
async def lifespan(app: FastAPI):
    crdt_task = asyncio.create_task(run_crdt_server())
    try:
        yield
    finally:
        crdt_task.cancel()
        try:
            await crdt_task
        except asyncio.CancelledError:
            pass


app = FastAPI(title="AgentSync API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AgentRequest(BaseModel):
    prompt: str
    room_name: str = "agent-sync-room"


@app.post("/trigger-agent")
async def trigger_agent(req: AgentRequest):
    asyncio.create_task(run_writer_agent(req.prompt, req.room_name))
    return {"status": "Agent dispatched", "room": req.room_name}


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "message": (
            f"FastAPI REST on port 8000, CRDT WebSocket on port {CRDT_PORT}."
        ),
    }


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)
