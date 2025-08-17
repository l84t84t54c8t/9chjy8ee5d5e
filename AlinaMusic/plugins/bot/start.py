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
import os
import time

# from py_yt import VideosSearch
from youtubesearchpython.__future__ import VideosSearch
from pyrogram import filters
from pyrogram.enums import ParseMode
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

import config
from AlinaMusic import app
from AlinaMusic.misc import SUDOERS, _boot_
from AlinaMusic.platforms import telegram, youtube
from AlinaMusic.plugins.bot.help import paginate_modules
from AlinaMusic.plugins.play.playlist import del_plist_msg
from AlinaMusic.plugins.sudo.sudoers import sudoers_list
from AlinaMusic.utils.database import (
    add_served_chat,
    add_served_user,
    get_assistant,
    get_lang,
    get_userss,
    is_on_off,
    is_served_private_chat,
)
from AlinaMusic.utils.decorators import LanguageStart, asyncify
from AlinaMusic.utils.formatters import get_readable_time
from AlinaMusic.utils.functions import MARKDOWN, WELCOMEHELP
from AlinaMusic.utils.inline import alive_panel, private_panel, start_pannel
from config import BANNED_USERS, START_IMG_URL
from config.config import OWNER_ID
from strings import command, get_command, get_string


@app.on_message(
    command("START_COMMAND") & filters.private & ~BANNED_USERS
)
@LanguageStart
async def start_comm(client, message: Message, _):
    chat_id = message.chat.id
    await add_served_user(message.from_user.id)
    if len(message.text.split()) > 1:
        name = message.text.split(None, 1)[1]
        if name[0:4] == "help":
            keyboard = await paginate_modules(0, chat_id, close=True)

            if config.START_IMG_URL:
                return await message.reply_photo(
                    photo=START_IMG_URL,
                    caption=_["help_1"],
                    reply_markup=keyboard,
                )
            else:
                return await message.reply_text(
                    text=_["help_1"],
                    reply_markup=keyboard,
                )
        if name[0:4] == "song":
            await message.reply_text(_["song_2"])
            return
        if name == "mkdwn_help":
            await message.reply(
                MARKDOWN,
                parse_mode=ParseMode.HTML,
                disable_web_page_preview=True,
            )
        if name == "greetings":
            await message.reply(
                WELCOMEHELP,
                parse_mode=ParseMode.HTML,
                disable_web_page_preview=True,
            )
        if name[0:3] == "sta":
            m = await message.reply_text("**🔎 گەڕان بۆ ئامار**")
            stats = await get_userss(message.from_user.id)
            tot = len(stats)
            if not stats:
                return await m.edit(_["ustats_1"])

            @asyncify
            def get_stats():
                msg = ""
                limit = 0
                results = {}
                for i in stats:
                    top_list = stats[i]["spot"]
                    results[str(i)] = top_list
                    list_arranged = dict(
                        sorted(
                            results.items(),
                            key=lambda item: item[1],
                            reverse=True,
                        )
                    )
                if not results:
                    return m.edit(_["ustats_1"])
                tota = 0
                videoid = None
                for vidid, count in list_arranged.items():
                    tota += count
                    if limit == 10:
                        continue
                    if limit == 0:
                        videoid = vidid
                    limit += 1
                    details = stats.get(vidid)
                    title = (details["title"][:35]).title()
                    if vidid == "telegram":
                        msg += f"🔗[Telegram Files and Audio]({config.SUPPORT_GROUP}) ** played {count} Times**\n\n"
                    else:
                        msg += f"🔗 [{title}](https://www.youtube.com/watch?v={vidid}) ** played {count} Times**\n\n"
                msg = _["ustats_2"].format(tot, tota, limit) + msg
                return videoid, msg

            try:
                videoid, msg = await get_stats()
            except Exception as e:
                print(e)
                return
            thumbnail = await youtube.thumbnail(videoid, True)
            await m.delete()
            await message.reply_photo(photo=thumbnail, caption=msg)
            return
        if name[0:3] == "sud":
            await sudoers_list(client=client, message=message, _=_)
            await asyncio.sleep(1)
            if await is_on_off(config.LOG):
                return await app.send_message(
                    config.LOG_GROUP_ID,
                    f"**🧑🏻‍💻┋ کەسێکی نوێ هاتە ناو بۆت پشکنینی گەشەپێدەران\n\n👤┋ ناوی : {message.from_user.mention}\n👾┋ یوزەری : @{message.from_user.username}\n🆔┋ ئایدی :** `{message.from_user.id}`",
                    reply_markup=InlineKeyboardMarkup(
                        [
                            [
                                InlineKeyboardButton(
                                    message.from_user.first_name,
                                    url=f"https://t.me/{message.from_user.username}",
                                )
                            ]
                        ]
                    ),
                )
            return
        if name[0:3] == "lyr":
            query = (str(name)).replace("lyrics_", "", 1)
            lyrical = config.lyrical
            lyrics = lyrical.get(query)
            if lyrics:
                await telegram.send_split_text(message, lyrics)
                return
            else:
                await message.reply_text("Failed to get lyrics ")
                return
        if name[0:3] == "del":
            await del_plist_msg(client=client, message=message, _=_)
            await asyncio.sleep(1)
        if name[0:3] == "inf":
            m = await message.reply_text("**🔎 گەڕان بۆ زانیاری گۆرانی . . **")
            query = (str(name)).replace("info_", "", 1)
            query = f"https://www.youtube.com/watch?v={query}"
            results = VideosSearch(query, limit=1)
            for result in (await results.next())["result"]:
                title = result["title"]
                duration = result["duration"]
                views = result["viewCount"]["short"]
                thumbnail = result["thumbnails"][0]["url"].split("?")[0]
                channellink = result["channel"]["link"]
                channel = result["channel"]["name"]
                link = result["link"]
                published = result["publishedTime"]
            searched_text = f"""
**🔍 زانیاری گۆرانی

❇️ ناونیشان : {title}

⏳ ماوە : {duration} Mins
👀 بینەر: {views}
⏰ کاتی بڵاوکردنەوە : {published}
🎥 کەناڵ : {channel}
📎 لینکی کەناڵ [ئێرە دابگرە]({channellink})
🔗 لینکی گۆرانی : [بەستەر]({link}) **
"""
            key = InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            text="🎸 𝖵𝗂𝖽𝖾𝗈", callback_data=f"downloadvideo {query}"
                        ),
                        InlineKeyboardButton(
                            text="🎸 𝖠𝗎𝖽𝗂𝗈", callback_data=f"downloadaudio {query}"
                        ),
                    ],
                    [
                        InlineKeyboardButton(text="🎧 sᴇᴇ ᴏɴ ʏᴏᴜᴛᴜʙᴇ 🎧", url=link),
                    ],
                ]
            )
            await m.delete()
            await app.send_photo(
                message.chat.id,
                photo=thumbnail,
                caption=searched_text,
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=key,
            )
            await asyncio.sleep(1)
            if await is_on_off(config.LOG):
                return await app.send_message(
                    config.LOG_GROUP_ID,
                    f"**🧑🏻‍💻┋ کەسێکی نوێ هاتە ناو بۆت زانیاری گۆرانی\n\n👤┋ ناوی : {message.from_user.mention}\n👾┋ یوزەری : @{message.from_user.username}\n🆔┋ ئایدی :** `{message.from_user.id}`",
                    reply_markup=InlineKeyboardMarkup(
                        [
                            [
                                InlineKeyboardButton(
                                    message.from_user.first_name,
                                    url=f"https://t.me/{message.from_user.username}",
                                )
                            ]
                        ]
                    ),
                )
    else:
        try:
            await app.resolve_peer(OWNER_ID[0])
            OWNER = OWNER_ID[0]
        except Exception:
            OWNER = None
        out = private_panel(_, app.username, OWNER)
        if config.START_IMG_URL:
            try:
                await message.reply_photo(
                    photo=config.START_IMG_URL,
                    caption=_["start_1"].format(message.from_user.mention, app.mention),
                    reply_markup=InlineKeyboardMarkup(out),
                )
            except Exception:
                await message.reply_text(
                    text=_["start_1"].format(message.from_user.mention, app.mention),
                    reply_markup=InlineKeyboardMarkup(out),
                )
        else:
            await message.reply_text(
                text=_["start_1"].format(message.from_user.mention, app.mention),
                reply_markup=InlineKeyboardMarkup(out),
            )
        if await is_on_off(config.LOG):
            message.from_user.id
            message.from_user.first_name
            return await app.send_message(
                config.LOG_GROUP_ID,
                f"**🧑🏻‍💻┋ کەسێکی نوێ هاتە ناو بۆت\n\n👤┋ ناوی : {message.from_user.mention}\n👾┋ یوزەری : @{message.from_user.username}\n🆔┋ ئایدی :** `{message.from_user.id}`",
                reply_markup=InlineKeyboardMarkup(
                    [
                        [
                            InlineKeyboardButton(
                                message.from_user.first_name,
                                url=f"https://t.me/{message.from_user.username}",
                            )
                        ]
                    ]
                ),
            )


