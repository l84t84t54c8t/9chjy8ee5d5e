#
# Copyright (C) 2024 by TheTeamVivek@Github, < https://github.com/TheTeamVivek >.
#
# This file is part of < https://github.com/TheTeamVivek/YukkiMusic > project,
# and is released under the MIT License.
# Please see < https://github.com/TheTeamVivek/YukkiMusic/blob/master/LICENSE >
#
# All rights reserved.
#

import random
import string
import traceback

from pyrogram import filters
from pyrogram.types import InlineKeyboardMarkup, Message

import config
from AlinaMusic import app
from AlinaMusic.misc import SUDOERS
from AlinaMusic.platforms import apple, resso, saavn, soundcloud
from AlinaMusic.platforms import spotify as spotifyapi
from AlinaMusic.platforms import telegram, youtube
from AlinaMusic.utils import seconds_to_min, time_to_seconds
from AlinaMusic.utils.database import (
    add_served_chat,
    add_must_join_channels,
    clear_must_join_channels,
    get_must_join_channels,
    is_global_join_check_enabled,
    is_video_allowed,
    remove_must_join_channels,
    set_global_join_check,
)
from AlinaMusic.utils.decorators.play import PlayWrapper
from AlinaMusic.utils.formatters import formats
from AlinaMusic.utils.inline.play import (
    livestream_markup,
    playlist_markup,
    slider_markup,
    track_markup,
)
from AlinaMusic.utils.inline.playlist import botplaylist_markup
from AlinaMusic.utils.logger import play_logs
from AlinaMusic.utils.stream.stream import stream
from config import BANNED_USERS, MUST_JOIN, lyrical
from strings import command


# Command to enable global join check
@app.on_message(
    filters.command(["enablejoin", "چالاککردنی جۆین"], prefixes=["/", ""]) & SUDOERS
)
async def enable_join(client, message: Message):
    current_status = await is_global_join_check_enabled()

    if current_status:
        await message.reply("**جۆینی ناچاری پێشتر چالاککراوە - 🖱️**")
    else:
        await set_global_join_check(True)  # Enable globally for all chats
        await message.reply("**بە سەرکەوتوویی جۆینی ناچاری چالاککرا - 🖱️**")


# Command to disable global join check
@app.on_message(
    filters.command(["disablejoin", "ناچالاککردنی جۆین"], prefixes=["/", ""]) & SUDOERS
)
async def disable_join(client, message: Message):
    current_status = await is_global_join_check_enabled()

    if not current_status:
        await message.reply("**جۆینی ناچاری پێشتر ناچالاککراوە - 🖱️**")
    else:
        await set_global_join_check(False)  # Disable globally for all chats
        await message.reply("**بە سەرکەوتوویی جۆینی ناچاری ناچالاککرا - 🖱️**")


@app.on_message(
    filters.command(
        ["addchannel", "addchannels", "addjoinchannel", "addjoinchannels"],
        prefixes=["/", ""],
    )
    & SUDOERS
)
async def add_join_channel(client, message: Message):
    args = message.text.split(maxsplit=1)
    if len(args) < 2 or not args[1].strip():
        return await message.reply(
            "**Usage:** /addchannel <username_or_id> [more channels...].\nExample: /addchannel @channel1 -1001234567890"
        )

    channels = [item.strip() for item in args[1].split() if item.strip()]
    await add_must_join_channels(channels)
    await message.reply(
        "**Added required join channels:**\n" + "\n".join(f"• {chan}" for chan in channels)
    )


@app.on_message(
    filters.command(
        ["removechannel", "removechannels", "delchannel", "delchannels"],
        prefixes=["/", ""],
    )
    & SUDOERS
)
async def remove_join_channel(client, message: Message):
    args = message.text.split(maxsplit=1)
    if len(args) < 2 or not args[1].strip():
        return await message.reply(
            "**Usage:** /removechannel <username_or_id> [more channels...] or /removechannel all"
        )

    if args[1].strip().lower() == "all":
        await clear_must_join_channels()
        return await message.reply("**All required join channels have been removed.**")

    channels = [item.strip() for item in args[1].split() if item.strip()]
    if await remove_must_join_channels(channels):
        await message.reply(
            "**Removed required join channels:**\n" + "\n".join(f"• {chan}" for chan in channels)
        )
    else:
        await message.reply("**No matching channels were found in the required join list.**")


@app.on_message(
    filters.command(
        ["listchannels", "channels", "joinchannels"],
        prefixes=["/", ""],
    )
    & SUDOERS
)
async def list_join_channels(client, message: Message):
    channels = await get_must_join_channels()
    if not channels:
        return await message.reply(
            f"**No custom required join channels are set.**\nDefault MUST_JOIN: @{MUST_JOIN if MUST_JOIN else 'not configured'}"
        )

    await message.reply(
        "**Configured required join channels:**\n" + "\n".join(f"• {chan}" for chan in channels)
    )


