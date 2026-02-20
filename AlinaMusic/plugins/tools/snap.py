import re
import html
import uuid
from typing import Union, List, Optional, Set
import asyncio

from pyrogram import Client, filters
from pyrogram.types import (
    InputMediaAnimation,
    InputMediaAudio,
    InputMediaPhoto,
    InputMediaVideo,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from AlinaMusic import app
from AlinaMusic.utils._apisnap import ApiData, SnapResponse
from AlinaMusic.utils._downloadersnap import Download
from AlinaMusic.utils._errors import Error

from AlinaMusic.logging import LOGGER



async def has_audio_stream(url: str) -> bool:
    cmd = [
        'ffprobe',
        '-v', 'error',
        '-select_streams', 'a',
        '-show_entries', 'stream=index',
        '-of', 'csv=p=0',
        '-user_agent', 'Mozilla/5.0',
        url
    ]

    try:
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

        stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=10)

        return bool(stdout.strip())
    except Exception as e:
        print(f"Error checking audio stream: {e}")
        return False
      

def batch_chunks(items: List[str], size: int = 10) -> List[List[str]]:
    return [items[i:i + size] for i in range(0, len(items), size)]



def command_filter(commands: Union[str, List[str]], prefixes: str = "/!") -> filters.Filter:
    """
    Custom command filter that supports bot mentions.
    """
    commands_set: Set[str] = {cmd.lower() for cmd in ([commands] if isinstance(commands, str) else commands)}
    prefix_pattern = f"[{re.escape(prefixes)}]"

    async def func(flt, client: Client, message: Message) -> bool:
        text = message.text or message.caption
        if not text:
            return False

        # Match pattern like /start@botname
        match = re.match(rf"^{prefix_pattern}(\w+)(?:@(\w+))?", text.strip(), re.IGNORECASE)
        if not match:
            return False

        cmd, mentioned_bot = match.groups()
        if cmd.lower() not in flt.commands_set:
            return False

        if mentioned_bot:
            bot_username = app.username
            return bot_username and mentioned_bot.lower() == bot_username.lower()

        return True

    # Attach commands_set to the filter function
    func.commands_set = commands_set
    return filters.create(func, commands_set=commands_set)


def regex_filter(pattern: str, flags: int = 0) -> filters.Filter:
    compiled = re.compile(pattern, flags)

    async def func(_, __, message: Message) -> bool:
        text = (message.text or message.caption)
        return bool(compiled.search(text)) if text else False

    return filters.create(func)


def save_snap_filter() -> filters.Filter:
    command_pattern = re.compile(r"^[!/]\w+(?:@\w+)?", re.IGNORECASE)

    async def func(_, __, message: Message) -> bool:
        text = (message.text or message.caption)
        if not text:
            return False
        if command_pattern.match(text.strip()):
            return False
        return ApiData(text).is_save_snap_url()

    return filters.create(func)


def sp_tube_filter() -> filters.Filter:
    command_pattern = re.compile(r"^[!/]\w+(?:@\w+)?", re.IGNORECASE)

    async def func(_, client: Client, message: Message) -> bool:
        text = (message.text or message.caption)
        if not text or command_pattern.match(text.strip()):
            return False

        # Skip if message is via bot (forwarded from inline)
        if message.via_bot and message.via_bot.id == client.me.id:
            return False

        chat_id = message.chat.id

        if ApiData(text).is_valid():
            return True

        # If it's a plain URL, allow only in private chats (chat_id > 0)
        return False if re.match(r"^https?://", text) else chat_id > 0

    return filters.create(func)


async def _handle_media_upload(
    client: Client,
    message: Message,
    media_url: str,
    media_type: str,
    reply_message: Message,
    caption: Optional[str] = None,
) -> Optional[str]:  # Return error message or None
    try:
        if media_type == "photo":
            await message.reply_photo(media_url, caption=caption)
        elif media_type == "video":
            await message.reply_video(media_url, caption=caption)
        elif media_type == "animation":
            await message.reply_animation(media_url, caption=caption)
        elif media_type == "audio":
            await message.reply_audio(media_url, caption=caption)
        else:
            return "جۆری میدیا پشتگیری نەکراوە"
        return None
    except Exception as e:
        if "WEBPAGE_CURL_FAILED" in str(e):
            # Fallback to local download
            file_ext = ".mp4" if media_type in {"video", "animation"} else ".jpg"
            file_name = f"{uuid.uuid4()}{file_ext}"

            local_file = await Download(None).download_file(media_url, file_name)
            if isinstance(local_file, Error):  # Assuming you kept the Error class
                LOGGER(__name__).warning(f"❌ Media download failed: {local_file.message}")
                return local_file.message

            try:
                if media_type == "photo":
                    await message.reply_photo(local_file, caption=caption)
                elif media_type == "video":
                    await message.reply_video(local_file, caption=caption)
                elif media_type == "animation":
                    await message.reply_animation(local_file, caption=caption)
                elif media_type == "audio":
                    await message.reply_audio(local_file, caption=caption)
                return None
            except Exception as ex:
                LOGGER.warning(f"❌ Local upload failed: {ex}")
                return str(ex)
        else:
            LOGGER(__name__).warning(f"❌ Media upload failed: {e}")
            return str(e)


