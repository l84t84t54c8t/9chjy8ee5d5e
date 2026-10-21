#
# Copyright (C) 2024-2025 by TheTeamVivek@Github, < https://github.com/TheTeamVivek >.
#
# This file is part of < https://github.com/TheTeamVivek/YukkiMusic > project,
# and is released under the MIT License.
# Please see < https://github.com/TheTeamVivek/YukkiMusic/blob/master/LICENSE >
#
# All rights reserved.

import os as _os
import re as _re
import sys as _sys
from pathlib import Path

import dotenv as _dotenv
from pyrogram import filters as _flt

_dotenv.load_dotenv()


def is_bool(value: str) -> bool:
    return str(value).lower() in ["true", "yes"]


def parse_list(text: str, sep: str = ",") -> list[str]:
    if not text:
        text = ""
    return [v.strip() for v in str(text).strip("'\"").split(sep) if v.strip()]


def getenv(key, default=None):
    value = default
    if v := _os.getenv(key):
        value = v
    return value


# Get it from my.telegram.org

API_ID = int(getenv("API_ID", ""))

API_HASH = getenv("API_HASH")


# Get it from @Botfather in Telegram.
BOT_TOKEN = getenv("BOT_TOKEN")


# Database to save your chats and stats... Get MongoDB:-  https://telegra.ph/How-To-get-Mongodb-URI-04-06
DB_NAME = "AlinaDB"

MONGO_DB_URI = getenv("MONGO_DB_URI", None)

# Your cookies pasted link on batbin.me
# you can skip if you are adding cookies
# manually in config/cookies dir

COOKIES_URL = [
    url for url in getenv("COOKIES_URL", "").split(" ")
    if url and "batbin.me" in url
]

CLEANMODE_DELETE_MINS = int(
    getenv("CLEANMODE_MINS", "9999")
)  # Remember to give value in Minute


# Custom max audio(music) duration for voice chat. set DURATION_LIMIT in variables with your own time(mins), Default to 60 mins.

DURATION_LIMIT_MIN = int(
    getenv("DURATION_LIMIT", "999999")
)  # Remember to give value in Minutes

# Time zone (iraq)
TIME_ZONE = "Asia/Baghdad"


EXTRA_PLUGINS = is_bool(getenv("EXTRA_PLUGINS", "True"))

# Fill False if you Don't want to load extra plugins


EXTRA_PLUGINS_REPO = getenv(
    "EXTRA_PLUGINS_REPO",
    "https://github.com/l84t84t54c8t/Extra-Plugin",
)
# Fill here the external plugins repo where plugins that you want to load


# Duration Limit for downloading Songs in MP3 or MP4 format from bot
SONG_DOWNLOAD_DURATION = int(
    getenv("SONG_DOWNLOAD_DURATION_LIMIT", "999")
)  # Remember to give value in Minutes


# You'll need a Group ID or USERNAME for this.
LOG_GROUP_ID = getenv("LOG_GROUP_ID", "").strip()

# Group_Bot
GROUP_BOT = int(getenv("GROUP_BOT", "-1001962701094"))


# join
MUST_JOIN = getenv("MUST_JOIN", "EHS4SS")
MUST_JOIN2 = getenv("MUST_JOIN2", "GroupAlina")

CHANNEL = "https://t.me/EHS4SS"
GROUP = "https://t.me/GroupAlina"


# Your User ID.
OWNER_ID = list(
    map(int, getenv("OWNER_ID", "833360381").split())
)  # Input type must be interger

# Owner Username
OWNER_USERNAME = getenv("OWNER_USERNAME", "IQ7amo")
USER_OWNER = getenv("USER_OWNER", "IQ7amo")


# Api for playing song
API_URL = getenv("API_URL")
API_KEY = getenv("API_KEY")

# Api for video downloads
API_URL1 = getenv("API_URL1")
API_KEY1 = getenv("API_KEY1")

# Dir
DOWNLOADS_DIR = Path("downloads")

