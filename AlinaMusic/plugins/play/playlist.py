#
# Copyright (C) 2024-2025 by TheTeamVivek@Github, < https://github.com/TheTeamVivek >.
#
# This file is part of < https://github.com/TheTeamVivek/YukkiMusic > project,
# and is released under the MIT License.
# Please see < https://github.com/TheTeamVivek/YukkiMusic/blob/master/LICENSE >
#
# All rights reserved.
#
from pykeyboard import InlineKeyboard
from pyrogram import filters
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

from config import BANNED_USERS, SERVER_PLAYLIST_LIMIT
from strings import command
from AlinaMusic import app
from AlinaMusic.platforms import youtube
from AlinaMusic.utils.database import (
    delete_playlist,
    get_playlist,
    get_playlist_names,
    save_playlist,
)
from AlinaMusic.utils.decorators import language, languageCB
from AlinaMusic.utils.decorators.play import botplaylist_markup
from AlinaMusic.utils.inline.playlist import (
    get_playlist_markup,
    warning_markup,
)
from AlinaMusic.utils.stream.stream import stream


@app.on_message(command("PLAYLIST_COMMAND") & filters.group & ~BANNED_USERS)
@language
async def check_playlist(client, message: Message, _):
    _playlist = await get_playlist_names(message.from_user.id)
    if _playlist:
        get = await message.reply_text(_["playlist_2"])
    else:
        return await message.reply_text(_["playlist_3"])
    msg = _["playlist_4"]
    count = 0
    for ptlist in _playlist:
        _note = await get_playlist(message.from_user.id, ptlist)
        title = _note["title"]
        title = title.title()
        duration = _note["duration"]
        count += 1
        msg += f"\n\n{count}- {title[:70]}\n"
        msg += _["playlist_5"].format(duration)
    await get.delete()
    await message.reply_text(msg)


async def get_keyboard(_, user_id):
    keyboard = InlineKeyboard(row_width=5)
    _playlist = await get_playlist_names(user_id)
    count = len(_playlist)
    for index, x in enumerate(_playlist):
        _note = await get_playlist(user_id, x)
        title = _note["title"]
        title = title.title()
        keyboard.row(
            InlineKeyboardButton(
                text=title,
                callback_data=f"del_playlist {index}",
            )
        )
    keyboard.row(
        InlineKeyboardButton(
            text=_["PL_B_5"],
            callback_data="delete_warning",
        ),
        InlineKeyboardButton(text=_["CLOSE_BUTTON"], callback_data="close"),
    )
    return keyboard, count


@app.on_message(command("DELETE_PLAYLIST_COMMAND") & filters.group & ~BANNED_USERS)
@language
async def del_group_message(client, message: Message, _):
    upl = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    text=_["PL_B_6"],
                    url=f"https://t.me/{app.username}?start=delplaylists",
                ),
            ]
        ]
    )
    await message.reply_text(_["playlist_6"], reply_markup=upl)


@app.on_message(command("DELETE_PLAYLIST_COMMAND") & filters.private & ~BANNED_USERS)
@language
async def del_plist_msg(client, message: Message, _):
    _playlist = await get_playlist_names(message.from_user.id)
    if _playlist:
        get = await message.reply_text(_["playlist_2"])
    else:
        return await message.reply_text(_["playlist_3"])
    keyboard, count = await get_keyboard(_, message.from_user.id)
    await get.edit_text(_["playlist_7"].format(count), reply_markup=keyboard)


@app.on_callback_query(filters.regex("play_playlist") & ~BANNED_USERS)
@languageCB
async def play_playlist(client, query, _):
    callback_data = query.data.strip()
    mode = callback_data.split(None, 1)[1]
    user_id = query.from_user.id
    _playlist = await get_playlist_names(user_id)
    if not _playlist:
        try:
            return await query.answer(
                _["playlist_3"],
                show_alert=True,
            )
        except Exception:
            return
    chat_id = query.message.chat.id
    user_name = query.from_user.first_name
    await query.message.delete()
    result = []
    try:
        await query.answer()
    except Exception:
        pass
    video = True if mode == "v" else None
    mystic = await query.message.reply_text(_["play_1"])
    for vidids in _playlist:
        result.append(vidids)
    try:
        await stream(
            _,
            mystic,
            user_id,
            result,
            chat_id,
            user_name,
            query.message.chat.id,
            video,
            streamtype="playlist",
        )
    except Exception as e:
        ex_type = type(e).__name__
        err = e if ex_type == "AssistantErr" else _["general_3"].format(ex_type)
        return await mystic.edit_text(err)
    return await mystic.delete()


