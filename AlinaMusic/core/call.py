#
# Copyright (C) 2024-2025 by TheTeamVivek@Github, < https://github.com/TheTeamVivek >.
#
# This file is part of < https://github.com/TheTeamVivek/YukkiMusic > project,
# and is released under the MIT License.
# Please see < https://github.com/TheTeamVivek/YukkiMusic/blob/master/LICENSE >
#
# All rights reserved.
#
import asyncio
import logging
from collections import deque

from ntgcalls import ConnectionNotFound, TelegramServerError
from pyrogram.enums import ChatMemberStatus
from pyrogram.errors import (
    ChannelsTooMuch,
    ChatAdminRequired,
    FloodWait,
    InviteRequestSent,
    UserAlreadyParticipant,
    UserNotParticipant,
)
from pyrogram.types import InlineKeyboardMarkup
from pytgcalls import PyTgCalls, filters
from pytgcalls.exceptions import NoActiveGroupCall
from pytgcalls.types import (
    ChatUpdate,
    GroupCallConfig,
    MediaStream,
    StreamEnded,
)

import config
from strings import get_string
from AlinaMusic import app, userbot
from AlinaMusic.core.userbot import assistants
from AlinaMusic.misc import db
from AlinaMusic.platforms import saavn, youtube
from AlinaMusic.utils.database import (
    add_active_chat,
    add_active_video_chat,
    get_active_chats,
    get_assistant,
    get_audio_bitrate,
    get_autoplay as is_autoplay_on,
    get_lang,
    get_loop,
    get_video_bitrate,
    group_assistant,
    music_on,
    remove_active_chat,
    remove_active_video_chat,
    set_assistant,
    set_loop,
)
from AlinaMusic.utils.exceptions import AssistantErr
from AlinaMusic.utils.inline.play import stream_markup, telegram_markup
from AlinaMusic.utils.stream.autoclear import auto_clean
from AlinaMusic.utils.thumbnails import gen_thumb

links = {}
logger = logging.getLogger(__name__)

AUTOPLAY_HISTORY_LIMIT = 30
autoplay_history: dict[int, deque] = {}


def remember_played(chat_id: int, track) -> None:
    if not isinstance(track, dict):
        return
    videoid = str(track.get("vidid") or "").strip()
    if not videoid or videoid in {"telegram", "soundcloud"} or "saavn" in videoid:
        return
    history = autoplay_history.setdefault(chat_id, deque(maxlen=AUTOPLAY_HISTORY_LIMIT))
    if history and history[-1]["vidid"] == videoid:
        return
    history.append({"vidid": videoid, "title": str(track.get("title") or "").strip()})


def _autoplay_exclusions(chat_id: int):
    exclude_ids = set()
    exclude_titles = set()
    for item in db.get(chat_id) or []:
        if not isinstance(item, dict):
            continue
        vidid = str(item.get("vidid") or "").strip()
        if vidid:
            exclude_ids.add(vidid)
        item_title = str(item.get("title") or "").strip()
        if item_title:
            exclude_titles.add(item_title)
    for entry in autoplay_history.get(chat_id, ()):
        exclude_ids.add(entry["vidid"])
        if entry.get("title"):
            exclude_titles.add(entry["title"])
    return exclude_ids, exclude_titles


async def _clear_(chat_id):
    popped = db.pop(chat_id, None)
    if popped:
        await auto_clean(popped)
    db[chat_id] = []
    autoplay_history.pop(chat_id, None)
    await remove_active_video_chat(chat_id)
    await remove_active_chat(chat_id)
    await set_loop(chat_id, 0)


