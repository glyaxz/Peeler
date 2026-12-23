import asyncio
import logging
import threading


class SyncScheduler:
    def __init__(self, interval: int, callback) -> None:
        self.interval = max(interval, 60)
        self.callback = callback
        self._lock = threading.Lock()
        self._stopped = threading.Event()

    def run_once(self) -> bool:
        if not self._lock.acquire(blocking=False):
            logging.getLogger("peeler").info("sync skipped: another run is active")
            return False
        try:
            self.callback()
            return True
        finally:
            self._lock.release()

    async def serve(self) -> None:
        loop = asyncio.get_running_loop()
        while not self._stopped.is_set():
            await loop.run_in_executor(None, self.run_once)
            await asyncio.sleep(self.interval)

    def stop(self) -> None:
        self._stopped.set()