@app.on_message(
    command(
        "PLAY_COMMAND",
        prefixes=["/", "!", "%", "", "@", "#"],
    )
    & ~filters.private
    & ~BANNED_USERS
)
@PlayWrapper
async def play_commnd(
    client,
    message: Message,
    _,
    chat_id,
    video,
    channel,
    playmode,
    url,
    fplay,
):
    await add_served_chat(message.chat.id)
    mystic = await message.reply_text(
        _["play_2"].format(channel) if channel else _["play_1"]
    )
    plist_id = None
    slider = None
    plist_type = None
    spotify = None

    user = message.from_user if message.from_user else message.sender_chat
    user_id = user.id if user else "929229398"
    try:
        user_name = user.mention
    except Exception:
        if user.username:
            user_name = f"[{user.title}](https://t.me/{user.username})"
        else:
            user_name = user.title if user else "admin"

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

    if audio_telegram:
        if audio_telegram.file_size > config.TG_AUDIO_FILESIZE_LIMIT:
            return await mystic.edit_text(_["play_5"])
        duration_min = seconds_to_min(audio_telegram.duration)
        if (audio_telegram.duration) > config.DURATION_LIMIT:
            return await mystic.edit_text(
                _["play_6"].format(config.DURATION_LIMIT_MIN, duration_min)
            )
        file_path = await telegram.get_filepath(audio=audio_telegram)
        if await telegram.download(_, message, mystic, file_path):
            message_link = await telegram.get_link(message)
            file_name = await telegram.get_filename(audio_telegram, audio=True)
            dur = await telegram.get_duration(audio_telegram)
            details = {
                "title": file_name,
                "link": message_link,
                "path": file_path,
                "dur": dur,
            }

            try:
                await stream(
                    _,
                    mystic,
                    user_id,
                    details,
                    chat_id,
                    user_name,
                    message.chat.id,
                    streamtype="telegram",
                    forceplay=fplay,
                )
            except Exception as e:
                ex_type = type(e).__name__
                if ex_type == "AssistantErr":
                    err = e
                else:
                    err = _["general_3"].format(ex_type)
                    traceback.print_exc()
                return await mystic.edit_text(err)
            return await mystic.delete()
        return
    elif video_telegram:
        if not await is_video_allowed(message.chat.id):
            return await mystic.edit_text(_["play_3"])
        if message.reply_to_message.document:
            try:
                ext = video_telegram.file_name.split(".")[-1]
                if ext.lower() not in formats:
                    return await mystic.edit_text(
                        _["play_8"].format(f"{' | '.join(formats)}")
                    )
            except Exception:
                return await mystic.edit_text(
                    _["play_8"].format(f"{' | '.join(formats)}")
                )
        if video_telegram.file_size > config.TG_VIDEO_FILESIZE_LIMIT:
            return await mystic.edit_text(_["play_9"])
        file_path = await telegram.get_filepath(video=video_telegram)
        if await telegram.download(_, message, mystic, file_path):
            message_link = await telegram.get_link(message)
            file_name = await telegram.get_filename(video_telegram)
            dur = await telegram.get_duration(video_telegram)
            details = {
                "title": file_name,
                "link": message_link,
                "path": file_path,
                "dur": dur,
            }
            try:
                await stream(
                    _,
                    mystic,
                    user_id,
                    details,
                    chat_id,
                    user_name,
                    message.chat.id,
                    video=True,
                    streamtype="telegram",
                    forceplay=fplay,
                )
            except Exception as e:
                ex_type = type(e).__name__
                if ex_type == "AssistantErr":
                    err = e
                else:
                    traceback.print_exc()
                    err = _["general_3"].format(ex_type)
                return await mystic.edit_text(err)
            return await mystic.delete()
        return
    elif url:
        if await youtube.exists(url):
            if "playlist" in url:
                try:
                    details = await youtube.playlist(
                        url,
                        config.PLAYLIST_FETCH_LIMIT,
                    )
                except Exception as e:
                    print(e)
                    return await mystic.edit_text(_["play_3"])
                streamtype = "playlist"
                plist_type = "yt"
                if "&" in url:
                    plist_id = (url.split("=")[1]).split("&")[0]
                else:
                    plist_id = url.split("=")[1]
                img = config.PLAYLIST_IMG_URL
                cap = _["play_10"]
            elif "https://youtu.be" in url:
                videoid = url.split("/")[-1].split("?")[0]
                details, track_id = await youtube.track(
                    f"https://www.youtube.com/watch?v={videoid}"
                )
                streamtype = "youtube"
                img = details["thumb"]
                cap = _["play_11"].format(
                    details["title"],
                    details["duration_min"],
                )
            else:
                try:
                    details, track_id = await youtube.track(url)
                except Exception as e:
                    print(e)
                    return await mystic.edit_text(_["play_3"])
                streamtype = "youtube"
                img = details["thumb"]
                cap = _["play_11"].format(
                    details["title"],
                    details["duration_min"],
                )
        elif await spotifyapi.valid(url):
            spotify = True
            if not config.SPOTIFY_CLIENT_ID and not config.SPOTIFY_CLIENT_SECRET:
                return await mystic.edit_text(
                    "This Bot can't play spotify tracks and playlist, please contact my owner and ask him to add Spotify player."
                )
            if "track" in url:
                try:
                    details, track_id = await spotifyapi.track(url)
                except Exception:
                    return await mystic.edit_text(_["play_3"])
                streamtype = "youtube"
                img = details["thumb"]
                cap = _["play_11"].format(details["title"], details["duration_min"])
            elif "playlist" in url:
                try:
                    details, plist_id = await spotifyapi.playlist(url)
                except Exception:
                    return await mystic.edit_text(_["play_3"])
                streamtype = "playlist"
                plist_type = "spplay"
                img = config.SPOTIFY_PLAYLIST_IMG_URL
                cap = _["play_12"].format(message.from_user.first_name)
            elif "album" in url:
                try:
                    details, plist_id = await spotifyapi.album(url)
                except Exception:
                    return await mystic.edit_text(_["play_3"])
                streamtype = "playlist"
                plist_type = "spalbum"
                img = config.SPOTIFY_ALBUM_IMG_URL
                cap = _["play_12"].format(message.from_user.first_name)
            elif "artist" in url:
                try:
                    details, plist_id = await spotifyapi.artist(url)
                except Exception:
                    return await mystic.edit_text(_["play_3"])
                streamtype = "playlist"
                plist_type = "spartist"
                img = config.SPOTIFY_ARTIST_IMG_URL
                cap = _["play_12"].format(message.from_user.first_name)
            else:
                return await mystic.edit_text(_["play_17"])
        elif await apple.valid(url):
            if "album" in url:
                try:
                    details, track_id = await apple.track(url)
                except Exception:
                    return await mystic.edit_text(_["play_3"])
                streamtype = "youtube"
                img = details["thumb"]
                cap = _["play_11"].format(details["title"], details["duration_min"])
            elif "playlist" in url:
                spotify = True
                try:
                    details, plist_id = await apple.playlist(url)
                except Exception:
                    return await mystic.edit_text(_["play_3"])
                streamtype = "playlist"
                plist_type = "apple"
                cap = _["play_13"].format(message.from_user.first_name)
                img = url
            else:
                return await mystic.edit_text(_["play_16"])
        elif await resso.valid(url):
            try:
                details, track_id = await resso.track(url)
            except Exception:
                return await mystic.edit_text(_["play_3"])
            streamtype = "youtube"
            img = details["thumb"]
            cap = _["play_11"].format(details["title"], details["duration_min"])
        elif await saavn.valid(url):
            if "shows" in url:
                return await mystic.edit_text(_["saavn_1"])

            elif await saavn.is_song(url):
                try:
                    file_path, details = await saavn.download(url)
                except Exception as e:
                    ex_type = type(e).__name__
                    traceback.print_exc()
                    return await mystic.edit_text(_["play_3"])
                duration_sec = details["duration_sec"]
                streamtype = "saavn_track"

                if duration_sec > config.DURATION_LIMIT:
                    return await mystic.edit_text(
                        _["play_6"].format(
                            config.DURATION_LIMIT_MIN,
                            details["duration_min"],
                        )
                    )
            elif await saavn.is_playlist(url):
                try:
                    details = await saavn.playlist(
                        url, limit=config.PLAYLIST_FETCH_LIMIT
                    )
                    streamtype = "saavn_playlist"
                except Exception as e:
                    ex_type = type(e).__name__
                    traceback.print_exc()
                    return await mystic.edit_text(_["play_3"])

                if len(details) == 0:
                    return await mystic.edit_text(_["play_3"])
            try:
                await stream(
                    _,
                    mystic,
                    user_id,
                    details,
                    chat_id,
                    user_name,
                    message.chat.id,
                    streamtype=streamtype,
                    forceplay=fplay,
                )
            except Exception as e:
                ex_type = type(e).__name__
                if ex_type == "AssistantErr":
                    err = e
                else:
                    err = _["general_3"].format(ex_type)
                    traceback.print_exc()
                return await mystic.edit_text(err)
            return await mystic.delete()

        elif await soundcloud.valid(url):
            try:
                details, track_path = await soundcloud.download(url)
            except Exception:
                return await mystic.edit_text(_["play_3"])
            duration_sec = details["duration_sec"]
            if duration_sec > config.DURATION_LIMIT:
                return await mystic.edit_text(
                    _["play_6"].format(
                        config.DURATION_LIMIT_MIN,
                        details["duration_min"],
                    )
                )
            try:
                await stream(
                    _,
                    mystic,
                    user_id,
                    details,
                    chat_id,
                    user_name,
                    message.chat.id,
                    streamtype="soundcloud",
                    forceplay=fplay,
                )
            except Exception as e:
                ex_type = type(e).__name__
                if ex_type == "AssistantErr":
                    err = e
                else:
                    traceback.print_exc()
                    
                    err = _["general_3"].format(ex_type)
                return await mystic.edit_text(err)
            return await mystic.delete()
        else:
            if not await telegram.is_streamable_url(url):
                return await mystic.edit_text(_["play_19"])

            await mystic.edit_text(_["str_2"])
            try:
                await stream(
                    _,
                    mystic,
                    user_id,
                    url,
                    chat_id,
                    message.from_user.first_name,
                    message.chat.id,
                    video=video,
                    streamtype="index",
                    forceplay=fplay,
                )
            except Exception as e:
                ex_type = type(e).__name__
                if ex_type == "AssistantErr":
                    err = e
                else:
                    traceback.print_exc()
                    
                    err = _["general_3"].format(ex_type)
                return await mystic.edit_text(err)
            return await play_logs(message, streamtype="M3u8 or Index Link")
    else:
        if len(message.command) < 2:
            buttons = botplaylist_markup(_)
            return await mystic.edit_text(
                _["playlist_1"],
                reply_markup=InlineKeyboardMarkup(buttons),
            )
        slider = True
        query = message.text.split(None, 1)[1]
        if "-v" in query:
            query = query.replace("-v", "")
        try:
            details, track_id = await youtube.track(query)
        except Exception:
            return await mystic.edit_text(_["play_3"])
        streamtype = "youtube"
    if str(playmode) == "Direct" and not plist_type:
        if details["duration_min"]:
            duration_sec = time_to_seconds(details["duration_min"])
            if duration_sec > config.DURATION_LIMIT:
                return await mystic.edit_text(
                    _["play_6"].format(
                        config.DURATION_LIMIT_MIN,
                        details["duration_min"],
                    )
                )
        else:
            buttons = livestream_markup(
                _,
                track_id,
                user_id,
                "v" if video else "a",
                "c" if channel else "g",
                "f" if fplay else "d",
            )
            return await mystic.edit_text(
                _["play_15"],
                reply_markup=InlineKeyboardMarkup(buttons),
            )
        try:
            await stream(
                _,
                mystic,
                user_id,
                details,
                chat_id,
                user_name,
                message.chat.id,
                video=video,
                streamtype=streamtype,
                spotify=spotify,
                forceplay=fplay,
            )
        except Exception as e:
            ex_type = type(e).__name__
            if ex_type == "AssistantErr":
                err = e
            else:
                traceback.print_exc()

                err = _["general_3"].format(ex_type)
            return await mystic.edit_text(err)
        await mystic.delete()
        return await play_logs(message, streamtype=streamtype)
    else:
        if plist_type:
            ran_hash = "".join(
                random.choices(string.ascii_uppercase + string.digits, k=10)
            )
            lyrical[ran_hash] = plist_id
            buttons = playlist_markup(
                _,
                ran_hash,
                user_id,
                plist_type,
                "c" if channel else "g",
                "f" if fplay else "d",
            )
            await mystic.delete()
            await message.reply_photo(
                photo=img,
                caption=cap,
                reply_markup=InlineKeyboardMarkup(buttons),
            )
            return await play_logs(message, streamtype=f"Playlist : {plist_type}")
        else:
            if slider:
                buttons = slider_markup(
                    _,
                    track_id,
                    user_id,
                    query,
                    0,
                    "c" if channel else "g",
                    "f" if fplay else "d",
                )
                await mystic.delete()
                await message.reply_photo(
                    photo=details["thumb"],
                    caption=_["play_11"].format(
                        details["title"].title(),
                        details["duration_min"],
                    ),
                    reply_markup=InlineKeyboardMarkup(buttons),
                )
                return await play_logs(message, streamtype="Searched on Youtube")
            else:
                buttons = track_markup(
                    _,
                    track_id,
                    user_id,
                    "c" if channel else "g",
                    "f" if fplay else "d",
                )
                await mystic.delete()
                await message.reply_photo(
                    photo=img,
                    caption=cap,
                    reply_markup=InlineKeyboardMarkup(buttons),
                )
                return await play_logs(message, streamtype="URL Searched Inline")
