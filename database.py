from motor.motor_asyncio import AsyncIOMotorClient
from config import MONGO_URI

client = AsyncIOMotorClient(MONGO_URI)
db = client["WelcomeBot"]

users_col = db["users"]
chats_col = db["chats"]


async def add_user(user_id: int):
    await users_col.update_one(
        {"user_id": user_id},
        {"$set": {"user_id": user_id}},
        upsert=True
    )


async def get_all_users() -> list[int]:
    users = await users_col.find({}, {"_id": 0, "user_id": 1}).to_list(length=None)
    return [u["user_id"] for u in users]


async def add_chat(chat_id: int, is_admin: bool = False):
    await chats_col.update_one(
        {"chat_id": chat_id},
        {"$set": {"chat_id": chat_id, "is_admin": is_admin}},
        upsert=True
    )


async def remove_chat(chat_id: int):
    await chats_col.delete_one({"chat_id": chat_id})


async def get_all_chats() -> list[int]:
    chats = await chats_col.find({}, {"_id": 0, "chat_id": 1}).to_list(length=None)
    return [c["chat_id"] for c in chats]


async def get_admin_chats() -> list[int]:
    chats = await chats_col.find({"is_admin": True}, {"_id": 0, "chat_id": 1}).to_list(length=None)
    return [c["chat_id"] for c in chats]
