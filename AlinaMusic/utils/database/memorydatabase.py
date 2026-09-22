#
# Copyright (C) 2024 by TheTeamVivek@Github, < https://github.com/TheTeamVivek >.
#
# This file is part of < https://github.com/TheTeamVivek/YukkiMusic > project,
# and is released under the MIT License.
# Please see < https://github.com/TheTeamVivek/YukkiMusic/blob/master/LICENSE >
#
# All rights reserved.
#


from pyrogram.enums import ChatMemberStatus
from pyrogram.errors import ChatAdminRequired, PeerIdInvalid
from pytgcalls import types as _types

import config
from AlinaMusic import app
from AlinaMusic.core.mongo import mongodb
from config import CHANNEL as CHANNELOWNER
from config import GROUP as GROUPOWNER

afkdb = mongodb.afk
channeldb = mongodb.cplaymode
commanddb = mongodb.commands
cleandb = mongodb.cleanmode
playmodedb = mongodb.playmode
playtypedb = mongodb.playtypedb
langdb = mongodb.language
authdb = mongodb.adminauth
videodb = mongodb.yukkivideocalls
onoffdb = mongodb.onoffper
autoenddb = mongodb.autoend
notesdb = mongodb.notes
filtersdb = mongodb.filters
global_filtersdb = mongodb.global_filters
chdb = mongodb.ch
groupdb = mongodb.gr
mustdb = mongodb.must
storydb = mongodb.story
nightdb = mongodb.night
nsfwdb = mongodb.nsfw
settingsjoinchdb = mongodb.settingsjoinch
autoplaydb = mongodb.autoplay


# Shifting to memory [ mongo sucks often]
audio = {}
video = {}
loop = {}
playtype = {}
playmode = {}
channelconnect = {}
langm = {}
pause = {}
mute = {}
active = []
activevideo = []
command = []
cleanmode = []
nonadmin = {}
vlimit = []
maintenance = []
autoend = {}
greeting_message = {"welcome": {}, "goodbye": {}}
CHANNEL = {}
GROUP = {}
must = {}
autoplay = {}


async def is_afk(user_id: int) -> bool:
    user = await afkdb.find_one({"user_id": user_id})
    if not user:
        return False, {}
    return True, user["reason"]


async def add_afk(user_id: int, mode):
    await afkdb.update_one(
        {"user_id": user_id}, {"$set": {"reason": mode}}, upsert=True
    )


async def remove_afk(user_id: int):
    user = await afkdb.find_one({"user_id": user_id})
    if user:
        return await afkdb.delete_one({"user_id": user_id})


async def get_afk_users() -> list:
    users = afkdb.find({"user_id": {"$gt": 0}})
    if not users:
        return []
    users_list = []
    for user in await users.to_list(length=1000000000):
        users_list.append(user)
    return users_list


async def nightmode_on(chat_id: int):
    return await nightdb.insert_one({"chat_id": chat_id})


async def nightmode_off(chat_id: int):
    return await nightdb.delete_one({"chat_id": chat_id})


async def get_nightchats() -> list:
    chats = nightdb.find({"chat_id": {"$lt": 0}})
    if not chats:
        return []
    chats_list = []
    for chat in await chats.to_list(length=1000000000):
        chats_list.append(chat)
    return chats_list


async def is_nsfw_on(chat_id: int) -> bool:
    """
    Check if Anti-NSFW is enabled for this chat.
    """
    chat = await nsfwdb.find_one({"chat_id": chat_id})
    return bool(chat)


async def nsfw_on(chat_id: int) -> bool:
    """
    Enable Anti-NSFW mode safely (idempotent).
    Creates or updates the chat entry.
    """
    await nsfwdb.update_one(
        {"chat_id": chat_id},
        {"$set": {"chat_id": chat_id, "enabled": True}},
        upsert=True,
    )
    return True


async def nsfw_off(chat_id: int) -> bool:
    """
    Disable Anti-NSFW mode for this chat.
    Removes the entry entirely.
    """
    await nsfwdb.delete_one({"chat_id": chat_id})
    return True


