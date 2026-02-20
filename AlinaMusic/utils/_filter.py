import re
from typing import Union, Optional, Set

from pyrogram import filters
from pyrogram.types import Message, CallbackQuery

from AlinaMusic.utils._apisnap import ApiData


class Filter:
    @staticmethod
    def _extract_text(event: Union[Message, CallbackQuery]) -> Optional[str]:
        """Extract text content from different event types."""
        if isinstance(event, Message):
            return event.text or event.caption
        if isinstance(event, CallbackQuery):
            return event.data
        return None

    @staticmethod
    def command(commands: Union[str, list], prefixes: str = "/!") -> filters.Filter:
        """
        Filter for commands.

        Args:
            commands: Single command or list of commands to match
            prefixes: String of allowed command prefixes (default: "/!")

        Returns:
            Filter that matches commands with optional bot username mention
        """
        commands_set: Set[str] = {
            cmd.lower() for cmd in ([commands] if isinstance(commands, str) else commands)
        }
        pattern = re.compile(
            rf"^[{re.escape(prefixes)}](\w+)(?:@(\w+))?",
            re.IGNORECASE
        )

        async def filter_func(flt, client, event) -> bool:
            text = Filter._extract_text(event)
            if not text:
                return False

            match = pattern.match(text.strip())
            if not match:
                return False

            cmd, mentioned_bot = match.groups()
            if cmd.lower() not in commands_set:
                return False

            if mentioned_bot:
                me = await client.get_me()
                return me.username and mentioned_bot.lower() == me.username.lower()

            return True

        return filters.create(filter_func)

    @staticmethod
    def regex(pattern: str, flags: int = 0) -> filters.Filter:
        """
        Filter for messages or callback queries matching a regex pattern.

        Args:
            pattern: Regex pattern to match
            flags: Regex flags (default: 0)

        Returns:
            Filter that matches text against the compiled regex pattern
        """
        compiled = re.compile(pattern, flags)

        async def filter_func(flt, _, event) -> bool:
            text = Filter._extract_text(event)
            return bool(compiled.search(text)) if text else False

        return filters.create(filter_func)

    @staticmethod
    def save_snap() -> filters.Filter:
        """
        Filter for Snapchat URLs that should be saved.

        Returns:
            Filter that matches valid Snapchat URLs and excludes commands
        """
        command_pattern = re.compile(r"^[!/]\w+(?:@\w+)?", re.IGNORECASE)

        async def filter_func(flt, _, event) -> bool:
            text = Filter._extract_text(event)
            if not text or command_pattern.match(text.strip()):
                return False
            return ApiData(text).is_save_snap_url()

        return filters.create(filter_func)

    @staticmethod
    def sp_tube() -> filters.Filter:
        """
        Filter for special tube URLs with additional checks.

        Returns:
            Filter that matches valid URLs and handles private/group chat logic
        """
        command_pattern = re.compile(r"^[!/]\w+(?:@\w+)?", re.IGNORECASE)

        async def filter_func(flt, client, event) -> bool:
            text = Filter._extract_text(event)
            if not text or command_pattern.match(text.strip()):
                return False

            if not isinstance(event, Message):
                return False

            me = await client.get_me()
            if event.via_bot and event.via_bot.id == me.id:
                return False

            chat_id = event.chat.id

            if ApiData(text).is_valid():
                return True

            return False if re.match("^https?://", text) else chat_id > 0

        return filters.create(filter_func)
