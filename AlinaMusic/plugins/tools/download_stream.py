import os
import time

import wget
from pyrogram import filters
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from youtubesearchpython import SearchVideos, VideosSearch
from yt_dlp import YoutubeDL

from AlinaMusic import app
from config import cookies

# User spam control
user_last_CallbackQuery_time = {}
user_CallbackQuery_count = {}

SPAM_WINDOW_SECONDS = 30

BANNED_USERS = []


def get_video_info(videoid):
    try:
        search = VideosSearch(videoid, limit=1)
        results = search.result()
        if "result" not in results or not results["result"]:
            return None
        return results["result"][0]
    except Exception:
        return None


@app.on_callback_query(filters.regex("downloadvideo") & ~filters.user(BANNED_USERS))
async def download_video(client, CallbackQuery):
    user_id = CallbackQuery.from_user.id
    current_time = time.time()

    if (
        current_time - user_last_CallbackQuery_time.get(user_id, 0)
        < SPAM_WINDOW_SECONDS
    ):
        await CallbackQuery.answer(
            "● ꒐ تۆ ئەم ڤیدیۆیەت داگرتووە لە چاتی تایبەتی منە\n\n● ꒐ ڤیدیۆیتر دوای 30 چرکە دابگرە",
            show_alert=True,
        )
        return
    user_last_CallbackQuery_time[user_id] = current_time
    user_CallbackQuery_count[user_id] = user_CallbackQuery_count.get(user_id, 0) + 1

    callback_data = CallbackQuery.data.strip()
    if len(callback_data.split()) < 2:
        return
    videoid = callback_data.split(None, 1)[1]

    chutiya = f"[{CallbackQuery.from_user.first_name}](tg://user?id={user_id})"
    await CallbackQuery.answer("کەمێك چاوەڕێ بکە ئەزیزم . . .", show_alert=True)
    pablo = await client.send_message(
        CallbackQuery.message.chat.id,
        f"**● ꒐ {chutiya} دەگەڕێم بۆ ڤیدیۆ چاوەڕێ بکە 🧑🏻‍💻**",
    )

    video_info = get_video_info(videoid)
    if not video_info:
        await pablo.edit(
            f"**● ꒐ {chutiya} ڤیدیۆ نەدۆزرایەوە لە یوتوب دووبارە هەوڵدەوە**"
        )
        return

    video_url = video_info.get("link")
    video_title = video_info.get("title")
    video_id = video_info.get("id")
    kekme = f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg"
    sedlyf = wget.download(kekme)

    opts = {
        "format": "best",
        "addmetadata": True,
        "key": "FFmpegMetadata",
        "prefer_ffmpeg": True,
        "cookiefile": cookies(),
        "geo_bypass": True,
        "nocheckcertificate": True,
        "postprocessors": [{"key": "FFmpegVideoConvertor", "preferedformat": "mp4"}],
        "outtmpl": "%(id)s.mp4",
        "logtostderr": False,
        "quiet": True,
    }

    try:
        with YoutubeDL(opts) as ytdl:
            ytdl_data = ytdl.extract_info(video_url, download=True)
    except Exception as e:
        await pablo.edit(f"**● ꒐ شکستی هێنا\nهەڵە : **\n`{str(e)}`")
        return

    file_stark = f"{ytdl_data['id']}.mp4"
    capy = f"**🎸 ꒐ داگرترا : [{video_title}]({video_url})\n\n🧑🏻‍💻 ꒐ لەلایەن : {chutiya}**"
    try:
        await client.send_video(
            CallbackQuery.from_user.id,
            video=open(file_stark, "rb"),
            duration=int(ytdl_data["duration"]),
            file_name=str(ytdl_data["title"]),
            thumb=sedlyf,
            caption=capy,
            supports_streaming=True,
            reply_markup=InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            "نوێکارییەکانی ئەلینا 🍻", url="https://t.me/MGIMT"
                        )
                    ]
                ]
            ),
        )

        await client.send_message(
            CallbackQuery.message.chat.id,
            f"**✅ ꒐ بە سەرکەوتوویی داگرترا\n\n● ꒐ ئەزیزم {chutiya}\n● ꒐ ڤیدیۆم ناردە چاتی تایبەت**",
            reply_markup=InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            "🎸 ئێرە دابگرە 🎸",
                            url=f"tg://openmessage?user_id={app.id}",
                        )
                    ]
                ]
            ),
        )
        await pablo.delete()
        for f in (sedlyf, file_stark):
            if f and os.path.exists(f):
                os.remove(f)

    except Exception:
        await pablo.delete()
        await client.send_message(
            CallbackQuery.message.chat.id,
            f"**● ꒐ {chutiya} بلۆکم لابدە تا بتوانم ڤیدیۆ دابگرم**",
            reply_markup=InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            "🧑🏻‍💻 بلۆکم لابدە 🧑🏻‍💻",
                            url=f"https://t.me/{app.username}?start=info_{videoid}",
                        )
                    ]
                ]
            ),
        )


