import asyncio
import os
import time
import wget
from AlinaMusic import app
from pyrogram import filters
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from youtubesearchpython import SearchVideos
from youtubesearchpython.__future__ import VideosSearch
from yt_dlp import YoutubeDL
# from AlinaMusic.platforms.youtube import YouTubeUtils  # <-- API downloader

user_last_CallbackQuery_time = {}
SPAM_WINDOW_SECONDS = 30
BANNED_USERS = []

def get_video_info(videoid):
    try:
        results = VideosSearch(videoid, limit=1).result()
        return results.get("result", [None])[0]
    except:
        return None


@app.on_callback_query(filters.regex("downloadvideo") & ~filters.user(BANNED_USERS))
async def download_video(client, CallbackQuery):
    user_id = CallbackQuery.from_user.id
    now = time.time()

    if now - user_last_CallbackQuery_time.get(user_id, 0) < SPAM_WINDOW_SECONDS:
        await CallbackQuery.answer(
            "● ꒐ تۆ ئەم ڤیدیۆیەت داگرتووە لە چاتی تایبەتی منە\n\n● ꒐ ڤیدیۆیتر دوای 30 چرکە دابگرە",
            show_alert=True,
        )
        return
    user_last_CallbackQuery_time[user_id] = now

    parts = CallbackQuery.data.strip().split(None, 1)
    if len(parts) < 2:
        return
    videoid = parts[1]
    mention = f"[{CallbackQuery.from_user.first_name}](tg://user?id={user_id})"
    await CallbackQuery.answer("کەمێك چاوەڕێ بکە ئەزیزم . . .", show_alert=True)
    pablo = await client.send_message(
        CallbackQuery.message.chat.id,
        f"**● ꒐ {mention} دەگەڕێم بۆ ڤیدیۆ چاوەڕێ بکە 🧑🏻‍💻**",
    )

    info = get_video_info(videoid)
    if not info:
        return await pablo.edit(f"**● ꒐ {mention} ڤیدیۆ نەدۆزرایەوە**")

    video_url = info["link"]
    video_title = info["title"]
    thumb_url = f"https://img.youtube.com/vi/{info['id']}/hqdefault.jpg"
    thumb_path = wget.download(thumb_url)

    # 1️⃣ Try API downloader
    # file_path = await YouTubeUtils.download_with_api(info["id"], is_video=True)
    file_path = None

    # 2️⃣ Fallback to yt-dlp
    if not file_path:
        opts = {
            "format": "best",
            "addmetadata": True,
            "key": "FFmpegMetadata",
            "prefer_ffmpeg": True,
            # "cookiefile": cookies(),
            "geo_bypass": True,
            "nocheckcertificate": True,
            "postprocessors": [{"key": "FFmpegVideoConvertor", "preferedformat": "mp4"}],
            "outtmpl": f"downloads/{info['id']}.mp4",
            "quiet": True,
        }
        def _yt_download():
            with YoutubeDL(opts) as ytdl:
                ytdl.extract_info(video_url, download=True)

        try:
            await asyncio.to_thread(_yt_download)
            file_path = f"downloads/{info['id']}.mp4"
        except Exception as e:
            return await pablo.edit(f"❌ هەڵە لە داگرتن: `{e}`")

    capy = f"**🎸 ꒐ داگرترا : [{video_title}]({video_url})\n\n🧑🏻‍💻 ꒐ لەلایەن : {mention}**"
    try:
        await client.send_video(
            user_id,
            video=file_path,
            duration=0,
            file_name=video_title,
            thumb=thumb_path,
            caption=capy,
            supports_streaming=True,
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("نوێکارییەکانی ئەلینا 🍻", url="https://t.me/MGIMT")]])
        )
        await client.send_message(
            CallbackQuery.message.chat.id,
            f"**✅ ꒐ بە سەرکەوتوویی داگرترا\n\n● ꒐ ئەزیزم {mention}\n● ꒐ گۆرانیم ناردە چاتی تایبەت**",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🎸 ئێرە دابگرە 🎸", url=f"tg://openmessage?user_id={app.id}")]])
        )
        await pablo.delete()
    except:
        await pablo.delete()
        await client.send_message(
            CallbackQuery.message.chat.id,
            f"**● ꒐ {mention} بلۆکم لابدە تا بتوانم گۆرانی دابگرم**",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🧑🏻‍💻 بلۆکم لابدە", url=f"https://t.me/{app.username}?start=info_{videoid}")]])
        )
    finally:
        for f in (thumb_path, file_path):
            if f and os.path.exists(f):
                os.remove(f)