# Ensure the global join check setting exists and is valid in the database
async def ensure_global_setting_in_db():
    """Ensure the global join check setting exists in the database."""
    existing_setting = await settingsjoinchdb.find_one({"_id": "global_join_check"})
    if not existing_setting:
        # Default is 'enable_join_check': True
        default_setting = {"_id": "global_join_check", "enable_join_check": True}
        await settingsjoinchdb.insert_one(default_setting)
        return default_setting
    return existing_setting


# Update global join check status
async def set_global_join_check(status: bool):
    """Enable or disable global join check for all chats."""
    await settingsjoinchdb.update_one(
        {"_id": "global_join_check"},
        {"$set": {"enable_join_check": status}},
        upsert=True,
    )


# Check if global join check is enabled
async def is_global_join_check_enabled():
    """Check if the global join check is enabled."""
    setting = (
        await ensure_global_setting_in_db()
    )  # Ensure the global setting is in the DB
    return setting.get("enable_join_check", True)  # Default to True if not set


async def get_must_join_channels() -> list:
    """Return the configured must-join channels list."""
    setting = await settingsjoinchdb.find_one({"_id": "must_join_channels"})
    if not setting:
        return []
    return setting.get("channels", [])


async def add_must_join_channels(channels: list) -> bool:
    """Add one or more required join channels to the database."""
    if not channels:
        return False
    await settingsjoinchdb.update_one(
        {"_id": "must_join_channels"},
        {"$addToSet": {"channels": {"$each": channels}}},
        upsert=True,
    )
    return True


async def remove_must_join_channels(channels: list) -> bool:
    """Remove one or more required join channels from the database."""
    if not channels:
        return False
    result = await settingsjoinchdb.update_one(
        {"_id": "must_join_channels"},
        {"$pull": {"channels": {"$in": channels}}},
    )
    return bool(result.modified_count)


async def clear_must_join_channels() -> bool:
    """Clear all configured must-join channels from the database."""
    result = await settingsjoinchdb.delete_one({"_id": "must_join_channels"})
    return bool(result.deleted_count)


# Function to enable or disable story deletion
async def set_deletion_feature(chat_id: int, status: bool):
    update_data = {"story": status}
    result = await storydb.update_one(
        {"chat_id": chat_id}, {"$set": update_data}, upsert=True
    )
    return result.modified_count > 0 or result.upserted_id is not None


# Function to check if story deletion is enabled, default to True
async def is_deletion_enabled(chat_id: int) -> bool:
    data = await storydb.find_one({"chat_id": chat_id})
    if data is None:
        try:
            # Check if the bot is an admin; if so, enable deletion by default
            chat_member = await app.get_chat_member(chat_id, (await app.get_me()).id)
            if chat_member.status == ChatMemberStatus.ADMINISTRATOR:
                await set_deletion_feature(chat_id, True)  # Enable by default
                return True
        except (ChatAdminRequired, PeerIdInvalid) as e:
            print(f"Error checking admin status in chat {chat_id}: {e}")
        return False  # Otherwise, return disabled
    return data.get("story", True)  # Default to True if not set


# Bot group
async def get_group(chat_id):
    name = GROUP.get(chat_id)
    if not name:
        bot = await groupdb.find_one({"chat_id": chat_id})
        if not bot:
            return GROUPOWNER
        GROUP[chat_id] = bot["group"]
        return bot["group"]
    return name


async def set_group(chat_id: str, group: str):
    GROUP[chat_id] = group
    await groupdb.update_one({"chat_id": chat_id}, {"$set": {"group": group}}, upsert=True)


# Bot channel
async def get_channel(chat_id):
    name = CHANNEL.get(chat_id)
    if not name:
        bot = await chdb.find_one({"chat_id": chat_id})
        if not bot:
            return CHANNELOWNER
        CHANNEL[chat_id] = bot["channel"]
        return bot["channel"]
    return name


async def set_channel(chat_id: str, channel: str):
    CHANNEL[chat_id] = channel
    await chdb.update_one(
        {"chat_id": chat_id}, {"$set": {"channel": channel}}, upsert=True
    )


async def must_join(chat_id):
    name = must.get(chat_id)
    if not name:
        bot = await mustdb.find_one({"chat_id": chat_id})  # Ensure awaiting here
        if not bot:
            return "off"
        must[chat_id] = bot["getmust"]
        return bot["getmust"]
    return name


