#
# Copyright (C) 2026 by TheTeamVivek@Github, < https://github.com/TheTeamVivek >.
#
# This file is part of < https://github.com/TheTeamVivek/YukkiMusic > project,
# and is released under the "MIT License".
# Please see < https://github.com/TheTeamVivek/YukkiMusic/blob/master/LICENSE >
#

import shutil
from pathlib import Path

from ..logging import LOGGER


def dirr():
    """
    Ensure that the necessary directories exist.
    """
    if not shutil.which("deno") or not shutil.which("ffmpeg"):
        raise RuntimeError("Deno and FFmpeg must be installed and accessible in the system PATH.")

    for dir in ["cache", "downloads"]:
        Path(dir).mkdir(parents=True, exist_ok=True)
    LOGGER(__name__).info("Cache directories updated.")
