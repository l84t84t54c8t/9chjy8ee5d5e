import io
import json
import os
import re

from pymongo import MongoClient
from pyrogram import filters
from pyrogram.types import Message

from AlinaMusic import app
from AlinaMusic.misc import SUDOERS

MONGO_DB_URI = os.getenv("MONGO_DB_URI")


@app.on_message(filters.command("mongochk"))
async def mongo_check_command(client, message: Message):
    if len(message.command) < 2:
        await message.reply(
            "Please provide your MongoDB URL with the command: `/mongochk your_mongo_url`"
        )
        return
    ok = await message.reply_text("**Please wait i am checking your mongo...**")
    mongo_url = message.command[1]

    try:
        mongo_client = MongoClient(mongo_url, serverSelectionTimeoutMS=5000)
        databases = mongo_client.list_database_names()

        result = (
            f"**MongoDB URL** `{mongo_url}` **is valid**.\n\n**Available Databases:**\n"
        )
        for db_name in databases:
            if db_name not in ["admin", "local"]:
                result += f"\n`{db_name}`:\n"
                db = mongo_client[db_name]
                for col_name in db.list_collection_names():
                    result += f"  `{col_name}` ({db[col_name].count_documents({})} documents)\n"

        if len(result) > 4096:
            paste_url = await Alinabin(result)
            await ok.delete()
            await message.reply(
                f"**The database list is too long to send here. You can view it at:** {paste_url}"
            )
        else:
            await ok.delete()
            await message.reply(result)

        mongo_client.close()

    except Exception as e:
        await message.reply(
            f"**Failed to connect to MongoDB**\n\n**Your Mongodb is dead❌**\n\n**Error:-** `{e}`"
        )


# ==============================[⚠️ DELETE DATABASE ⚠️]===================


def delete_collection(client, db_name, col_name):
    db = client[db_name]
    db.drop_collection(col_name)


def delete_database(client, db_name):
    client.drop_database(db_name)


def list_databases_and_collections(client):
    numbered_list = []
    counter = 1
    for db_name in client.list_database_names():
        if db_name not in ["admin", "local"]:
            numbered_list.append((counter, db_name, None))
            counter += 1
            db = client[db_name]
            for col_name in db.list_collection_names():
                numbered_list.append((counter, db_name, col_name))
                counter += 1
    return numbered_list


@app.on_message(
    filters.command(["deletedb", "deletedatabase", "deldb", "deldatabase"]) & SUDOERS
)
async def delete_db_command(client, message: Message):
    try:
        mongo_client = MongoClient(MONGO_DB_URI, serverSelectionTimeoutMS=5000)
        databases_and_collections = list_databases_and_collections(mongo_client)

        if len(message.command) == 1:
            if len(databases_and_collections) > 0:
                result = "**MongoDB Databases and Collections given below you can delete by /deldb 1,2,7,5 (your choice you can delete multiple databse in one command with multiple count value seperated by comma:**\n\n"
                for num, db_name, col_name in databases_and_collections:
                    if col_name:
                        result += f"{num}.) `{col_name}`\n"
                    else:
                        result += f"\n{num}.) **{db_name}** (Database)\n"
                ok = await message.reply(result)
            else:
                await message.reply("**No user databases found. ❌**")

        elif "," in message.command[1]:
            numbers = message.command[1].split(",")
            failed = []
            for num_str in numbers:
                num_str = num_str.strip()
                if num_str.isdigit():
                    number = int(num_str)
                    if number > 0 and number <= len(databases_and_collections):
                        num, db_name, col_name = databases_and_collections[number - 1]
                        try:
                            if col_name:
                                delete_collection(mongo_client, db_name, col_name)
                                await message.reply(
                                    f"**Collection** `{col_name}` **in database** `{db_name}` **has been deleted successfully. 🧹**\n\n**Check Rest databse by: /checkdb, /deldb**"
                                )
                                await ok.delete()
                            else:
                                delete_database(mongo_client, db_name)
                                await message.reply(
                                    f"**Database** `{db_name}` **has been deleted successfully. 🧹**\n\n**Check Rest databse by: /checkdb, /deldb**"
                                )
                                await ok.delete()
                        except Exception:
                            failed.append(num_str)
                    else:
                        failed.append(num_str)
                else:
                    failed.append(num_str)

            if failed:
                await message.reply(
                    f"Some entries could not be deleted or were invalid: {', '.join(failed)} ❌\n\n**Check Rest databse by: /checkdb, /deldb**"
                )

        elif message.command[1].isdigit():
            number = int(message.command[1])
            if number > 0 and number <= len(databases_and_collections):
                num, db_name, col_name = databases_and_collections[number - 1]
                if col_name:
                    delete_collection(mongo_client, db_name, col_name)
                    await message.reply(
                        f"**Collection** `{col_name}` **in database** `{db_name}` **has been deleted successfully. 🧹**\n\n**Check Rest databse by: /checkdb, /deldb**"
                    )
                else:
                    delete_database(mongo_client, db_name)
                    await message.reply(
                        f"**Database** `{db_name}` **has been deleted successfully. 🧹**\n\n**Check Rest databse by: /checkdb, /deldb**"
                    )
            else:
                await message.reply("**Invalid number. Please check the list again.**")

        else:
            db_name = message.command[1]

            if len(message.command) == 3:
                col_name = message.command[2]
                if db_name in [db[1] for db in databases_and_collections if not db[2]]:
                    delete_collection(mongo_client, db_name, col_name)
                    await message.reply(
                        f"**Collection** `{col_name}` **in database** `{db_name}` **has been deleted successfully. 🧹**\n\n**Check Rest databse by: /checkdb, /deldb**"
                    )
                else:
                    await message.reply(
                        f"**Database** `{db_name}` **does not exist. ❌**"
                    )

            else:
                if db_name in [db[1] for db in databases_and_collections if not db[2]]:
                    delete_database(mongo_client, db_name)
                    await message.reply(
                        f"**Database** `{db_name}` **has been deleted successfully. 🧹**\n\n**Check Rest databse by: /checkdb, /deldb**"
                    )
                else:
                    await message.reply(
                        f"**Database** `{db_name}` **does not exist. ❌**"
                    )

        mongo_client.close()

    except Exception:
        await message.reply(f"**Failed to delete databases Try to delete by count**")


