import aiohttp
import os
import re
from typing import Union
import yt_dlp
from pyrogram.enums import MessageEntityType
from pyrogram.types import Message
from py_yt import VideosSearch, Playlist, Recommendations

import config

from AlinaMusic import app
from AlinaMusic.logging import LOGGER
from AlinaMusic.utils.formatters import time_to_seconds
from ._api import FallenApi

DOWNLOAD_DIR = "downloads"


def _env_dir(name: str) -> str:
    value = os.environ.get(name, "").strip()
    return os.path.abspath(os.path.expanduser(value)) if value else ""


AUDIO_DOWNLOAD_PATH = _env_dir("AUDIO_DOWNLOAD_PATH")
VIDEO_DOWNLOAD_PATH = _env_dir("VIDEO_DOWNLOAD_PATH")
AUDIO_EXTENSIONS = ("webm", "m4a", "mp3", "ogg")
VIDEO_EXTENSIONS = ("mp4", "mkv", "webm")


def is_external_path(path) -> bool:
    if not path:
        return False
    full = os.path.abspath(str(path))
    for base in (AUDIO_DOWNLOAD_PATH, VIDEO_DOWNLOAD_PATH):
        if base and full.startswith(base + os.sep):
            return True
    return False


def _find_external(directory: str, video_id: str, extensions, resp=None):
    names = []
    if resp is not None:
        disposition = resp.content_disposition
        if disposition and disposition.filename:
            name = os.path.basename(disposition.filename)
            if name.startswith(video_id + "."):
                names.append(name)
    names.extend(f"{video_id}.{ext}" for ext in extensions)
    for name in names:
        path = os.path.join(directory, name)
        if os.path.isfile(path) and os.path.getsize(path) > 0:
            return path
    return None


async def _download_media(link: str, kind: str, timeout: int) -> str:
    video_id = link.split("v=")[-1].split("&")[0] if "v=" in link else link
    if not video_id or len(video_id) < 3:
        return None

    is_audio = kind == "audio"
    external = AUDIO_DOWNLOAD_PATH if is_audio else VIDEO_DOWNLOAD_PATH
    extensions = AUDIO_EXTENSIONS if is_audio else VIDEO_EXTENSIONS

    if external:
        found = _find_external(external, video_id, extensions)
        if found:
            return found

    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    file_path = os.path.join(DOWNLOAD_DIR, f"{video_id}.{'mp3' if is_audio else 'mp4'}")
    if os.path.exists(file_path) and os.path.getsize(file_path) > 0:
        return file_path

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{config.API_URL1}/download",
                params={"url": video_id, "type": kind, "api_key": config.API_KEY1},
                timeout=aiohttp.ClientTimeout(total=timeout),
            ) as resp:
                if resp.status != 200:
                    return None
                if external:
                    found = _find_external(external, video_id, extensions, resp)
                    if found:
                        return found
                with open(file_path, "wb") as f:
                    async for chunk in resp.content.iter_chunked(131072):
                        f.write(chunk)
        if os.path.exists(file_path) and os.path.getsize(file_path) > 0:
            return file_path
        return None
    except Exception:
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass
        return None


async def download_song(link: str) -> str:
    return await _download_media(link, "audio", 300)


async def download_video(link: str) -> str:
    return await _download_media(link, "video", 600)


async def _download_audio_fallen(link: str, fallen: FallenApi) -> str:
    """Download audio using Fallen API, fallback to API 2 on failure."""
    try:
        track = await fallen.get_track(link)
        if track and track.cdnurl:
            result = await fallen.download_track(track)
            if result:
                if os.path.isfile(str(result)):
                    return result
                if str(result).startswith("http"):
                    downloaded = await fallen.download_cdn(
                        str(result), track_id=track.id, platform=track.platform
                    )
                    if downloaded and os.path.isfile(str(downloaded)):
                        return downloaded
    except Exception:
        pass
    return await _download_media(link, "audio", 300)


