from AlinaMusic.utils.welcome import MongoDB


lock_t = [
    "bot",
    "anti_c_send",
    "anti_fwd",
    "anti_fwd_u",
    "anti_fwd_c",
    "anti_links",
    "anti_messages",
    "anti_media",
    "anti_polls",
    "anti_invites",
    "anti_pin",
    "anti_info",
    "anti_webprev",
    "anti_inline",
    "anti_gifs",
    "anti_games",
    "anti_stickers",
]


class LOCKS(MongoDB):
    db_name = "locks"

    def __init__(self) -> None:
        super().__init__(self.db_name)

    async def get_lock_channel(self, chat: int, locktype: str = "all"):
        # First get existing locks
        existing_locks = await self.find_all({"chat_id": chat})
        
        # If no locks exist at all, return default with forwardc locked
        if not existing_locks and locktype == "all":
            return {"anti_fwd_c": True}  # Default locked
        
        # Normal lock check behavior
        if locktype != "all":
            if locktype == "anti_fwd_c" and not existing_locks:
                return True  # Default locked
            return bool(await self.find_one({"chat_id": chat, "locktype": locktype}))

        # Return existing locks (empty dict if none)
        return {entry["locktype"]: True for entry in existing_locks} if existing_locks else {}

    async def insert_lock_channel(self, chat: int, locktype: str):
        # Normal lock insertion
        if locktype == "all":
            for i in lock_t:
                if i in ["anti_fwd_u", "anti_fwd_c"]:
                    continue
                if not await self.find_one({"chat_id": chat, "locktype": i}):
                    await self.insert_one({"chat_id": chat, "locktype": i})
            return True

        if await self.find_one({"chat_id": chat, "locktype": locktype}):
            return False

        if not await self.merge_u_and_c(chat, locktype):
            await self.insert_one({"chat_id": chat, "locktype": locktype})
        return True

    async def remove_lock_channel(self, chat: int, locktype: str):
        # Normal unlock behavior
        if locktype == "all":
            for i in lock_t:
                await self.delete_one({"chat_id": chat, "locktype": i})
            return True

        if await self.find_one({"chat_id": chat, "locktype": locktype}):
            await self.delete_one({"chat_id": chat, "locktype": locktype})
            return True
            
        return False

    async def get_lock_channel(self, chat: int, locktype: str = "all"):
        if locktype != "all":
            return bool(await self.find_one({"chat_id": chat, "locktype": locktype}))

        all_locks = await self.find_all({"chat_id": chat})
        return {entry["locktype"]: True for entry in all_locks} if all_locks else {}

    async def merge_u_and_c(self, chat: int, locktype: str):
        if locktype == "anti_fwd_u":
            curr = await self.find_one({"chat_id": chat, "locktype": "anti_fwd_c"})
        elif locktype == "anti_fwd_c":
            curr = await self.find_one({"chat_id": chat, "locktype": "anti_fwd_u"})
        else:
            return False

        if curr:
            await self.delete_one({"chat_id": chat, "locktype": locktype})
            await self.insert_one({"chat_id": chat, "locktype": "anti_fwd"})
            return True
        return False

    async def is_particular_lock(self, chat: int, locktype: str):
        return bool(await self.find_one({"chat_id": chat, "locktype": locktype}))
