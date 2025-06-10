#
# Copyright (C) 2024 by TheTeamVivek@Github, < https://github.com/TheTeamVivek >.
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
from AlinaMusic import HELPABLE, LOGGER, app, initialize_clients, userbot
from AlinaMusic.core.call import Alina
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

    # Load main plugins
    for mod in app.load_plugins_from("AlinaMusic/plugins"):
        if mod and hasattr(mod, "__MODULE__") and mod.__MODULE__:
            if hasattr(mod, "__HELP__") and mod.__HELP__:
                HELPABLE[mod.__MODULE__.lower()] = mod

    # Load EXTRA_PLUGINS if set
    if config.EXTRA_PLUGINS:
        if os.path.exists("xtraplugins"):
            if os.path.exists("xtraplugins/.git"):
                logger.info(
                    "Found 'xtraplugins' git directory. Attempting to pull updates."
                )
                result = await app.run_shell_command(
                    ["git", "-C", "xtraplugins", "pull"]
                )
                if result["returncode"] != 0:
                    logger.warning("Could not pull updates from EXTRA_PLUGINS_REPO")
            else:
                logger.info(
                    "Found local 'xtraplugins' directory. Using as private plugins without Git."
                )

        # Install requirements if found
        req = os.path.join("xtraplugins", "requirements.txt")
        if os.path.exists(req):
            result = await app.run_shell_command(
                ["uv", "pip", "install", "--system", "-r", req]
            )
            if result["returncode"] != 0:
                logger.error(f"Error installing extra requirements: {result['stderr']}")
                exit()

        # Try to pull updates if it's a public repo
        if os.path.exists("xtraplugins/.git"):
            result = await app.run_shell_command(["git", "-C", "xtraplugins", "pull"])
            if result["returncode"] != 0:
                logger.warning("Could not pull updates from EXTRA_PLUGINS_REPO")

        # Load the extra plugins
        for mod in app.load_plugins_from("xtraplugins"):
            if mod and hasattr(mod, "__MODULE__") and mod.__MODULE__:
                if hasattr(mod, "__HELP__") and mod.__HELP__:
                    HELPABLE[mod.__MODULE__.lower()] = mod

    LOGGER("AlinaMusic.plugins").info("Successfully Imported All Modules")

    await userbot.start()
    await Alina.start()
    LOGGER("AlinaMusic").info("Assistant Started Successfully")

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


def main():
    loop.run_until_complete(init())
    LOGGER("AlinaMusic").info("Stopping AlinaMusic! GoodBye")


if __name__ == "__main__":
    main()