@app.on_message(command("PLAY_PLAYLIST_COMMAND") & ~BANNED_USERS & filters.group)
@language
async def play_playlist_command(client, message, _):
    mode = message.command[0][0]
    user_id = message.from_user.id
    _playlist = await get_playlist_names(user_id)
    if not _playlist:
        try:
            return await message.reply(
                _["playlist_3"],
                quote=True,
            )
        except Exception:
            return

    chat_id = message.chat.id
    user_name = message.from_user.first_name

    try:
        await message.delete()
    except Exception:
        pass

    result = []
    video = True if mode == "v" else None
    mystic = await message.reply_text(_["play_1"])

    for vidids in _playlist:
        result.append(vidids)

    try:
        await stream(
            _,
            mystic,
            user_id,
            result,
            chat_id,
            user_name,
            message.chat.id,
            video,
            streamtype="playlist",
        )
    except Exception as e:
        ex_type = type(e).__name__
        err = e if ex_type == "AssistantErr" else _["general_3"].format(ex_type)
        return await mystic.edit_text(err)

    return await mystic.delete()



def _format_duration(seconds: int) -> str:
    """Return mm:ss or h:mm:ss from seconds."""
    try:
        seconds = int(seconds)
    except Exception:
        return "0:00"
    hrs, rem = divmod(seconds, 3600)
    mins, secs = divmod(rem, 60)
    if hrs:
        return f"{hrs}:{mins:02d}:{secs:02d}"
    return f"{mins}:{secs:02d}"


def _get_playlist_query(message: Message) -> str | None:
    text = (message.text or message.caption or "").strip()
    parts = text.split(None, 1)
    if len(parts) < 2:
        return None
    query = parts[1].strip()
    return query or None


