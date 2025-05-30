#
# Copyright (C) 2024 by TheTeamVivek@Github, < https://github.com/TheTeamVivek >
#
# This file is part of < https://github.com/TheTeamVivek/YukkiMusic > project,
# and is released under the MIT License.
# Please see < https://github.com/TheTeamVivek/YukkiMusic/blob/master/LICENSE >
#
# All rights reserved.

from AlinaMusic import app
from AlinaMusic.utils.database import get_lang, is_on_off
from config import LOG, LOG_GROUP_ID
from strings import get_string


async def play_logs(message, streamtype):
    if await is_on_off(LOG):
        try:
            language = await get_lang(message.chat.id)
            _ = get_string(language)
        except Exception:
            _ = get_string("en")

        chatusername = (
            f"@{message.chat.username}" if message.chat.username else "گرووپی تایبەت"
        )

        user_id = message.from_user.id if message.from_user else "نەناسراو"
        user_mention = message.from_user.mention if message.from_user else "نەناسراو"
        user_username = (
            f"@{message.from_user.username}"
            if message.from_user and message.from_user.username
            else "نەناسراو"
        )
        if message.reply_to_message:
            query = "Replied Message"
        else:
            query = message.text.split(None, 1)[1]

        logger_text = _["logger_text"].format(
            bot_mention=app.mention,
            chat_id=message.chat.id,
            title=message.chat.title,
            chatusername=chatusername,
            sender_id=user_id,
            user_mention=user_mention,
            username=user_username,
            query=query,
            streamtype=streamtype,
        )
        if message.chat.id != LOG_GROUP_ID:
            try:
                await app.send_message(
                    chat_id=LOG_GROUP_ID,
                    text=logger_text,
                    disable_web_page_preview=True,
                )
            except Exception as e:
                print(e)
        return
