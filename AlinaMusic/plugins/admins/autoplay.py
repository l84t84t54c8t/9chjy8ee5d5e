from pyrogram import filters
from pyrogram.errors import MessageNotModified, QueryIdInvalid
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

from AlinaMusic import app
from AlinaMusic.utils.database import get_autoplay, get_cmode, set_autoplay
from AlinaMusic.utils.decorators.admins import AdminActual, ActualAdminCB
from AlinaMusic.utils.inline import close_markup
from config import BANNED_USERS, START_IMG_URL


def _autoplay_status(strings, enabled: bool) -> str:
    return strings["ST_B_18"] if enabled else strings["ST_B_19"]


def _autoplay_text(strings, enabled: bool) -> str:
    return strings["admin_52"].format(_autoplay_status(strings, enabled))


def _autoplay_markup(strings, enabled: bool, chat_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    text=_autoplay_status(strings, enabled),
                    callback_data=f"autoplay {chat_id}",
                )
            ]
        ]
    )


@app.on_message(
    filters.command(["autoplay", "cautoplay"]) & filters.group & ~BANNED_USERS
)
@AdminActual
async def autoplay_control(_, message: Message, strings):
    usage = strings["admin_49"]
    command = message.command[0].lower()

    if command.startswith("c"):
        chat_id = await get_cmode(message.chat.id)
        if chat_id is None:
            return await message.reply_text(strings["setting_7"])
        try:
            await app.get_chat(chat_id)
        except Exception:
            return await message.reply_text(strings["cplay_4"])
    else:
        chat_id = message.chat.id

    if len(message.command) == 1:
        enabled = await get_autoplay(chat_id)
        text = _autoplay_text(strings, enabled)
        markup = _autoplay_markup(strings, enabled, chat_id)
        if START_IMG_URL:
            return await message.reply_photo(
                photo=START_IMG_URL,
                caption=text,
                reply_markup=markup,
            )
        return await message.reply_text(text, reply_markup=markup)

    state = message.text.split(None, 1)[1].strip().lower()
    if state in {"on", "enable", "enabled", "yes"}:
        await set_autoplay(chat_id, True)
        return await message.reply_text(
            strings["admin_50"].format(message.from_user.mention),
            reply_markup=_autoplay_markup(strings, True, chat_id),
        )

    if state in {"off", "disable", "disabled", "no"}:
        await set_autoplay(chat_id, False)
        return await message.reply_text(
            strings["admin_51"].format(message.from_user.mention),
            reply_markup=_autoplay_markup(strings, False, chat_id),
        )

    return await message.reply_text(usage, reply_markup=close_markup(strings))


@app.on_callback_query(filters.regex(r"^autoplay (-?\d+)$") & ~BANNED_USERS)
@ActualAdminCB
async def autoplay_toggle(_, query, strings):
    chat_id = int(query.matches[0].group(1))
    enabled = not await get_autoplay(chat_id)
    await set_autoplay(chat_id, enabled)

    try:
        await query.answer(_autoplay_status(strings, enabled))
    except QueryIdInvalid:
        pass

    text = _autoplay_text(strings, enabled)
    markup = _autoplay_markup(strings, enabled, chat_id)
    try:
        if query.message.photo:
            return await query.message.edit_caption(
                caption=text,
                reply_markup=markup,
            )
        return await query.message.edit_text(text, reply_markup=markup)
    except (MessageNotModified, QueryIdInvalid):
        return
    except Exception:
        return