@app.on_message(command("START_COMMAND") & filters.group & ~BANNED_USERS)
@LanguageStart
async def testbot(client, message: Message, _):
    message.chat.id
    uptime = int(time.time() - _boot_)
    out = alive_panel(_)

    # Check if the group has a profile photo
    if message.chat.photo and message.chat.photo.big_file_id:
        try:
            photo_file = await app.download_media(message.chat.photo.big_file_id)

            # Ensure the file is valid before sending
            if os.path.exists(photo_file) and os.path.getsize(photo_file) > 0:
                await message.reply_photo(
                    photo=photo_file,
                    caption=_["start_7"].format(app.mention, get_readable_time(uptime)),
                    reply_markup=InlineKeyboardMarkup(out),
                )
            else:
                raise ValueError("Downloaded file is empty.")

        except Exception as e:
            print(f"Error downloading profile photo: {e}")  # Debugging
            if config.START_IMG_URL:
                await message.reply_photo(
                    photo=config.START_IMG_URL,
                    caption=_["start_7"].format(app.mention, get_readable_time(uptime)),
                    reply_markup=InlineKeyboardMarkup(out),
                )
            else:
                await message.reply(
                    text=_["start_7"].format(app.mention, get_readable_time(uptime)),
                    reply_markup=InlineKeyboardMarkup(out),
                )
    else:
        # If no photo exists, fallback to START_IMG_URL if defined
        if config.START_IMG_URL:
            await message.reply_photo(
                photo=config.START_IMG_URL,
                caption=_["start_7"].format(app.mention, get_readable_time(uptime)),
                reply_markup=InlineKeyboardMarkup(out),
            )
        else:
            # Reply with text if no group photo and no fallback image
            await message.reply(
                text=_["start_7"].format(app.mention, get_readable_time(uptime)),
                reply_markup=InlineKeyboardMarkup(out),
            )

    # Add the chat to the served chats
    return await add_served_chat(message.chat.id)


