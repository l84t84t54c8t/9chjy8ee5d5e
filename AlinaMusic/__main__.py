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
import signal
import sys
from contextlib import suppress

from pyrogram import idle
from pytgcalls.exceptions import NoActiveGroupCall

import config
from AlinaMusic import HELPABLE, LOGGER, app, userbot
#initialize_clients, aiohttpsession
from AlinaMusic.utils.zombie_reaper import zombie_reaper
from AlinaMusic.core.call import Alina
from AlinaMusic.platforms import youtube
from AlinaMusic.misc import sudo
from AlinaMusic.utils.database import get_banned_users, get_gbanned
from config import BANNED_USERS

logger = LOGGER("AlinaMusic")
loop = asyncio.get_event_loop()


async def init():
    started_services = {
        "app": False,
        "userbot": False,
        "call": False,
    }

    async def shutdown():
        stop_tasks = []
        stop_tasks.append(youtube.close())
        if started_services["call"]:
            stop_tasks.append(Alina.stop())
        if started_services["userbot"]:
            stop_tasks.append(userbot.stop())
        if started_services["app"]:
            stop_tasks.append(app.stop())

        if stop_tasks:
            results = await asyncio.gather(*stop_tasks, return_exceptions=True)
            for result in results:
                if isinstance(result, asyncio.CancelledError):
                    logger.info("Shutdown task cancelled during Ctrl+C, continuing...")
                elif isinstance(result, Exception):
                    logger.warning(f"Error during shutdown: {result}")

#        if aiohttpsession and not aiohttpsession.closed:
#            with suppress(asyncio.CancelledError):
#                logger.info("Closing aiohttp session...")
#                await aiohttpsession.close()
#                logger.info("aiohttp session closed.")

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
    # await initialize_clients()
    await app.start()
    started_services["app"] = True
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
                ["uv", "pip", "install", "--system", "--break-system-packages", "-r", req]
            )
            if result["returncode"] != 0:
                logger.error(f"Error installing requirements: {result['stderr']}")

        for mod in app.load_plugins_from(extra_plugins_dir):
            if mod and hasattr(mod, "__MODULE__") and mod.__MODULE__:
                if hasattr(mod, "__HELP__") and mod.__HELP__:
                    HELPABLE[mod.__MODULE__.lower()] = mod

    LOGGER("AlinaMusic.plugins").info("Successfully Imported All Modules ")
    await userbot.start()
    started_services["userbot"] = True
    await Alina.start()
    started_services["call"] = True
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

    # -- Zombie process prevention --
    # On Linux, install SIGCHLD handler so the kernel auto-reaps children
    # spawned from worker threads (yt-dlp -> ffmpeg/ffprobe).
    if sys.platform != "win32":
        try:
            signal.signal(signal.SIGCHLD, signal.SIG_IGN)
            logger.info("SIGCHLD set to SIG_IGN (auto-reap children)")
        except OSError as e:
            logger.warning("Could not set SIGCHLD handler: %s", e)

    # Periodic fallback reaper for any zombies the signal handler misses
    reaper_task = asyncio.create_task(zombie_reaper(interval=30))
    logger.info("Zombie reaper background task started")

    LOGGER("AlinaMusic").info("AlinaMusic Started Successfully")
    try:
        await idle()
    except (KeyboardInterrupt, asyncio.CancelledError):
        logger.info("Received Ctrl+C. Shutting down AlinaMusic...")
    finally:
        reaper_task.cancel()
        with suppress(asyncio.CancelledError):
            await reaper_task
        await shutdown()


def main():
    try:
        loop.run_until_complete(init())
    except KeyboardInterrupt:
        LOGGER("AlinaMusic").info("Interrupted by Ctrl+C")
    LOGGER("AlinaMusic").info("Stopping AlinaMusic! GoodBye")


if __name__ == "__main__":
    main()