async def set_must(chat_id: str, m: str):
    if m == "• ناچالاککردنی جۆینی ناچاری •":
        ii = "off"
    else:
        ii = "on"
    must[chat_id] = ii
    await mustdb.update_one({"chat_id": chat_id}, {"$set": {"getmust": ii}}, upsert=True)


# Function to save global filters
async def save_global_filter(name: str, _filter: dict):
    name = name.lower().strip()
    await global_filtersdb.update_one(
        {"name": name},
        {"$set": {"filter": _filter}},
        upsert=True,
    )


# Function to get a global filter by name
async def get_global_filter(name: str) -> bool | dict:
    name = name.lower().strip()
    global_filter = await global_filtersdb.find_one({"name": name})
    if global_filter:
        return global_filter["filter"]
    return False


# Function to get all global filter names
async def get_global_filter_names() -> list[str]:
    filters = []
    async for filter in global_filtersdb.find():
        filters.append(filter["name"])
    return filters


# Function to delete a global filter by name
async def delete_global_filter(name: str) -> bool:
    name = name.lower().strip()
    result = await global_filtersdb.delete_one({"name": name})
    return result.deleted_count > 0  # Returns True if a document was deleted


# Function to delete all global filters
async def delete_all_global_filters() -> bool:
    result = await global_filtersdb.delete_many({})
    return result.deleted_count > 0  # Returns True if any documents were deleted


async def get_filters_count() -> dict:
    chats_count = 0
    filters_count = 0
    async for chat in filtersdb.find({"chat_id": {"$lt": 0}}):
        filters_name = await get_filters_names(chat["chat_id"])
        filters_count += len(filters_name)
        chats_count += 1
    return {
        "chats_count": chats_count,
        "filters_count": filters_count,
    }


async def _get_filters(chat_id: int) -> dict[str, int]:
    _filters = await filtersdb.find_one({"chat_id": chat_id})
    if not _filters:
        return {}
    return _filters["filters"]


async def get_filters_names(chat_id: int) -> list[str]:
    _filters = []
    for _filter in await _get_filters(chat_id):
        _filters.append(_filter)
    return _filters


async def get_filter(chat_id: int, name: str) -> bool | dict:
    name = name.lower().strip()
    _filters = await _get_filters(chat_id)
    if name in _filters:
        return _filters[name]
    return False


async def save_filter(chat_id: int, name: str, _filter: dict):
    name = name.lower().strip()
    _filters = await _get_filters(chat_id)
    _filters[name] = _filter

    await filtersdb.update_one(
        {"chat_id": chat_id},
        {"$set": {"filters": _filters}},
        upsert=True,
    )


async def delete_filter(chat_id: int, name: str) -> bool:
    filtersd = await _get_filters(chat_id)
    name = name.lower().strip()

    if name in filtersd:
        del filtersd[name]
        await filtersdb.update_one(
            {"chat_id": chat_id},
            {"$set": {"filters": filtersd}},
            upsert=True,
        )
        return True

    return False


async def deleteall_filters(chat_id: int):
    result = await filtersdb.delete_one({"chat_id": chat_id})
    return result.deleted_count > 0  # Returns True if a document was deleted


async def get_notes_count() -> dict:
    chats_count = 0
    notes_count = 0
    async for chat in notesdb.find({"chat_id": {"$exists": 1}}):
        notes_name = await get_note_names(chat["chat_id"])
        notes_count += len(notes_name)
        chats_count += 1
    return {"chats_count": chats_count, "notes_count": notes_count}


async def _get_notes(chat_id: int) -> dict[str, int]:
    _notes = await notesdb.find_one({"chat_id": chat_id})
    if not _notes:
        return {}
    return _notes["notes"]


async def get_note_names(chat_id: int) -> list[str]:
    _notes = []
    for note in await _get_notes(chat_id):
        _notes.append(note)
    return _notes


async def get_note(chat_id: int, name: str) -> bool | dict:
    name = name.lower().strip()
    _notes = await _get_notes(chat_id)
    if name in _notes:
        return _notes[name]
    return False


