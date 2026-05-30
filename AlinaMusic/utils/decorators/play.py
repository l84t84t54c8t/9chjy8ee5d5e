#
# Copyright (C) 2024 by TheTeamVivek@Github, < https://github.com/TheTeamVivek >.
#
# This file is part of < https://github.com/TheTeamVivek/YukkiMusic > project,
# and is released under the MIT License.
# Please see < https://github.com/TheTeamVivek/YukkiMusic/blob/master/LICENSE >
#
# All rights reserved.
#

from pyrogram.enums import ChatType
from pyrogram.errors import ChannelPrivate, UserNotParticipant
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from AlinaMusic import app
from AlinaMusic.core.call import Alina
from AlinaMusic.misc import SUDOERS
from AlinaMusic.platforms import youtube
from AlinaMusic.utils.database import add_served_chat
from AlinaMusic.utils.database import (
    get_assistant,
    get_cmode,
    get_lang,
    get_must_join_channels,
    get_off_reason,
    get_playmode,
    get_playtype,
    is_active_chat,
    is_commanddelete_on,
    is_global_join_check_enabled,
    is_maintenance,
    is_on_off,
    is_served_private_chat,
)
from AlinaMusic.utils.inline import alive_panel
from config import (
    MUST_JOIN,
    MUST_JOIN2,
    PLAY,
    PLAYLIST_IMG_URL,
    PRIVATE_BOT_MODE,
    adminlist,
)
from strings import get_string


# Function proceeding (globally)
async def joinch(message):
    await add_served_chat(message.chat.id)
    user_id = (
        message.from_user.id
        if message.from_user
        else message.sender_chat.id
        if message.sender_chat
        else None
    )
    # Fetch the global join check status first
    global_join_enabled = await is_global_join_check_enabled()
    if not global_join_enabled:  # If the global join check is disabled, skip the check
        return False

    # Ignore messages from channels
    if message.chat.type == ChatType.CHANNEL:
        return False

    # Skip deletion if the user is in SUDOERS
    if user_id in SUDOERS:
        return

    async def _get_join_channels():
        channels = await get_must_join_channels()
        if not channels and MUST_JOIN:
            return [MUST_JOIN]
        return channels

    async def _invite_link(channel_name: str) -> str:
        channel_name = str(channel_name).strip()
        if channel_name.startswith("@"):
            channel_name = channel_name[1:]
        if channel_name.lstrip("-").isdigit():
            try:
                chat = await app.get_chat(int(channel_name))
                return chat.invite_link or f"https://t.me/{channel_name}"
            except Exception:
                return f"https://t.me/{channel_name}"
        try:
            return f"https://t.me/{channel_name}"
        except Exception:
            try:
                chat = await app.get_chat(channel_name)
                return chat.invite_link
            except Exception:
                return f"https://t.me/{channel_name}"

    try:
        join_channels = await _get_join_channels()
        for channel_target in join_channels:
            try:
                await app.get_chat_member(channel_target, user_id)
            except UserNotParticipant:
                link1 = await _invite_link(channel_target)
                channel_label = (
                    f"@{channel_target.lstrip('@')}"
                    if not str(channel_target).lstrip("-").isdigit()
                    else str(channel_target)
                )
                await message.reply(
                    f"**• You must join the channel\n• To be able to use command\n• Channel: « {channel_label} »\n\n• پێویستە جۆینی کەناڵ بکەیت\n• بۆ ئەوەی بتوانی فەرمان بەکاربھێنیت\n• کەناڵ : « {channel_label} »**",
                    reply_markup=InlineKeyboardMarkup(
                        [[InlineKeyboardButton("• جۆینی کەناڵ بکە •", url=link1)]]
                    ),
                    disable_web_page_preview=True,
                )
                return True

        if MUST_JOIN2:
            try:
                await app.get_chat_member(MUST_JOIN2, user_id)
            except UserNotParticipant:
                link2 = (
                    f"https://t.me/{MUST_JOIN2}"
                    if MUST_JOIN2.isalpha()
                    else (await app.get_chat(MUST_JOIN2)).invite_link
                )

                await message.reply(
                    f"**• You must join the group\n• To be able to use command\n• Group: « @{MUST_JOIN2} »\n\n• پێویستە جۆینی گرووپ بکەیت\n• بۆ ئەوەی بتوانی فەرمان بەکاربھێنیت\n• گرووپ : « @{MUST_JOIN2} »**",
                    reply_markup=InlineKeyboardMarkup(
                        [[InlineKeyboardButton("• جۆینی گرووپ بکە •", url=link2)]]
                    ),
                    disable_web_page_preview=True,
                )
                return True
    except Exception:
        pass  # Just pass if an exception occurs

    return False


links = {}


import asyncio
from time import time

# Define spam tracking dictionaries globally
user_last_message_time = {}
user_command_count = {}
SPAM_THRESHOLD = 3
SPAM_WINDOW_SECONDS = 5


