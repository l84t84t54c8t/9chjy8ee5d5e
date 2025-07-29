# Copyright (c) 2025 IQ7amo
# Licensed under GNU AGPL v3.0: https://www.gnu.org/licenses/agpl-3.0.html

import asyncio
import re
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional, Union, Dict
from urllib.parse import unquote

import aiofiles
import aiofiles.os
import httpx

from config import API_KEY, API_URL, DOWNLOADS_DIR
from AlinaMusic.logging import LOGGER


@dataclass
class DownloadResult:
    success: bool
    file_path: Optional[Path] = None
    error: Optional[str] = None
    status_code: Optional[int] = None


class HttpxClient:
    DEFAULT_TIMEOUT = 30
    DEFAULT_DOWNLOAD_TIMEOUT = 120
    CHUNK_SIZE = 1024 * 1024  # 1 MB
    MAX_RETRIES = 2
    BACKOFF_FACTOR = 1.0

    def __init__(
        self,
        timeout: int = DEFAULT_TIMEOUT,
        download_timeout: int = DEFAULT_DOWNLOAD_TIMEOUT,
        max_redirects: int = 0,
    ) -> None:
        self._timeout = timeout
        self._download_timeout = download_timeout
        self._max_redirects = max_redirects
        self._session = httpx.AsyncClient(
            timeout=httpx.Timeout(
                connect=timeout, read=timeout, write=timeout, pool=timeout
            ),
            follow_redirects=max_redirects > 0,
            max_redirects=max_redirects,
        )

    async def close(self) -> None:
        try:
            await self._session.aclose()
        except Exception as e:
            LOGGER(__name__).error("Error closing HTTP session: %s", repr(e), exc_info=True)

    @staticmethod
    def _get_headers(url: str, base_headers: Dict[str, str]) -> Dict[str, str]:
        headers = base_headers.copy()
        if API_URL and url.startswith(API_URL):
            headers["X-API-Key"] = API_KEY
        return headers

    @staticmethod
    def _sanitize_filename(name: str) -> str:
        return re.sub(r'[<>:"/\\|?*]', "", name).strip()

    @staticmethod
    async def _parse_error_response(response: httpx.Response) -> str:
        try:
            data = response.json()
            if isinstance(data, dict):
                return data.get("error") or data.get("message") or str(data)
        except ValueError:
            return response.text or "No error details"
        return "Unknown error"

    async def download_file(
        self,
        url: str,
        file_path: Optional[Union[str, Path]] = None,
        overwrite: bool = False,
        **kwargs: Any,
    ) -> DownloadResult:
        if not url:
            return DownloadResult(success=False, error="Empty URL provided")

        headers = self._get_headers(url, kwargs.pop("headers", {}))

        try:
            async with self._session.stream("GET", url, timeout=self._download_timeout, headers=headers) as response:
                if not response.is_success:
                    error_msg = await self._parse_error_response(response)
                    LOGGER(__name__).error("Download failed %s (%d): %s", url, response.status_code, error_msg)
                    return DownloadResult(success=False, error=error_msg, status_code=response.status_code)

                # Determine filename
                if file_path is None:
                    cd = response.headers.get("Content-Disposition", "")
                    match = re.search(r'filename="?([^"]+)"?', cd)
                    filename = unquote(match[1]) if match else Path(url).name or f"{uuid.uuid4().hex}.tmp"
                    path = DOWNLOADS_DIR / self._sanitize_filename(filename)
                else:
                    path = Path(file_path) if isinstance(file_path, str) else file_path

                if path.exists() and not overwrite:
                    LOGGER(__name__).debug("File exists at %s (overwrite=False)", path)
                    return DownloadResult(success=True, file_path=path)

                # Write to a temp file first
                temp_path = path.with_suffix(path.suffix + ".part")
                path.parent.mkdir(parents=True, exist_ok=True)

                try:
                    async with aiofiles.open(temp_path, "wb") as f:
                        async for chunk in response.aiter_bytes(self.CHUNK_SIZE):
                            await f.write(chunk)
                except Exception as e:
                    if await aiofiles.os.path.exists(temp_path):
                        await aiofiles.os.remove(temp_path)
                    raise e

                temp_path.rename(path)
                LOGGER(__name__).info("Downloaded file to %s (%d bytes)", path, path.stat().st_size)
                return DownloadResult(success=True, file_path=path, status_code=response.status_code)

        except Exception as e:
            error_msg = f"Unexpected error for {url}: {repr(e)}"
            LOGGER(__name__).error(error_msg, exc_info=True)
            return DownloadResult(success=False, error=error_msg)

    async def make_request(
        self,
        url: str,
        max_retries: int = MAX_RETRIES,
        backoff_factor: float = BACKOFF_FACTOR,
        **kwargs: Any,
    ) -> Optional[Dict[str, Any]]:
        if not url:
            LOGGER(__name__).warning("Empty URL provided")
            return None

        headers = self._get_headers(url, kwargs.pop("headers", {}))
        last_error = None

        for attempt in range(max_retries):
            try:
                start = time.monotonic()
                response = await self._session.get(url, headers=headers, **kwargs)
                duration = time.monotonic() - start

                if not response.is_success:
                    error_msg = await self._parse_error_response(response)
                    LOGGER(__name__).warning(
                        "Request failed (%s, attempt %d/%d, status %d): %s",
                        url, attempt + 1, max_retries, response.status_code, error_msg
                    )
                    last_error = error_msg
                    await asyncio.sleep(backoff_factor * (2 ** attempt))
                    continue

                LOGGER(__name__).debug("Request to %s succeeded in %.2fs", url, duration)
                return response.json()

            except (httpx.RequestError, httpx.HTTPStatusError, ValueError) as e:
                last_error = str(e)
                LOGGER(__name__).warning(
                    "Attempt %d/%d failed for %s: %s",
                    attempt + 1, max_retries, url, last_error, exc_info=True
                )
                await asyncio.sleep(backoff_factor * (2 ** attempt))

            except Exception as e:
                LOGGER(__name__).error("Unexpected error for %s: %s", url, repr(e), exc_info=True)
                return None

        LOGGER(__name__).error("All retries failed for %s. Last error: %s", url, last_error)
        return None
