import asyncio
import html
import uuid
from typing import Union, List, Optional

from pyrogram import Client, filters
from pyrogram.types import Message, InputMediaPhoto, InputMediaVideo, InputMediaAnimation, InputMediaAudio
from pyrogram.errors import RPCError
from pyrogram.handlers import StopPropagation

from AlinaMusic import app
from AlinaMusic.utils._apisnap import ApiData, SnapResponse
from AlinaMusic.utils._downloadersnap import Download
from AlinaMusic.utils._errors import Error

from AlinaMusic.logging import LOGGER


from AlinaMusic.utils._apisnap ApiData
from AlinaMusic.utils._downloadersnap import Download
from AlinaMusic.utils._dataclass import SnapResponse
from AlinaMusic.utils._errors import Error
from AlinaMusic.utils._filter import Filter


# ---------------------------------------------------------------------------
# Utility: audio stream detection via ffprobe
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def batch_chunks(items: List[str], size: int = 10) -> List[List[str]]:
    return [items[i:i + size] for i in range(0, len(items), size)]


async def _handle_media_upload(
    client: Client,
    message: Message,
    media_url: str,
    media_type: str,
    reply_message: Message,
    text: Optional[str] = None,
) -> Optional[Error]:
    """
    Send a single media item. Falls back to local download if Telegram
    cannot curl the remote URL.
    """
    send_map = {
        "photo": message.reply_photo,
        "video": message.reply_video,
        "animation": message.reply_animation,
        "audio": message.reply_audio,
    }
    send_func = send_map.get(media_type)
    if not send_func:
        return Error(message="جۆری میدیا پشتگیری نەکراوە")

    try:
        result = await send_func(media_url, caption=text)
        return None
    except RPCError as e:
        # Telegram couldn't fetch the URL — download locally and retry
        if "WEBPAGE_CURL_FAILED" not in str(e) and "FILE_REFERENCE_EXPIRED" not in str(e):
            LOGGER(__name__).warning(f"❌ Media upload failed: {e}")
            return Error(message=str(e))

    file_ext = ".mp4" if media_type in {"video", "animation"} else ".jpg"
    file_name = f"{uuid.uuid4()}{file_ext}"

    local_file = await Download(None).download_file(media_url, file_name)
    if isinstance(local_file, Error):
        LOGGER(__name__).warning(f"❌ Media download failed: {local_file.message}")
        return local_file

    try:
        await send_func(local_file, caption=text)
        return None
    except RPCError as e:
        LOGGER(__name__).warning(f"❌ Media upload (local) failed: {e}")
        return Error(message=str(e))


async def _send_media_album(
    client: Client,
    message: Message,
    media_urls: List[str],
    media_type: str,
    caption: str = None,
) -> Optional[Error]:
    """
    Send a media group (album). Pyrogram accepts InputMedia* objects.
    Caption is attached only to the first item.
    """
    _type_map = {
        "photo": InputMediaPhoto,
        "video": InputMediaVideo,
        "animation": InputMediaAnimation,
        "audio": InputMediaAudio,
    }
    media_cls = _type_map.get(media_type)
    if not media_cls:
        return Error(message="جۆری میدیا پشتگیری نەکراوە")

    media_group = [
        media_cls(url, caption=caption if idx == 0 else None, parse_mode="HTML")
        for idx, url in enumerate(media_urls)
    ]

    try:
        await client.send_media_group(
            chat_id=message.chat.id,
            media=media_group,
            reply_to_message_id=message.id,
        )
        return None
    except RPCError as e:
        LOGGER(__name__).warning(
            f"❌ Media album upload failed: {e}\ntype: {media_type}"
        )
        return Error(message=str(e))


# ---------------------------------------------------------------------------
# Core processing logic
# ---------------------------------------------------------------------------

