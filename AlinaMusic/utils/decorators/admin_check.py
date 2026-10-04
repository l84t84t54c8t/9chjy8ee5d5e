from functools import wraps

from pyrogram.enums import ChatMemberStatus
from pyrogram.types import Message

from AlinaMusic.misc import SUDOERS


def admin_required(permission: str = None):
    """Decorator that restricts a handler to group admins with an optional permission check.

    Args:
        permission: Optional admin privilege name (e.g. 'can_delete_messages').
    """

    def decorator(func):
        @wraps(func)
        async def wrapper(client, message: Message, *args, **kwargs):
            if not message.from_user:
                return await message.reply_text(
                    "**Anonymous admins are not supported for this command.**"
                )

            user_id = message.from_user.id
            if user_id in SUDOERS:
                return await func(client, message, *args, **kwargs)

            try:
                member = await client.get_chat_member(message.chat.id, user_id)
            except Exception as e:
                return await message.reply_text(f"**Error:** {e}")

            if member.status not in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER):
                return await message.reply_text(
                    "**You need to be an admin to use this command.**"
                )

            if (
                permission
                and member.status == ChatMemberStatus.ADMINISTRATOR
                and member.privileges
                and not getattr(member.privileges, permission, False)
            ):
                return await message.reply_text(
                    f"**You need the `{permission}` permission to use this command.**"
                )

            return await func(client, message, *args, **kwargs)

        return wrapper

    return decorator
