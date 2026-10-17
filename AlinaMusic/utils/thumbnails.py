#
# Copyright (C) 2025 by TheTeamVivek@Github, < https://github.com/TheTeamVivek >.
#
# This file is part of < https://github.com/TheTeamVivek/YukkiMusic > project,
# and is released under the MIT License .
# Please see < https://github.com/TheTeamVivek/YukkiMusic/blob/master/LICENSE >
#
# All rights reserved.
#

import asyncio
import math
import os
import re
from io import BytesIO

import httpx
from aiofiles.os import path as aiopath
from gpytranslate import Translator
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
from py_yt import VideosSearch

from AlinaMusic import LOGGER

translator = Translator()
FALLBACK_LOCAL_THUMB = "assets/upic.png"


def changeImageSize(maxWidth, maxHeight, image):
    widthRatio = maxWidth / image.size[0]
    heightRatio = maxHeight / image.size[1]
    newWidth = int(widthRatio * image.size[0])
    newHeight = int(heightRatio * image.size[1])
    newImage = image.resize((newWidth, newHeight))
    return newImage


def truncate(text):
    words = text.split(" ")
    text1 = ""
    text2 = ""
    for i in words:
        if len(text1) + len(i) < 30:
            text1 += " " + i
        elif len(text2) + len(i) < 30:
            text2 += " " + i

    text1 = text1.strip()
    text2 = text2.strip()
    return [text1, text2]


def crop_center_circle(img, output_size, border, crop_scale=1.5):
    half_the_width = img.size[0] / 2
    half_the_height = img.size[1] / 2
    larger_size = int(output_size * crop_scale)
    img = img.crop(
        (
            half_the_width - larger_size / 2,
            half_the_height - larger_size / 2,
            half_the_width + larger_size / 2,
            half_the_height + larger_size / 2,
        )
    )

    img = img.resize((output_size - 2 * border, output_size - 2 * border))

    final_img = Image.new("RGBA", (output_size, output_size), "white")

    mask_main = Image.new("L", (output_size - 2 * border, output_size - 2 * border), 0)
    draw_main = ImageDraw.Draw(mask_main)
    draw_main.ellipse(
        (0, 0, output_size - 2 * border, output_size - 2 * border), fill=255
    )

    final_img.paste(img, (border, border), mask_main)

    mask_border = Image.new("L", (output_size, output_size), 0)
    draw_border = ImageDraw.Draw(mask_border)
    draw_border.ellipse((0, 0, output_size, output_size), fill=255)

    result = Image.composite(
        final_img, Image.new("RGBA", final_img.size, (0, 0, 0, 0)), mask_border
    )

    return result


def create_rgb_neon_circle(image, center, radius, border_width, steps=30):
    draw = ImageDraw.Draw(image)

    for step in range(steps):
        red = int((math.sin(step / steps * math.pi * 2) * 127) + 128)
        green = int(
            (math.sin((step / steps * math.pi * 2) + (math.pi / 3)) * 127) + 128
        )
        blue = int(
            (math.sin((step / steps * math.pi * 2) + (math.pi * 2 / 3)) * 127) + 128
        )

        draw.ellipse(
            [
                center[0] - radius - border_width + step,
                center[1] - radius - border_width + step,
                center[0] + radius + border_width - step,
                center[1] + radius + border_width - step,
            ],
            outline=(red, green, blue),
            width=border_width,
        )

    return image


FONTS = {
    "cfont": ImageFont.truetype("assets/cfont.ttf", 15),
    "dfont": ImageFont.truetype("assets/font2.otf", 12),
    "nfont": ImageFont.truetype("assets/font.ttf", 10),
    "tfont": ImageFont.truetype("assets/font.ttf", 20),
}


