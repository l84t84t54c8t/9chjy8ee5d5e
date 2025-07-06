from sys import exit as exiter
import logging

from pymongo import AsyncMongoClient
from pymongo.errors import PyMongoError

from AlinaMusic.logging import *
from AlinaMusic.logging import LOGGERR

from config import DB_NAME, MONGO_DB_URI


try:
    alinachat_db_client = AsyncMongoClient(MONGO_DB_URI)
except PyMongoError as f:
    LOGGERR.error(f"Error in Mongodb: {f}")
    exiter(1)
alinachat_main_db = alinachat_db_client[DB_NAME]


class MongoDB:
    """Async Class for interacting with Bot database."""

    def __init__(self, collection) -> None:
        self.collection = alinachat_main_db[collection]

    # Insert one entry into collection
    async def insert_one(self, document):
        result = await self.collection.insert_one(document)
        return repr(result.inserted_id)

    # Find one entry from collection
    async def find_one(self, query):
        result = await self.collection.find_one(query)
        if result:
            return result
        return False

    # Find entries from collection
    async def find_all(self, query=None):
        if query is None:
            query = {}
        cursor = self.collection.find(query)
        return [doc async for doc in cursor]

    # Count entries from collection
    async def count(self, query=None):
        if query is None:
            query = {}
        return await self.collection.count_documents(query)

    # Delete entry/entries from collection
    async def delete_one(self, query):
        await self.collection.delete_many(query)
        return await self.collection.count_documents({})

    # Replace one entry in collection
    async def replace(self, query, new_data):
        old = await self.collection.find_one(query)
        if not old:
            return None, None
        _id = old["_id"]
        await self.collection.replace_one({"_id": _id}, new_data)
        new = await self.collection.find_one({"_id": _id})
        return old, new

    # Update one entry from collection
    async def update(self, query, update):
        result = await self.collection.update_one(query, {"$set": update})
        new_document = await self.collection.find_one(query)
        return result.modified_count, new_document

    @staticmethod
    async def close():
        alinachat_db_client.close()


async def __connect_first():
    _ = MongoDB("test")
    LOGGERR.info("Initialized Database!\n")

# To call this on startup, remember to await __connect_first() from an async context