@app.on_callback_query(filters.regex("downloadaudio") & ~filters.user(BANNED_USERS))
async def download_audio(client, CallbackQuery):
    user_id = CallbackQuery.from_user.id
    now = time.time()

    if now - user_last_CallbackQuery_time.get(user_id, 0) < SPAM_WINDOW_SECONDS:
        await CallbackQuery.answer(
            "● ꒐ تۆ ئەم گۆرانییەت داگرتووە لە چاتی تایبەتی منە\n\n● ꒐ گۆرانیتر دوای 30 چرکە دابگرە",
            show_alert=True,
        )
        return
    user_last_CallbackQuery_time[user_id] = now

    parts = CallbackQuery.data.strip().split(None, 1)
    if len(parts) < 2:
        return await CallbackQuery.answer("هەڵەی داواکاری!", show_alert=True)
    videoid = parts[1]
    mention = f"[{CallbackQuery.from_user.first_name}](tg://user?id={user_id})"
    await CallbackQuery.answer("کەمێك چاوەڕێ بکە ئەزیزم . . .", show_alert=True)
    pablo = await client.send_message(
        CallbackQuery.message.chat.id,
        f"**● ꒐ {mention} دەگەڕێم بۆ گۆرانی چاوەڕێ بکە 🧑🏻‍💻**",
    )

    # Search by link or ID
    try:
        results = SearchVideos(f"https://youtube.com/{videoid}", mode="dict", max_results=1).result()
        info = results["search_result"][0]
    except:
        return await pablo.edit(f"**● ꒐ {mention} گۆرانی نەدۆزرایەوە**")

    audio_url = info["link"]
    audio_title = info["title"]
    vid_id = info["id"]
    thumb_url = f"https://img.youtube.com/vi/{vid_id}/hqdefault.jpg"
    thumb_path = wget.download(thumb_url)

    # 1️⃣ Try API download
    # file_path = await YouTubeUtils.download_with_api(vid_id, is_video=False)
    file_path = None

    # 2️⃣ Fallback yt-dlp
    if not file_path:
        opts = {
            "format": "bestaudio/best",
            "addmetadata": True,
            "key": "FFmpegMetadata",
            "prefer_ffmpeg": True,
            # "cookiefile": cookies(),
            "geo_bypass": True,
            "nocheckcertificate": True,
            "outtmpl": f"downloads/{vid_id}.mp3",
            "quiet": True,
        }
        def _yt_download_audio():
            with YoutubeDL(opts) as ytdl:
                ytdl.extract_info(audio_url, download=True)

        try:
            await asyncio.to_thread(_yt_download_audio)
            file_path = f"downloads/{vid_id}.mp3"
        except Exception as e:
            return await pablo.edit(f"❌ هەڵە لە داگرتن: `{e}`")

    caption = f"**🎸 ꒐ داگرترا : [{audio_title}]({audio_url})\n\n🧑🏻‍💻 ꒐ لەلایەن : {mention}**"
    try:
        await client.send_audio(
            chat_id=user_id,
            audio=file_path,
            title=audio_title,
            thumb=thumb_path,
            caption=caption,
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("نوێکارییەکانی ئەلینا 🍻", url="https://t.me/MGIMT")]])
        )
        await client.send_message(
            CallbackQuery.message.chat.id,
            f"**✅ ꒐ بە سەرکەوتوویی داگرترا\n\n● ꒐ ئەزیزم {mention}\n● ꒐ گۆرانیم ناردە چاتی تایبەت**",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🎸 ئێرە دابگرە 🎸", url=f"tg://openmessage?user_id={app.id}")]])
        )
        await pablo.delete()
    except:
        await pablo.delete()
        await client.send_message(
            CallbackQuery.message.chat.id,
            f"**● ꒐ {mention} بلۆکم لابدە تا بتوانم گۆرانی دابگرم**",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🧑🏻‍💻 بلۆکم لابده", url=f"https://t.me/{app.username}?start=info_{videoid}")]])
        )
    finally:
        for f in (thumb_path, file_path):
            if f and os.path.exists(f):
                os.remove(f)
