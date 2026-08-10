"""
Periodic zombie process reaper.

On Linux, when yt-dlp (running inside worker threads via @asyncify)
spawns ffmpeg / ffprobe subprocesses, the main asyncio event loop's
child watcher never sees them.  Once they exit, they stay as zombies
(state Z) because nobody calls waitpid().

This module provides a lightweight background coroutine that sweeps
up those zombies every `interval` seconds.
"""

import asyncio
import logging
import os

logger = logging.getLogger(__name__)


async def zombie_reaper(interval: int = 30):
    """Periodically reap zombie child processes.

    Calls ``os.waitpid(-1, os.WNOHANG)`` in a loop until there are
    no more exited children, then sleeps for *interval* seconds and
    repeats.  Safe to run as a fire-and-forget ``asyncio.create_task``.
    """
    while True:
        try:
            reaped = 0
            while True:
                try:
                    pid, status = os.waitpid(-1, os.WNOHANG)
                    if pid == 0:
                        # No more exited children right now.
                        break
                    reaped += 1
                except ChildProcessError:
                    # No child processes at all.
                    break
            if reaped:
                logger.debug("Reaped %d zombie process(es)", reaped)
        except Exception as e:
            logger.debug("Zombie reaper cycle error: %s", e)
        await asyncio.sleep(interval)
