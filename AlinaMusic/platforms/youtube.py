#
# Copyright (C) 2024-2025 by TheTeamVivek@Github, < https://github.com/TheTeamVivek >.
#
# This file is part of < https://github.com/TheTeamVivek/YukkiMusic > project,
# and is released under the MIT License.
# Please see < https://github.com/TheTeamVivek/YukkiMusic/blob/master/LICENSE >
#
# All rights reserved.
#
import asyncio
import os
import re
import random
import aiohttp

from async_lru import alru_cache
from py_yt import VideosSearch
from pyrogram.enums import MessageEntityType
from pyrogram.types import Message
from yt_dlp import YoutubeDL

import config

from ._api import FallenApi

from AlinaMusic.logging import LOGGER
from AlinaMusic.utils.database import is_on_off
from AlinaMusic.utils.decorators import asyncify
from AlinaMusic.utils.formatters import seconds_to_min, time_to_seconds



async def shell_cmd(cmd):
    proc = await asyncio.create_subprocess_shell(
        cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    out, errorz = await proc.communicate()
    if errorz:
        if "unavailable videos are hidden" in (errorz.decode("utf-8")).lower():
            return out.decode("utf-8")
        else:
            return errorz.decode("utf-8")
    return out.decode("utf-8")


class YouTube:
    def __init__(self):
        self.base = "https://www.youtube.com/watch?v="
        self.cookies = []
        self.checked = False
        self.cookie_dir = "AlinaMusic/cookies"
        self.warned = False
        self.fallen = FallenApi()
        self.regex = r"(?:youtube\.com|youtu\.be)"
        self.status = "https://www.youtube.com/oembed?url="
        self.listbase = "https://youtube.com/playlist?list="
        self.reg = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")
        self.ytdlp_semaphore = asyncio.Semaphore(4)

    async def _run_limited(self, coro):
        async with self.ytdlp_semaphore:
            return await coro

    async def exists(self, link: str, videoid: bool | str = None):
        if videoid:
            link = self.base + link
        if re.search(self.regex, link):
            return True
        else:
            return False

    def get_cookies(self):
        if not self.checked:
            for file in os.listdir(self.cookie_dir):
                if file.endswith(".txt"):
                    self.cookies.append(f"{self.cookie_dir}/{file}")
            self.checked = True
        if not self.cookies:
            if not self.warned:
                self.warned = True
                LOGGER(__name__).warning("Cookies are missing; downloads might fail.")
            return None
        return random.choice(self.cookies)

    def _ytdlp_common_opts(self, cookie: str | None):
        """Common yt-dlp/YoutubeDL options (optimized for VPS/datacenter IPs)."""
        opts = {
            "quiet": True,
            "no_warnings": True,
        "ignore_no_formats_error": True,
            "noplaylist": True,
            "geo_bypass": True,
            "nocheckcertificate": True,
            # IMPORTANT for datacenter VPS IPs: use android client
            "extractor_args": {
                "youtube": {
                    "player_client": ["android"],
                }
            },
        }
        if cookie:
            opts["cookiefile"] = cookie
        return opts

    async def save_cookies(self, urls: list[str]) -> None:
        LOGGER(__name__).info("Saving cookies from urls...")
        async with aiohttp.ClientSession() as session:
            for url in urls:
                name = url.split("/")[-1]
                link = "https://batbin.me/raw/" + name
                async with session.get(link) as resp:
                    resp.raise_for_status()
                    with open(f"{self.cookie_dir}/{name}.txt", "wb") as fw:
                        fw.write(await resp.read())
        LOGGER(__name__).info(f"Cookies saved in {self.cookie_dir}.")

    @asyncify
    def url(self, message_1: Message) -> str | None:
        messages = [message_1]
        if message_1.reply_to_message:
            messages.append(message_1.reply_to_message)
        text = ""
        offset = None
        length = None
        for message in messages:
            if offset:
                break
            if message.entities:
                for entity in message.entities:
                    if entity.type == MessageEntityType.URL:
                        text = message.text or message.caption
                        offset, length = entity.offset, entity.length
                        break
            elif message.caption_entities:
                for entity in message.caption_entities:
                    if entity.type == MessageEntityType.TEXT_LINK:
                        return entity.url
        if offset in (None,):
            return None
        return text[offset : offset + length]

    @alru_cache(maxsize=None)
    async def details(self, link: str, videoid: bool | str = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            title = result["title"]
            duration_min = result["duration"]
            thumbnail = result["thumbnails"][0]["url"].split("?")[0]
            vidid = result["id"]
            if str(duration_min) == "None":
                duration_sec = 0
            else:
                duration_sec = int(time_to_seconds(duration_min))
        return title, duration_min, duration_sec, thumbnail, vidid

    @alru_cache(maxsize=None)
    async def title(self, link: str, videoid: bool | str = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            title = result["title"]
        return title

    @alru_cache(maxsize=None)
    async def duration(self, link: str, videoid: bool | str = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            duration = result["duration"]
        return duration

    @alru_cache(maxsize=None)
    async def thumbnail(self, link: str, videoid: bool | str = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            thumbnail = result["thumbnails"][0]["url"].split("?")[0]
        return thumbnail

    async def video(self, link: str, videoid: bool | str = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]

        cookie = self.get_cookies()

        cmd = [
            "yt-dlp",
            "-g",
            "-f",
            "best[height<=?720][width<=?1280]",
            "--extractor-args",
            "youtube:player_client=android",
        ]
        if cookie:
            cmd += ["--cookies", cookie]
        cmd.append(f"{link}")

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()
        if stdout:
            return 1, stdout.decode().split("\n")[0]
        return 0, stderr.decode()


    @alru_cache(maxsize=None)
    async def playlist(self, link, limit, videoid: bool | str = None):
        if videoid:
            link = self.listbase + link
        if "&" in link:
            link = link.split("&")[0]

        cmd = (
            f"yt-dlp -i --compat-options no-youtube-unavailable-videos "
            f'--get-id --flat-playlist --playlist-end {limit} --skip-download "{link}" '
            f"2>/dev/null"
        )

        playlist = await shell_cmd(cmd)

        try:
            result = [key for key in playlist.split("\n") if key]
        except Exception:
            result = []
        return result

    @alru_cache(maxsize=None)
    async def track(self, link: str, videoid: bool | str = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        if link.startswith("http://") or link.startswith("https://"):
            return await self._track(link)
        try:
            results = VideosSearch(link, limit=1)
            result_list = (await results.next()).get("result", [])
            if not result_list:
                return await self._track(link)

            result = result_list[0]
            title = result["title"]
            duration_min = result["duration"]
            vidid = result["id"]
            yturl = result["link"]
            thumbnail = result["thumbnails"][0]["url"].split("?")[0]
            track_details = {
                "title": title,
                "link": yturl,
                "vidid": vidid,
                "duration_min": duration_min,
                "thumb": thumbnail,
            }
            return track_details, vidid
        except Exception:
            return await self._track(link)

    @asyncify
    def _track(self, q):
        cookie = self.get_cookies()
        options = self._ytdlp_common_opts(cookie)
        options.update({
            "format": "best",
            "extract_flat": "in_playlist",
        })

        query = q if q.startswith(("http://", "https://")) else f"ytsearch:{q}"

        with YoutubeDL(options) as ydl:
            info_dict = ydl.extract_info(query, download=False)

            if "entries" in info_dict:
                entries = info_dict.get("entries") or []
                if not entries:
                    raise IndexError("No YouTube results found")
                details = entries[0]
            else:
                details = info_dict

            video_id = details.get("id")
            track_link = details.get("webpage_url") or details.get("url")
            if track_link and track_link.startswith("/"):
                track_link = f"https://www.youtube.com{track_link}"
            if not track_link and video_id:
                track_link = f"{self.base}{video_id}"
            if not track_link:
                track_link = q

            thumbs = details.get("thumbnails") or []
            thumbnail = thumbs[0].get("url") if thumbs else None
            if not thumbnail and video_id:
                thumbnail = f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg"

            duration = details.get("duration")
            info = {
                "title": details.get("title"),
                "link": track_link,
                "vidid": video_id,
                "duration_min": (
                    seconds_to_min(duration) if duration not in (None, 0) else None
                ),
                "thumb": thumbnail,
            }
            return info, video_id

    @alru_cache(maxsize=None)
    @asyncify
    def formats(self, link: str, videoid: bool | str = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]

        cookie = self.get_cookies()

        ytdl_opts = self._ytdlp_common_opts(cookie)
        ydl = YoutubeDL(ytdl_opts)
        with ydl:
            formats_available = []
            r = ydl.extract_info(link, download=False)
            for format in r["formats"]:
                try:
                    str(format["format"])
                except Exception:
                    continue
                if "dash" not in str(format["format"]).lower():
                    try:
                        format["format"]
                        format["filesize"]
                        format["format_id"]
                        format["ext"]
                        format["format_note"]
                    except KeyError:
                        continue
                    formats_available.append(
                        {
                            "format": format["format"],
                            "filesize": format["filesize"],
                            "format_id": format["format_id"],
                            "ext": format["ext"],
                            "format_note": format["format_note"],
                            "yturl": link,
                        }
                    )
        return formats_available, link

    @alru_cache(maxsize=None)
    async def slider(
        self,
        link: str,
        query_type: int,
        videoid: bool | str = None,
    ):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        a = VideosSearch(link, limit=10)
        result = (await a.next()).get("result")
        title = result[query_type]["title"]
        duration_min = result[query_type]["duration"]
        vidid = result[query_type]["id"]
        thumbnail = result[query_type]["thumbnails"][0]["url"].split("?")[0]
        return title, duration_min, thumbnail, vidid

    async def download(
        self,
        link: str,
        mystic,
        video: bool | str = None,
        videoid: bool | str = None,
        songaudio: bool | str = None,
        songvideo: bool | str = None,
        format_id: bool | str = None,
        title: bool | str = None,
    ) -> str:
        if videoid:
            link = self.base + link

        # 🔹 Try Fallen API first for audio-only (non-video) requests
        if not video and config.API_KEY and config.API_URL:
            LOGGER(__name__).info(f"[API] Attempting download via Fallen API for: {link}")
            if file_path := await self.fallen.download_track(videoid, link):
                LOGGER(__name__).info(f"[API] Successfully downloaded via API: {file_path}")
                return file_path, True  # direct = True since it's a local file

        # 🔸 Fall back to yt-dlp if API not used or failed

        @asyncify
        def audio_dl():
            cookie = self.get_cookies()
            ydl_opts = self._ytdlp_common_opts(cookie)
            ydl_opts.update({
                "format": "bestaudio[acodec=opus]/bestaudio[ext=webm]/bestaudio[ext=m4a]/bestaudio/best",
                "outtmpl": "downloads/%(id)s.%(ext)s",
                "prefer_ffmpeg": True,
                "postprocessors": [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "320",
                    }
                ],
            })
            with YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(link, download=True)

                filename = ydl.prepare_filename(info)
                filename = os.path.splitext(filename)[0] + ".mp3"

                if not os.path.exists(filename):
                    raise FileNotFoundError("Audio download failed")

                return filename

        @asyncify
        def video_dl():
            cookie = self.get_cookies()
            ydl_optssx = self._ytdlp_common_opts(cookie)
            ydl_optssx.update({
                "format": "(bestvideo[height<=?720][width<=?1280][ext=mp4])+(bestaudio)",
                "outtmpl": "downloads/%(id)s.%(ext)s",
                "prefer_ffmpeg": True,
            })
            with YoutubeDL(ydl_optssx) as x:
                info = x.extract_info(link, download=False)

                # yt-dlp may not set info['ext'] when download=False depending on
                # extractor responses / format selection. Build a safe filepath.
                def _pick_ext(i: dict) -> str:
                    return (
                        i.get("ext")
                        or (i.get("requested_downloads") or [{}])[0].get("ext")
                        or (i.get("requested_formats") or [{}])[0].get("ext")
                        or (i.get("formats") or [{}])[0].get("ext")
                        or "mp4"
                    )

                vid = info.get("id", "unknown")
                ext = _pick_ext(info)

                # Try yt-dlp's own filename resolver first
                try:
                    xyz = x.prepare_filename(info)
                except Exception:
                    xyz = os.path.join("downloads", f"{vid}.{ext}")

                if os.path.exists(xyz):
                    return xyz

                # Download now
                x.download([link])

                # After download, confirm file exists; otherwise try to locate it by ID
                if os.path.exists(xyz):
                    return xyz

                candidates = glob.glob(os.path.join("downloads", f"{vid}.*"))
                if candidates:
                    # Return the newest match
                    candidates.sort(key=lambda p: os.path.getmtime(p), reverse=True)
                    return candidates[0]

                return xyz

        @asyncify
        def song_video_dl():
            cookie = self.get_cookies()
            ydl_optssx = self._ytdlp_common_opts(cookie)
            ydl_optssx.update({
                "format": f"{format_id}+140",
                "outtmpl": os.path.join("downloads", f"%(id)s_{format_id}.%(ext)s"),
                "prefer_ffmpeg": True,
                "merge_output_format": "mp4",
            })
            with YoutubeDL(ydl_optssx) as x:
                x.download([link])
                info = x.extract_info(link, download=False)
                filename = f"{info['id']}_{format_id}.mp4"
                return os.path.join("downloads", filename)

        @asyncify
        def song_audio_dl():
            cookie = self.get_cookies()
            ydl_optssx = self._ytdlp_common_opts(cookie)
            ydl_optssx.update({
                "format": format_id,
                "outtmpl": os.path.join("downloads", f"%(id)s_{format_id}.%(ext)s"),
                "prefer_ffmpeg": True,
                "postprocessors": [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "320",
                    }
                ],
            })
            with YoutubeDL(ydl_optssx) as x:
                x.download([link])
                info = x.extract_info(link, download=False)
                filename = f"{info['id']}_{format_id}.mp3"
                return os.path.join("downloads", filename)

        if songvideo:
            return await self._run_limited(song_video_dl()), True

        elif songaudio:
            return await self._run_limited(song_audio_dl()), True

        elif video:
            if await is_on_off(config.YTDOWNLOADER):
                downloaded_file = await self._run_limited(video_dl())
                direct = True
            else:
                cookie = self.get_cookies()
                command = [
                    "yt-dlp",
                    "-g",
                    "-f",
                    "best",
                    "--extractor-args",
                    "youtube:player_client=android",
                ]
                if cookie:
                    command += ["--cookies", cookie]
                command.append(link)
                proc = await asyncio.create_subprocess_exec(
                    *command,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                stdout, stderr = await proc.communicate()
                if stdout:
                    downloaded_file = stdout.decode().split("\n")[0]
                    direct = False  # streaming URL
                else:
                    downloaded_file = await self._run_limited(video_dl())
                    direct = True
        else:
            downloaded_file = await self._run_limited(audio_dl())
            direct = True

        return downloaded_file, direct