# ARQ
ARQ_API_URL = getenv("ARQ_API_URL")
ARQ_API_KEY = getenv("ARQ_API_KEY")

# Get it from http://dashboard.heroku.com/account
HEROKU_API_KEY = getenv("HEROKU_API_KEY")

# You have to Enter the app name which you gave to identify your  Music Bot in Heroku.
HEROKU_APP_NAME = getenv("HEROKU_APP_NAME")


# For customized or modified Repository
UPSTREAM_REPO = getenv(
    "UPSTREAM_REPO",
    "https://github.com/l84t84t54c8t/9chjy8ee5d5e",
)
UPSTREAM_BRANCH = getenv("UPSTREAM_BRANCH", "master")

# GIT TOKEN ( if your edited repo is private)
GIT_TOKEN = getenv(
    "GIT_TOKEN",
    "",
)


# Only  Links formats are  accepted for this Var value.
SUPPORT_CHANNEL = getenv(
    "SUPPORT_CHANNEL", "https://t.me/MGIMT"
)  # Example:- https://t.me/MGIMT
SUPPORT_GROUP = getenv(
    "SUPPORT_GROUP", "https://t.me/GroupAlina"
)  # Example:- https://t.me/GroupAlina
# Channel owner
OWNER_CHANNEL = getenv("OWNER_CHANNEL", "https://t.me/EHS4SS")

SUPPORT_CHAT = getenv(
    "SUPPORT_GROUP", "https://t.me/GroupAlina"
)  # Example:- https://t.me/GroupAlina


# Set it in True if you want to leave your assistant after a certain amount of time. [Set time via AUTO_LEAVE_ASSISTANT_TIME]
AUTO_LEAVING_ASSISTANT = is_bool(getenv("AUTO_LEAVING_ASSISTANT", "False"))

# Time after which you're assistant account will leave chats automatically.
AUTO_LEAVE_ASSISTANT_TIME = int(
    getenv("ASSISTANT_LEAVE_TIME", 5800)
)  # Remember to give value in Seconds


# Set it true if you want your bot to be private only [You'll need to allow CHAT_ID via /authorize command then only your bot will play music in that chat.]
PRIVATE_BOT_MODE = is_bool(getenv("PRIVATE_BOT_MODE", "False"))


# Time sleep duration For Youtube Downloader
YOUTUBE_DOWNLOAD_EDIT_SLEEP = int(getenv("YOUTUBE_EDIT_SLEEP", "3"))

# Time sleep duration For Telegram Downloader
TELEGRAM_DOWNLOAD_EDIT_SLEEP = int(getenv("TELEGRAM_EDIT_SLEEP", "5"))


# Your Github Repo.. Will be shown on /start Command
GITHUB_REPO = getenv("GITHUB_REPO", "https://github.com/IQ7amo")


# Spotify Client.. Get it from https://developer.spotify.com/dashboard
SPOTIFY_CLIENT_ID = getenv("SPOTIFY_CLIENT_ID", "19609edb1b9f4ed7be0c8c1342039362")
SPOTIFY_CLIENT_SECRET = getenv(
    "SPOTIFY_CLIENT_SECRET", "409e31d3ddd64af08cfcc3b0f064fcbe"
)


# Maximum number of video calls allowed on bot. You can later set it via /set_video_limit on telegram
VIDEO_STREAM_LIMIT = int(getenv("VIDEO_STREAM_LIMIT", "999"))


# Maximum Limit Allowed for users to save playlists on bot's server
SERVER_PLAYLIST_LIMIT = int(getenv("SERVER_PLAYLIST_LIMIT", "25"))

# MaximuM limit for fetching playlist's track from youtube, spotify, apple links.
PLAYLIST_FETCH_LIMIT = int(getenv("PLAYLIST_FETCH_LIMIT", "25"))


# Telegram audio  and video file size limit

TG_AUDIO_FILESIZE_LIMIT = int(
    getenv("TG_AUDIO_FILESIZE_LIMIT", "4294967296")
)  # Remember to give value in bytes

