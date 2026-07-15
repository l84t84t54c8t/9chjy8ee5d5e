import html
import uuid
from typing import Union, List, Optional
import asyncio

from pyrogram import Client, StopPropagation, filters
from pyrogram.types import Message, InputMediaPhoto, InputMediaVideo, InputMediaAudio, InputMediaAnimation
from pyrogram.enums import ParseMode
from pyrogram.errors import RPCError

from AlinaMusic import app
from AlinaMusic.utils._apisnap import ApiData
from AlinaMusic.utils._downloadersnap import Download
from AlinaMusic.utils._dataclass import SnapResponse
from AlinaMusic.utils._errors import Error
from AlinaMusic.utils._filter import Filter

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
    process = None
    try:
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=10)
        return bool(stdout.strip())
    except asyncio.TimeoutError:
        if process:
            process.kill()
            await process.wait()
        return False
    except Exception as e:
        if process:
            try:
                process.kill()
                await process.wait()
            except ProcessLookupError:
                pass
        print(f"Error checking audio stream: {e}")
        return False




def batch_chunks(items: List[str], size: int = 10) -> List[List[str]]:
    return [items[i:i + size] for i in range(0, len(items), size)]


async def _handle_media_upload(
    client: Client,
    message: Message,
    media_url: str,
    media_type: str,
    reply_message: Message,
    text: Optional[str] = None,
) -> Optional[Exception]:
    send_func = {
        "photo": message.reply_photo,
        "video": message.reply_video,
        "animation": message.reply_animation,
        "audio": message.reply_audio,
    }.get(media_type)

    if not send_func:
        return Exception("جۆری میدیا پشتگیری نەکراوە")

    try:
        if media_type == "photo":
            result = await send_func(photo=media_url, caption=text)
        elif media_type == "video":
            result = await send_func(video=media_url, caption=text)
        elif media_type == "animation":
            result = await send_func(animation=media_url, caption=text)
        elif media_type == "audio":
            result = await send_func(audio=media_url, caption=text)
        
        return None
        
    except RPCError as e:
        if "WEBPAGE_CURL_FAILED" in str(e):
            file_ext = ".mp4" if media_type in {"video", "animation"} else ".jpg"
            file_name = f"{uuid.uuid4()}{file_ext}"

            local_file = await Download(None).download_file(media_url, file_name)
            if isinstance(local_file, Exception):
                LOGGER(__name__).warning(f"❌ Media download failed: {local_file}")
                return local_file

            try:
                if media_type == "photo":
                    await send_func(photo=local_file, caption=text)
                elif media_type == "video":
                    await send_func(video=local_file, caption=text)
                elif media_type == "animation":
                    await send_func(animation=local_file, caption=text)
                elif media_type == "audio":
                    await send_func(audio=local_file, caption=text)
                return None
            except RPCError as e2:
                LOGGER(__name__).warning(f"❌ Media upload failed: {e2}")
                return e2
        
        LOGGER(__name__).warning(f"❌ Media upload failed: {e}")
        return e


async def _send_media_album(
    client: Client,
    message: Message,
    media_urls: List[str],
    media_type: str,
    caption: str = None,
) -> Optional[Exception]:
    media_list = []
    
    for idx, url in enumerate(media_urls):
        # Only first item gets caption
        cap = caption if idx == 0 else None
        
        if media_type == "photo":
            media_list.append(InputMediaPhoto(media=url, caption=cap, parse_mode=ParseMode.HTML))
        elif media_type == "video":
            media_list.append(InputMediaVideo(media=url, caption=cap, parse_mode=ParseMode.HTML))
        elif media_type == "animation":
            # Pyrogram doesn't have InputMediaAnimation, use InputMediaVideo for animations
            media_list.append(InputMediaVideo(media=url, caption=cap, parse_mode=ParseMode.HTML))
        elif media_type == "audio":
            media_list.append(InputMediaAudio(media=url, caption=cap, parse_mode=ParseMode.HTML))
        else:
            return Exception("جۆری میدیا پشتگیری نەکراوە")

    try:
        await client.send_media_group(
            chat_id=message.chat.id,
            media=media_list,
            reply_to_message_id=message.id
        )
        return None
        
    except RPCError as e:
        LOGGER(__name__).warning(
            f"❌ Media album upload failed: {e} \n"
            f"type: {media_type}"
        )
        return e


async def process_insta_query(client: Client, message: Message, query: str) -> None:
    reply = await message.reply_text("<b>⏳ دادەبەزێت کەمێک چاوەڕێ بکە...</b>")
    api = ApiData(query)
    api_data: Union[SnapResponse, Error] = await api.get_snap()
    
    if not api_data or isinstance(api_data, Error):
        error_msg = str(api_data) if isinstance(api_data, Error) else "هیچ ئەنجامێ نەدۆزرایەوە"
        await reply.edit_text(f"❌ هەڵە: {error_msg}")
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
                await reply.edit_text(f"❌ شکستی هێنا لە ناردنی وێنە: {error}")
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
                LOGGER(__name__).warning(f"❌ شکستی هێنا لە ناردنی دەنگ: {error}")

    # --- Handle Videos ---
    if api_data.videos:
        video_urls = [v.url for v in api_data.videos if v.url]
        if not video_urls:
            await reply.delete()
            return

        if len(video_urls) == 1:
            if error := await _handle_media_upload(client, message, video_urls[0], "video", reply, caption):
                await reply.edit_text(f"❌ شکستی هێنالە ناردنی ڤیدیۆ: {error}")
            else:
                await reply.delete()
            return

        results = await asyncio.gather(*(has_audio_stream(url) for url in video_urls), return_exceptions=True)
        videos_with_audio, videos_without_audio = [], []
        for url, result in zip(video_urls, results):
            if isinstance(result, Exception):
                LOGGER(__name__).warning(f"❌ شکستی هێنا لە پشکنینی دەنگ لە {url}: {result}")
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
                await reply.edit_text(f"❌ شکستی هێنا لەناردنی ڤیدیۆ: {error}")
                return
            await asyncio.sleep(1)

        if not videos_without_audio:
            await reply.delete()
            return

        # Send videos without audio as animations
        for i, url in enumerate(videos_without_audio):
            current_caption = caption if i == 0 else None
            if error := await _handle_media_upload(client, message, url, "animation", reply, current_caption):
                LOGGER(__name__).warning(f"❌ شکستی هێنا لە ناردنی گیف: {error}")

    await reply.delete()
    return


@app.on_message(filters.command("insta"))
async def insta_cmd(client: Client, message: Message) -> None:
    parts = message.text.split(" ", 1)
    if len(parts) < 2 or not parts[1].strip():
        await message.reply_text("تکایە دەستەواژەیەکی گەڕانی دروست بنووسە.")
        return None

    api = ApiData(parts[1].strip())
    valid_url = api.extract_save_snap_url()
    if not valid_url:
        await message.reply_text("تکایە دەستەواژەیەکی گەڕانی دروست بنووسە.")
        return None

    await process_insta_query(client, message, valid_url)
    raise StopPropagation


@app.on_message(filters.private & Filter.save_snap())
async def insta_autodetect(client: Client, message: Message):
    api = ApiData(message.text.strip())
    valid_url = api.extract_save_snap_url()
    if not valid_url:
        return None
    await process_insta_query(client, message, valid_url)
    raise StopPropagation
