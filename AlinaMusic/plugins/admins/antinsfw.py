import asyncio
import os
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from pyrogram import enums, filters
from pyrogram.errors import (
    ChatAdminRequired,
    MessageNotModified,
    QueryIdInvalid,
    RPCError,
)
from pyrogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from AlinaMusic import app
from AlinaMusic.logging import LOGGER
from AlinaMusic.misc import SUDOERS
from AlinaMusic.utils.database import get_lang
from AlinaMusic.utils.database.antinsfwdb import (
    get_cached_detection,
    is_antinsfw_on,
    save_detection_cache,
    set_antinsfw_state,
)
from AlinaMusic.utils.decorators.admin_check import admin_required
from AlinaMusic.utils.decorators.language import language, languageCB
from AlinaMusic.utils.inline import close_markup
from AlinaMusic.utils.nsfw_detection import detect_nsfw_file
from config import (
    BANNED_USERS,
    NSFW_DOWNLOAD_TIMEOUT,
    NSFW_INFERENCE_CONCURRENCY,
    NSFW_MAX_IMAGE_SIZE_MB,
    NSFW_MAX_VIDEO_SIZE_MB,
    NSFW_PROCESSING_TIMEOUT,
)
from strings import command, get_string


logger = LOGGER(__name__)

TEMP_DIR = Path("downloads") / "antinsfw"
MAX_IMAGE_BYTES = NSFW_MAX_IMAGE_SIZE_MB * 1024 * 1024
MAX_VIDEO_BYTES = NSFW_MAX_VIDEO_SIZE_MB * 1024 * 1024
_detection_gate = asyncio.Semaphore(max(1, NSFW_INFERENCE_CONCURRENCY))

ENABLE_ACTIONS = {"on", "enable", "enabled", "yes"}
DISABLE_ACTIONS = {"off", "disable", "disabled", "no"}


@dataclass(frozen=True)
class MediaInfo:
    kind: str
    file_id: str
    file_unique_id: str
    file_size: int
    suffix: str

    @property
    def size_limit(self) -> int:
        return MAX_VIDEO_BYTES if self.kind == "video" else MAX_IMAGE_BYTES


def _status_label(strings, enabled: bool) -> str:
    return strings["ST_B_18"] if enabled else strings["ST_B_19"]


def _panel_text(strings, enabled: bool) -> str:
    return strings["antinsfw_1"].format(_status_label(strings, enabled))


def _panel_markup(strings, chat_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    text=strings["antinsfw_9"],
                    callback_data=f"antinsfw on {chat_id}",
                ),
                InlineKeyboardButton(
                    text=strings["antinsfw_10"],
                    callback_data=f"antinsfw off {chat_id}",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=strings["CLOSE_BUTTON"],
                    callback_data="close",
                ),
            ],
        ]
    )


@app.on_message(
    command("ANTINSFW_COMMAND") & filters.group & ~BANNED_USERS,
    group=413,
)
@language
@admin_required("can_delete_messages")
async def antinsfw_cmd(client, message: Message, strings):
    chat_id = message.chat.id
    args = message.command[1:]

    if not args:
        enabled = await is_antinsfw_on(chat_id)
        return await message.reply_text(
            _panel_text(strings, enabled),
            reply_markup=_panel_markup(strings, chat_id),
        )

    action = args[0].lower()
    if action == "status":
        enabled = await is_antinsfw_on(chat_id)
        return await message.reply_text(
            _panel_text(strings, enabled),
            reply_markup=_panel_markup(strings, chat_id),
        )

    if action in ENABLE_ACTIONS:
        if not await _bot_can_delete(client, chat_id):
            return await message.reply_text(
                strings["antinsfw_4"],
                reply_markup=close_markup(strings),
            )
        await set_antinsfw_state(chat_id, "on")
        return await message.reply_text(
            strings["antinsfw_2"].format(message.from_user.mention),
            reply_markup=_panel_markup(strings, chat_id),
        )

    if action in DISABLE_ACTIONS:
        await set_antinsfw_state(chat_id, "off")
        return await message.reply_text(
            strings["antinsfw_3"].format(message.from_user.mention),
            reply_markup=_panel_markup(strings, chat_id),
        )

    return await message.reply_text(
        strings["antinsfw_5"],
        reply_markup=close_markup(strings),
    )


