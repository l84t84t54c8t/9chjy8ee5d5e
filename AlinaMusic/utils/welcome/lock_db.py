from threading import RLock
from AlinaMusic.utils.welcome import MongoDB

INSERTION_LOCK = RLock()

# ✅ Full list of supported lock types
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
    """Class to store locks"""

    db_name = "locks"

    def __init__(self) -> None:
        super().__init__(self.db_name)

    def insert_lock_channel(self, chat: int, locktype: str):
        if locktype == "all":
            for i in lock_t:
                if i in ["anti_fwd_u", "anti_fwd_c"]:
                    continue  # handled via merge logic
                if not self.find_one({"chat_id": chat, "locktype": i}):
                    self.insert_one({"chat_id": chat, "locktype": i})
            return True

        if self.find_one({"chat_id": chat, "locktype": locktype}):
            return False

        with INSERTION_LOCK:
            if not self.merge_u_and_c(chat, locktype):
                self.insert_one({"chat_id": chat, "locktype": locktype})
        return True

    def remove_lock_channel(self, chat: int, locktype: str):
        if locktype == "all":
            for i in lock_t:
                self.delete_one({"chat_id": chat, "locktype": i})
            return True

        if self.find_one({"chat_id": chat, "locktype": locktype}):
            with INSERTION_LOCK:
                self.delete_one({"chat_id": chat, "locktype": locktype})
            return True
        return False

    def get_lock_channel(self, chat: int, locktype: str = "all"):
        if locktype != "all":
            return bool(self.find_one({"chat_id": chat, "locktype": locktype}))

        all_locks = self.find_all({"chat_id": chat})
        if not all_locks:
            return {}

        result = {}
        for entry in all_locks:
            result[entry["locktype"]] = True
        return result

    def merge_u_and_c(self, chat: int, locktype: str):
        if locktype == "anti_fwd_u":
            curr = self.find_one({"chat_id": chat, "locktype": "anti_fwd_c"})
        elif locktype == "anti_fwd_c":
            curr = self.find_one({"chat_id": chat, "locktype": "anti_fwd_u"})
        else:
            return False

        if curr:
            self.delete_one({"chat_id": chat, "locktype": locktype})
            self.insert_one({"chat_id": chat, "locktype": "anti_fwd"})
            return True
        return False

    def is_particular_lock(self, chat: int, locktype: str):
        return bool(self.find_one({"chat_id": chat, "locktype": locktype}))
