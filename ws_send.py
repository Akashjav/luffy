import asyncio
import json

import websockets


async def main():
    async with websockets.connect("ws://127.0.0.1:8765/ws") as ws:
        await ws.send(json.dumps({"type": "user_text", "text": "What time is it?"}))
        print("Sent! Listen to LUFFY...")
        await asyncio.sleep(1)


asyncio.run(main())