import asyncio
import html
import os
import uuid
from typing import List, Optional, Union

from pyrogram import Client, StopPropagation, filters
from pyrogram.enums import ParseMode
from pyrogram.errors import RPCError
from pyrogram.types import (
    InputMediaAudio,
    InputMediaPhoto,
    InputMediaVideo,
    Message,
)

from AlinaMusic import app
from AlinaMusic.logging import LOGGER
from AlinaMusic.utils._apisnap import ApiData
from AlinaMusic.utils._dataclass import SnapResponse
from AlinaMusic.utils._downloadersnap import Download
from AlinaMusic.utils._errors import Error
from AlinaMusic.utils._filter import Filter

# Telegram errors that mean "I couldn't fetch that URL myself"
URL_FETCH_ERRORS = ("WEBPAGE_CURL_FAILED", "WEBPAGE_MEDIA_EMPTY", "MEDIA_EMPTY")


async def has_audio_stream(url: str) -> bool:
    cmd = [
        "ffprobe",
        "-v", "error",
        "-select_streams", "a",
        "-show_entries", "stream=index",
        "-of", "csv=p=0",
        "-user_agent", "Mozilla/5.0",
        url,
    ]
    process = None
    try:
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await asyncio.wait_for(process.communicate(), timeout=10)
        return bool(stdout.strip())
    except asyncio.TimeoutError:
        if process:
            try:
                process.kill()
                await process.wait()
            except ProcessLookupError:
                pass
        return False
    except Exception as e:
        if process:
            try:
                process.kill()
                await process.wait()
            except ProcessLookupError:
                pass
        LOGGER(__name__).warning(f"Error checking audio stream: {e}")
        return False


def batch_chunks(items: List[str], size: int = 10) -> List[List[str]]:
    return [items[i:i + size] for i in range(0, len(items), size)]


def _ext_for(media_type: str) -> str:
    return {
        "photo": ".jpg",
        "video": ".mp4",
        "animation": ".mp4",
        "audio": ".mp3",
    }.get(media_type, ".bin")


def _cleanup(paths: List[str]) -> None:
    for p in paths:
        try:
            if isinstance(p, str) and os.path.isfile(p):
                os.remove(p)
        except Exception:
            pass


async def _send_single(message: Message, media_type: str, media, caption: Optional[str]):
    kwargs = {"caption": caption, "parse_mode": ParseMode.HTML}
    if media_type == "photo":
        return await message.reply_photo(photo=media, **kwargs)
    if media_type == "video":
        return await message.reply_video(video=media, **kwargs)
    if media_type == "animation":
        return await message.reply_animation(animation=media, **kwargs)
    if media_type == "audio":
        return await message.reply_audio(audio=media, **kwargs)
    raise ValueError("جۆری میدیا پشتگیری نەکراوە")


async def _handle_media_upload(
    client: Client,
    message: Message,
    media_url: str,
    media_type: str,
    reply_message: Message,
    text: Optional[str] = None,
) -> Optional[Exception]:
    if media_type not in {"photo", "video", "animation", "audio"}:
        return Exception("جۆری میدیا پشتگیری نەکراوە")

    try:
        await _send_single(message, media_type, media_url, text)
        return None

    except RPCError as e:
        if not any(code in str(e) for code in URL_FETCH_ERRORS):
            LOGGER(__name__).warning(f"❌ Media upload failed: {e}")
            return e

        file_name = f"{uuid.uuid4()}{_ext_for(media_type)}"
        local_file = await Download(None).download_file(media_url, file_name)
        if isinstance(local_file, Exception):
            LOGGER(__name__).warning(f"❌ Media download failed: {local_file}")
            return local_file

        try:
            await _send_single(message, media_type, local_file, text)
            return None
        except RPCError as e2:
            LOGGER(__name__).warning(f"❌ Media upload failed: {e2}")
            return e2
        finally:
            _cleanup([local_file])


def _build_media_list(media_urls: list, media_type: str, caption: Optional[str]) -> list:
    media_list = []
    for idx, media in enumerate(media_urls):
        cap = caption if idx == 0 else None  # only the first item carries the caption
        if media_type == "photo":
            media_list.append(InputMediaPhoto(media=media, caption=cap, parse_mode=ParseMode.HTML))
        elif media_type in ("video", "animation"):
            media_list.append(InputMediaVideo(media=media, caption=cap, parse_mode=ParseMode.HTML))
        elif media_type == "audio":
            media_list.append(InputMediaAudio(media=media, caption=cap, parse_mode=ParseMode.HTML))
        else:
            raise ValueError("جۆری میدیا پشتگیری نەکراوە")
    return media_list


