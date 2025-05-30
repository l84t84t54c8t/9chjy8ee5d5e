from pyrogram import filters

import config
from AlinaMusic import app
from AlinaMusic.misc import SUDOERS
from AlinaMusic.utils.database import add_off, add_on
from AlinaMusic.utils.decorators.language import language


@app.on_message(filters.command("playing") & SUDOERS)
@language
async def toggle_play(client, message, _):
    usage = "**بەکارهێنان: /playing enable | disable**"
    if len(message.command) != 2:
        return await message.reply_text(usage)

    state = message.text.split(None, 1)[1].strip().lower()

    if state == "enable":
        await add_on(config.PLAY)
        await message.reply_text("**✅ فەرمانی /play کرایەوە لەلایەن گەشەپێدەر.**")
    elif state == "disable":
        await add_off(config.PLAY)
        await message.reply_text("**🚫 فەرمانی /play داخرا لەلایەن گەشەپێدەر.**")
    else:
        await message.reply_text(usage)
