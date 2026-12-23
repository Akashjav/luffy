import queue
import time

DEBUG_EVENTS = True   # print every event in the terminal (for testing)

event_queue = queue.Queue()
typed_queue = queue.Queue()   # messages typed in the UI, waiting for LUFFY


def emit(event_type: str, **data):
    """Announce what LUFFY is doing, so the UI (or anyone listening) can react."""
    event = {"type": event_type, "time": time.time(), **data}
    event_queue.put(event)
    if DEBUG_EVENTS:
        print(f"  [event] {event_type}: {data}")