TG_VIDEO_FILESIZE_LIMIT = int(
    getenv("TG_VIDEO_FILESIZE_LIMIT", "4294967296")
)  # Remember to give value in bytes

# Chceckout https://www.gbmb.org/mb-to-bytes  for converting mb to bytes


# If you want your bot to setup the commands automatically in the bot's menu set it to true.
# Refer to https://i.postimg.cc/Bbg3LQTG/image.png
SET_CMDS = is_bool(getenv("SET_CMDS", "False"))


# You'll need a Pyrogram String Session for these vars. See config/README.md for more information.
# Get the environment variable with a default value of an empty
STRING_SESSIONS = parse_list(getenv("STRING_SESSIONS", ""))

#  __     ___    _ _  ___  _______   __  __ _    _  _____ _____ _____
#  \ \   / / |  | | |/ / |/ /_   _| |  \/  | |  | |/ ____|_   _/ ____|
#   \ \_/ /| |  | | ' /| ' /  | |   | \  / | |  | | (___   | || |
#    \   / | |  | |  < |  <   | |   | |\/| | |  | |\___ \  | || |
#     | |  | |__| | . \| . \ _| |_  | |  | | |__| |____) |_| || |____
#     |_|   \____/|_|\_\_|\_\_____| |_|  |_|\____/|_____/|_____\_____|


# DONT TOUCH or EDIT codes after this line

# Anti-NSFW Detection Settings
NSFW_MODEL_NAME = getenv("NSFW_MODEL_NAME", "Falconsai/nsfw_image_detection")
NSFW_THRESHOLD = float(getenv("NSFW_THRESHOLD", "0.85"))
NSFW_TORCH_DEVICE = getenv("NSFW_TORCH_DEVICE", "auto")
NSFW_TORCH_NUM_THREADS = int(getenv("NSFW_TORCH_NUM_THREADS", "0"))
NSFW_MAX_IMAGE_SIZE_MB = int(getenv("NSFW_MAX_IMAGE_SIZE_MB", "10"))
NSFW_MAX_VIDEO_SIZE_MB = int(getenv("NSFW_MAX_VIDEO_SIZE_MB", "50"))
NSFW_MAX_VIDEO_FRAMES = int(getenv("NSFW_MAX_VIDEO_FRAMES", "8"))
NSFW_VIDEO_FRAME_INTERVAL = float(getenv("NSFW_VIDEO_FRAME_INTERVAL", "2.0"))
NSFW_DOWNLOAD_TIMEOUT = int(getenv("NSFW_DOWNLOAD_TIMEOUT", "30"))
NSFW_PROCESSING_TIMEOUT = int(getenv("NSFW_PROCESSING_TIMEOUT", "60"))
NSFW_INFERENCE_CONCURRENCY = int(getenv("NSFW_INFERENCE_CONCURRENCY", "2"))
NSFW_SAFE_CACHE_TTL_SECONDS = int(getenv("NSFW_SAFE_CACHE_TTL_SECONDS", "86400"))

# NSFW Fallback (online API)
NSFW_FALLBACK_ENABLED = is_bool(getenv("NSFW_FALLBACK_ENABLED", "False"))
NSFW_FALLBACK_PROVIDER = getenv("NSFW_FALLBACK_PROVIDER", "huggingface")
NSFW_FALLBACK_URL = getenv("NSFW_FALLBACK_URL", "")
NSFW_FALLBACK_THRESHOLD = float(getenv("NSFW_FALLBACK_THRESHOLD", "0.85"))
NSFW_FALLBACK_TIMEOUT = int(getenv("NSFW_FALLBACK_TIMEOUT", "15"))
NSFW_FALLBACK_MIN_LOCAL_SCORE = float(getenv("NSFW_FALLBACK_MIN_LOCAL_SCORE", "0.3"))