# Track user activity for spam prevention
user_last_CallbackQuery_time = {}
user_CallbackQuery_count = {}


@app.on_callback_query(filters.regex("downloadaudio") & ~filters.user(BANNED_USERS))
async def download_audio(client, CallbackQuery):
    user_id = CallbackQuery.from_user.id
    current_time = time.time()

    # Anti-spam mechanism
    last_Query_time = user_last_CallbackQuery_time.get(user_id, 0)
    if current_time - last_Query_time < SPAM_WINDOW_SECONDS:
        await CallbackQuery.answer(
            "● ꒐ تۆ ئەم گۆرانییەت داگرتووە لە چاتی تایبەتی منە\n\n● ꒐ گۆرانیتر دوای 30 چرکە دابگرە",
            show_alert=True,
        )
        return
    else:
        user_last_CallbackQuery_time[user_id] = current_time
        user_CallbackQuery_count[user_id] = user_CallbackQuery_count.get(user_id, 0) + 1

    # Parse callback data
    callback_data = CallbackQuery.data.strip()
    try:
        videoid = callback_data.split(None, 1)[1]
    except IndexError:
        return await CallbackQuery.answer("هەڵەیە لە داتای گەڕان!", show_alert=True)

    user_name = CallbackQuery.from_user.first_name
    chutiya = f"[{user_name}](tg://user?id={user_id})"

    await CallbackQuery.answer("کەمێك چاوەڕێ بکە ئەزیزم . . .", show_alert=True)
    pablo = await client.send_message(
        CallbackQuery.message.chat.id,
        f"**● ꒐ {chutiya} دەگەڕێم بۆ گۆرانی چاوەڕێ بکە 🧑🏻‍💻**",
    )

    # Search YouTube
    search = SearchVideos(
        f"https://youtube.com/{videoid}", offset=1, mode="dict", max_results=1
    )
    mi = search.result()
    mio = mi.get("search_result", [])
    if not mio:
        return await pablo.edit(
            f"**● ꒐ {chutiya} گۆرانی نەدۆزرایەوە لە یوتوب دووبارە هەوڵدەوە**"
        )

    video_info = mio[0]
    url = video_info.get("link", "")
    title = video_info.get("title", "")
    vid_id = video_info.get("id", "")
    video_info.get("channel", "")
    thumb_url = f"https://img.youtube.com/vi/{vid_id}/hqdefault.jpg"
    sedlyf = wget.download(thumb_url)

    # yt-dl options
    opts = {
        "format": "bestaudio/best",
        "addmetadata": True,
        "key": "FFmpegMetadata",
        "prefer_ffmpeg": True,
        "cookiefile": cookies(),
        "geo_bypass": True,
        "nocheckcertificate": True,
        "outtmpl": "%(id)s.mp3",
        "logtostderr": False,
        "quiet": True,
    }
    try:
        with YoutubeDL(opts) as ytdl:
            ytdl_data = ytdl.extract_info(url, download=True)
    except Exception as e:
        return await pablo.edit(f"**● ꒐ شکستی هێنا\nهەڵە : **\n`{str(e)}`")

    file_path = f"{ytdl_data['id']}.mp3"
    caption = f"**🎸 ꒐ داگرترا : [{title}]({url})\n\n🧑🏻‍💻 ꒐ لەلایەن : {chutiya}**"

    try:
        await client.send_audio(
            chat_id=user_id,
            audio=open(file_path, "rb"),
            title=str(ytdl_data.get("title", "Music")),
            thumb=sedlyf,
            caption=caption,
            reply_markup=InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            "نوێکارییەکانی ئەلینا 🍻", url="https://t.me/MGIMT"
                        )
                    ]
                ]
            ),
        )

        await client.send_message(
            CallbackQuery.message.chat.id,
            f"**✅ ꒐ بە سەرکەوتوویی داگرترا\n\n● ꒐ ئەزیزم {chutiya}\n● ꒐ گۆرانیم ناردە چاتی تایبەت\n● ꒐ [ئێرە دابگرە](tg://openmessage?user_id={app.id}) 🎸**",
            reply_markup=InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            "🎸 ئێرە دابگرە 🎸",
                            url=f"tg://openmessage?user_id={app.id}",
                        )
                    ]
                ]
            ),
        )
        await pablo.delete()

        # Clean up
        for f in (sedlyf, file_path):
            if os.path.exists(f):
                os.remove(f)

    except Exception:
        await pablo.delete()
        await client.send_message(
            CallbackQuery.message.chat.id,
            f"**● ꒐ {chutiya} بلۆکم لابدە تا بتوانم ڤیدیۆ دابگرم**",
            reply_markup=InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            "🧑🏻‍💻 بلۆکم لابدە 🧑🏻‍💻",
                            url=f"https://t.me/{app.username}?start=info_{videoid}",
                        )
                    ]
                ]
            ),
        )