@app.on_callback_query(filters.regex(r"^antinsfw (on|off) (-?\d+)$") & ~BANNED_USERS)
@languageCB
async def antinsfw_cb(client, query, strings):
    action = query.matches[0].group(1)
    chat_id = int(query.matches[0].group(2))

    if not await _is_admin(client, query.message.chat.id, query.from_user.id):
        return await query.answer(strings["antinsfw_6"], show_alert=True)

    if action == "on" and not await _bot_can_delete(client, chat_id):
        return await query.answer(strings["antinsfw_4"], show_alert=True)

    await set_antinsfw_state(chat_id, "on" if action == "on" else "off")
    enabled = action == "on"

    try:
        await query.answer(_status_label(strings, enabled))
    except QueryIdInvalid:
        pass

    try:
        return await query.edit_message_text(
            _panel_text(strings, enabled),
            reply_markup=_panel_markup(strings, chat_id),
        )
    except (MessageNotModified, QueryIdInvalid):
        return
    except Exception:
        return


@app.on_message(
    filters.group
    & ~BANNED_USERS
    & (
        filters.photo
        | filters.sticker
        | filters.animation
        | filters.video
        | filters.document
    ),
    group=8,
)
async def scan_nsfw_media(client, message: Message):
    if not await is_antinsfw_on(message.chat.id):
        return

    if _is_exempt(message):
        return

    info = _extract_media_info(message)
    if not info:
        return

    cached = await get_cached_detection(info.file_unique_id)
    if cached:
        if cached.get("status") == "nsfw":
            await _delete_and_warn(client, message)
        return

    if info.file_size and info.file_size > info.size_limit:
        return

    downloaded_path = None
    try:
        TEMP_DIR.mkdir(parents=True, exist_ok=True)
        target = TEMP_DIR / f"{message.chat.id}_{message.id}_{uuid4().hex}{info.suffix}"
        downloaded_path = await asyncio.wait_for(
            message.download(file_name=str(target)),
            timeout=NSFW_DOWNLOAD_TIMEOUT,
        )
        if not downloaded_path:
            return

        path = Path(downloaded_path)
        async with _detection_gate:
            result = await asyncio.wait_for(
                detect_nsfw_file(path, info.kind),
                timeout=NSFW_PROCESSING_TIMEOUT,
            )

        await save_detection_cache(
            info.file_unique_id,
            info.kind,
            result.status,
            result.confidence,
            result.label,
        )

        if result.is_nsfw:
            await _delete_and_warn(client, message)
    except asyncio.TimeoutError:
        logger.warning(
            "Anti-NSFW scan timed out for chat=%s message=%s",
            message.chat.id,
            message.id,
        )
    except Exception as exc:
        logger.warning(
            "Anti-NSFW scan failed for chat=%s message=%s: %s",
            message.chat.id,
            message.id,
            exc,
        )
    finally:
        if downloaded_path and os.path.exists(downloaded_path):
            try:
                os.remove(downloaded_path)
            except OSError:
                pass


