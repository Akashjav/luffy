import asyncio
import json
import queue
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

import luffy                       # loads LUFFY's brain, ears and voice
from events import emit, event_queue, muted, typed_queue

clients = set()                    # every UI that is connected right now
last_status = {"type": "status", "state": "sleeping"}
ALLOWED_ORIGINS = {
    "http://localhost:5173", "http://127.0.0.1:5173",   # Vite (development)
    "http://localhost:8765", "http://127.0.0.1:8765",   # built UI served by this server
}


async def broadcast_events():
    """Take events from LUFFY's queue and send them to every connected UI."""
    global last_status
    while True:
        try:
            event = event_queue.get_nowait()
        except queue.Empty:
            await asyncio.sleep(0.05)
            continue

        if event["type"] == "status":
            last_status = event

        for ws in list(clients):
            try:
                await ws.send_json(event)
            except Exception:
                clients.discard(ws)


@asynccontextmanager
async def lifespan(app):
    # When the server starts: run LUFFY in a background thread
    threading.Thread(target=luffy.run, daemon=True).start()
    task = asyncio.create_task(broadcast_events())
    yield
    # When the server stops
    task.cancel()


app = FastAPI(title="LUFFY server", lifespan=lifespan)


@app.get("/status")
def home():
    return {"name": "LUFFY", "status": "running", "connected_uis": len(clients)}


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    origin = ws.headers.get("origin")
    if origin is not None and origin not in ALLOWED_ORIGINS:
        await ws.close(code=1008)      # 1008 = policy violation: not our UI
        return

    await ws.accept()
    clients.add(ws)
    await ws.send_json(last_status)     # tell the new UI LUFFY's current state
    await ws.send_json({"type": "muted", "value": muted.is_set()})

    try:
        while True:
            raw = await ws.receive_text()
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                continue                          # ignore anything that isn't JSON

            if data.get("type") == "user_text":
                text = str(data.get("text", "")).strip()[:500]   # max 500 characters
                if text:
                    typed_queue.put(text)
            elif data.get("type") == "set_muted":
                if data.get("muted"):
                    muted.set()
                else:
                    muted.clear()
                emit("muted", value=muted.is_set())
    except WebSocketDisconnect:
        clients.discard(ws)

# Serve the built React UI (ui/dist) at http://127.0.0.1:8765/
UI_DIST = Path(__file__).parent / "ui" / "dist"
if UI_DIST.exists():
    app.mount("/", StaticFiles(directory=UI_DIST, html=True), name="ui")