#
# Copyright (C) 2024 by TheTeamVivek@Github, < https://github.com/TheTeamVivek >.
#
# This file is part of < https://github.com/TheTeamVivek/YukkiMusic > project,
# and is released under the MIT License.
# Please see < https://github.com/TheTeamVivek/YukkiMusic/blob/master/LICENSE >
#
# All rights reserved.
#
import asyncio

from pyrogram import filters
from pyrogram.enums import ChatMemberStatus
from pyrogram.errors import FloodWait, InviteRequestSent

from AlinaMusic import app
from AlinaMusic.misc import SUDOERS
from AlinaMusic.utils.alina_ban import admin_filter
from AlinaMusic.utils.database import get_assistant
from strings.filter import command


async def safe_api_call(coro, *args, **kwargs):
    """
    Executes an API call and handles FloodWait by sleeping for the required time.
    """
    while True:
        try:
            return await coro(*args, **kwargs)
        except FloodWait as e:
            # Wait for the required duration then retry
            await asyncio.sleep(e.x)


@app.on_message(
    command(
        [
            "/userbotjoin",
            f"userbotjoin@{app.username}",
            "زیادکردنی یاریدەدەر",
            f"جۆین@{app.username}",
        ]
    )
    & ~filters.private
)
async def join_group(client, message):
    chat_id = message.chat.id
    userbot = await get_assistant(chat_id)
    userbot_id = userbot.id

    response = await message.reply("**✅┋ تکایە کەمێك چاوەڕێ بکە بانگھێشت دەکرێت . .**")
    chat_member = await safe_api_call(app.get_chat_member, chat_id, app.id)

    try:
        # Condition: Bot is not admin
        if chat_member.status != ChatMemberStatus.ADMINISTRATOR:
            raise PermissionError("Bot must be an admin to invite the userbot.")

        # Check if Userbot is banned
        userbot_member = await safe_api_call(app.get_chat_member, chat_id, userbot.id)
        if userbot_member.status in [
            ChatMemberStatus.BANNED,
            ChatMemberStatus.RESTRICTED,
        ]:
            await safe_api_call(app.unban_chat_member, chat_id, userbot.id)
            await response.edit_text(
                "**✅┋ باندی یاریدەدەر لادرا . . . جۆینی گروپ دەکرێت.**"
            )

        # Handle join via invite link or username
        if message.chat.username:
            await safe_api_call(userbot.join_chat, message.chat.username)
        else:
            invite_link = await safe_api_call(app.create_chat_invite_link, chat_id)
            await safe_api_call(userbot.join_chat, invite_link.invite_link)
        await response.edit_text("**✅┋ بە سەرکەوتوویی یاریدەدەری بۆت جۆینی کرد**")

    except InviteRequestSent:
        await safe_api_call(app.approve_chat_join_request, chat_id, userbot_id)
        await response.edit_text("**✅┋ بانگھێشتی یاریدەدەر تایبەتی پەسەند کرا**")
    except PermissionError as e:
        await response.edit_text(f"**❌┋ ڕووەکاری: {str(e)}**")
    except Exception as e:
        await response.edit_text(f"**❌┋ هەڵەیەکی نەزانراو ڕویدا: {str(e)}**")


@app.on_message(
    command(["/userbotleave", "دەرکردنی یاریدەدەر", "/assleft"])
    & ~filters.private
    & admin_filter
)
async def leave_one(client, message):
    try:
        userbot = await get_assistant(message.chat.id)
        await safe_api_call(userbot.leave_chat, message.chat.id)
        await app.send_message(
            message.chat.id, "**✅┋ بە سەرکەوتوویی ئەکاونتی یاریدەدەر لێفتی کرد**"
        )
    except Exception as e:
        await message.reply(f"**❌┋ هەڵە: {str(e)}**")


@app.on_message(
    command(["لێفتی گشتی", f"/leaveall@{app.username}", f"لێفت@{app.username}"])
    & SUDOERS
)
async def leave_all(client, message):
    left, failed = 0, 0
    response = await message.reply("**✅┋ دەستپێک بە لێفت کردنی یاریدەدەری بۆت . . .**")
    userbot = await get_assistant(message.chat.id)

    try:
        async for dialog in userbot.get_dialogs():
            # Skip a specific chat if needed
            if dialog.chat.id == -1001906948158:
                continue
            try:
                await safe_api_call(userbot.leave_chat, dialog.chat.id)
                left += 1
            except Exception:
                failed += 1
            await asyncio.sleep(1)  # Avoid flooding additional requests
            await response.edit_text(
                f"**✅┋ لێفتی کرد: {left} گرووپ\n❌┋ شکستی هێنا لە: {failed} گرووپ**"
            )
    finally:
        await app.send_message(
            message.chat.id,
            f"**✅┋ هەموو گرووپەکان ئەنجام درا:\n لێفت: {left} گرووپ\nشکستی: {failed} گرووپ**",
        )


__MODULE__ = "UsᴇʀBᴏᴛJᴏɪɴ"
__HELP__ = """
/userbotjoin : یاریدەدەر جۆینی گروپ بکات.
/userbotleave : یاریدەدەر لێفت بکات لە گروپ.
/leaveall@IQMCBOT : یاریدەدەر لێفت بکات لە هەموو گرووپەکان (تەنها گەشەپێدەران دەتوانن بەکاریبهێنن)."""