async def save_note(chat_id: int, name: str, note: dict):
    name = name.lower().strip()
    _notes = await _get_notes(chat_id)
    _notes[name] = note

    await notesdb.update_one(
        {"chat_id": chat_id}, {"$set": {"notes": _notes}}, upsert=True
    )


async def delete_note(chat_id: int, name: str) -> bool:
    notesd = await _get_notes(chat_id)
    name = name.lower().strip()
    if name in notesd:
        del notesd[name]
        await notesdb.update_one(
            {"chat_id": chat_id},
            {"$set": {"notes": notesd}},
            upsert=True,
        )
        return True
    return False


async def deleteall_notes(chat_id: int):
    return await notesdb.delete_one({"chat_id": chat_id})


async def set_private_note(chat_id, private_note):
    await notesdb.update_one(
        {"chat_id": chat_id}, {"$set": {"private_note": private_note}}, upsert=True
    )


async def is_pnote_on(chat_id) -> bool:
    GetNoteData = await notesdb.find_one({"chat_id": chat_id})
    if not GetNoteData == None:
        if "private_note" in GetNoteData:
            private_note = GetNoteData["private_note"]
            return private_note
        else:
            return False
    else:
        return False


# Auto End Stream


async def is_autoend() -> bool:
    chat_id = 123
    mode = autoend.get(chat_id)
    if not mode:
        user = await autoenddb.find_one({"chat_id": chat_id})
        if not user:
            autoend[chat_id] = False
            return False
        autoend[chat_id] = True
        return True
    return mode


async def autoend_on():
    chat_id = 123
    autoend[chat_id] = True
    user = await autoenddb.find_one({"chat_id": chat_id})
    if not user:
        return await autoenddb.insert_one({"chat_id": chat_id})


async def autoend_off():
    chat_id = 123
    autoend[chat_id] = False
    user = await autoenddb.find_one({"chat_id": chat_id})
    if user:
        return await autoenddb.delete_one({"chat_id": chat_id})


# LOOP PLAY
async def get_loop(chat_id: int) -> int:
    lop = loop.get(chat_id)
    if not lop:
        return 0
    return lop


async def set_loop(chat_id: int, mode: int):
    loop[chat_id] = mode


# Channel Play IDS
async def get_cmode(chat_id: int) -> int:
    mode = channelconnect.get(chat_id)
    if not mode:
        mode = await channeldb.find_one({"chat_id": chat_id})
        if not mode:
            return None
        channelconnect[chat_id] = mode["mode"]
        return mode["mode"]
    return mode


async def set_cmode(chat_id: int, mode: int):
    channelconnect[chat_id] = mode
    await channeldb.update_one(
        {"chat_id": chat_id}, {"$set": {"mode": mode}}, upsert=True
    )


# PLAY TYPE WHETHER ADMINS ONLY OR EVERYONE
async def get_playtype(chat_id: int) -> str:
    mode = playtype.get(chat_id)
    if not mode:
        mode = await playtypedb.find_one({"chat_id": chat_id})
        if not mode:
            playtype[chat_id] = "Everyone"
            return "Everyone"
        playtype[chat_id] = mode["mode"]
        return mode["mode"]
    return mode


async def set_playtype(chat_id: int, mode: str):
    playtype[chat_id] = mode
    await playtypedb.update_one(
        {"chat_id": chat_id}, {"$set": {"mode": mode}}, upsert=True
    )


# play mode whether inline or direct query
async def get_playmode(chat_id: int) -> str:
    mode = playmode.get(chat_id)
    if not mode:
        mode = await playmodedb.find_one({"chat_id": chat_id})
        if not mode:
            playmode[chat_id] = "Direct"
            return "Direct"
        playmode[chat_id] = mode["mode"]
        return mode["mode"]
    return mode


async def set_playmode(chat_id: int, mode: str):
    playmode[chat_id] = mode
    await playmodedb.update_one(
        {"chat_id": chat_id}, {"$set": {"mode": mode}}, upsert=True
    )


# language
async def get_lang(chat_id: int) -> str:
    mode = langm.get(chat_id)
    if not mode:
        lang = await langdb.find_one({"chat_id": chat_id})
        if not lang:
            langm[chat_id] = "en"
            return "en"
        langm[chat_id] = lang["lang"]
        return lang["lang"]
    return mode


