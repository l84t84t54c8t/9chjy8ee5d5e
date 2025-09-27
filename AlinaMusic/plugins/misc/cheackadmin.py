
from AlinaMusic import app
from pyrogram import Client
from pyrogram.enums import ChatMemberStatus, ChatType
from pyrogram.types import (
    ChatMemberUpdated,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)


# === Admin rights by chat type ===
REQUIRED_PERMISSIONS_GROUP = [
    "can_manage_chat",
    "can_delete_messages",
    "can_invite_users",
    "can_manage_video_chats",
]

# Channel-only rights: posting/editing messages; others shared where applicable
REQUIRED_PERMISSIONS_CHANNEL = [
    "can_manage_chat",
    "can_invite_users",
    "can_manage_video_chats",
    "can_post_messages",
    "can_edit_messages",
]


def build_admin_param(perms: list[str]) -> str:
    # Rights are joined by '+', per Telegram deep-link format
    return "+".join(perms)


async def make_add_buttons(client: Client) -> InlineKeyboardMarkup:
    """
    Inline keyboard with separate Add-to-Group and Add-to-Channel buttons.
    Each uses the proper permission list.
    """
    me = await client.get_me()
    bot_username = me.username

    admin_group = build_admin_param(REQUIRED_PERMISSIONS_GROUP)
    admin_channel = build_admin_param(REQUIRED_PERMISSIONS_CHANNEL)

    add_group_url = f"https://t.me/{bot_username}?startgroup=true&admin={admin_group}"
    add_channel_url = (
        f"https://t.me/{bot_username}?startchannel=true&admin={admin_channel}"
    )

    kb = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("➕ زیادم بکە بۆ گرووپت", url=add_group_url)],
            [InlineKeyboardButton("📣 زیادم بکە بۆ کەناڵت", url=add_channel_url)],
        ]
    )
    return kb


def pick_required_perms(chat_type: ChatType) -> list[str]:
    if chat_type in (ChatType.GROUP, ChatType.SUPERGROUP):
        return REQUIRED_PERMISSIONS_GROUP
    # ChatType.CHANNEL for broadcast channels
    return REQUIRED_PERMISSIONS_CHANNEL


async def check_admin_and_leave(client: Client, chat_id: int) -> bool:
    """
    Checks if the bot is admin and has the required permissions for THIS chat type.
    If not, it sends a warning with 'Add' buttons and leaves the chat.
    """
    try:
        chat = await client.get_chat(chat_id)  # to know group vs channel
        req_perms = pick_required_perms(chat.type)

        me = await client.get_me()
        member = await client.get_chat_member(chat_id, me.id)

        if member.status == ChatMemberStatus.ADMINISTRATOR:
            privileges = member.privileges  # ChatPrivileges
            missing = [p for p in req_perms if not getattr(privileges, p, False)]

            if missing:
                text = (
                    "**⚠️ مۆڵەتی ئەدمینی پێویستم نییە بۆ ئەوەی بە باشی کاربکەم:**\n"
                    + "\n".join([f"• `{perm}`" for perm in missing])
                    + "\n\n**🤖 ئێستا دەڕۆم. تکایە لە دوگمەکان خوارەوە پەنجە بنێ بۆ ئەوەی دووبارە زیادم بکەیتەوە بە مۆڵەتە گونجاو.**"
                )
                try:
                    kb = await make_add_buttons(client)
                    await client.send_message(chat_id, text, reply_markup=kb)
                except Exception as e:
                    print(f"⚠️ Could not send message in {chat_id}: {e}")

                print(
                    f"Missing admin rights in {chat_id}: {', '.join(missing)}. Leaving…"
                )
                await client.leave_chat(chat_id)
                return False

            print(
                f"✅ Bot is admin in {chat_id} with all required permissions for {chat.type}."
            )
            return True

        else:
            try:
                kb = await make_add_buttons(client)
                await client.send_message(
                    chat_id,
                    "**❌ من لێرە ئەدمین نیم، بۆیە دەڕۆم.**\n\n"
                    "**لە دوگمەکان خوارەوە پەنجە بنێ بۆ ئەوەی بە مۆڵەتی گونجاو زیادم بکەیتەوە.**",
                    reply_markup=kb,
                )
            except Exception as e:
                print(f"⚠️ Could not send message in {chat_id}: {e}")

            print(f"Not admin in {chat_id}. Leaving…")
            await client.leave_chat(chat_id)
            return False

    except Exception as e:
        print(f"⚠️ Error in check_admin_and_leave({chat_id}): {e}")
        return False


# Auto-trigger on bot being added / promoted / demoted
# If you want this for ALL chats:
@app.on_chat_member_updated()
async def on_my_chat_member_update(client: Client, cmu: ChatMemberUpdated):
    # Safe checks
    if not (
        cmu.new_chat_member
        and cmu.new_chat_member.user
        and cmu.new_chat_member.user.is_self
    ):
        return

    chat_id = cmu.chat.id
    new_status = cmu.new_chat_member.status

    if new_status in (
        ChatMemberStatus.MEMBER,  # added as normal member
        ChatMemberStatus.RESTRICTED,  # added but restricted
        ChatMemberStatus.ADMINISTRATOR,  # added/promoted as admin
    ):
        await check_admin_and_leave(client, chat_id)
    elif new_status in (
        ChatMemberStatus.KICKED,
        ChatMemberStatus.LEFT,
        ChatMemberStatus.BANNED,
    ):
        print(f"ℹ️ Bot is not in chat {chat_id} anymore ({new_status}).")