class Call:
    def __init__(self):
        self.calls = []

        for client in userbot.clients:
            pycall = PyTgCalls(
                client,
                cache_duration=100,
            )
            self.calls.append(pycall)

    async def pause_stream(self, chat_id: int):
        assistant = await group_assistant(self, chat_id)
        await assistant.pause(chat_id)

    async def resume_stream(self, chat_id: int):
        assistant = await group_assistant(self, chat_id)
        await assistant.resume(chat_id)

    async def mute_stream(self, chat_id: int):
        assistant = await group_assistant(self, chat_id)
        await assistant.mute(chat_id)

    async def unmute_stream(self, chat_id: int):
        assistant = await group_assistant(self, chat_id)
        await assistant.unmute(chat_id)

    async def leave_call(self, chat_id):
        assistant = await group_assistant(self, chat_id)
        await assistant.leave_call(chat_id)

    async def stop_stream(self, chat_id: int):
        try:
            await _clear_(chat_id)
            await self.leave_call(chat_id)
        except Exception:
            pass

    async def force_stop_stream(self, chat_id: int):
        assistant = await group_assistant(self, chat_id)
        try:
            check = db.get(chat_id)
            check.pop(0)
        except Exception:
            pass
        await remove_active_video_chat(chat_id)
        await remove_active_chat(chat_id)
        try:
            await assistant.leave_call(chat_id)
        except Exception:
            pass

    async def skip_stream(
        self,
        chat_id: int,
        link: str,
        video: bool | str = None,
        image: bool | str = None,
    ):
        assistant = await group_assistant(self, chat_id)
        audio_stream_quality = await get_audio_bitrate(chat_id)
        video_stream_quality = await get_video_bitrate(chat_id)
        call_config = GroupCallConfig(auto_start=False)
        if video:
            stream = MediaStream(
                link,
                audio_parameters=audio_stream_quality,
                video_parameters=video_stream_quality,
            )
        elif image and config.PRIVATE_BOT_MODE:
            stream = MediaStream(
                image,
                audio_path=link,
                audio_parameters=audio_stream_quality,
                video_parameters=video_stream_quality,
            )
        else:
            stream = MediaStream(
                link,
                audio_parameters=audio_stream_quality,
                video_flags=MediaStream.Flags.IGNORE,
            )

        await assistant.play(chat_id, stream, config=call_config)

    async def seek_stream(self, chat_id, file_path, to_seek, duration, mode):
        assistant = await group_assistant(self, chat_id)
        audio_stream_quality = await get_audio_bitrate(chat_id)
        video_stream_quality = await get_video_bitrate(chat_id)
        call_config = GroupCallConfig(auto_start=False)
        stream = (
            MediaStream(
                file_path,
                audio_parameters=audio_stream_quality,
                video_parameters=video_stream_quality,
                ffmpeg_parameters=f"-ss {to_seek} -to {duration}",
            )
            if mode == "video"
            else MediaStream(
                file_path,
                audio_parameters=audio_stream_quality,
                ffmpeg_parameters=f"-ss {to_seek} -to {duration}",
                video_flags=MediaStream.Flags.IGNORE,
            )
        )
        await assistant.play(chat_id, stream, config=call_config)

    async def stream_call(self, link):
        assistant = await group_assistant(self, config.LOG_GROUP_ID)
        call_config = GroupCallConfig(auto_start=False)
        await assistant.play(
            config.LOG_GROUP_ID,
            MediaStream(link),
            config=call_config,
        )
        await asyncio.sleep(0.5)
        await assistant.leave_call(config.LOG_GROUP_ID)

    async def join_chat(self, chat_id, attempts=1):
        max_attempts = len(assistants) - 1
        userbot = await get_assistant(chat_id)
        try:
            language = await get_lang(chat_id)
            _ = get_string(language)
        except Exception:
            _ = get_string("en")
        try:
            try:
                get = await app.get_chat_member(chat_id, userbot.id)
            except ChatAdminRequired:
                raise AssistantErr(_["call_1"])
            if get.status in [ChatMemberStatus.BANNED, ChatMemberStatus.RESTRICTED]:
                try:
                    await app.unban_chat_member(chat_id, userbot.id)
                except Exception:
                    raise AssistantErr(_["call_2"].format(userbot.username, userbot.id))
        except UserNotParticipant:
            pass
        try:
            chat = await app.get_chat(chat_id)
        except ChatAdminRequired:
            raise AssistantErr(_["call_1"])
        except Exception as e:
            raise AssistantErr(_["call_3"].format(app.mention, type(e).__name__))
        if chat_id in links:
            invitelink = links[chat_id]
        else:
            if chat.username:
                invitelink = chat.username
                try:
                    await userbot.resolve_peer(invitelink)
                except Exception:
                    pass
            else:
                try:
                    invitelink = await app.export_chat_invite_link(chat_id)
                except ChatAdminRequired:
                    raise AssistantErr(_["call_1"])
                except Exception as e:
                    raise AssistantErr(
                        _["call_3"].format(app.mention, type(e).__name__)
                    )

            if invitelink.startswith("https://t.me/+"):
                invitelink = invitelink.replace(
                    "https://t.me/+", "https://t.me/joinchat/"
                )
            links[chat_id] = invitelink

        try:
            await asyncio.sleep(1)
            await userbot.join_chat(invitelink)
        except InviteRequestSent:
            try:
                await app.approve_chat_join_request(chat_id, userbot.id)
            except Exception as e:
                raise AssistantErr(_["call_3"].format(type(e).__name__))
            await asyncio.sleep(1)
            # raise AssistantErr(_["call_6"].format(app.mention))
        except UserAlreadyParticipant:
            pass
        except ChannelsTooMuch:
            if attempts <= max_attempts:
                attempts += 1
                userbot = await set_assistant(chat_id)
                return await self.join_chat(chat_id, attempts)
            else:
                raise AssistantErr(_["call_9"].format(config.SUPPORT_GROUP))
        except FloodWait as e:
            time = e.value
            if time < 20:
                await asyncio.sleep(time)
                attempts += 1
                return await self.join_chat(chat_id, attempts)
            else:
                if attempts <= max_attempts:
                    attempts += 1
                    userbot = await set_assistant(chat_id)
                    return await self.join_chat(chat_id, attempts)

                raise AssistantErr(_["call_10"].format(time))
        except Exception as e:
            raise AssistantErr(_["call_3"].format(type(e).__name__))


    async def join_call(
        self,
        chat_id: int,
        original_chat_id: int,
        link,
        video: bool | str = None,
        image: bool | str = None,
    ):
        # Fail early if the file was not downloaded
        if not link:
            logger.error("join_call: file path is None for chat %s — download failed", chat_id)
            raise AssistantErr(
                "**⇜ داگرتنی فایل سەرکەوتوو نەبوو\n\nتکایە دووبارە هەوڵبدەرەوە ⎋**"
            )

        assistant = await group_assistant(self, chat_id)
        audio_stream_quality = await get_audio_bitrate(chat_id)
        video_stream_quality = await get_video_bitrate(chat_id)
        call_config = GroupCallConfig(auto_start=False)
        if video:
            stream = MediaStream(
                link,
                audio_parameters=audio_stream_quality,
                video_parameters=video_stream_quality,
            )
        elif image and config.PRIVATE_BOT_MODE:
            stream = MediaStream(
                image,
                audio_path=link,
                audio_parameters=audio_stream_quality,
                video_parameters=video_stream_quality,
            )
        else:
            stream = MediaStream(
                link,
                audio_parameters=audio_stream_quality,
                video_flags=MediaStream.Flags.IGNORE,
            )

        try:
            await assistant.play(
                chat_id,
                stream=stream,
                config=call_config,
            )
        except NoActiveGroupCall:
            await self.stop_stream(chat_id)
            raise AssistantErr(
                "**⇜ تێل نەکراوەتەوە لە گرووپ\nدڵنیابەوە کە تێل کراوەتەوە\nئەگەر تێل کراوەتەوە تازەی بکەوە بە /restart\nبۆ بانگکردنی یاریدەدەر : /userbotjoin ⎋**"
            )
        except (ConnectionNotFound, TelegramServerError):
            await self.stop_stream(chat_id)
            raise AssistantErr(
                "**⇜ هەڵەیەك لە سێرڤەری تێلەگرام\n\nتکایە تێل دابخە و دووبارە دەستپێبکەوە ⎋**"
            )
        except TimeoutError:
            logger.warning("TimeoutError in join_call for chat %s with link: %s", chat_id, link)
            await self.stop_stream(chat_id)
            try:
                await self.join_chat(chat_id)
                await assistant.play(
                    chat_id,
                    stream=stream,
                    config=call_config,
                )
            except Exception as e:
                logger.error("Retry after TimeoutError also failed for chat %s: %s", chat_id, e)
                await self.stop_stream(chat_id)
                raise AssistantErr(
                    "**⇜ کاتی داگرتنی فایل تەواو بوو\n\nتکایە دووبارە هەوڵبدەرەوە ⎋**"
                )
        except Exception:
            await self.join_chat(chat_id)
            try:
                await assistant.play(
                    chat_id,
                    stream=stream,
                    config=call_config,
                )
            except Exception:
                await self.stop_stream(chat_id)
                raise AssistantErr(
                    "**⇜ تێل نەکراوەتەوە لە گرووپ\nدڵنیابەوە کە تێل کراوەتەوە\nئەگەر تێل کراوەتەوە تازەی بکەوە بە /restart\nبۆ بانگکردنی یاریدەدەر : /userbotjoin ⎋**"
                )
        await add_active_chat(chat_id)
        await music_on(chat_id)
        if video:
            await add_active_video_chat(chat_id)
    
    async def _enqueue_autoplay_track(self, chat_id: int, finished_track) -> bool:
        try:
            if not isinstance(finished_track, dict):
                return False
            if not await is_autoplay_on(chat_id):
                return False

            queued_file = str(finished_track.get("file") or "")
            if "live_" in queued_file or "index_" in queued_file:
                return False

            videoid = str(finished_track.get("vidid") or "").strip()
            if (
                not videoid
                or videoid in {"telegram", "soundcloud"}
                or "saavn" in videoid
            ):
                return False

            streamtype = str(finished_track.get("streamtype") or "audio")

            try:
                seed_seconds = int(finished_track.get("seconds") or 0)
            except (TypeError, ValueError):
                seed_seconds = 0
            max_duration = None
            if seed_seconds > 0:
                max_duration = min(max(seed_seconds * 3, 240), 900)

            exclude_ids, exclude_titles = _autoplay_exclusions(chat_id)

            recommendation = await youtube.autoplay(
                videoid,
                finished_track.get("title") or "",
                max_duration=max_duration,
                exclude_ids=exclude_ids,
                exclude_titles=exclude_titles,
            )
            if not recommendation or not recommendation.get("vidid"):
                return False

            duration_min = recommendation.get("duration_min")
            if not isinstance(duration_min, str) or not duration_min:
                try:
                    duration_sec = int(recommendation.get("duration_sec") or 0)
                except (TypeError, ValueError):
                    duration_sec = 0
                minutes, seconds = divmod(duration_sec, 60)
                duration_min = f"{minutes}:{seconds:02d}"

            db.setdefault(chat_id, []).append(
                {
                    "title": str(recommendation["title"]).title(),
                    "dur": duration_min,
                    "streamtype": streamtype,
                    "by": "Autoplay",
                    "user_id": 0,
                    "chat_id": finished_track.get("chat_id") or chat_id,
                    "file": f"vid_{recommendation['vidid']}",
                    "vidid": recommendation["vidid"],
                    "seconds": recommendation.get("duration_sec") or 0,
                    "played": 0,
                    "url": None,
                }
            )
            remember_played(chat_id, recommendation)
            logger.info(
                "Autoplay queued next track for chat %s: %s",
                chat_id,
                recommendation.get("title"),
            )
            return True
        except Exception as err:
            logger.warning("Autoplay failed for chat %s: %s", chat_id, err)
            return False

    async def change_stream(self, client, chat_id):
        check = db.get(chat_id)
        popped = None
        loop = await get_loop(chat_id)
        try:
            if loop == 0:
                popped = check.pop(0)
            else:
                loop = loop - 1
                await set_loop(chat_id, loop)
            if popped:
                remember_played(chat_id, popped)
                await auto_clean(popped)
                if popped.get("mystic"):
                    try:
                        await popped.get("mystic").delete()
                    except Exception:
                        pass
            if not check:
                if popped and await self._enqueue_autoplay_track(chat_id, popped):
                    check = db.get(chat_id) or check
                else:
                    await _clear_(chat_id)
                    return await client.leave_call(chat_id)
        except Exception:
            try:
                await _clear_(chat_id)
                return await client.leave_call(chat_id)
            except Exception:
                return
        else:
            queued = check[0]["file"]
            language = await get_lang(chat_id)
            _ = get_string(language)
            title = (check[0]["title"]).title()
            user = check[0]["by"]
            original_chat_id = check[0]["chat_id"]
            streamtype = check[0]["streamtype"]
            audio_stream_quality = await get_audio_bitrate(chat_id)
            video_stream_quality = await get_video_bitrate(chat_id)
            videoid = check[0]["vidid"]
            check[0].get("user_id")
            check[0]["played"] = 0
            video = True if str(streamtype) == "video" else False
            call_config = GroupCallConfig(auto_start=False)
            if "live_" in queued:
                n, link = await youtube.video(videoid, True)
                if n == 0:
                    return await app.send_message(
                        original_chat_id,
                        text=_["call_7"],
                    )
                if video:
                    stream = MediaStream(
                        link,
                        audio_parameters=audio_stream_quality,
                        video_parameters=video_stream_quality,
                    )
                else:
                    try:
                        image = await youtube.thumbnail(videoid, True)
                    except Exception:
                        image = None
                    if image and config.PRIVATE_BOT_MODE:
                        stream = MediaStream(
                            image,
                            audio_path=link,
                            audio_parameters=audio_stream_quality,
                            video_parameters=video_stream_quality,
                        )
                    else:
                        stream = MediaStream(
                            link,
                            audio_parameters=audio_stream_quality,
                            video_flags=MediaStream.Flags.IGNORE,
                        )
                try:
                    await client.play(chat_id, stream, config=call_config)
                except Exception:
                    return await app.send_message(
                        original_chat_id,
                        text=_["call_7"],
                    )
                img = await gen_thumb(videoid)
                button = telegram_markup(_, chat_id)
                run = await app.send_photo(
                    original_chat_id,
                    photo=img,
                    caption=_["stream_1"].format(
                        title[:18],
                        f"https://t.me/{app.username}?start=info_{videoid}",
                        check[0]["dur"],
                        user,
                    ),
                    reply_markup=InlineKeyboardMarkup(button),
                )
                db[chat_id][0]["mystic"] = run
                db[chat_id][0]["markup"] = "tg"
            elif "vid_" in queued:
                mystic = await app.send_message(original_chat_id, _["call_8"])
                try:
                    file_path, direct = await youtube.download(
                        videoid,
                        mystic,
                        videoid=True,
                        video=True if str(streamtype) == "video" else False,
                    )
                except Exception:
                    return await mystic.edit_text(_["call_7"])

                if video:
                    stream = MediaStream(
                        file_path,
                        audio_parameters=audio_stream_quality,
                        video_parameters=video_stream_quality,
                    )
                else:
                    try:
                        image = await youtube.thumbnail(videoid, True)
                    except Exception:
                        image = None
                    if image and config.PRIVATE_BOT_MODE:
                        stream = MediaStream(
                            image,
                            audio_path=file_path,
                            audio_parameters=audio_stream_quality,
                            video_parameters=video_stream_quality,
                        )
                    else:
                        stream = MediaStream(
                            file_path,
                            audio_parameters=audio_stream_quality,
                            video_flags=MediaStream.Flags.IGNORE,
                        )
                try:
                    await client.play(chat_id, stream, config=call_config)
                except Exception:
                    return await app.send_message(
                        original_chat_id,
                        text=_["call_7"],
                    )
                img = await gen_thumb(videoid)
                button = stream_markup(_, videoid, chat_id)
                await mystic.delete()
                run = await app.send_photo(
                    original_chat_id,
                    photo=img,
                    caption=_["stream_1"].format(
                        title[:18],
                        f"https://t.me/{app.username}?start=info_{videoid}",
                        check[0]["dur"],
                        user,
                    ),
                    reply_markup=InlineKeyboardMarkup(button),
                )
                db[chat_id][0]["mystic"] = run
                db[chat_id][0]["markup"] = "stream"
            elif "index_" in queued:
                stream = (
                    MediaStream(
                        videoid,
                        audio_parameters=audio_stream_quality,
                        video_parameters=video_stream_quality,
                    )
                    if str(streamtype) == "video"
                    else MediaStream(
                        videoid,
                        audio_parameters=audio_stream_quality,
                        video_flags=MediaStream.Flags.IGNORE,
                    )
                )
                try:
                    await client.play(chat_id, stream, config=call_config)
                except Exception:
                    return await app.send_message(
                        original_chat_id,
                        text=_["call_7"],
                    )
                button = telegram_markup(_, chat_id)
                run = await app.send_photo(
                    original_chat_id,
                    photo=config.STREAM_IMG_URL,
                    caption=_["stream_2"].format(user),
                    reply_markup=InlineKeyboardMarkup(button),
                )
                db[chat_id][0]["mystic"] = run
                db[chat_id][0]["markup"] = "tg"
            else:
                url = check[0].get("url")
                if videoid == "telegram":
                    image = None
                elif videoid == "soundcloud":
                    image = None

                elif "saavn" in videoid:
                    url = check[0].get("url")
                    details = await saavn.info(url)
                    image = details["thumb"]
                else:
                    try:
                        image = await youtube.thumbnail(videoid, True)
                    except Exception:
                        image = None
                if video:
                    stream = MediaStream(
                        queued,
                        audio_parameters=audio_stream_quality,
                        video_parameters=video_stream_quality,
                    )
                else:
                    if image and config.PRIVATE_BOT_MODE:
                        stream = MediaStream(
                            image,
                            audio_path=queued,
                            audio_parameters=audio_stream_quality,
                            video_parameters=video_stream_quality,
                        )
                    else:
                        stream = MediaStream(
                            queued,
                            audio_parameters=audio_stream_quality,
                            video_flags=MediaStream.Flags.IGNORE,
                        )
                try:
                    await client.play(chat_id, stream, config=call_config)
                except Exception:
                    return await app.send_message(
                        original_chat_id,
                        text=_["call_7"],
                    )
                if videoid == "telegram":
                    button = telegram_markup(_, chat_id)
                    run = await app.send_photo(
                        original_chat_id,
                        photo=(
                            config.TELEGRAM_AUDIO_URL
                            if str(streamtype) == "audio"
                            else config.TELEGRAM_VIDEO_URL
                        ),
                        caption=_["stream_1"].format(
                            title, config.SUPPORT_GROUP, check[0]["dur"], user
                        ),
                        reply_markup=InlineKeyboardMarkup(button),
                    )
                    db[chat_id][0]["mystic"] = run
                    db[chat_id][0]["markup"] = "tg"
                elif videoid == "soundcloud":
                    button = telegram_markup(_, chat_id)
                    run = await app.send_photo(
                        original_chat_id,
                        photo=config.SOUNCLOUD_IMG_URL,
                        caption=_["stream_1"].format(
                            title, config.SUPPORT_GROUP, check[0]["dur"], user
                        ),
                        reply_markup=InlineKeyboardMarkup(button),
                    )
                    db[chat_id][0]["mystic"] = run
                    db[chat_id][0]["markup"] = "tg"
                elif "saavn" in videoid:
                    button = telegram_markup(_, chat_id)
                    run = await app.send_photo(
                        original_chat_id,
                        photo=image,
                        caption=_["stream_1"].format(title, url, check[0]["dur"], user),
                        reply_markup=InlineKeyboardMarkup(button),
                    )
                    db[chat_id][0]["mystic"] = run
                    db[chat_id][0]["markup"] = "tg"

                else:
                    img = await gen_thumb(videoid)
                    button = stream_markup(_, videoid, chat_id)
                    run = await app.send_photo(
                        original_chat_id,
                        photo=img,
                        caption=_["stream_1"].format(
                            title[:18],
                            f"https://t.me/{app.username}?start=info_{videoid}",
                            check[0]["dur"],
                            user,
                        ),
                        reply_markup=InlineKeyboardMarkup(button),
                    )
                    db[chat_id][0]["mystic"] = run
                    db[chat_id][0]["markup"] = "stream"

    async def ping(self):
        pings = []
        for call in self.calls:
            pings.append(call.ping)
        if pings:
            return str(round(sum(pings) / len(pings), 3))
        else:
            logger.error("No active clients for ping calculation.")
            return "No active clients"

    async def start(self):
        """Starts all PyTgCalls instances for the existing userbot clients."""
        logger.info("Starting PyTgCall Clients")
        await asyncio.gather(*[c.start() for c in self.calls])

    async def stop(self):
        t = []
        for x in await get_active_chats():
            t.append(self.leave_call(x))
        await asyncio.gather(*t, return_exceptions=True)

    async def decorators(self):
        for call in self.calls:

            @call.on_update(filters.chat_update(ChatUpdate.Status.LEFT_CALL))
            async def stream_services_handler(client, update: ChatUpdate):
                await self.stop_stream(update.chat_id)

            @call.on_update(filters.stream_end())
            async def stream_end_handler(client, update: StreamEnded):
                if not update.stream_type == StreamEnded.Type.AUDIO:
                    return
                await self.change_stream(client, update.chat_id)

    def __getattr__(self, name):
        if not self.calls:
            raise AttributeError(
                f"'{type(self).__name__}' object has no attribute '{name}'"
            )
        first_call = self.calls[0]
        if hasattr(first_call, name):
            return getattr(first_call, name)
        raise AttributeError(
            f"'{type(first_call).__name__}' object has no attribute '{name}'"
        )


Alina = Call()