def resize_youtube_thumbnail(img: Image.Image) -> Image.Image:
    """
    Resize a YouTube thumbnail to 640x640 while keeping important content.
    It crops the center of the image after resizing.
    """
    target_size = 640
    aspect_ratio = img.width / img.height

    if aspect_ratio > 1:
        new_width = int(target_size * aspect_ratio)
        new_height = target_size
    else:
        new_width = target_size
        new_height = int(target_size / aspect_ratio)

    img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

    # Crop to 640x640 (center crop)
    left = (img.width - target_size) // 2
    top = (img.height - target_size) // 2
    right = left + target_size
    bottom = top + target_size

    return img.crop((left, top, right, bottom))


def resize_jiosaavn_thumbnail(img: Image.Image) -> Image.Image:
    """
    Resize a JioSaavn thumbnail from 500x500 to 600x600.
    It upscales the image while preserving quality.
    """
    target_size = 600
    img = img.resize((target_size, target_size), Image.Resampling.LANCZOS)
    return img


async def fetch_image(url: str) -> Image.Image | None:
    """
    Fetches an image from the given URL, resizes it if necessary for JioSaavn and
    YouTube thumbnails, and returns the loaded image as a PIL Image object, or None on
    failure.
    """
    if not url:
        return None
    original_url = url

    async with httpx.AsyncClient() as client:
        try:
            if url.startswith("https://is1-ssl.mzstatic.com"):
                url = url.replace("500x500bb.jpg", "600x600bb.jpg")
            response = await client.get(url, timeout=5)
            response.raise_for_status()
            img = Image.open(BytesIO(response.content)).convert("RGBA")
            if url.startswith("https://i.ytimg.com"):
                img = resize_youtube_thumbnail(img)
            elif url.startswith("http://c.saavncdn.com") or url.startswith(
                "https://i1.sndcdn"
            ):
                img = resize_jiosaavn_thumbnail(img)
            return img
        except httpx.HTTPStatusError as e:
            status_code = e.response.status_code if e.response else None
            is_youtube_thumb = "img.youtube.com/vi/" in original_url or "i.ytimg.com/vi/" in original_url
            # 404 is common for some YouTube thumbnails (e.g. maxresdefault), fallback logic handles it.
            if status_code == 404 and is_youtube_thumb:
                if "maxresdefault" in original_url:
                    fallback_url = original_url.replace("maxresdefault", "hqdefault")
                    try:
                        retry = await client.get(fallback_url, timeout=5)
                        retry.raise_for_status()
                        img = Image.open(BytesIO(retry.content)).convert("RGBA")
                        if fallback_url.startswith("https://i.ytimg.com"):
                            img = resize_youtube_thumbnail(img)
                        return img
                    except Exception:
                        pass
                LOGGER(__name__).debug("YouTube thumbnail missing (404): %s", original_url)
                return None
            LOGGER(__name__).error("Image loading error: %s", e)
            return None
        except Exception as e:
            LOGGER(__name__).error("Image loading error: %s", e)
            return None


def clean_text(text: str, limit: int = 17) -> str:
    """
    Sanitizes and truncates text to fit within the limit.
    """
    text = text.strip()
    return f"{text[: limit - 3]}..." if len(text) > limit else text


def add_controls(img: Image.Image) -> Image.Image:
    """
    Adds blurred background effect and overlay controls.
    """
    img = img.filter(ImageFilter.GaussianBlur(25))
    box = (120, 120, 520, 480)

    region = img.crop(box)
    controls = Image.open("assets/controls.png").convert("RGBA")
    dark_region = ImageEnhance.Brightness(region).enhance(0.5)

    mask = Image.new("L", dark_region.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, box[2] - box[0], box[3] - box[1]), 40, fill=255
    )

    img.paste(dark_region, box, mask)
    img.paste(controls, (135, 305), controls)

    return img


def make_sq(image: Image.Image, size: int = 125) -> Image.Image:
    """
    Crops an image into a rounded square.
    """
    width, height = image.size
    side_length = min(width, height)
    crop = image.crop(
        (
            (width - side_length) // 2,
            (height - side_length) // 2,
            (width + side_length) // 2,
            (height + side_length) // 2,
        )
    )
    resize = crop.resize((size, size), Image.Resampling.LANCZOS)

    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size, size), radius=30, fill=255)

    rounded = ImageOps.fit(resize, (size, size))
    rounded.putalpha(mask)
    return rounded