REPLICATE_API_TOKEN = getenv("REPLICATE_API_TOKEN")  # optional
REPLICATE_API_TOKENS = getenv("REPLICATE_API_TOKENS", "")  # optional comma-separated pool
GENVID_USE_PUBLIC_FALLBACKS = getenv("GENVID_USE_PUBLIC_FALLBACKS", "0")
HF_TOKEN = getenv("HF_TOKEN")  # optional
HF_TOKENS = getenv("HF_TOKENS", "")  # optional comma-separated pool
OCR_SPACE_API_KEY = getenv("OCR_SPACE_API_KEY", "helloworld")  # optional shared free key
ELITE_LLM_API_BASE = getenv("ELITE_LLM_API_BASE", "https://elite-llms.vercel.app/v1")
ELITE_LLM_API_KEY = getenv("ELITE_LLM_API_KEY", "theelitekey")

BANNED_USERS = _flt.user()
YTDOWNLOADER = 1
LOG = 2
PLAY = 3
PROTECTION = 4
LOG_FILE_NAME = "logs.txt"
adminlist = {}
lyrical = {}
chatstats = {}
userstats = {}
clean = {}

autoclean = []


# Images

START_IMG_URL = getenv(
    "START_IMG_URL",
    "https://iili.io/BDmejNs.png",
)

PING_IMG_URL = getenv(
    "PING_IMG_URL",
    "https://iili.io/BDmejNs.png",
)

PLAYLIST_IMG_URL = getenv(
    "PLAYLIST_IMG_URL",
    "https://iili.io/BDmejNs.png",
)

GLOBAL_IMG_URL = getenv(
    "GLOBAL_IMG_URL",
    "https://telegra.ph/file/de1db74efac1770b1e8e9.jpg",
)

STATS_IMG_URL = getenv(
    "STATS_IMG_URL",
    "https://iili.io/BDmejNs.png",
)

TELEGRAM_AUDIO_URL = getenv(
    "TELEGRAM_AUDIO_URL",
    "https://iili.io/BDmejNs.png",
)

TELEGRAM_VIDEO_URL = getenv(
    "TELEGRAM_VIDEO_URL",
    "https://iili.io/BDmejNs.png",
)

STREAM_IMG_URL = getenv(
    "STREAM_IMG_URL",
    "https://iili.io/BDmejNs.png",
)

SOUNCLOUD_IMG_URL = getenv(
    "SOUNCLOUD_IMG_URL",
    "https://envs.sh/nAD.jpg",
)

YOUTUBE_IMG_URL = getenv(
    "YOUTUBE_IMG_URL",
    "https://iili.io/BDmejNs.png",
)

SPOTIFY_ARTIST_IMG_URL = getenv(
    "SPOTIFY_ARTIST_IMG_URL",
    "https://iili.io/BDmejNs.png",
)

SPOTIFY_ALBUM_IMG_URL = getenv(
    "SPOTIFY_ALBUM_IMG_URL",
    "https://iili.io/BDmejNs.png",
)

SPOTIFY_PLAYLIST_IMG_URL = getenv(
    "SPOTIFY_PLAYLIST_IMG_URL",
    "https://iili.io/BDmejNs.png",
)


def time_to_seconds(time):
    stringt = str(time)
    return sum(int(x) * 60**i for i, x in enumerate(reversed(stringt.split(":"))))


def seconds_to_time(seconds):
    minutes = seconds // 60
    remaining_seconds = seconds % 60
    return f"{minutes:02d}:{remaining_seconds:02d}"


DURATION_LIMIT = int(time_to_seconds(f"{DURATION_LIMIT_MIN}:00"))
SONG_DOWNLOAD_DURATION_LIMIT = int(time_to_seconds(f"{SONG_DOWNLOAD_DURATION}:00"))

# Check if LOG_GROUP_ID is a numeric ID
if LOG_GROUP_ID.lstrip("-").isdigit():
    LOG_GROUP_ID = int(LOG_GROUP_ID)

if SUPPORT_CHANNEL:
    if not _re.match("(?:http|https)://", SUPPORT_CHANNEL):
        print(
            "[ERROR] - Your SUPPORT_CHANNEL url is wrong. Please ensure that it starts with https://"
        )
        _sys.exit()