@app.on_message(filters.new_chat_members, group=-20)
async def welcome(client, message: Message):
    chat_id = message.chat.id
    if config.PRIVATE_BOT_MODE:
        if not await is_served_private_chat(message.chat.id):
            await message.reply_text(
                "This Bot's private mode has been enabled only my owner can use this if want to use in your chat so say my Owner to authorize your chat."
            )
            return await app.leave_chat(message.chat.id)
    else:
        await add_served_chat(chat_id)
    for member in message.new_chat_members:
        try:
            language = await get_lang(message.chat.id)
            _ = get_string(language)
            if member.id == app.id:
                chat_type = message.chat.type
                if chat_type != ChatType.SUPERGROUP:
                    await message.reply_text(_["start_5"])
                    return await app.leave_chat(message.chat.id)
                if chat_id in await blacklisted_chats():
                    await message.reply_text(
                        _["start_6"].format(
                            f"https://t.me/{app.username}?start=sudolist"
                        )
                    )
                    return await app.leave_chat(chat_id)
                userbot = await get_assistant(message.chat.id)
                out = start_pannel(_)
                await message.reply_text(
                    _["start_2"].format(
                        app.mention,
                        userbot.username,
                        userbot.id,
                    ),
                    reply_markup=InlineKeyboardMarkup(out),
                )
            if member.id in config.OWNER_ID:
                return await message.reply_text(
                    _["start_3"].format(app.mention, member.mention)
                )
            if member.id in SUDOERS:
                return await message.reply_text(
                    _["start_4"].format(app.mention, member.mention)
                )
            return
        except Exception:
            return
