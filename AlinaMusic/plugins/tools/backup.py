import asyncio
import json
import os
from datetime import datetime

from bson import ObjectId
from pymongo import AsyncMongoClient as AsyncIOMotorClient
from pyrogram import filters
from pyrogram.errors import FloodWait

from AlinaMusic import app
from AlinaMusic.core.mongo import DB_NAME
from config import BANNED_USERS, MONGO_DB_URI, OWNER_ID


class CustomJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, ObjectId):
            return str(obj)  # Convert ObjectId to string
        if isinstance(obj, datetime):
            return obj.isoformat()  # Convert datetime to ISO 8601 format
        return super().default(obj)


async def ex_port(db, db_name):
    data = {}
    collections = await db.list_collection_names()

    for collection_name in collections:
        collection = db[collection_name]
        documents = await collection.find().to_list(length=None)
        data[collection_name] = documents

    file_path = os.path.join("cache", f"{db_name}_backup.txt")
    with open(file_path, "w") as backup_file:
        json.dump(data, backup_file, indent=4, cls=CustomJSONEncoder)

    return file_path


async def drop_db(client, db_name):
    await client.drop_database(db_name)


async def edit_or_reply(mystic, text):
    try:
        return await mystic.edit_text(text, disable_web_page_preview=True)
    except FloodWait as e:
        await asyncio.sleep(e.value)
        return await mystic.edit_text(text, disable_web_page_preview=True)
    try:
        await mystic.delete()
    except Exception:
        pass
    return await app.send_message(mystic.chat.id, text, disable_web_page_preview=True)


@app.on_message(filters.command("export") & ~BANNED_USERS)
async def export_database(client, message):
    if message.from_user.id not in OWNER_ID:
        return
    if MONGO_DB_URI is None:
        return await message.reply_text(
            "**Due to some privacy Issue, You can't Import/Export when you are using Yukki Database\n\n Please Fill Your MONGO_DB_URI in vars to use this features**"
        )
    mystic = await message.reply_text("Exporting Your MongoDB database...")
    _mongo_async_ = AsyncIOMotorClient(MONGO_DB_URI)
    databases = await _mongo_async_.list_database_names()

    for db_name in databases:
        if db_name in ["local", "admin", DB_NAME]:
            continue

        db = _mongo_async_[db_name]
        mystic = await edit_or_reply(
            mystic,
            f"Found data of {db_name} database. **Uploading**...",
        )

        file_path = await ex_port(db, db_name)
        try:
            await app.send_document(
                message.chat.id, file_path, caption=f"MongoDB backup data for {db_name}"
            )
        except FloodWait as e:
            await asyncio.sleep(e.value)

        try:
            os.remove(file_path)
        except Exception:
            pass

    db = _mongo_async_[DB_NAME]
    mystic = await edit_or_reply(mystic, f"Please wait...\nExporting data of the bot.")

    async def progress(current, total):
        try:
            percentage = current * 100 / total
            if (
                not hasattr(progress, "last_percentage")
                or percentage != progress.last_percentage
            ):
                progress.last_percentage = percentage
                await mystic.edit_text(f"Uploading... {percentage:.1f}%")
        except FloodWait as e:
            await asyncio.sleep(e.value)

    file_path = await ex_port(db, DB_NAME)
    try:
        await app.send_document(
            message.chat.id,
            file_path,
            caption=f"MongoDB backup of {app.mention}. You can import this in a new MongoDB instance by replying /import.",
            progress=progress,
        )
    except FloodWait as e:
        await asyncio.sleep(e.value)

    await mystic.delete()


@app.on_message(filters.command("import") & ~BANNED_USERS)
async def import_database(client, message):
    if message.from_user.id not in OWNER_ID:
        return

    if MONGO_DB_URI is None:
        return await message.reply_text(
            "Due to some privacy Issue, You can't Import/Export when you are using Yukki Database\n\n Please Fill Your MONGO_DB_URI in vars to use this features"
        )

    if not message.reply_to_message or not message.reply_to_message.document:
        return await message.reply_text(
            "You need to reply to an exported file to import it."
        )

    document = message.reply_to_message.document
    filename = document.file_name or "unknown.txt"
    db_name = filename.replace("_backup.txt", "").replace(".txt", "").strip()

    mystic = await message.reply_text(f"Downloading {filename}...")

    async def progress(current, total):
        try:
            percentage = current * 100 / total
            if (
                not hasattr(progress, "last_percentage")
                or percentage != progress.last_percentage
            ):
                progress.last_percentage = percentage
                await mystic.edit_text(f"Downloading... {percentage:.1f}%")
        except FloodWait as w:
            await asyncio.sleep(w.value)

    file_path = await message.reply_to_message.download(progress=progress)

    try:
        with open(file_path) as backup_file:
            data = json.load(backup_file)
    except (json.JSONDecodeError, OSError):
        return await edit_or_reply(
            mystic, "Invalid data format. Please provide a valid exported file."
        )

    if not isinstance(data, dict):
        return await edit_or_reply(
            mystic, "Invalid data format. Please provide a valid exported file."
        )

    _mongo_async_ = AsyncIOMotorClient(MONGO_DB_URI)
    db = _mongo_async_[db_name]  # Use dynamic DB name here

    try:
        for collection_name, documents in data.items():
            if documents:
                mystic = await edit_or_reply(
                    mystic, f"Importing...\nCollection {collection_name}."
                )
                collection = db[collection_name]

                for document in documents:
                    await collection.replace_one(
                        {"_id": document["_id"]}, document, upsert=True
                    )

        await edit_or_reply(
            mystic,
            f"✅ Data imported into **{db_name}** successfully."
        )
    except Exception as e:
        await edit_or_reply(mystic, f"❌ Error during import: {e}")

    if os.path.exists(file_path):
        os.remove(file_path)