# ==============================[⚠️ CHECK DATABASE ⚠️]====================


# Environment variable for the MongoDB URL
MONGO_DB_URI = os.getenv("MONGO_DB_URI")

# Command handler for /checkdb


@app.on_message(filters.command(["checkdb", "checkdatabase"]) & SUDOERS)
async def check_db_command(client, message: Message):
    try:
        ok = await message.reply_text(
            "**Please wait while checking your bot mongodb database...**"
        )
        mongo_client = MongoClient(MONGO_DB_URI, serverSelectionTimeoutMS=5000)
        databases = mongo_client.list_database_names()

        if len(databases) > 2:  # More than just admin and local
            result = "MongoDB Databases:\n"
            for db_name in databases:
                if db_name not in ["admin", "local"]:
                    result += f"\n{db_name}:\n"
                    db = mongo_client[db_name]
                    for col_name in db.list_collection_names():
                        collection = db[col_name]
                        result += f"  {col_name} ({collection.count_documents({})} documents)\n"

            # Check if message exceeds Telegram's limit
            if len(result) > 4096:  # Telegram's message length limit is 4096 characters
                paste_url = await Alinabin(result)
                await message.reply(
                    f"**The database list is too long to send here. You can view it at:** {paste_url}"
                )
                await ok.delete()
            else:
                await ok.delete()
                await message.reply(result)
        else:
            await ok.delete()
            await message.reply("**No user databases found. ❌**")

        mongo_client.close()

    except Exception as e:
        await ok.delete()
        await message.reply(f"**Failed to check databases:** {e}")


# ============================================[ ⚠️ TRANSFER DATABASE ⚠️ ]=

mongo_url_pattern = re.compile(r"mongodb(?:\+srv)?:\/\/[^\s]+")

# Function to backup old MongoDB data


def backup_old_mongo_data(old_client):
    backup_data = {}
    for db_name in old_client.list_database_names():
        db = old_client[db_name]
        backup_data[db_name] = {}
        for col_name in db.list_collection_names():
            collection = db[col_name]
            backup_data[db_name][col_name] = list(
                collection.find()
            )  # Store all documents
    return backup_data


# Function to restore data to new MongoDB instance


def restore_data_to_new_mongo(new_client, backup_data):
    for db_name, collections in backup_data.items():
        db = new_client[db_name]
        for col_name, documents in collections.items():
            collection = db[col_name]
            if documents:
                # Insert all documents into the new collection
                collection.insert_many(documents)


# Command handler for `/transferdb`


@app.on_message(
    filters.command(
        ["transferdb", "copydb", "paste", "copydatabase", "transferdatabase"]
    )
    & SUDOERS
)
async def transfer_db_command(client, message: Message):
    try:
        if len(message.command) == 2:
            main_mongo_url = MONGO_DB_URI
            target_mongo_url = message.command[1]
        elif len(message.command) == 3:
            main_mongo_url = message.command[1]
            target_mongo_url = message.command[2]
        else:
            await message.reply("Please provide one or two MongoDB URLs as required.")
            return

        if not re.match(mongo_url_pattern, target_mongo_url):
            await message.reply("**The target MongoDB URL format is invalid! ❌**")
            return

        # Backup data from the main MongoDB instance
        main_client = MongoClient(main_mongo_url, serverSelectionTimeoutMS=5000)
        backup_data = backup_old_mongo_data(main_client)
        main_client.close()

        # Restore to the target MongoDB instance
        target_client = MongoClient(target_mongo_url, serverSelectionTimeoutMS=5000)
        restore_data_to_new_mongo(target_client, backup_data)
        target_client.close()

        await message.reply("**Data transfer to the new MongoDB is successful! 🎉**")

    except Exception as e:
        await message.reply(f"**Data transfer failed:** {e}")


# ================DOWNLOAD-DATA===================


