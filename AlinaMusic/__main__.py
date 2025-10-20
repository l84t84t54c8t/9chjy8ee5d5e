#
# Copyright (C) 2025 by TheTeamVivek@Github, < https://github.com/TheTeamVivek >.
#
# This file is part of < https://github.com/TheTeamVivek/YukkiMusic > project,
# and is released under the MIT License.
# Please see < https://github.com/TheTeamVivek/YukkiMusic/blob/master/LICENSE >
#
# All rights reserved.
import asyncio
import os

# Set uvloop policy BEFORE any other imports that might create event loops
try:
    import uvloop
    asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())
except ImportError:
    pass  # uvloop not available, use default policy

from pyrogram import idle, utils
from pytgcalls.exceptions import NoActiveGroupCall

import config
from AlinaMusic import HELPABLE, LOGGER, app, userbot, initialize_clients, aiohttpsession
from AlinaMusic.core.call import Alina
from AlinaMusic.misc import sudo
from AlinaMusic.utils.database import get_banned_users, get_gbanned
from config import BANNED_USERS

logger = LOGGER("AlinaMusic")

def get_peer_type_new(peer_id: int) -> str:
    peer_id_str = str(peer_id)
    if not peer_id_str.startswith("-"):
        return "user"
    elif peer_id_str.startswith("-100"):
        return "channel"
    else:
        return "chat"

utils.get_peer_type = get_peer_type_new

async def init():
    if len(config.STRING_SESSIONS) == 0:
        logger.error("No Assistant Clients Vars Defined!.. Exiting Process.")
        return
    if not config.SPOTIFY_CLIENT_ID and not config.SPOTIFY_CLIENT_SECRET:
        logger.warning(
            "No Spotify Vars defined. Your bot won't be able to play spotify queries."
        )
    try:
        users = await get_gbanned()
        for user_id in users:
            BANNED_USERS.add(user_id)
        users = await get_banned_users()
        for user_id in users:
            BANNED_USERS.add(user_id)
    except Exception:
        pass
    await sudo()
    await initialize_clients()
    await app.start()
    for mod in app.load_plugins_from("AlinaMusic/plugins"):
        if mod and hasattr(mod, "__MODULE__") and mod.__MODULE__:
            if hasattr(mod, "__HELP__") and mod.__HELP__:
                HELPABLE[mod.__MODULE__.lower()] = mod

    if config.EXTRA_PLUGINS:
        if os.path.exists("xtraplugins"):
            result = await app.run_shell_command(["git", "-C", "xtraplugins", "pull"])
            if result["returncode"] != 0:
                logger.error(
                    f"Error pulling updates for extra plugins: {result['stderr']}"
                )
                exit()
        else:
            result = await app.run_shell_command(
                ["git", "clone", config.EXTRA_PLUGINS_REPO, "xtraplugins"]
            )
            if result["returncode"] != 0:
                logger.error(f"Error cloning extra plugins: {result['stderr']}")
                exit()

        req = os.path.join("xtraplugins", "requirements.txt")
        if os.path.exists(req):
            result = await app.run_shell_command(
                ["uv", "pip", "install", "--system", "-r", req]
            )
            if result["returncode"] != 0:
                logger.error(f"Error installing requirements: {result['stderr']}")

        for mod in app.load_plugins_from("xtraplugins"):
            if mod and hasattr(mod, "__MODULE__") and mod.__MODULE__:
                if hasattr(mod, "__HELP__") and mod.__HELP__:
                    HELPABLE[mod.__MODULE__.lower()] = mod

    LOGGER("AlinaMusic.plugins").info("Successfully Imported All Modules ")
    await userbot.start()
    await Alina.start()
    LOGGER("AlinaMusic").info("Assistant Started Sucessfully")
    try:
        await Alina.stream_call(
            "http://docs.evostream.com/sample_content/assets/sintel1m720p.mp4"
        )
    except NoActiveGroupCall:
        LOGGER("AlinaMusic").error(
            "Please ensure the voice call in your log group is active."
        )
        exit()

    await Alina.decorators()
    LOGGER("AlinaMusic").info("AlinaMusic Started Successfully")
    await idle()
    await app.stop()
    await userbot.stop()
    await Alina.stop()
    
    # ✅ Properly close aiohttp session to prevent memory leaks
    if aiohttpsession and not aiohttpsession.closed:
        try:
            logger.info("Closing aiohttp session...")
            await aiohttpsession.close()
            logger.info("aiohttp session closed.")
        except Exception as e:
            logger.warning(f"Failed to close aiohttp session: {e}")


def main():
    # Use asyncio.run() instead of get_event_loop().run_until_complete()
    asyncio.run(init())
    LOGGER("AlinaMusic").info("Stopping AlinaMusic! GoodBye")


if __name__ == "__main__":
    main()
