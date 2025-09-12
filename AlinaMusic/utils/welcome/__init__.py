from sys import exit as exiter
from pymongo.errors import PyMongoError
from pymongo.errors import DuplicateKeyError
from pymongo import ASCENDING
from motor.motor_asyncio import AsyncIOMotorClient

from AlinaMusic.logging import LOGGERR
from config import DB_NAME, MONGO_DB_URI

try:
    alinachat_db_client = AsyncIOMotorClient(MONGO_DB_URI)
except PyMongoError as e:
    LOGGERR.error(f"MongoDB connection failed: {e}")
    exiter(1)

alinachat_main_db = alinachat_db_client[DB_NAME]


class MongoDB:
    """Async MongoDB handler using pymongo.AsyncMongoClient."""

    def __init__(self, collection: str):
        self.collection = alinachat_main_db[collection]

    async def insert_one(self, document: dict):
        result = await self.collection.insert_one(document)
        return str(result.inserted_id)

    async def insert_one(self, document: dict):
        try:
            result = await self.collection.insert_one(document)
            return str(result.inserted_id)
        except DuplicateKeyError:
            LOGGERR.warning(f"Duplicate _id detected: {document.get('_id')}")
            return None


    async def find_one(self, query: dict):
        return await self.collection.find_one(query) or False

    async def find_all(self, query: dict = None):
        query = query or {}
        cursor = self.collection.find(query)
        return [doc async for doc in cursor]

    async def count(self, query: dict = None):
        query = query or {}
        return await self.collection.count_documents(query)

    async def delete_one(self, query: dict):
        await self.collection.delete_one(query)
        return await self.collection.count_documents({})

    async def delete_many(self, query: dict):
        await self.collection.delete_many(query)
        return await self.collection.count_documents({})

    async def update(self, query: dict, update: dict):
        result = await self.collection.update_one(query, {"$set": update})
        new_doc = await self.collection.find_one(query)
        return result.modified_count, new_doc

    async def replace(self, query: dict, new_data: dict):
        old = await self.collection.find_one(query)
        if not old:
            return None, None
        _id = old["_id"]
        await self.collection.replace_one({"_id": _id}, new_data)
        return old, new_data

    async def ensure_indexes(self, fields: list[str], unique: bool = False):
        """Create indexes on the given fields."""
        for field in fields:
            try:
                await self.collection.create_index(
                    [(field, ASCENDING)],
                    unique=unique if field == "_id" else False,
                    background=True,
                )
                LOGGERR.info(f"Ensured index on `{field}` in `{self.collection.name}`")
            except Exception as e:
                LOGGERR.warning(f"Index creation failed for `{field}`: {e}")

    @staticmethod
    async def close():
        alinachat_db_client.close()


async def __connect_first():
    test_col = MongoDB("test")
    await test_col.ensure_indexes(["_id"])  # Optional test index
    LOGGERR.info("✅ MongoDB connection initialized.")
