#
# Copyright (C) 2024 by TheTeamVivek@Github
# This file is part of https://github.com/TheTeamVivek/YukkiMusic
# Released under the MIT License.
#

from pyrogram.types import Message

from config import BANNED_USERS
from AlinaMusic import app
from AlinaMusic.misc import SUDOERS
from AlinaMusic.utils.database import (
    blacklist_chat,
    blacklisted_chats,
    whitelist_chat,
)
from AlinaMusic.utils.decorators.language import language
from strings import command


async def extract_chat_id(chat_arg: str) -> int | None:
    """Extract chat_id from a given ID or @username."""
    try:
        if chat_arg.startswith("@") or not chat_arg.lstrip("-").isdigit():
            chat = await app.get_chat(chat_arg)
            return chat.id
        return int(chat_arg)
    except Exception:
        return None


@app.on_message(command("BLACKLISTCHAT_COMMAND") & SUDOERS)
@language
async def blacklist_chat_func(client, message: Message, _):
    try:
        chat_arg = message.text.strip().split()[1]
    except IndexError:
        return await message.reply_text(_["black_1"])  # Missing argument

    chat_id = await extract_chat_id(chat_arg)
    if not chat_id:
        return await message.reply_text("❌ Invalid username or chat ID.")

    blacklisted = await blacklisted_chats()
    if chat_id in blacklisted:
        return await message.reply_text(_["black_2"])  # Already blacklisted

    success = await blacklist_chat(chat_id)
    if success:
        await message.reply_text(_["black_3"])  # Blacklisted successfully
    else:
        await message.reply_text("❌ Something went wrong.")

    try:
        await app.leave_chat(chat_id)
    except Exception:
        pass


@app.on_message(command("WHITELISTCHAT_COMMAND") & SUDOERS)
@language
async def whitelist_chat_func(client, message: Message, _):
    try:
        chat_arg = message.text.strip().split()[1]
    except IndexError:
        return await message.reply_text(_["black_4"])  # Missing argument

    chat_id = await extract_chat_id(chat_arg)
    if not chat_id:
        return await message.reply_text("❌ Invalid username or chat ID.")

    blacklisted = await blacklisted_chats()
    if chat_id not in blacklisted:
        return await message.reply_text(_["black_5"])  # Not in blacklist

    success = await whitelist_chat(chat_id)
    if success:
        return await message.reply_text(_["black_6"])  # Removed from blacklist
    await message.reply_text("❌ Something went wrong.")


@app.on_message(command("BLACKLISTEDCHAT_COMMAND") & ~BANNED_USERS)
@language
async def list_blacklisted_chats(client, message: Message, _):
    chats = await blacklisted_chats()
    if not chats:
        return await message.reply_text(_["black_8"])  # No blacklisted chats

    text = _["black_7"]
    for count, chat_id in enumerate(chats, 1):
        try:
            title = (await app.get_chat(chat_id)).title
        except Exception:
            title = "Private"
        text += f"**{count}. {title}** [`{chat_id}`]\n"

    await message.reply_text(text)