def get_duration(duration, time: str = "0:24") -> str:
    """
    Calculates remaining duration between total duration and elapsed time.
    Accepts duration as either int (seconds) or str ("MM:SS" or "HH:MM:SS").
    """
    try:
        if isinstance(duration, str):
            parts = list(map(int, duration.strip().split(":")))
            if len(parts) == 3:
                h, m, s = parts
                duration = h * 3600 + m * 60 + s
            elif len(parts) == 2:
                m, s = parts
                duration = m * 60 + s
            else:
                duration = 0
        elif not isinstance(duration, int):
            duration = 0

        if isinstance(time, str):
            time_parts = list(map(int, time.strip().split(":")))
            if len(time_parts) == 3:
                h, m, s = time_parts
                elapsed = h * 3600 + m * 60 + s
            elif len(time_parts) == 2:
                m, s = time_parts
                elapsed = m * 60 + s
            else:
                elapsed = 0
        else:
            elapsed = 0

        sec = duration - elapsed
        _min, sec = divmod(max(sec, 0), 60)
        return f"{_min}:{sec:02d}"
    except Exception as e:
        LOGGER(__name__).error("Duration calculation error: %s", e)
        return "0:00"


# Add this helper function for text wrapping
def wrap_text(text, font, max_width):
    lines = []
    words = text.split()

    while words:
        line = ""
        while words and font.getlength(line + words[0]) <= max_width:
            line += words.pop(0) + " "
        if not line and words:
            # Word is too long to fit - force break
            word = words.pop(0)
            while word:
                if font.getlength(line + word[0]) <= max_width:
                    line += word[0]
                    word = word[1:]
                else:
                    break
            if word:
                words.insert(0, word)
        lines.append(line.strip())
    return lines


# Update the gen_thumb function
async def gen_thumb(videoid) -> str:
    """
    Generates and saves a thumbnail for a song using YouTube video ID.
    """
    save_path = f"cache/{videoid}.png"
    if await aiopath.exists(save_path):
        return save_path

    # Default thumbnail if search fails
    default_thumb = f"https://i.ytimg.com/vi/{videoid}/hqdefault.jpg"
    title = "Unsupported Title"
    artist = "YouTube"
    duration = "0:00"

    try:
        url = f"https://www.youtube.com/watch?v={videoid}"
        results = VideosSearch(videoid, limit=1)
        data = (await results.next())["result"][0]

        # Extract title, duration, and thumbnail
        try:
            raw_title = data["title"]
            clean_title = re.sub(r"\W+", " ", raw_title).title()
            try:
                translated = await translator.translate(clean_title, dest="en")
                title = translated.text
            except Exception:
                title = clean_title
        except Exception:
            title = "Unsupported Title"

        # Truncate title if too long
        if len(title) > 30:
            title = title[:27] + "..."

        try:
            duration = data.get("duration", "0:00")
        except Exception:
            duration = "Unknown Mins"

        try:
            thumbnail = data["thumbnails"][0]["url"].split("?")[0]
            thumb = await fetch_image(thumbnail)
        except Exception:
            thumb = await fetch_image(default_thumb)
    except Exception:
        # Use default thumbnail if search fails completely
        thumb = await fetch_image(default_thumb)

    if not thumb:
        return FALLBACK_LOCAL_THUMB if os.path.isfile(FALLBACK_LOCAL_THUMB) else default_thumb

    # Process image
    bg = add_controls(thumb)
    image = make_sq(thumb)

    # Paste thumbnail image into the background
    bg.paste(image, (145, 155), image)

    draw = ImageDraw.Draw(bg)
    draw.text((285, 180), "Alina Music", (192, 192, 192), font=FONTS["nfont"])

    # Handle long title with wrapping
    title_font = FONTS["tfont"]
    max_title_width = 300

    # Wrap the title if needed
    if title_font.getlength(title) > max_title_width:
        lines = wrap_text(title, title_font, max_title_width)
        y_offset = 200
        line_height = title_font.size + 5

        for i, line in enumerate(lines[:2]):  # Max 2 lines
            draw.text(
                (285, y_offset + i * line_height),
                line,
                (255, 255, 255),
                font=title_font,
            )

        # Move artist down if we have multiple lines
        artist_y = 200 + len(lines) * line_height + 5
    else:
        draw.text((285, 200), title, (255, 255, 255), font=title_font)
        artist_y = 235

    draw.text((287, artist_y), artist, (255, 255, 255), font=FONTS["cfont"])
    draw.text((478, 321), get_duration(duration), (192, 192, 192), font=FONTS["dfont"])

    os.makedirs("cache", exist_ok=True)
    await asyncio.to_thread(bg.save, save_path)
    if os.path.isfile(save_path):
        return save_path
    return FALLBACK_LOCAL_THUMB if os.path.isfile(FALLBACK_LOCAL_THUMB) else default_thumb