def _extract_media_info(message: Message) -> MediaInfo | None:
    if message.photo:
        return MediaInfo(
            "image",
            message.photo.file_id,
            message.photo.file_unique_id,
            message.photo.file_size or 0,
            ".jpg",
        )

    if message.sticker:
        sticker = message.sticker
        if getattr(sticker, "is_animated", False):
            return None
        if (
            getattr(sticker, "is_video", False)
            or getattr(sticker, "mime_type", "") == "video/webm"
        ):
            return MediaInfo(
                "video",
                sticker.file_id,
                sticker.file_unique_id,
                sticker.file_size or 0,
                ".webm",
            )
        return MediaInfo(
            "image",
            sticker.file_id,
            sticker.file_unique_id,
            sticker.file_size or 0,
            ".webp",
        )

    if message.animation:
        animation = message.animation
        suffix = _suffix_from_name(getattr(animation, "file_name", ""), ".mp4")
        return MediaInfo(
            "video",
            animation.file_id,
            animation.file_unique_id,
            animation.file_size or 0,
            suffix,
        )

    if message.video:
        video = message.video
        suffix = _suffix_from_name(getattr(video, "file_name", ""), ".mp4")
        return MediaInfo(
            "video", video.file_id, video.file_unique_id, video.file_size or 0, suffix
        )

    if message.document:
        document = message.document
        mime_type = (document.mime_type or "").lower()
        suffix = _suffix_from_name(document.file_name or "", ".bin")
        if mime_type == "image/gif" or suffix == ".gif":
            return MediaInfo(
                "gif",
                document.file_id,
                document.file_unique_id,
                document.file_size or 0,
                ".gif",
            )
        if mime_type.startswith("image/"):
            return MediaInfo(
                "image",
                document.file_id,
                document.file_unique_id,
                document.file_size or 0,
                suffix,
            )
        if mime_type.startswith("video/"):
            return MediaInfo(
                "video",
                document.file_id,
                document.file_unique_id,
                document.file_size or 0,
                suffix,
            )

    return None


def _suffix_from_name(file_name: str, default: str) -> str:
    suffix = Path(file_name or "").suffix.lower()
    if suffix and 2 <= len(suffix) <= 8:
        return suffix
    return default


def _is_exempt(message: Message) -> bool:
    user = message.from_user
    return bool(user and user.id in SUDOERS)


async def _delete_and_warn(client, message: Message) -> None:
    if _is_exempt(message):
        return

    mention = _sender_mention(message)
    deleted = True
    try:
        await message.delete()
    except (ChatAdminRequired, RPCError):
        deleted = False

    strings = await _chat_strings(message.chat.id)
    key = "antinsfw_7" if deleted else "antinsfw_8"
    try:
        await client.send_message(message.chat.id, strings[key].format(mention))
    except RPCError:
        pass


def _sender_mention(message: Message) -> str:
    if message.from_user:
        return message.from_user.mention
    if message.sender_chat:
        return message.sender_chat.title
    return "User"


async def _chat_strings(chat_id: int):
    try:
        return get_string(await get_lang(chat_id))
    except Exception:
        return get_string("en")


async def _bot_can_delete(client, chat_id: int) -> bool:
    try:
        me = await client.get_me()
        member = await client.get_chat_member(chat_id, me.id)
    except RPCError:
        return False
    if member.status == enums.ChatMemberStatus.OWNER:
        return True
    privileges = getattr(member, "privileges", None)
    return bool(
        member.status == enums.ChatMemberStatus.ADMINISTRATOR
        and privileges
        and privileges.can_delete_messages
    )


async def _is_admin(client, chat_id: int, user_id: int) -> bool:
    if user_id in SUDOERS:
        return True
    try:
        member = await client.get_chat_member(chat_id, user_id)
    except RPCError:
        return False
    return member.status in (
        enums.ChatMemberStatus.OWNER,
        enums.ChatMemberStatus.ADMINISTRATOR,
    )


__MODULE__ = "Anti-NSFW"

__HELP__ = """
❍ /antinsfw - Anti-NSFW settings panel (enable / disable with buttons)
❍ /antinsfw on - Auto-delete NSFW media
❍ /antinsfw off - Stop auto-deleting NSFW media
❍ /antinsfw status - Current status

❍ /antinsfw - پەنەلی ڕێکخستنی دژە نەشیاو (بە دوگمە چالاک / ناچالاک بکە)
❍ /antinsfw on - خۆکارانە سڕینەوەی میدیای نەشیاو
❍ /antinsfw off - ناچالاککردنی سڕینەوەی خۆکارانەی میدیای نەشیاو
"""