if SUPPORT_GROUP:
    if not _re.match("(?:http|https)://", SUPPORT_GROUP):
        print(
            "[ERROR] - Your SUPPORT_GROUP url is wrong. Please ensure that it starts with https://"
        )
        _sys.exit()

if UPSTREAM_REPO:
    if not _re.match("(?:http|https)://", UPSTREAM_REPO):
        print(
            "[ERROR] - Your UPSTREAM_REPO url is wrong. Please ensure that it starts with https://"
        )
        _sys.exit()

if GITHUB_REPO:
    if not _re.match("(?:http|https)://", GITHUB_REPO):
        print(
            "[ERROR] - Your GITHUB_REPO url is wrong. Please ensure that it starts with https://"
        )
        _sys.exit()


if PING_IMG_URL:
    if PING_IMG_URL != "https://iili.io/BDmejNs.png":
        if not _re.match("(?:http|https)://", PING_IMG_URL):
            print(
                "[ERROR] - Your PING_IMG_URL url is wrong. Please ensure that it starts with https://"
            )
            _sys.exit()

if PLAYLIST_IMG_URL:
    if PLAYLIST_IMG_URL != "https://iili.io/BDmejNs.png":
        if not _re.match("(?:http|https)://", PLAYLIST_IMG_URL):
            print(
                "[ERROR] - Your PLAYLIST_IMG_URL url is wrong. Please ensure that it starts with https://"
            )
            _sys.exit()

if GLOBAL_IMG_URL:
    if GLOBAL_IMG_URL != "https://telegra.ph/file/de1db74efac1770b1e8e9.jpg":
        if not _re.match("(?:http|https)://", GLOBAL_IMG_URL):
            print(
                "[ERROR] - Your GLOBAL_IMG_URL url is wrong. Please ensure that it starts with https://"
            )
            _sys.exit()


if STATS_IMG_URL:
    if STATS_IMG_URL != "https://iili.io/BDmejNs.png":
        if not _re.match("(?:http|https)://", STATS_IMG_URL):
            print(
                "[ERROR] - Your STATS_IMG_URL url is wrong. Please ensure that it starts with https://"
            )
            _sys.exit()


if TELEGRAM_AUDIO_URL:
    if TELEGRAM_AUDIO_URL != "https://iili.io/BDmejNs.png":
        if not _re.match("(?:http|https)://", TELEGRAM_AUDIO_URL):
            print(
                "[ERROR] - Your TELEGRAM_AUDIO_URL url is wrong. Please ensure that it starts with https://"
            )
            _sys.exit()


if STREAM_IMG_URL:
    if STREAM_IMG_URL != "https://iili.io/BDmejNs.png":
        if not _re.match("(?:http|https)://", STREAM_IMG_URL):
            print(
                "[ERROR] - Your STREAM_IMG_URL url is wrong. Please ensure that it starts with https://"
            )
            _sys.exit()


if SOUNCLOUD_IMG_URL:
    if SOUNCLOUD_IMG_URL != "https://telegra.ph/file/7645d1e04021323c21db9.jpg":
        if not _re.match("(?:http|https)://", SOUNCLOUD_IMG_URL):
            print(
                "[ERROR] - Your SOUNCLOUD_IMG_URL url is wrong. Please ensure that it starts with https://"
            )
            _sys.exit()

if YOUTUBE_IMG_URL:
    if YOUTUBE_IMG_URL != "https://iili.io/BDmejNs.png":
        if not _re.match("(?:http|https)://", YOUTUBE_IMG_URL):
            print(
                "[ERROR] - Your YOUTUBE_IMG_URL url is wrong. Please ensure that it starts with https://"
            )
            _sys.exit()


if TELEGRAM_VIDEO_URL:
    if TELEGRAM_VIDEO_URL != "https://iili.io/BDmejNs.png":
        if not _re.match("(?:http|https)://", TELEGRAM_VIDEO_URL):
            print(
                "[ERROR] - Your TELEGRAM_VIDEO_URL url is wrong. Please ensure that it starts with https://"
            )
            _sys.exit()
