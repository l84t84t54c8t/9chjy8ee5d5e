#
# Copyright (C) 2024 by TheTeamVivek@Github, < https://github.com/TheTeamVivek >.
#
# This file is part of < https://github.com/TheTeamVivek/YukkiMusic > project,
# and is released under the MIT License.
# Please see < https://github.com/TheTeamVivek/YukkiMusic/blob/master/LICENSE >
#
# All rights reserved.

# ──────────────────────────────────────────────────────────────
# ✅ FIX for Python 3.12 + uvloop event-loop initialization issue
# ──────────────────────────────────────────────────────────────
import asyncio as _asyncio
try:
    import uvloop as _uvloop
except Exception:
    _uvloop = None

# Use uvloop if available
if _uvloop:
    _asyncio.set_event_loop_policy(_uvloop.EventLoopPolicy())
else:
    _asyncio.set_event_loop_policy(_asyncio.DefaultEventLoopPolicy())

# Ensure there is always an event loop for the main thread
try:
    _asyncio.get_running_loop()
except RuntimeError:
    loop = _asyncio.new_event_loop()
    _asyncio.set_event_loop(loop)
# ──────────────────────────────────────────────────────────────

from aiohttp import ClientSession
from Python_ARQ import ARQ

from AlinaMusic.core.bot import AlinaBot
from AlinaMusic.core.dir import dirr
from AlinaMusic.core.git import git
from AlinaMusic.core.userbot import Userbot
from AlinaMusic.misc import dbb, heroku

from .logging import LOGGER
from config import ARQ_API_URL, ARQ_API_KEY

# Directories
dirr()

# Check Git Updates
git()

# Initialize Memory DB
dbb()

# Heroku APP
heroku()

app = AlinaBot()
userbot = Userbot()

HELPABLE = {}

aiohttpsession = None
arq = None


async def initialize_clients():
    global aiohttpsession, arq
    print("[INFO]: INITIALIZING AIOHTTP SESSION")
    aiohttpsession = ClientSession()
    print("[INFO]: INITIALIZING ARQ CLIENT")
    arq = ARQ(ARQ_API_URL, ARQ_API_KEY, aiohttpsession)