async def set_lang(chat_id: int, lang: str):
    langm[chat_id] = lang
    await langdb.update_one({"chat_id": chat_id}, {"$set": {"lang": lang}}, upsert=True)


# Muted
async def is_muted(chat_id: int) -> bool:
    mode = mute.get(chat_id)
    if not mode:
        return False
    return mode


async def mute_on(chat_id: int):
    mute[chat_id] = True


async def mute_off(chat_id: int):
    mute[chat_id] = False


async def is_autoplay(chat_id: int) -> bool:
    mode = autoplay.get(chat_id)
    if mode is not None:
        return mode
    user = await autoplaydb.find_one({"chat_id": chat_id})
    if not user:
        autoplay[chat_id] = False
        return False
    autoplay[chat_id] = True
    return True


async def autoplay_on(chat_id: int):
    autoplay[chat_id] = True
    user = await autoplaydb.find_one({"chat_id": chat_id})
    if not user:
        await autoplaydb.insert_one({"chat_id": chat_id})


async def autoplay_off(chat_id: int):
    autoplay[chat_id] = False
    user = await autoplaydb.find_one({"chat_id": chat_id})
    if user:
        await autoplaydb.delete_one({"chat_id": chat_id})


# Pause-Skip
async def is_music_playing(chat_id: int) -> bool:
    mode = pause.get(chat_id)
    if not mode:
        return False
    return mode


async def music_on(chat_id: int):
    pause[chat_id] = True


async def music_off(chat_id: int):
    pause[chat_id] = False


# Active Voice Chats
async def get_active_chats() -> list:
    return active


async def is_active_chat(chat_id: int) -> bool:
    if chat_id not in active:
        return False
    else:
        return True


async def add_active_chat(chat_id: int):
    if chat_id not in active:
        active.append(chat_id)


async def remove_active_chat(chat_id: int):
    if chat_id in active:
        active.remove(chat_id)


# Active Video Chats
async def get_active_video_chats() -> list:
    return activevideo


async def is_active_video_chat(chat_id: int) -> bool:
    if chat_id not in activevideo:
        return False
    else:
        return True


async def add_active_video_chat(chat_id: int):
    if chat_id not in activevideo:
        activevideo.append(chat_id)


async def remove_active_video_chat(chat_id: int):
    if chat_id in activevideo:
        activevideo.remove(chat_id)


# Delete command mode
async def is_cleanmode_on(chat_id: int) -> bool:
    return chat_id not in cleanmode


async def cleanmode_off(chat_id: int):
    if chat_id not in cleanmode:
        cleanmode.append(chat_id)


async def cleanmode_on(chat_id: int):
    if chat_id in cleanmode:
        cleanmode.remove(chat_id)


async def is_commanddelete_on(chat_id: int) -> bool:
    return chat_id not in command


async def commanddelete_off(chat_id: int):
    if chat_id not in command:
        command.append(chat_id)


async def commanddelete_on(chat_id: int):
    if chat_id in command:
        command.remove(chat_id)


# Non Admin Chat
async def check_nonadmin_chat(chat_id: int) -> bool:
    user = await authdb.find_one({"chat_id": chat_id})
    if not user:
        return False
    return True


async def is_nonadmin_chat(chat_id: int) -> bool:
    mode = nonadmin.get(chat_id)
    if not mode:
        user = await authdb.find_one({"chat_id": chat_id})
        if not user:
            nonadmin[chat_id] = False
            return False
        nonadmin[chat_id] = True
        return True
    return mode


async def add_nonadmin_chat(chat_id: int):
    nonadmin[chat_id] = True
    is_admin = await check_nonadmin_chat(chat_id)
    if is_admin:
        return
    return await authdb.insert_one({"chat_id": chat_id})


async def remove_nonadmin_chat(chat_id: int):
    nonadmin[chat_id] = False
    is_admin = await check_nonadmin_chat(chat_id)
    if not is_admin:
        return
    return await authdb.delete_one({"chat_id": chat_id})