async def _send_media_album(
    client: Client,
    message: Message,
    media_urls: List[str],
    media_type: str,
    caption: Optional[str] = None,
) -> Optional[Exception]:
    try:
        media_list = _build_media_list(media_urls, media_type, caption)
    except ValueError as e:
        return e

    try:
        await message.reply_media_group(media=media_list)
        return None

    except RPCError as e:
        if not any(code in str(e) for code in URL_FETCH_ERRORS):
            LOGGER(__name__).warning(
                f"❌ Media album upload failed: {e}\ntype: {media_type}"
            )
            return e

        # Telegram couldn't fetch the URLs: download locally and retry
        LOGGER(__name__).info("Album URL fetch failed, retrying with local files")
        local_files: List[str] = []
        try:
            for url in media_urls:
                file_name = f"{uuid.uuid4()}{_ext_for(media_type)}"
                local = await Download(None).download_file(url, file_name)
                if isinstance(local, Exception):
                    LOGGER(__name__).warning(f"❌ Media download failed: {local}")
                    return local
                local_files.append(local)

            media_list = _build_media_list(local_files, media_type, caption)
            await message.reply_media_group(media=media_list)
            return None
        except (RPCError, ValueError) as e2:
            LOGGER(__name__).warning(f"❌ Local album upload failed: {e2}")
            return e2
        finally:
            _cleanup(local_files)


async def _send_batches(
    client: Client,
    message: Message,
    reply: Message,
    urls: List[str],
    media_type: str,
    caption: Optional[str],
) -> Optional[Exception]:
    """Send urls in batches of 10. Only the very first batch gets the caption."""
    for i, batch in enumerate(batch_chunks(urls, 10)):
        cap = caption if i == 0 else None
        if len(batch) == 1:
            error = await _handle_media_upload(client, message, batch[0], media_type, reply, cap)
        else:
            error = await _send_media_album(client, message, batch, media_type, cap)
        if error:
            return error
        if i < len(urls) // 10:
            await asyncio.sleep(1)
    return None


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
    caption_used = False

    # --- Images ---
    if api_data.images:
        image_urls = [u for u in api_data.images if u]
        if image_urls:
            error = await _send_batches(client, message, reply, image_urls, "photo", caption)
            if error:
                await reply.edit_text(f"❌ شکستی هێنا لە ناردنی وێنە: {error}")
                return
            caption_used = True

    # --- Audio ---
    if api_data.audios:
        audio_urls = [a.url for a in api_data.audios if a.url]
        if audio_urls:
            error = await _send_batches(
                client, message, reply, audio_urls, "audio",
                None if caption_used else caption,
            )
            if error:
                LOGGER(__name__).warning(f"❌ شکستی هێنا لە ناردنی دەنگ: {error}")
            else:
                caption_used = True

    # --- Videos ---
    if api_data.videos:
        video_urls = [v.url for v in api_data.videos if v.url]
        if not video_urls:
            await reply.delete()
            return

        if len(video_urls) == 1:
            error = await _handle_media_upload(
                client, message, video_urls[0], "video", reply,
                None if caption_used else caption,
            )
            if error:
                await reply.edit_text(f"❌ شکستی هێنا لە ناردنی ڤیدیۆ: {error}")
            else:
                await reply.delete()
            return

        results = await asyncio.gather(
            *(has_audio_stream(url) for url in video_urls), return_exceptions=True
        )
        videos_with_audio, videos_without_audio = [], []
        for url, result in zip(video_urls, results):
            if isinstance(result, Exception):
                LOGGER(__name__).warning(f"❌ شکستی هێنا لە پشکنینی دەنگ لە {url}: {result}")
                continue
            (videos_with_audio if result else videos_without_audio).append(url)

        if not videos_with_audio and not videos_without_audio:
            await reply.edit_text("❌ هیچ ڤیدیۆیەک نەدۆزرایەوە.")
            return

        if videos_with_audio:
            error = await _send_batches(
                client, message, reply, videos_with_audio, "video",
                None if caption_used else caption,
            )
            if error:
                await reply.edit_text(f"❌ شکستی هێنا لەناردنی ڤیدیۆ: {error}")
                return
            caption_used = True

        # Videos without audio are sent as animations (GIFs)
        for url in videos_without_audio:
            error = await _handle_media_upload(
                client, message, url, "animation", reply,
                None if caption_used else caption,
            )
            if error:
                LOGGER(__name__).warning(f"❌ شکستی هێنا لە ناردنی گیف: {error}")
            else:
                caption_used = True

    await reply.delete()


@app.on_message(filters.command("insta"))
async def insta_cmd(client: Client, message: Message) -> None:
    parts = (message.text or "").split(" ", 1)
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
    if not message.text:
        return None
    api = ApiData(message.text.strip())
    valid_url = api.extract_save_snap_url()
    if not valid_url:
        return None
    await process_insta_query(client, message, valid_url)
    raise StopPropagation
