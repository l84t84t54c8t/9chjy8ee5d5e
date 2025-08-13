#
# Copyright (C) 2024-2025 by TheTeamVivek@Github, < https://github.com/TheTeamVivek >.
#
# This file is part of < https://github.com/TheTeamVivek/YukkiMusic > project,
# and is released under the MIT License.
# Please see < https://github.com/TheTeamVivek/YukkiMusic/blob/master/LICENSE >
#
# All rights reserved.
#
import asyncio
import contextlib
import sys

from pyrogram import Client
from pyrogram.errors import ChatWriteForbidden

import config
from ..logging import LOGGER

assistants = []
assistantids = []


class Userbot:
    def __init__(self):
        self.clients = [
            Client(
                f"AlinaString_{i}",
                api_id=config.API_ID,
                api_hash=config.API_HASH,
                session_string=session.strip(),
            )
            for i, session in enumerate(config.STRING_SESSIONS, start=1)
        ]
        self.handlers = []

    async def _start(self, client, index):
        LOGGER(__name__).info(f"Starting Assistant Client {index}")
        try:
            await client.start()
            assistants.append(index)
            try:
                await client.send_message(config.LOG_GROUP_ID, "<b>یاریدەدەر چالاککرا</b>")
            except ChatWriteForbidden:
                try:
                    await client.join_chat(config.LOG_GROUP_ID)
                    await client.send_message(config.LOG_GROUP_ID, "<b>یاریدەدەر چالاککرا</b>")
                except Exception:
                    LOGGER(__name__).error(
                        f"Assistant Account {index} failed to send message in log group. "
                        f"Ensure the assistant is added to the log group."
                    )
                    sys.exit(1)

            get_me = await client.get_me()
            client.username = get_me.username
            client.id = get_me.id
            client.mention = get_me.mention
            assistantids.append(get_me.id)
            client.name = f"{get_me.first_name} {get_me.last_name or ''}".strip()

            # Add stored handlers to the client
            for handler, group in self.handlers:
                client.add_handler(handler, group)

        except Exception as e:
            LOGGER(__name__).error(
                f"Assistant Account {index} failed with error: {str(e)}. Exiting..."
            )
            sys.exit(1)

    async def start(self):
        """Start all clients."""
        tasks = [
            self._start(client, i) for i, client in enumerate(self.clients, start=1)
        ]
        await asyncio.gather(*tasks)

    async def stop(self):
        """Gracefully stop all clients."""
        tasks = []
        for client in self.clients:
            with contextlib.suppress(Exception):
                tasks.append(client.stop())  # ✅ use stop() instead of disconnect()
        await asyncio.gather(*tasks)
