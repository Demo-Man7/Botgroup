import asyncio
import logging
from pyrogram import Client, filters, enums
from pyrogram.types import Message, ChatMemberUpdated
from pyrogram.errors import FloodWait
from config import OWNER_ID
from database import add_user, get_all_users, add_chat, remove_chat, get_all_chats

logger = logging.getLogger(__name__)

_broadcast_lock = asyncio.Lock()  # တစ်ချိန်တည်း broadcast ၂ ခု မဖြစ်စေရန်


@Client.on_message(filters.command("start") & filters.private, group=10)
async def save_user(client: Client, message: Message):
    if message.from_user:
        await add_user(message.from_user.id)


@Client.on_chat_member_updated(group=10)
async def auto_save_chat(client: Client, chat_member: ChatMemberUpdated):
    new_m = getattr(chat_member, "new_chat_member", None) or getattr(chat_member, "new_member", None)
    if not new_m or not new_m.user:
        return

    if new_m.user.id == client.me.id:
        chat_id = chat_member.chat.id
        if new_m.status in [enums.ChatMemberStatus.MEMBER, enums.ChatMemberStatus.ADMINISTRATOR]:
            is_admin = (new_m.status == enums.ChatMemberStatus.ADMINISTRATOR)
            await add_chat(chat_id, is_admin=is_admin)
        elif new_m.status in [enums.ChatMemberStatus.LEFT, enums.ChatMemberStatus.BANNED]:
            await remove_chat(chat_id)


# FloodWait ကို ကိုင်တွယ်ပြီး ပို့ပေးမည့် helper
async def _safe_send(query: Message, chat_id: int, retries: int = 3):
    for attempt in range(retries):
        try:
            await query.copy(chat_id=chat_id)
            return True, None
        except FloodWait as e:
            wait = e.value + 3
            logger.warning(f"FloodWait {wait}s → chat {chat_id}")
            await asyncio.sleep(wait)
        except Exception as e:
            return False, str(e)
    return False, "Max retries exceeded"


@Client.on_message(filters.command("broadcast") & filters.user(OWNER_ID))
async def broadcast_message(client: Client, message: Message):
    if _broadcast_lock.locked():
        return await message.reply_text(
            "⚠️ Broadcast တစ်ခု လုပ်ဆောင်နေဆဲဖြစ်ပါတယ်။ ပြီးဆုံးသည်အထိ စောင့်ပါ။"
        )

    if not message.reply_to_message:
        return await message.reply_text(
            "ကျေးဇူးပြု၍ Broadcast လုပ်လိုသည့် စာသား (သို့) ပုံကို Reply လုပ်ပြီးမှ /broadcast ဟု ပို့ပါ။"
        )

    async with _broadcast_lock:
        users = await get_all_users()
        chats = await get_all_chats()
        query = message.reply_to_message

        status = await message.reply_text("📤 Broadcast စတင်နေပါပြီ...")

        ok_users = ok_chats = fail_users = fail_chats = 0

        # User များ
        for uid in users:
            ok, err = await _safe_send(query, uid)
            if ok:
                ok_users += 1
            else:
                fail_users += 1
                logger.warning(f"User {uid} failed: {err}")
            await asyncio.sleep(0.5)   # ⭐ ၀.၅ စက္ကန့် ခြား

        # Group များ
        for cid in chats:
            ok, err = await _safe_send(query, cid)
            if ok:
                ok_chats += 1
            else:
                fail_chats += 1
                logger.warning(f"Chat {cid} failed: {err}")
            await asyncio.sleep(0.5)

        await status.edit_text(
            f"✅ **Broadcast ပြီးစီးပါပြီ**\n\n"
            f"👤 User ရောက်ရှိမှု: {ok_users} ဦး (မအောင်: {fail_users})\n"
            f"👥 Group ရောက်ရှိမှု: {ok_chats} ခု (မအောင်: {fail_chats})\n"
            f"📊 စုစုပေါင်း: {ok_users + ok_chats} ခု\n"
            f"❌ မအောင်မြင်မှု: {fail_users + fail_chats} ခု"
        )