async def _send_media_album(
    client: Client,
    message: Message,
    media_urls: List[str],
    media_type: str,
    caption: Optional[str] = None,
) -> Optional[str]:
    try:
        media_list = []
        for url in media_urls:
            if media_type == "photo":
                media_list.append(message.photo(url))
            elif media_type == "video":
                media_list.append(message.video(url))
            elif media_type == "animation":
                media_list.append(message.animation(url))
            elif media_type == "audio":
                media_list.append(message.audio(url))
            else:
                return "جۆری میدیا پشتگیری نەکراوە"

        # Only first item gets caption
        if media_list:
            if caption:
                if hasattr(media_list[0], 'caption'):
                    media_list[0].caption = caption
                else:
                    # For InputMedia, use InputMediaPhoto/Video
                    from pyrogram.types import InputMediaPhoto, InputMediaVideo
                    new_list = []
                    for i, url in enumerate(media_urls):
                        if media_type == "photo":
                            new_list.append(InputMediaPhoto(url, caption=caption if i == 0 else None))
                        elif media_type == "video":
                            new_list.append(InputMediaVideo(url, caption=caption if i == 0 else None))
                        elif media_type == "animation":
                            new_list.append(InputMediaVideo(url, caption=caption if i == 0 else None))  # Animation = video
                    media_list = new_list

        await message.reply_media_group(media_list)
        return None
    except Exception as e:
        LOGGER(__name__).warning(f"❌ Media album upload failed: {e} (type: {media_type})")
        return str(e)


async def process_insta_query(client: Client, message: Message, query: str) -> None:
    reply = await message.reply("<b>⏳ دادەبەزێت کەمێک چاوەڕێ بکە...</b>")
    api = ApiData(query)
    api_data: Union[SnapResponse, Error, None] = await api.get_snap()

    if isinstance(api_data, Error) or not api_data:
        await reply.edit_text(f"❌ هەڵە: {api_data.message if api_data else 'هیچ ئەنجامێک نەدۆزرایەوە'}")
        return

    raw_caption = api_data.title or "#FA"
    if len(raw_caption) >= 1000:
        raw_caption = raw_caption[:1000] + "..."

    caption = html.escape(raw_caption)

    # --- Images ---
    if api_data.images:
        if len(api_data.images) == 1:
            error = await _handle_media_upload(client, message, api_data.images[0], "photo", reply, caption)
            if error:
                await reply.edit_text(f"❌ ناردنی وێنە سەرکەوتوو نەبوو: {error}")
                return
        else:
            for batch in batch_chunks(api_data.images, 10):
                error = await _send_media_album(client, message, batch, "photo", caption)
                if error:
                    await reply.edit_text(f"❌ ناردنی ئەلبومی وێنە سەرکەوتوو نەبوو: {error}")
                    return

    # --- Audios ---
    if api_data.audios:
        audio_urls = [a.url for a in api_data.audios if a.url]
        for batch in batch_chunks(audio_urls, 10):
            if len(batch) == 1:
                error = await _handle_media_upload(client, message, batch[0], "audio", reply, caption)
            else:
                error = await _send_media_album(client, message, batch, "audio", caption)
            if error:
                LOGGER(__name__).warning(f"❌ Failed to send audio(s): {error}")

    # --- Videos ---
    if api_data.videos:
        video_urls = [v.url for v in api_data.videos if v.url]
        if not video_urls:
            await reply.delete()
            return

        if len(video_urls) == 1:
            error = await _handle_media_upload(client, message, video_urls[0], "video", reply, caption)
            if error:
                await reply.edit_text(f"❌ ناردنی ڤیدیۆ سەرکەوتوو نەبوو: {error}")
            else:
                await reply.delete()
            return

        # Check for audio
        results = await asyncio.gather(*(has_audio_stream(url) for url in video_urls), return_exceptions=True)
        videos_with_audio, videos_without_audio = [], []
        for url, result in zip(video_urls, results):
            if isinstance(result, Exception):
                LOGGER(__name__).warning(f"❌ Failed to check audio for {url}: {result}")
                continue
            (videos_with_audio if result else videos_without_audio).append(url)

        if not videos_with_audio and not videos_without_audio:
            await reply.edit_text("❌ هیچ ڤیدیۆیەک نەدۆزرایەوە.")
            return

        # Send videos with audio
        if videos_with_audio:
            if len(videos_with_audio) == 1:
                error = await _handle_media_upload(client, message, videos_with_audio[0], "video", reply, caption)
            else:
                for batch in batch_chunks(videos_with_audio, 10):
                    error = await _send_media_album(client, message, batch, "video", caption)
                    if error:
                        await reply.edit_text(f"❌ ناردنی ڤیدیۆ سەرکەوتوو نەبوو: {error}")
                        return
                    await asyncio.sleep(1)

        # Send videos without audio as animations
        if videos_without_audio:
            for i, url in enumerate(videos_without_audio):
                current_caption = caption if i == 0 else None
                error = await _handle_media_upload(client, message, url, "animation", reply, current_caption)
                if error:
                    LOGGER(__name__).warning(f"❌ Failed to send animation: {error}")

    await reply.delete()



@app.on_message(command_filter("insta") & filters.text & filters.private)
async def insta_cmd(client: Client, message: Message):
    parts = (message.text or "").split(" ", 1)
    if len(parts) < 2 or not parts[1].strip():
        await message.reply_text("تکایە دەستەواژەیەکی گەڕانی دروست بنووسە.")
        return

    api = ApiData(parts[1].strip())
    valid_url = api.extract_save_snap_url()
    if not valid_url:
        await message.reply_text("تکایە دەستەواژەیەکی گەڕانی دروست بنووسە.")
        return

    await process_insta_query(client, message, valid_url)


@app.on_message(save_snap_filter() & filters.text & filters.private)
async def insta_autodetect(client: Client, message: Message):
  
    api = ApiData((message.text or "").strip())
    valid_url = api.extract_save_snap_url()
    if not valid_url:
        return
    await process_insta_query(client, message, valid_url)
