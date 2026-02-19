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

from pyrogram import idle
from pytgcalls.exceptions import NoActiveGroupCall

import config
from AlinaMusic import HELPABLE, LOGGER, app, userbot, initialize_clients, aiohttpsession
from AlinaMusic.core.call import Alina
from AlinaMusic.platforms import youtube
from AlinaMusic.misc import sudo
from AlinaMusic.utils.database import get_banned_users, get_gbanned
from config import BANNED_USERS

logger = LOGGER("AlinaMusic")
loop = asyncio.get_event_loop()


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
        extra_plugins_dir = "xtraplugins"
        if os.path.exists(extra_plugins_dir):
            git_dir = os.path.join(extra_plugins_dir, ".git")
            if os.path.exists(git_dir):
                result = await app.run_shell_command(
                    ["git", "-C", extra_plugins_dir, "pull"],
                    env={"GIT_TERMINAL_PROMPT": "0"},
                )
                if result["returncode"] != 0:
                    logger.warning(
                        "Unable to pull extra plugins updates. "
                        "Continuing with local xtraplugins folder."
                    )
        else:
            result = await app.run_shell_command(
                ["git", "clone", config.EXTRA_PLUGINS_REPO, extra_plugins_dir],
                env={"GIT_TERMINAL_PROMPT": "0"},
            )
            if result["returncode"] != 0:
                logger.warning(
                    "Unable to clone extra plugins repo. "
                    "Continuing with local xtraplugins folder."
                )
                os.makedirs(extra_plugins_dir, exist_ok=True)

        req = os.path.join(extra_plugins_dir, "requirements.txt")
        if os.path.exists(req):
            result = await app.run_shell_command(
                ["uv", "pip", "install", "--system", "-r", req]
            )
            if result["returncode"] != 0:
                logger.error(f"Error installing requirements: {result['stderr']}")

        for mod in app.load_plugins_from(extra_plugins_dir):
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

    ### if config.COOKIES_URL:
        ### await youtube.save_cookies(config.COOKIES_URL)
        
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
    loop.run_until_complete(init())
    LOGGER("AlinaMusic").info("Stopping AlinaMusic! GoodBye")


if __name__ == "__main__":
    main()
