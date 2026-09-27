#
# Copyright (C) 2024 by TheTeamVivek@Github, < https://github.com/TheTeamVivek >.
#
# This file is part of < https://github.com/TheTeamVivek/YukkiMusic > project,
# and is released under the MIT License.
# Please see < https://github.com/TheTeamVivek/YukkiMusic/blob/master/LICENSE >
#
# All rights reserved.


import asyncio as _asyncio
import uvloop as _uvloop

_asyncio.set_event_loop_policy(_uvloop.EventLoopPolicy())


try:
    _asyncio.get_running_loop()
except RuntimeError:
    _asyncio.set_event_loop(_asyncio.new_event_loop())

"""
# from aiohttp import ClientSession
# try:
#    from Python_ARQ import ARQ
# except ImportError:
#    ARQ = None
"""

from AlinaMusic.core.bot import AlinaBot
from AlinaMusic.core.dir import dirr
from AlinaMusic.core.git import git
from AlinaMusic.core.userbot import Userbot
from AlinaMusic.misc import dbb, heroku

from .logging import LOGGER
# from config import ARQ_API_URL, ARQ_API_KEY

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

# aiohttpsession = None
# arq = None

# async def initialize_clients():
#    global aiohttpsession, arq
#    print("[INFO]: INITIALIZING AIOHTTP SESSION")
#    aiohttpsession = ClientSession()
#    if ARQ is not None:
#        print("[INFO]: INITIALIZING ARQ CLIENT")
#        arq = ARQ(ARQ_API_URL, ARQ_API_KEY, aiohttpsession)
#    else:
#        print("[WARNING]: ARQ module not available, skipping ARQ initialization")