async def process_insta_query(client: Client, message: Message, query: str) -> None:
    reply = await message.reply_text("<b>⏳ دادەبەزێت کەمێک چاوەڕێ بکە...</b>")
    api = ApiData(query)
    api_data: Union[SnapResponse, Error, None] = await api.get_snap()

    if isinstance(api_data, Error) or not api_data:
        await reply.edit_text(
            f"❌ هەڵە: {api_data.message if api_data else 'هیچ ئەنجامێک نەدۆزرایەوە'}"
        )
        return

    raw_caption = api_data.title or "#FA"
    if len(raw_caption) >= 1000:
        raw_caption = raw_caption[:1000] + "..."
    caption = html.escape(raw_caption)

    # --- Handle Images ---
    if api_data.images:
        for batch in batch_chunks(api_data.images, 10):
            error = await (
                _handle_media_upload(client, message, api_data.images[0], "photo", reply, caption)
                if len(api_data.images) == 1
                else _send_media_album(client, message, batch, "photo", caption)
            )
            if error:
                await reply.edit_text(f"❌ ناردنی ئەلبومی وێنە سەرکەوتوو نەبوو: {error.message}")
                return

    # --- Handle Audio ---
    if api_data.audios:
        audio_urls = [a.url for a in api_data.audios if a.url]
        for batch in batch_chunks(audio_urls, 10):
            if error := await (
                _handle_media_upload(client, message, batch[0], "audio", reply, caption)
                if len(batch) == 1
                else _send_media_album(client, message, batch, "audio", caption)
            ):
                LOGGER(__name__).warning(f"❌ Failed to send audio(s): {error.message}")

    # --- Handle Videos ---
    if api_data.videos:
        video_urls = [v.url for v in api_data.videos if v.url]
        if not video_urls:
            await reply.delete()
            return

        if len(video_urls) == 1:
            if error := await _handle_media_upload(
                client, message, video_urls[0], "video", reply, caption
            ):
                await reply.edit_text(f"❌ ناردنی ڤیدیۆ سەرکەوتوو نەبوو: {error.message}")
            else:
                await reply.delete()
            return

        results = await asyncio.gather(
            *(has_audio_stream(url) for url in video_urls),
            return_exceptions=True
        )
        videos_with_audio, videos_without_audio = [], []
        for url, result in zip(video_urls, results):
            if isinstance(result, Exception):
                LOGGER(__name__).warning(f"❌ Failed to check audio for {url}: {result}")
                continue
            (videos_with_audio if result else videos_without_audio).append(url)

        if not videos_with_audio and not videos_without_audio:
            await reply.edit_text("❌ هیچ ڤیدیۆیەک نەدۆزرایەوە.")
            return

        for batch in batch_chunks(videos_with_audio, 10):
            error = await (
                _handle_media_upload(client, message, videos_with_audio[0], "video", reply, caption)
                if len(videos_with_audio) == 1
                else _send_media_album(client, message, batch, "video", caption)
            )
            if error:
                await reply.edit_text(f"❌ ناردنی ڤیدیۆ سەرکەوتوو نەبوو: {error.message}")
                return
            await asyncio.sleep(1)

        if not videos_without_audio:
            await reply.delete()
            return

        # Send muted videos as animations
        for i, url in enumerate(videos_without_audio):
            current_caption = caption if i == 0 else None
            if error := await _handle_media_upload(
                client, message, url, "animation", reply, current_caption
            ):
                LOGGER(__name__).warning(f"❌ Failed to send animation: {error.message}")

    await reply.delete()


# ---------------------------------------------------------------------------
# Handlers
# ---------------------------------------------------------------------------

@app.on_message(Filter.command("insta"))
async def insta_cmd(client: Client, message: Message) -> None:
    parts = (message.text or "").split(" ", 1)
    if len(parts) < 2 or not parts[1].strip():
        await message.reply_text("تکایە دەستەواژەیەکی گەڕانی دروست بنووسە.")
        raise StopPropagation

    api = ApiData(parts[1].strip())
    valid_url = api.extract_save_snap_url()
    if not valid_url:
        await message.reply_text("تکایە دەستەواژەیەکی گەڕانی دروست بنووسە.")
        raise StopPropagation

    await process_insta_query(client, message, valid_url)
    raise StopPropagation


@app.on_message(Filter.save_snap())
async def insta_autodetect(client: Client, message: Message) -> None:
    api = ApiData((message.text or "").strip())
    valid_url = api.extract_save_snap_url()
    if not valid_url:
        raise StopPropagation
    await process_insta_query(client, message, valid_url)
    raise StopPropagation
