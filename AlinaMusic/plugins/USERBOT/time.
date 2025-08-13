import asyncio
from datetime import datetime

import pytz
from pyrogram import filters
from pyrogram.types import Message
from AlinaMusic import userbot
# Timezone and spacing
TIMEZONE = "Asia/Baghdad"
SPACER = "  "  # EN SPACE


# Bold time generator
def make_bold_time():
    now = datetime.now(pytz.timezone(TIMEZONE))
    return "".join(
        {
            "0": "𝟬",
            "1": "𝟭",
            "2": "𝟮",
            "3": "𝟯",
            "4": "𝟰",
            "5": "𝟱",
            "6": "𝟲",
            "7": "𝟳",
            "8": "𝟴",
            "9": "𝟵",
            ":": ":",
        }.get(c, c)
        for c in now.strftime("%I:%M")
    )


# Control variable
running_clock = False


# Start clock updater
@userbot.on_message(filters.me & filters.command("timeupdate", prefixes="."))
async def start_clock_updater(client, message: Message):
    global running_clock
    if running_clock:
        await message.reply("⏳ Already running.")
        return

    running_clock = True
    me = await client.get_me()
    arabic_name = me.first_name
    last_time = ""

    await message.reply("✅ Started name clock updater!")

    while running_clock:
        now = datetime.now(pytz.timezone(TIMEZONE))
        current_time = now.strftime("%I:%M")
        seconds_left = 60 - now.second - (now.microsecond / 1e6)

        if current_time != last_time:
            try:
                await client.update_profile(
                    first_name=f"{arabic_name}{SPACER}", last_name=make_bold_time()
                )
                print(f"{arabic_name}{SPACER} {make_bold_time()} updated.")
                last_time = current_time
            except Exception as e:
                print(f"Update error: {e}")
                await asyncio.sleep(5)

        await asyncio.sleep(max(0.5, seconds_left))


# Stop clock updater
@userbot.on_message(filters.me & filters.command("stopupdate", prefixes="."))
async def stop_clock_updater(client, message: Message):
    global running_clock
    running_clock = False
    await message.reply("🛑 Stopped name clock updater.")
