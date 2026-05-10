from pyrogram import filters

import config
from AlinaMusic import app
from AlinaMusic.misc import SUDOERS
from AlinaMusic.utils.database import add_off, add_on, get_off_reason
from AlinaMusic.utils.decorators.language import language


@app.on_message(filters.command("playing") & SUDOERS)
@language
async def toggle_play(client, message, _):
    usage = (
        "**بەکارهێنان:**\n"
        "`/playing enable` — چالاککردنی فەرمانی play\n"
        "`/playing disable` — داخستنی فەرمانی play\n"
        "`/playing disable <هۆکار>` — داخستنی فەرمانی play بە هۆکار\n"
        "`/playing reason` — بینینی هۆکاری داخستن"
    )
    if len(message.command) < 2:
        return await message.reply_text(usage)

    state = message.command[1].strip().lower()

    if state == "enable":
        await add_on(config.PLAY)
        await message.reply_text("**✅ فەرمانی /play کرایەوە لەلایەن گەشەپێدەر.**")

    elif state == "disable":
        reason = None
        if len(message.command) > 2:
            reason = message.text.split(None, 2)[2].strip()

        await add_off(config.PLAY, reason=reason)

        if reason:
            await message.reply_text(
                f"**🚫 فەرمانی /play داخرا لەلایەن گەشەپێدەر.**\n\n"
                f"**📝 هۆکار:** {reason}"
            )
        else:
            await message.reply_text(
                "**🚫 فەرمانی /play داخرا لەلایەن گەشەپێدەر.**"
            )

    elif state == "reason":
        reason = await get_off_reason(config.PLAY)
        if reason:
            await message.reply_text(f"**📝 هۆکاری داخستنی play:**\n\n{reason}")
        else:
            await message.reply_text(
                "**هیچ هۆکارێک دیاری نەکراوە یان فەرمانی play چالاکە.**"
            )

    else:
        await message.reply_text(usage)