@app.on_message(command("ADD_PLAYLIST_COMMAND") & filters.group & ~BANNED_USERS)
@language
async def add_playlist(client, message: Message, _):
    # Require at least an argument or a reply with media
    if len(message.command) < 2 and not message.reply_to_message:
        return await message.reply_text(_["playlist_22"])

    user_id = message.from_user.id

    # If the user replied to a message with media -> try to save the Telegram media
    if message.reply_to_message:
        rm = message.reply_to_message

        # helper to collect info
        file_id = None
        title = None
        duration = "0:00"
        thumb = None

        # Audio message (music file)
        if rm.audio:
            file_id = rm.audio.file_id
            title = rm.audio.title or rm.audio.file_name or (rm.caption or "Audio")
            duration = _format_duration(rm.audio.duration or 0)
            # no reliable thumbnail in audio
        # Voice message
        elif rm.voice:
            file_id = rm.voice.file_id
            title = rm.caption or "Voice Message"
            duration = _format_duration(rm.voice.duration or 0)
        # Video message (video or video note)
        elif rm.video:
            file_id = rm.video.file_id
            title = rm.caption or (rm.video.file_name if hasattr(rm.video, "file_name") else "Video")
            duration = _format_duration(rm.video.duration or 0)
            # attempt to take thumb file id
            if rm.video.thumbs:
                try:
                    thumb = rm.video.thumbs[0].file_id
                except Exception:
                    thumb = None
        # Document: could be audio/video file disguised as document
        elif rm.document:
            mime = (rm.document.mime_type or "").lower()
            if mime.startswith("audio") or mime.startswith("video"):
                file_id = rm.document.file_id
                title = rm.document.file_name or rm.caption or "File"
                # duration not guaranteed for document; try to parse from attributes (not always available)
                duration = "0:00"
            else:
                # Not an audio/video document
                file_id = None

        if file_id:
            # check duplicate
            _check = await get_playlist(user_id, file_id)
            if _check:
                try:
                    return await message.reply_text(_["playlist_8"])
                except KeyError:
                    pass

            # check limit
            _count = await get_playlist_names(user_id)
            count = len(_count)
            if count == SERVER_PLAYLIST_LIMIT:
                try:
                    return await message.reply_text(_["playlist_9"].format(SERVER_PLAYLIST_LIMIT))
                except KeyError:
                    pass

            # normalize title
            title = (title or "Media").strip()[:50].title()
            plist = {
                "videoid": file_id,
                "title": title,
                "duration": duration,
                # optionally store thumbnail id if available
                "thumbnail": thumb,
                "type": "telegram",  # useful later in stream logic
            }

            await save_playlist(user_id, file_id, plist)
            # send a small confirmation: if we have a thumb, show it, otherwise simple text
            try:
                if thumb:
                    await message.reply_photo(thumb, caption=_["playlist_20"])
                else:
                    await message.reply_text(_["playlist_20"])
            except Exception:
                await message.reply_text(_["playlist_20"])
            return

        # If reply didn't contain recognizable media, continue to other checks below

    # --- If not reply-to-media, handle URLs / youtube or raw ids as before ---
    query = _get_playlist_query(message)
    if not query:
        return await message.reply_text(_["playlist_22"])

    # handle youtube playlist link
    if "youtube.com/playlist" in query or "list=" in query:
        adding = await message.reply_text(_["playlist_21"])
        try:
            video_ids = await youtube.playlist(query, SERVER_PLAYLIST_LIMIT)
            if not video_ids:
                raise ValueError("empty playlist")

            existing_items = set(await get_playlist_names(user_id))
            available_slots = max(SERVER_PLAYLIST_LIMIT - len(existing_items), 0)
            added_count = 0

            for video_id in video_ids:
                if video_id in existing_items or added_count >= available_slots:
                    continue

                title, duration_min, _, thumbnail, vidid = await youtube.details(
                    video_id, True
                )
                video_info = {
                    "videoid": vidid,
                    "title": title[:50].title(),
                    "duration": duration_min,
                    "thumbnail": thumbnail,
                }
                await save_playlist(user_id, vidid, video_info)
                existing_items.add(vidid)
                added_count += 1
        except Exception:
            await adding.delete()
            return await message.reply_text(
                "Looking like not a valid youtube playlist url or\n"
                "Playlist created by YouTube Not Supported"
            )

        await adding.delete()
        if added_count == 0:
            return await message.reply_text(_["playlist_8"])
        return await message.reply_text(_["playlist_20"])
    else:
        try:
            m = await message.reply(_["playlist_21"])
            title, duration_min, _, thumbnail, videoid = await youtube.details(query)
            _check_vid = await get_playlist(user_id, videoid)
            if _check_vid:
                await m.delete()
                return await message.reply_text(_["playlist_8"])
            _count = await get_playlist_names(user_id)
            if len(_count) >= SERVER_PLAYLIST_LIMIT:
                await m.delete()
                return await message.reply_text(
                    _["playlist_9"].format(SERVER_PLAYLIST_LIMIT)
                )
            title = title[:50].title()
            plist = {
                "videoid": videoid,
                "title": title,
                "duration": duration_min,
                "thumbnail": thumbnail,
            }
            await save_playlist(user_id, videoid, plist)
            await m.delete()
            await message.reply_photo(thumbnail, caption=_["playlist_20"])
        except KeyError:
            return await message.reply_text("**Something wrong happens **")
        except Exception:
            # fallback: if youtube.details failed, tell the user
            try:
                return await message.reply_text(_["playlist_24"])  # consider adding this string in your lang file
            except Exception:
                return await message.reply_text("Failed to add playlist item.")


@app.on_callback_query(filters.regex("remove_playlist") & ~BANNED_USERS)
@languageCB
async def del_plist(client, query, _):
    callback_data = query.data.strip()
    videoid = callback_data.split(None, 1)[1]
    deleted = await delete_playlist(query.from_user.id, videoid)
    if deleted:
        try:
            await query.answer(_["playlist_11"], show_alert=True)
        except Exception:
            pass
    else:
        try:
            return await query.answer(_["playlist_12"], show_alert=True)
        except Exception:
            return

    return await query.edit_message_text(text=_["playlist_23"])