# Video Limit
async def is_video_allowed(chat_idd) -> str:
    chat_id = 123456
    if not vlimit:
        dblimit = await videodb.find_one({"chat_id": chat_id})
        if not dblimit:
            vlimit.clear()
            vlimit.append(config.VIDEO_STREAM_LIMIT)
            limit = config.VIDEO_STREAM_LIMIT
        else:
            limit = dblimit["limit"]
            vlimit.clear()
            vlimit.append(limit)
    else:
        limit = vlimit[0]
    if limit == 0:
        return False
    count = len(await get_active_video_chats())
    if int(count) == int(limit):
        if not await is_active_video_chat(chat_idd):
            return False
    return True


async def get_video_limit() -> str:
    chat_id = 123456
    if not vlimit:
        dblimit = await videodb.find_one({"chat_id": chat_id})
        if not dblimit:
            limit = config.VIDEO_STREAM_LIMIT
        else:
            limit = dblimit["limit"]
    else:
        limit = vlimit[0]
    return limit


async def set_video_limit(limt: int):
    chat_id = 123456
    vlimit.clear()
    vlimit.append(limt)
    return await videodb.update_one(
        {"chat_id": chat_id}, {"$set": {"limit": limt}}, upsert=True
    )


# On Off
async def is_on_off(on_off: int) -> bool:
    onoff = await onoffdb.find_one({"on_off": on_off})
    if not onoff:
        return True  # Default is ENABLED if not found
    return False  # If found, it's disabled


async def add_on(on_off: int):
    is_on = await is_on_off(on_off)
    if is_on:
        return
    return await onoffdb.delete_one({"on_off": on_off})  # Remove to enable


async def add_off(on_off: int, reason: str = None):
    is_off = await is_on_off(on_off)
    if not is_off:
        if reason:
            await onoffdb.update_one(
                {"on_off": on_off}, {"$set": {"reason": reason}}
            )
        return
    data = {"on_off": on_off}
    if reason:
        data["reason"] = reason
    return await onoffdb.insert_one(data)  # Insert to disable


async def get_off_reason(on_off: int) -> str:
    """Get the reason why a feature was disabled. Returns None if no reason."""
    onoff = await onoffdb.find_one({"on_off": on_off})
    if onoff:
        return onoff.get("reason")
    return None


# Maintenance


async def is_maintenance():
    if not maintenance:
        get = await onoffdb.find_one({"on_off": 1})
        if not get:
            maintenance.clear()
            maintenance.append(2)
            return True
        else:
            maintenance.clear()
            maintenance.append(1)
            return False
    else:
        if 1 in maintenance:
            return False
        else:
            return True


async def maintenance_off():
    maintenance.clear()
    maintenance.append(2)
    is_off = await is_on_off(1)
    if not is_off:
        return
    return await onoffdb.delete_one({"on_off": 1})


async def maintenance_on():
    maintenance.clear()
    maintenance.append(1)
    is_on = await is_on_off(1)
    if is_on:
        return
    return await onoffdb.insert_one({"on_off": 1})


async def save_audio_bitrate(chat_id: int, bitrate: str):
    audio[chat_id] = bitrate


async def save_video_bitrate(chat_id: int, bitrate: str):
    video[chat_id] = bitrate


async def get_aud_bit_name(chat_id: int) -> str:
    return audio.get(chat_id, "STUDIO")


async def get_vid_bit_name(chat_id: int) -> str:
    return video.get(chat_id, "HD_720p")


async def get_audio_bitrate(chat_id: int) -> str:
    mode = audio.get(chat_id, "STUDIO")
    return {
        "STUDIO": _types.AudioQuality.STUDIO,
        "HIGH": _types.AudioQuality.HIGH,
        "MEDIUM": _types.AudioQuality.MEDIUM,
        "LOW": _types.AudioQuality.LOW,
    }.get(mode, _types.AudioQuality.STUDIO)


async def get_video_bitrate(chat_id: int) -> str:
    mode = video.get(chat_id, "HD_720p")
    return {
        "UHD_4K": _types.VideoQuality.UHD_4K,
        "QHD_2K": _types.VideoQuality.QHD_2K,
        "FHD_1080p": _types.VideoQuality.FHD_1080p,
        "HD_720p": _types.VideoQuality.HD_720p,
        "SD_480p": _types.VideoQuality.SD_480p,
        "SD_360p": _types.VideoQuality.SD_360p,
    }.get(mode, _types.VideoQuality.HD_720p)
