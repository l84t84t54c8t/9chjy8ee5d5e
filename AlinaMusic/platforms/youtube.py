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
from pathlib import Path
from typing import Union, Optional

from async_lru import alru_cache
from py_yt import VideosSearch
from pyrogram.errors import FloodWait
from pyrogram.enums import MessageEntityType
from pyrogram.types import Message
from yt_dlp import YoutubeDL

import config
from AlinaMusic.logging import LOGGER
from AlinaMusic.platforms._httpx import HttpxClient
from AlinaMusic.utils.database import is_on_off
from AlinaMusic.utils.decorators import asyncify
from AlinaMusic.utils.formatters import seconds_to_min, time_to_seconds
from config import API_URL, API_KEY, cookies

NOTHING = {"cookies_dead": None}


class YouTubeUtils:
    @staticmethod
    async def download_with_api(
            video_id: str, is_video: bool = False
    ) -> Optional[Path]:
        """
        Download audio using the API.
        """
        if API_URL is None or API_KEY is None:
            return None
        if video_id is None:
            LOGGER(__name__).warning("Video ID is None")
            return None

        from AlinaMusic import app

        video_url = f"https://www.youtube.com/watch?v={video_id}"

        if re.match("^https?://", video_id):
            video_url = video_id

        get_track = await HttpxClient().make_request(
            f"{API_URL}/track?url={video_url}&video={is_video}"
        )
        if not get_track:
            LOGGER(__name__).error(f"Response from API is empty")
            return None

        cdn_url = get_track.get("cdnurl")
        if not cdn_url:
            LOGGER(__name__).error("CDN URL not found in response")
            return None

        if not re.match(r"https:\/\/t\.me\/([a-zA-Z0-9_]{5,})\/(\d+)", cdn_url):
            dl = await HttpxClient().download_file(cdn_url)
            return dl.file_path if dl.success else None

        try:
            msg = await app.get_messages(message_ids=cdn_url)
            if not msg:
                LOGGER(__name__).error("Message not found in pyrogram channel")
                return None
            path = await msg.download()
            return path
        except FloodWait as e:
            await asyncio.sleep(e.value + 1)
            return await YouTubeUtils.download_with_api(video_id)
        except Exception as e:
            LOGGER(__name__).error(f"Error getting message from pyrogram channel: {e}")
            return None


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
        self.regex = r"(?:youtube\.com|youtu\.be)"
        self.status = "https://www.youtube.com/oembed?url="
        self.listbase = "https://youtube.com/playlist?list="
        self.reg = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")

    async def exists(self, link: str, videoid: bool | str = None):
        if videoid:
            link = self.base + link
        if re.search(self.regex, link):
            return True
        else:
            return False

    @property
    def use_fallback(self):
        return NOTHING["cookies_dead"] is True

    @use_fallback.setter
    def use_fallback(self, value):
        if NOTHING["cookies_dead"] is None:
            NOTHING["cookies_dead"] = value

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
        return text[offset: offset + length]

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
        if dl := await YouTubeUtils.download_with_api(link, True):
            return True, str(dl)

        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        cmd = [
            "yt-dlp",
            f"--cookies",
            cookies(),
            "-g",
            "-f",
            "best[height<=?720][width<=?1280]",
            f"{link}",
        ]
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()
        if stdout:
            return 1, stdout.decode().split("\n")[0]
        else:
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

        # Initialize variables with default values
        title = None
        duration_min = None
        vidid = None
        yturl = None
        thumbnail = None

        try:
            results = VideosSearch(link, limit=1)
            search_results = await results.next()
            if search_results["result"]:
                result = search_results["result"][0]
                title = result.get("title", "Unknown Title")
                duration_min = result.get("duration", "0:00")
                vidid = result.get("id", "")
                yturl = result.get("link", link)
                thumbnail = result.get("thumbnails", [{}])[0].get("url", "").split("?")[0]

            track_details = {
                "title": title or "Unknown Title",
                "link": yturl or link,
                "vidid": vidid or "",
                "duration_min": duration_min or "0:00",
                "thumb": thumbnail or "",
            }
            return track_details, vidid or ""
        except Exception as e:
            LOGGER(__name__).warning(f"VideosSearch failed for {link}, falling back to yt-dlp: {e}")
            return await self._track(link)

    @asyncify
    def _track(self, q):
        options = {
            "format": "best",
            "noplaylist": True,
            "quiet": True,
            "extract_flat": "in_playlist",
            "cookiefile": f"{cookies()}",
        }
        try:
            with YoutubeDL(options) as ydl:
                info_dict = ydl.extract_info(f"ytsearch: {q}", download=False)

                # Check if we have entries and they're not empty
                entries = info_dict.get("entries", [])
                if not entries:
                    LOGGER(__name__).warning(f"No entries found for: {q}")
                    # Return default track details
                    return {
                        "title": "Unknown Title",
                        "link": f"https://www.youtube.com/results?search_query={q.replace(' ', '+')}",
                        "vidid": "",
                        "duration_min": "0:00",
                        "thumb": "",
                    }, ""

                details = entries[0]
                info = {
                    "title": details.get("title", "Unknown Title"),
                    "link": details.get("url", f"https://www.youtube.com/results?search_query={q.replace(' ', '+')}"),
                    "vidid": details.get("id", ""),
                    "duration_min": (
                        seconds_to_min(details["duration"])
                        if details.get("duration") and details["duration"] != 0
                        else "0:00"
                    ),
                    "thumb": details.get("thumbnails", [{}])[0].get("url", "") if details.get("thumbnails") else "",
                }
                return info, details.get("id", "")
        except Exception as e:
            LOGGER(__name__).error(f"Error in _track for {q}: {e}")
            # Return default values to prevent complete failure
            return {
                "title": "Unknown Title",
                "link": f"https://www.youtube.com/results?search_query={q.replace(' ', '+')}",
                "vidid": "",
                "duration_min": "0:00",
                "thumb": "",
            }, ""
        

    @alru_cache(maxsize=None)
    @asyncify
    def formats(self, link: str, videoid: bool | str = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]

        ytdl_opts = {
            "quiet": True,
            "cookiefile": f"{cookies()}",
        }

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

        @asyncify
        def audio_dl():
            ydl_optssx = {
                "format": "bestaudio[ext=m4a]/bestaudio[ext=mp4]/bestaudio[ext=webm]/bestaudio/best",
                "outtmpl": "downloads/%(id)s.%(ext)s",
                "geo_bypass": True,
                "noplaylist": True,
                "nocheckcertificate": True,
                "quiet": True,
                "no_warnings": True,
                "cookiefile": f"{cookies()}",
                "prefer_ffmpeg": True,
            }

            with YoutubeDL(ydl_optssx) as x:
                info = x.extract_info(link, False)
                xyz = os.path.join("downloads", f"{info['id']}.{info['ext']}")
                if os.path.exists(xyz):
                    return xyz
                x.download([link])
                return xyz

        @asyncify
        def video_dl():
            ydl_optssx = {
                "format": "bestvideo[ext=mp4][height<=1080]+bestaudio[ext=m4a]/best[ext=mp4][height<=1080]",
                "outtmpl": "downloads/%(id)s.%(ext)s",
                "geo_bypass": True,
                "noplaylist": True,
                "nocheckcertificate": True,
                "quiet": True,
                "no_warnings": True,
                "prefer_ffmpeg": True,
                "cookiefile": f"{cookies()}",
            }

            with YoutubeDL(ydl_optssx) as x:
                info = x.extract_info(link, False)
                xyz = os.path.join("downloads", f"{info['id']}.{info['ext']}")
                if os.path.exists(xyz):
                    return xyz
                x.download([link])
                return xyz

        @asyncify
        def song_video_dl():
            ydl_optssx = {
                "format": f"{format_id}+140",
                "outtmpl": os.path.join("downloads", f"%(id)s_{format_id}.%(ext)s"),
                "geo_bypass": True,
                "noplaylist": True,
                "nocheckcertificate": True,
                "quiet": True,
                "no_warnings": True,
                "prefer_ffmpeg": True,
                "merge_output_format": "mp4",
                "cookiefile": f"{cookies()}",
            }

            with YoutubeDL(ydl_optssx) as x:
                info = x.extract_info(link)
                filename = f"{info['id']}_{format_id}.mp4"
                file_path = os.path.join("downloads", filename)
                return file_path

        @asyncify
        def song_audio_dl():
            ydl_optssx = {
                "format": format_id,
                "outtmpl": os.path.join("downloads", f"%(id)s_{format_id}.%(ext)s"),
                "geo_bypass": True,
                "noplaylist": True,
                "nocheckcertificate": True,
                "quiet": True,
                "no_warnings": True,
                "prefer_ffmpeg": True,
                "postprocessors": [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "192",
                    }
                ],
                "cookiefile": f"{cookies()}",
            }

            with YoutubeDL(ydl_optssx) as x:
                info = x.extract_info(link)
                filename = f"{info['id']}_{format_id}.mp3"
                file_path = os.path.join("downloads", filename)
                return file_path

        if songvideo:
            if dl := await YouTubeUtils.download_with_api(link, True):
                return str(dl), True
            return await song_video_dl()

        elif songaudio:
            if dl := await YouTubeUtils.download_with_api(link):
                return str(dl), True
            return await song_audio_dl()

        elif video:

            if await is_on_off(config.YTDOWNLOADER):
                direct = True
                downloaded_file = await video_dl()
            else:
                if dl := await YouTubeUtils.download_with_api(link, True):
                    return str(dl), direct

                command = [
                    "yt-dlp",
                    f"--cookies",
                    cookies(),
                    "-g",
                    "-f",
                    "best",
                    link,
                ]

                proc = await asyncio.create_subprocess_exec(
                    *command,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                stdout, stderr = await proc.communicate()

                if stdout:
                    downloaded_file = stdout.decode().split("\n")[0]
                    direct = None
                else:
                    downloaded_file = await video_dl()
                    direct = True
        else:

            direct = True
            if dl := await YouTubeUtils.download_with_api(link):
                return str(dl), direct

            downloaded_file = await audio_dl()

        return downloaded_file, direct