class YouTube:
    def __init__(self):
        self.base = "https://www.youtube.com/watch?v="
        self.regex = r"(?:youtube\.com|youtu\.be)"
        self.status = "https://www.youtube.com/oembed?url="
        self.listbase = "https://youtube.com/playlist?list="
        self.reg = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")
        self.fallen = FallenApi(app)

    def _clean_autoplay_query(self, title: str) -> str:
        if not title:
            return ""
        title = re.sub(r"\[[^\]]*\]|\([^\)]*\)", " ", title)
        title = re.sub(
            r"\b(official|video|audio|lyrics?|lyrical|fullscreen|4k|hd|hq|remix|status|song|songs|music|feat\.?|ft\.?|prod\.?|visualizer)\b",
            " ",
            title,
            flags=re.IGNORECASE,
        )
        title = re.sub(r"\s+", " ", title).strip()
        return title[:100]

    def _normalize_autoplay_title(self, title: str) -> str:
        cleaned = self._clean_autoplay_query(title).lower()
        if not cleaned:
            return ""
        cleaned = re.sub(r"[^0-9a-z\u0600-\u06ff\s]", " ", cleaned)
        return re.sub(r"\s+", " ", cleaned).strip()

    def _autoplay_search_queries(self, title: str) -> list:
        base = self._clean_autoplay_query(title)
        if not base:
            return []
        return [base]

    MIXED_TITLE_PATTERN = re.compile(
        r"\b(mix|mixes|mixed|mixing|megamix|mashup|mashups|medley|compilation|"
        r"compilations|playlist|playlists|nonstop|non-stop|non stop|radio|"
        r"bestof|best\s+of|greatesthits|greatest\s+hits|fullalbum|full\s+album|"
        r"24\s*\/\s*7|looped|extended\s+mix|dj\s+set|dj\s+set)\b",
        re.IGNORECASE,
    )

    def _is_mixed_autoplay_title(self, title: str) -> bool:
        if not title:
            return True
        return bool(self.MIXED_TITLE_PATTERN.search(title))

    def _duration_to_seconds(self, duration: str) -> int:
        if duration is None:
            return 0
        if isinstance(duration, (int, float)):
            return int(duration)
        text = str(duration).strip()
        if not text or text == "None":
            return 0
        if text.isdigit():
            return int(text)
        try:
            return int(time_to_seconds(text) or 0)
        except Exception:
            return 0

    def _format_autoplay_candidate(
        self,
        result: dict,
        current_videoid: str,
        max_duration: Union[int, None] = None,
    ) -> Union[dict, None]:
        if not isinstance(result, dict):
            return None
        videoid = result.get("id")
        duration_min = result.get("duration")
        if not videoid or str(videoid) == str(current_videoid):
            return None
        duration_sec = self._duration_to_seconds(duration_min)
        if not duration_sec or duration_sec > config.DURATION_LIMIT:
            return None
        if max_duration and duration_sec > max_duration:
            return None
        title = result.get("title")
        thumbnails = result.get("thumbnails") or []
        first_thumb = (
            thumbnails[0] if isinstance(thumbnails, list) and thumbnails else None
        )
        thumb_url = (
            first_thumb.get("url") if isinstance(first_thumb, dict) else first_thumb
        )
        thumbnail = thumb_url.split("?")[0] if thumb_url else None
        if not title or not thumbnail:
            return None
        return {
            "title": title,
            "duration_min": duration_min,
            "duration_sec": duration_sec,
            "thumb": thumbnail,
            "vidid": str(videoid),
            "link": result.get("link") or f"{self.base}{videoid}",
        }

    async def exists(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        return bool(re.search(self.regex, link))

    async def url(self, message_1: Message) -> Union[str, None]:
        messages = [message_1]
        if message_1.reply_to_message:
            messages.append(message_1.reply_to_message)
        for message in messages:
            if message.entities:
                for entity in message.entities:
                    if entity.type == MessageEntityType.URL:
                        text = message.text or message.caption
                        return text[entity.offset : entity.offset + entity.length]
            elif message.caption_entities:
                for entity in message.caption_entities:
                    if entity.type == MessageEntityType.TEXT_LINK:
                        return entity.url
        return None

    async def details(self, link: str, videoid: Union[bool, str] = None):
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
            duration_sec = int(time_to_seconds(duration_min)) if duration_min else 0
        return title, duration_min, duration_sec, thumbnail, vidid

    async def title(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            return result["title"]

    async def duration(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            return result["duration"]

    async def thumbnail(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            return result["thumbnails"][0]["url"].split("?")[0]

    async def video(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        try:
            downloaded_file = await download_video(link)
            if downloaded_file:
                return 1, downloaded_file
            return 0, "Video download failed"
        except Exception as e:
            return 0, f"Video download error: {e}"

    async def playlist(self, link, limit, user_id, videoid: Union[bool, str] = None):
        if videoid:
            link = self.listbase + link
        if "&" in link:
            link = link.split("&")[0]
        try:
            plist = await Playlist.get(link)
        except Exception:
            return []
        videos = plist.get("videos") or []
        ids = []
        for data in videos[:limit]:
            if not data:
                continue
            vid = data.get("id")
            if not vid:
                continue
            ids.append(vid)
        return ids

    async def track(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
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

    async def _pick_autoplay_candidate(
        self,
        candidates,
        current_videoid: str,
        max_duration: Union[int, None],
        banned_ids: set,
        banned_titles: set,
        seed_tokens: set = None,
        seed_artist_tokens: set = None,
        seed_song_tokens: set = None,
    ) -> Union[dict, None]:
        valid = []
        seen = set(banned_titles)
        resolved = 0
        for candidate in candidates or []:
            if not isinstance(candidate, dict):
                continue
            candidate_id = str(candidate.get("id") or "").strip()
            if not candidate_id or candidate_id in banned_ids:
                continue
            if self._is_mixed_autoplay_title(candidate.get("title") or ""):
                continue
            normalized = self._normalize_autoplay_title(candidate.get("title") or "")
            if normalized and normalized in seen:
                continue
            formatted = self._format_autoplay_candidate(
                candidate, current_videoid, max_duration
            )
            if not formatted and resolved < 5:
                resolved += 1
                try:
                    (
                        resolved_title,
                        duration_min,
                        duration_sec,
                        thumbnail,
                        resolved_videoid,
                    ) = await self.details(candidate_id, videoid=True)
                except Exception:
                    continue
                if (
                    not resolved_videoid
                    or str(resolved_videoid) != candidate_id
                    or not duration_sec
                    or duration_sec > config.DURATION_LIMIT
                    or (max_duration and duration_sec > max_duration)
                ):
                    continue
                if self._is_mixed_autoplay_title(resolved_title):
                    continue
                normalized = self._normalize_autoplay_title(resolved_title)
                if normalized and normalized in seen:
                    continue
                formatted = {
                    "title": resolved_title,
                    "duration_min": duration_min,
                    "duration_sec": duration_sec,
                    "thumb": thumbnail,
                    "vidid": str(resolved_videoid),
                    "link": f"{self.base}{resolved_videoid}",
                }
            if not formatted:
                continue
            if normalized:
                seen.add(normalized)
            valid.append(formatted)
        if not valid:
            return None
        if seed_artist_tokens or seed_song_tokens:

            def _similarity(item):
                tokens = set(self._normalize_autoplay_title(item["title"]).split())
                artist_hits = len(tokens & (seed_artist_tokens or set()))
                song_hits = len(tokens & (seed_song_tokens or set()))
                song_share = 0
                if seed_song_tokens:
                    song_share = song_hits / len(seed_song_tokens)
                same_song = song_share >= 0.7
                return (-1 if same_song else 0, artist_hits, -song_hits)

            valid.sort(key=_similarity, reverse=True)
        elif seed_tokens:

            def _similarity(item):
                tokens = set(self._normalize_autoplay_title(item["title"]).split())
                return len(tokens & seed_tokens)

            valid.sort(key=_similarity, reverse=True)
        return valid[0]

    async def autoplay(
        self,
        videoid: str,
        title: str = "",
        max_duration: Union[int, None] = None,
        exclude_ids=None,
        exclude_titles=None,
    ) -> Union[dict, None]:
        banned_ids = {str(v) for v in (exclude_ids or ()) if v}
        banned_ids.add(str(videoid or ""))
        banned_titles = set()
        for value in exclude_titles or ():
            normalized = self._normalize_autoplay_title(value)
            if normalized:
                banned_titles.add(normalized)
        seed_title = self._normalize_autoplay_title(title)
        seed_tokens = set(seed_title.split()) if seed_title else set()
        seed_artist_tokens = set()
        seed_song_tokens = set()
        if seed_title:
            banned_titles.add(seed_title)
            parts = re.split(r"\s+[-|\u2013]\s+", self._clean_autoplay_query(title))
            if len(parts) > 1 and len(parts[0].strip()) > 2:
                seed_artist_tokens = set(
                    self._normalize_autoplay_title(parts[0]).split()
                )
                seed_song_tokens = set(self._normalize_autoplay_title(parts[1]).split())
            else:
                seed_song_tokens = seed_tokens

        candidates = []

        if videoid and Recommendations is not None:
            try:
                related = getattr(Recommendations, "get_related", None) or getattr(
                    Recommendations, "getRelated", None
                )
                if related is not None:
                    data = await related(f"{self.base}{videoid}", timeout=5)
                    if isinstance(data, dict):
                        candidates = (
                            data.get("result")
                            or data.get("related")
                            or data.get("videos")
                            or []
                        )
                    elif isinstance(data, list):
                        candidates = data
            except Exception as err:
                LOGGER(__name__).warning(
                    "Autoplay recommendations failed for %s: %s", videoid, err
                )

        picked = await self._pick_autoplay_candidate(
            candidates,
            videoid,
            max_duration,
            banned_ids,
            banned_titles,
            seed_tokens,
            seed_artist_tokens,
            seed_song_tokens,
        )
        if picked:
            return picked

        for query in self._autoplay_search_queries(title):
            try:
                search = VideosSearch(query, limit=15)
                results = (await search.next()).get("result", [])
            except Exception as err:
                LOGGER(__name__).warning(
                    "Autoplay fallback search failed for %s: %s", query, err
                )
                continue
            picked = await self._pick_autoplay_candidate(
                results,
                videoid,
                max_duration,
                banned_ids,
                banned_titles,
                seed_tokens,
                seed_artist_tokens,
                seed_song_tokens,
            )
            if picked:
                return picked
        return None

    async def formats(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        ytdl_opts = {"quiet": True}
        ydl = yt_dlp.YoutubeDL(ytdl_opts)
        with ydl:
            formats_available = []
            r = ydl.extract_info(link, download=False)
            for format in r["formats"]:
                try:
                    if "dash" not in str(format["format"]).lower():
                        formats_available.append(
                            {
                                "format": format["format"],
                                "filesize": format.get("filesize"),
                                "format_id": format["format_id"],
                                "ext": format["ext"],
                                "format_note": format["format_note"],
                                "yturl": link,
                            }
                        )
                except Exception:
                    continue
        return formats_available, link

    async def slider(
        self, link: str, query_type: int, videoid: Union[bool, str] = None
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
        video: Union[bool, str] = None,
        videoid: Union[bool, str] = None,
        songaudio: Union[bool, str] = None,
        songvideo: Union[bool, str] = None,
        format_id: Union[bool, str] = None,
        title: Union[bool, str] = None,
    ) -> str:
        if videoid:
            link = self.base + link
        try:
            if songaudio or songvideo:
                # Song command: always use API 2
                kind = "video" if songvideo else "audio"
                downloaded_file = await _download_media(
                    link, kind, 600 if songvideo else 300
                )
            elif video:
                # Streaming video: use API 2
                downloaded_file = await download_video(link)
            else:
                # Streaming audio: use Fallen API
                downloaded_file = await _download_audio_fallen(link, self.fallen)
            if downloaded_file:
                return downloaded_file, True
            return None, False
        except Exception:
            return None, False

    async def close(self):
        await self.fallen.close()
