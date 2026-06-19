#
# Check Served Chats & Users Command
# Sends a test message to all served chats/users
# and removes any that fail (bot removed/blocked).
#

import asyncio

from pyrogram.errors import FloodWait
from pyrogram.types import Message

from AlinaMusic import app
from AlinaMusic.misc import SUDOERS
from AlinaMusic.utils.database import (
    delete_served_chat,
    delete_served_user,
    get_served_chats,
    get_served_users,
)
from AlinaMusic.utils.decorators.language import language
from strings import command


@app.on_message(command("CHECKSERVED_COMMAND") & SUDOERS)
@language
async def check_served(client, message: Message, _):
    mystic = await message.reply_text(_["served_1"])

    if len(message.command) > 1:
        query = message.text.split(None, 1)[1]
        delete_msg = False
    else:
        query = _["served_4"]
        delete_msg = True

    # --- Check served chats ---
    chats = await get_served_chats()
    total_chats = len(chats)
    removed_chats = 0

    for chat in chats:
        chat_id = int(chat["chat_id"])
        try:
            m = await app.send_message(chat_id, query)
            if delete_msg:
                await m.delete()
            await asyncio.sleep(0.3)
        except FloodWait as e:
            await asyncio.sleep(int(e.value))
        except Exception:
            await delete_served_chat(chat_id)
            removed_chats += 1

    # --- Check served users ---
    users = await get_served_users()
    total_users = len(users)
    removed_users = 0

    for user in users:
        user_id = int(user["user_id"])
        try:
            m = await app.send_message(user_id, query)
            if delete_msg:
                await m.delete()
            await asyncio.sleep(0.3)
        except FloodWait as e:
            await asyncio.sleep(int(e.value))
        except Exception:
            await delete_served_user(user_id)
            removed_users += 1

    await mystic.edit_text(
        _["served_2"].format(
            total_chats,
            removed_chats,
            total_chats - removed_chats,
            total_users,
            removed_users,
            total_users - removed_users,
        )
    )