def PlayWrapper(command):
    async def wrapper(client, message):
        language = await get_lang(message.chat.id)
        _ = get_string(language)

        user_id = (
            message.from_user.id
            if message.from_user
            else message.sender_chat.id
            if message.sender_chat
            else None
        )

        if user_id is None:
            return await message.reply("ناتوانم ناسنامەی بەکارهێنەر بدۆزمەوە.")

        # Anti-spam check
        current_time = time()
        last_message_time = user_last_message_time.get(user_id, 0)

        if current_time - last_message_time < SPAM_WINDOW_SECONDS:
            user_last_message_time[user_id] = current_time
            user_command_count[user_id] = user_command_count.get(user_id, 0) + 1
            if user_command_count[user_id] > SPAM_THRESHOLD:
                hu = await message.reply_text(
                    f"**ئەزیزم {message.from_user.mention if message.from_user else 'نەناسراوە'}\nتکایە سپام مەکە، دوای 5 چرکە هەوڵبدەوە.**"
                )
                await asyncio.sleep(3)
                await hu.delete()
                return
        else:
            user_command_count[user_id] = 1
            user_last_message_time[user_id] = current_time

        # Rest of your original code...
        if not await is_on_off(PLAY):
            if user_id not in SUDOERS:
                reason = await get_off_reason(PLAY)
                if reason:
                    return await message.reply_text(
                        f"**🚫 ببورە فەرمانی /play ناچالاککراوە لەلایەن گەشەپێدەر.**\n\n"
                        f"**📝 هۆکار:** {reason}"
                    )
                return await message.reply_text(
                    "**🚫 ببورە فەرمانی /play ناچالاککراوە لەلایەن گەشەپێدەر.**"
                )

        if await joinch(message):
            return

        if await is_maintenance() is False:
            if message.from_user and message.from_user.id not in SUDOERS:
                return

        if PRIVATE_BOT_MODE == str(True):
            if not await is_served_private_chat(message.chat.id):
                await message.reply_text(
                    "**PRIVATE MUSIC BOT**\n\nOnly For Authorized chats from the owner ask my owner to allow your chat first."
                )
                return await app.leave_chat(message.chat.id)

        if await is_commanddelete_on(message.chat.id):
            try:
                await message.delete()
            except Exception:
                pass

        audio_telegram = (
            (message.reply_to_message.audio or message.reply_to_message.voice)
            if message.reply_to_message
            else None
        )
        video_telegram = (
            (message.reply_to_message.video or message.reply_to_message.document)
            if message.reply_to_message
            else None
        )
        url = await youtube.url(message)
        if audio_telegram is None and video_telegram is None and url is None:
            if len(message.command) < 2:
                if "stream" in message.command:
                    return await message.reply_text(_["str_1"])
                buttons = alive_panel(_)
                return await message.reply_photo(
                    photo=PLAYLIST_IMG_URL,
                    caption=_["playlist_1"],
                    reply_markup=InlineKeyboardMarkup(buttons),
                )
        if message.command[0][0] == "c":
            chat_id = await get_cmode(message.chat.id)
            if chat_id is None:
                return await message.reply_text(_["setting_12"])
            try:
                chat = await app.get_chat(chat_id)
            except Exception:
                return await message.reply_text(_["cplay_4"])
            channel = chat.title
        else:
            chat_id = message.chat.id
            channel = None
        try:
            is_call_active = (await app.get_chat(chat_id)).is_call_active
            if not is_call_active:
                try:
                    userbot = await get_assistant(message.chat.id)
                    async for _ in userbot.get_call_members(chat_id):
                        is_call_active = True
                        break
                except Exception:
                    pass
            if not is_call_active:
                return await message.reply_text(
                    "**⇜ تێل نەکراوەتەوە لە گرووپ\nدڵنیابەوە کە تێل کراوەتەوە\nئەگەر تێل کراوەتەوە تازەی بکەوە بە /restart\nبۆ بانگکردنی یاریدەدەر : /userbotjoin ⎋**"
                )
        except Exception:
            pass

        playmode = await get_playmode(message.chat.id)
        playty = await get_playtype(message.chat.id)
        if playty != "Everyone":
            if message.from_user and message.from_user.id not in SUDOERS:
                admins = adminlist.get(message.chat.id)
                if not admins:
                    return await message.reply_text(_["admin_18"])
                else:
                    if message.from_user.id not in admins:
                        return await message.reply_text(_["play_4"])
        if message.command[0][0] == "v" or message.command[0][0] == "ڤ":
            video = True
        else:
            if "-v" in message.text:
                video = True
            else:
                video = True if message.command[0][1] == "v" else None
        if message.command[0][-1] == "e":
            if not await is_active_chat(chat_id):
                return await message.reply_text(_["play_18"])
            fplay = True
        else:
            fplay = None
        if await is_active_chat(chat_id):
            userbot = await get_assistant(message.chat.id)
            try:
                call_participants_id = [
                    member.chat.id
                    async for member in userbot.get_call_members(chat_id)
                    if member.chat
                ]
                if not call_participants_id or userbot.id not in call_participants_id:
                    await Alina.stop_stream(chat_id)
            except ChannelPrivate:
                pass

        return await command(
            client,
            message,
            _,
            chat_id,
            video,
            channel,
            playmode,
            url,
            fplay,
        )

    return wrapper