@app.on_callback_query(filters.regex("add_playlist") & ~BANNED_USERS)
@languageCB
async def add_playlist(client, query, _):
    callback_data = query.data.strip()
    videoid = callback_data.split(None, 1)[1]
    user_id = query.from_user.id
    _check = await get_playlist(user_id, videoid)
    if _check:
        try:
            return await query.answer(_["playlist_8"], show_alert=True)
        except Exception:
            return
    _count = await get_playlist_names(user_id)
    count = len(_count)
    if count == SERVER_PLAYLIST_LIMIT:
        try:
            return await query.answer(
                _["playlist_9"].format(SERVER_PLAYLIST_LIMIT),
                show_alert=True,
            )
        except Exception:
            return
    (
        title,
        duration_min,
        duration_sec,
        thumbnail,
        vidid,
    ) = await youtube.details(videoid, True)
    title = (title[:50]).title()
    plist = {
        "videoid": vidid,
        "title": title,
        "duration": duration_min,
    }
    await save_playlist(user_id, videoid, plist)
    try:
        title = (title[:30]).title()
        return await query.answer(_["playlist_10"].format(title), show_alert=True)
    except Exception:
        return


@app.on_callback_query(filters.regex("del_playlist") & ~BANNED_USERS)
@languageCB
async def del_plistcb(client, query, _):
    callback_data = query.data.strip()
    user_id = query.from_user.id

    # Callback payloads are capped by Telegram; use index-based payloads.
    parts = callback_data.split(None, 1)
    if len(parts) < 2:
        try:
            return await query.answer(_["playlist_12"], show_alert=True)
        except Exception:
            return
    raw_value = parts[1]
    videoid = raw_value
    if raw_value.isdigit():
        playlist_ids = await get_playlist_names(user_id)
        idx = int(raw_value)
        if idx < 0 or idx >= len(playlist_ids):
            try:
                return await query.answer(_["playlist_12"], show_alert=True)
            except Exception:
                return
        videoid = playlist_ids[idx]

    deleted = await delete_playlist(query.from_user.id, videoid)
    if deleted:
        try:
            await query.answer(_["playlist_11"], show_alert=True)
        except Exception:
            pass
    else:
        try:
            return await query.answer(_["playlist_12"], show_alert=True)
        except Exception:
            return
    keyboard, count = await get_keyboard(_, user_id)
    return await query.edit_message_reply_markup(reply_markup=keyboard)


@app.on_callback_query(filters.regex("delete_whole_playlist") & ~BANNED_USERS)
@languageCB
async def del_whole_playlist(client, query, _):
    _playlist = await get_playlist_names(query.from_user.id)
    for x in _playlist:
        await query.answer(_["playlist_25"], show_alert=True)
        await delete_playlist(query.from_user.id, x)
    return await query.edit_message_text(_["playlist_13"])


@app.on_callback_query(filters.regex("get_playlist_playmode") & ~BANNED_USERS)
@languageCB
async def get_playlist_playmode_(client, query, _):
    try:
        await query.answer()
    except Exception:
        pass
    buttons = get_playlist_markup(_)
    await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup(buttons))


@app.on_callback_query(filters.regex("home_play") & ~BANNED_USERS)
@languageCB
async def home_play_(client, query, _):
    pass

    try:
        await query.answer()
    except Exception:
        pass
    buttons = botplaylist_markup(_)
    return await query.edit_message_reply_markup(
        reply_markup=InlineKeyboardMarkup(buttons)
    )


@app.on_callback_query(filters.regex("delete_warning") & ~BANNED_USERS)
@languageCB
async def delete_warning_message(client, query, _):
    try:
        await query.answer()
    except Exception:
        pass
    upl = warning_markup(_)
    return await query.edit_message_text(_["playlist_14"], reply_markup=upl)


@app.on_callback_query(filters.regex("del_back_playlist") & ~BANNED_USERS)
@languageCB
async def del_back_playlist(client, query, _):
    user_id = query.from_user.id
    _playlist = await get_playlist_names(user_id)
    if _playlist:
        try:
            await query.answer(_["playlist_2"], show_alert=True)
        except Exception:
            pass
    else:
        try:
            return await query.answer(_["playlist_3"], show_alert=True)
        except Exception:
            return
    keyboard, count = await get_keyboard(_, user_id)
    return await query.edit_message_text(
        _["playlist_7"].format(count), reply_markup=keyboard
    )