@app.on_message(filters.command("downloaddata") & SUDOERS)
async def download_data_command(client, message: Message):
    try:
        mongo_url = MONGO_DB_URI  # Replace with your actual MongoDB URI if needed
        mongo_client = MongoClient(mongo_url, serverSelectionTimeoutMS=5000)

        data = {}
        for db_name in mongo_client.list_database_names():
            if db_name not in ["admin", "local"]:
                data[db_name] = {}
                db = mongo_client[db_name]
                for col_name in db.list_collection_names():
                    data[db_name][col_name] = list(db[col_name].find())

        mongo_client.close()

        # Convert data to text format
        text_data = ""
        for db_name, collections in data.items():
            text_data += f"Database: {db_name}\n"
            for col_name, documents in collections.items():
                text_data += f"  Collection: {col_name}\n"
                for doc in documents:
                    # Convert doc to JSON string
                    text_data += f"    {json.dumps(doc, default=str)}\n"

        # Prepare the file
        file = io.BytesIO(text_data.encode("utf-8"))
        file.name = "mongo_data.txt"
        await client.send_document(chat_id=message.chat.id, document=file)

    except Exception as e:
        await message.reply(f"**Failed to download data:** {e}")


@app.on_message(filters.command("downloaddb") & SUDOERS)
async def download_db_command(client, message: Message):
    try:
        # Extract the database name from the command
        args = message.text.split(maxsplit=1)
        if len(args) < 2:
            return await message.reply(
                "**Please specify a database name!**\nUsage: `/downloaddb <db_name>`"
            )

        db_name = args[1].strip()  # Remove spaces
        # Convert to lowercase for case-insensitive comparison
        db_name_lower = db_name.lower()

        mongo_url = MONGO_DB_URI  # Ensure this variable is correctly set
        mongo_client = MongoClient(mongo_url, serverSelectionTimeoutMS=5000)

        # Get database names (all lowercase)
        db_names = {name.lower(): name for name in mongo_client.list_database_names()}

        # Check if the requested database exists (case-insensitive match)
        if db_name_lower not in db_names:
            return await message.reply(f"**Database `{db_name}` not found!**")

        # Get the actual case-sensitive database name
        real_db_name = db_names[db_name_lower]

        file = io.BytesIO()
        file.write(f"Database: {real_db_name}\n".encode())

        db = mongo_client[real_db_name]
        for col_name in db.list_collection_names():
            file.write(f"  Collection: {col_name}\n".encode())
            for doc in db[col_name].find():
                file.write(f"    {json.dumps(doc, default=str)}\n".encode())

        mongo_client.close()

        file.name = f"{real_db_name}_data.txt"
        await client.send_document(chat_id=message.chat.id, document=file)

    except Exception as e:
        await message.reply(f"**Failed to download data:** {e}")


@app.on_message(filters.command("downloadcol") & SUDOERS)
async def download_collection_command(client, message: Message):
    try:
        # Extract the collection name from the command
        args = message.text.split(maxsplit=1)
        if len(args) < 2:
            return await message.reply(
                "**Please specify a collection name!**\nUsage: `/downloadcol <col_name>`"
            )

        col_name = args[1].strip()  # Collection name

        mongo_url = MONGO_DB_URI  # Ensure this variable is correctly set
        mongo_client = MongoClient(mongo_url, serverSelectionTimeoutMS=5000)

        # List all databases
        databases = mongo_client.list_database_names()

        # Iterate over each database and check for the collection
        found = False
        for db_name in databases:
            db = mongo_client[db_name]
            if col_name in db.list_collection_names():
                collection = db[col_name]
                documents = list(collection.find())
                if documents:
                    found = True
                    # Prepare data for download as text
                    text_data = f"Collection: {col_name}\n"
                    for doc in documents:
                        text_data += f"    {json.dumps(doc, default=str)}\n"

                    file = io.BytesIO(text_data.encode("utf-8"))
                    file.name = f"{col_name}_data.txt"

                    # Send the file as a document to the chat
                    await client.send_document(chat_id=message.chat.id, document=file)
                    break

        # If collection is not found in any database
        if not found:
            await message.reply(
                f"**Collection `{col_name}` not found in any database!**"
            )

        mongo_client.close()

    except Exception as e:
        await message.reply(f"**Failed to download collection data:** {e}")


__MODULE__ = "MongoDB"
__HELP__ = """
**MongoDB Management Commands:**

• /deletedb : You can delete by /deletedb 1,2,7,5.

• /deletedb [database_name] [collection_name]: Deletes the specified collection within the database.

• /deletedb all: Deletes all user databases.

• /checkdb: Lists all databases and collections with the number of documents in the MongoDB.

• **MongoDB Transfer Commands:**

• /transferdb [new_mongo_url]: - Transfers all databases from the old MongoDB (from environment) to the new MongoDB URL.

• /downloaddata - Download your all data from database in a document file.

• /downloaddb - Download your data from database in a document file.

• /mongochk [MongoDB_URL]: Verifies the given MongoDB URL and lists all databases and collections in it.
"""