async def gen_qthumb(vidid) -> str:
    """
    Generates and saves a thumbnail for a song using YouTube video ID.
    """
    save_path = f"cache/{vidid}.png"
    if await aiopath.exists(save_path):
        return save_path

    # Default thumbnail if search fails
    default_thumb = f"https://i.ytimg.com/vi/{vidid}/hqdefault.jpg"
    title = "Unsupported Title"
    artist = "YouTube"
    duration = "0:00"

    try:
        url = f"https://www.youtube.com/watch?v={vidid}"
        results = VideosSearch(vidid, limit=1)
        data = (await results.next())["result"][0]

        # Extract title, duration, and thumbnail
        try:
            raw_title = data["title"]
            clean_title = re.sub(r"\W+", " ", raw_title).title()
            try:
                translated = await translator.translate(clean_title, dest="en")
                title = translated.text
            except Exception:
                title = clean_title
        except Exception:
            title = "Unsupported Title"

        # Truncate title if too long
        if len(title) > 30:
            title = title[:27] + "..."

        try:
            duration = data.get("duration", "0:00")
        except Exception:
            duration = "Unknown Mins"

        try:
            thumbnail = data["thumbnails"][0]["url"].split("?")[0]
            thumb = await fetch_image(thumbnail)
        except Exception:
            thumb = await fetch_image(default_thumb)
    except Exception:
        # Use default thumbnail if search fails completely
        thumb = await fetch_image(default_thumb)

    if not thumb:
        return FALLBACK_LOCAL_THUMB if os.path.isfile(FALLBACK_LOCAL_THUMB) else default_thumb

    # Process image
    bg = add_controls(thumb)
    image = make_sq(thumb)

    # Paste thumbnail image into the background
    bg.paste(image, (145, 155), image)

    draw = ImageDraw.Draw(bg)
    draw.text((285, 180), "Alina Music", (192, 192, 192), font=FONTS["nfont"])

    # Handle long title with wrapping
    title_font = FONTS["tfont"]
    max_title_width = 300

    # Wrap the title if needed
    if title_font.getlength(title) > max_title_width:
        lines = wrap_text(title, title_font, max_title_width)
        y_offset = 200
        line_height = title_font.size + 5

        for i, line in enumerate(lines[:2]):  # Max 2 lines
            draw.text(
                (285, y_offset + i * line_height),
                line,
                (255, 255, 255),
                font=title_font,
            )

        # Move artist down if we have multiple lines
        artist_y = 200 + len(lines) * line_height + 5
    else:
        draw.text((285, 200), title, (255, 255, 255), font=title_font)
        artist_y = 235

    draw.text((287, artist_y), artist, (255, 255, 255), font=FONTS["cfont"])
    draw.text((478, 321), get_duration(duration), (192, 192, 192), font=FONTS["dfont"])

    os.makedirs("cache", exist_ok=True)
    await asyncio.to_thread(bg.save, save_path)
    if os.path.isfile(save_path):
        return save_path
    return FALLBACK_LOCAL_THUMB if os.path.isfile(FALLBACK_LOCAL_THUMB) else default_thumb
