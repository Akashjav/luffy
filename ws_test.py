import asyncio
import json

import websockets


async def main():
    try:
        async with websockets.connect("ws://127.0.0.1:8765/ws") as ws:
            print("Connected to LUFFY! Waiting for events...\n")
            async for message in ws:
                print(json.loads(message))
    except websockets.exceptions.ConnectionClosed:
        print("\nLUFFY server stopped. Bye!")
    except OSError:
        print("Can't connect. Is the server running?")


asyncio.run(main())