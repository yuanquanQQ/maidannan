"""SQLite is single-writer. Serialize write services in one event loop.

A lock is created per running event loop so pytest can use fresh loops per
test without "attached to a different loop" failures. Production runs one
Uvicorn worker, hence one loop and one lock.
"""

import asyncio

_lock: asyncio.Lock | None = None
_loop: asyncio.AbstractEventLoop | None = None


def get_write_lock() -> asyncio.Lock:
    global _lock, _loop
    loop = asyncio.get_running_loop()
    if _lock is None or _loop is not loop:
        _lock = asyncio.Lock()
        _loop = loop
    return _lock