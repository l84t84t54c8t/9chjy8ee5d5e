from AlinaMusic import LOGGER
from AlinaMusic.utils.welcome import MongoDB

class Approve(MongoDB):
    db_name = "approve"

    def __init__(self, chat_id: int) -> None:
        super().__init__(self.db_name)
        self.chat_id = chat_id

    async def __ensure_in_db(self):
        chat_data = await self.find_one({"_id": self.chat_id})
        if not chat_data:
            new_data = {"_id": self.chat_id, "users": []}
            await self.insert_one(new_data)
            return new_data
        return chat_data

    async def check_approve(self, user_id: int):
        chat_info = await self.__ensure_in_db()
        return any(user_id == uid for uid, _ in chat_info["users"])

    async def add_approve(self, user_id: int, user_name: str):
        chat_info = await self.__ensure_in_db()
        if not any(user_id == uid for uid, _ in chat_info["users"]):
            chat_info["users"].append((user_id, user_name))
            return await self.update({"_id": self.chat_id}, {"users": chat_info["users"]})
        return True

    async def remove_approve(self, user_id: int):
        chat_info = await self.__ensure_in_db()
        chat_info["users"] = [user for user in chat_info["users"] if user[0] != user_id]
        return await self.update({"_id": self.chat_id}, {"users": chat_info["users"]})

    async def unapprove_all(self):
        return await self.delete_one({"_id": self.chat_id})

    async def clean_approve(self):
        return await self.delete_one({"_id": self.chat_id})

    async def list_approved(self):
        chat_info = await self.__ensure_in_db()
        return chat_info["users"]

    async def count_approved(self):
        users = await self.list_approved()
        return len(users)

    async def migrate_chat(self, new_chat_id: int):
        old_data = await self.find_one({"_id": self.chat_id})
        if old_data:
            old_data["_id"] = new_chat_id
            await self.insert_one(old_data)
            await self.delete_one({"_id": self.chat_id})

    @staticmethod
    async def count_all_approved():
        collection = MongoDB(Approve.db_name)
        all_data = await collection.find_all()
        count = 0
        async for doc in all_data:
            if "users" in doc:
                count += len(doc["users"])
        return count

    @staticmethod
    async def count_approved_chats():
        collection = MongoDB(Approve.db_name)
        all_data = await collection.find_all()
        count = 0
        async for doc in all_data:
            if "users" in doc and len(doc["users"]) >= 1:
                count += 1
        return count

    @staticmethod
    async def repair_db():
        collection = MongoDB(Approve.db_name)
        all_data = await collection.find_all()
        async for data in all_data:
            if "users" not in data:
                LOGGER.warning(f"Repairing DB: adding 'users': [] to chat {data['_id']}")
                await collection.update({"_id": data["_id"]}, {"users": []})
