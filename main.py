import json
import logging
import os
import threading
import time
from flask import Flask
import telebot
from telebot import types

logging.basicConfig(level=logging.INFO)

# Render Environment Variables me bhi set kar sakte ho, ya direct yahan se chalega
BOT_TOKEN = os.getenv("BOT_TOKEN", "9108762644:AAFsDHPW9UhCgX15F7viXUpobC7jKYiMIcY")
ADMIN_ID = int(os.getenv("ADMIN_ID", "8429424734"))  # Tera numeric ID (ref link se)

# Force-Join Channels (Bot ko dono channels me Admin banana zaroori hai)
CHANNEL_1_ID = -1004474453856  # https://t.me/+ILptMG11g3c0ZDg1
CHANNEL_2_ID = -1004383355739  # https://t.me/+UyBmDcQRKORlNGI1 (agar alag channel hai toh iski ID update kar lena)

FORCE_CHANNELS = [
    {"chat_id": CHANNEL_1_ID, "text": "📢 JOIN CHANNEL 1", "url": "https://t.me/+ILptMG11g3c0ZDg1"},
    {"chat_id": CHANNEL_2_ID, "text": "📢 JOIN CHANNEL 2", "url": "https://t.me/+UyBmDcQRKORlNGI1"},
]

USERS_FILE = "users.json"
bot = telebot.TeleBot(BOT_TOKEN)
awaiting_broadcast = set()

# --- Flask Keep-Alive Server (Render 15-min stop fix) ---
web_app = Flask(__name__)


@web_app.route("/")
def home():
    return "MOHIT FZX Bot is Alive!"


def run_web():
    port = int(os.getenv("PORT", 10000))
    web_app.run(host="0.0.0.0", port=port)


# --- User Storage ---
def load_users() -> set[int]:
    if not os.path.exists(USERS_FILE):
        return set()
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return set(int(uid) for uid in json.load(f))
    except Exception:
        return set()


def save_users(users_set: set[int]) -> None:
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(list(users_set)), f)


def register_user(user_id: int) -> None:
    users = load_users()
    if user_id not in users:
        users.add(user_id)
        save_users(users)


def is_admin(user_id: int) -> bool:
    return ADMIN_ID != 0 and user_id == ADMIN_ID


# --- Force-Join Check ---
def is_user_joined_all(user_id: int) -> bool:
    for ch in FORCE_CHANNELS:
        try:
            member = bot.get_chat_member(ch["chat_id"], user_id)
            if member.status not in ("creator", "administrator", "member", "restricted"):
                return False
        except Exception as e:
            logging.warning(f"Force-join check failed for {ch['chat_id']}: {e}")
            return False
    return True


# --- Keyboards & Messages ---
def get_force_join_markup() -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup(row_width=1)
    for ch in FORCE_CHANNELS:
        kb.add(types.InlineKeyboardButton(text=ch["text"], url=ch["url"]))
    kb.add(types.InlineKeyboardButton(text="✅ I HAVE JOINED", callback_data="/claim"))
    return kb


def get_unlocked_markup(user_id: int) -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(types.InlineKeyboardButton(text="🔗 OTP PANEL 1", url="https://t.me/eraXotp_bot?start=ref_8429424734"))
    kb.add(types.InlineKeyboardButton(text="🔗 OTP PANEL 2", url="https://t.me/PDOTPROBOT?start=ref_8429424734"))
    kb.add(types.InlineKeyboardButton(text="🤖 Most wanted bot 🥶", url="https://t.me/HardXotp_Bot?start=ref_8429424734"))
    kb.add(types.InlineKeyboardButton(text="🔗 OTP PANEL 4☠️", url="https://t.me/mahibhaiaurasmsbot?start=ref_8472943262"))
    kb.add(types.InlineKeyboardButton(text="🔗 new otp panel☠️", url="https://t.me/PDOTPROBOT?start=ref_8429424734"))
    kb.add(types.InlineKeyboardButton(text="💬 Contact Admin", callback_data="/contact"))

    # Sirf Admin ko Broadcast button dikhega
    if is_admin(user_id):
        kb.add(types.InlineKeyboardButton(text="📣 Broadcast Message", callback_data="/broadcast"))

    return kb


def send_force_join_msg(chat_id: int) -> None:
    text = (
        "🔥 WELCOME TO otp panels BOT 🔥\n\n"
        "📢 Is bot ko use karne ke liye aapko hamare channels join karna zaroori hai!\n\n"
        "👇 Niche diye gaye buttons par click karke channels join karein:"
    )
    bot.send_message(chat_id, text, reply_markup=get_force_join_markup())


def send_unlocked_msg(chat_id: int, user_id: int, message_id: int | None = None) -> None:
    text = (
        "👑 WELCOME TO MOHIT FZX 👑\n\n"
        "🔥 नमस्कार! आपका हमारे Telegram Account पर स्वागत है। ❤️\n\n"
        "🚀 यहाँ आपको मिलेंगे हमारे सभी जरूरी OTP Panel और Bot Links एक ही जगह पर।\n\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "📲 नीचे दिए गए बटन पर क्लिक करें:\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        "👤 Admin / Contact: @FZXMOHIT1\n"
        "💬 Need help? Type /contact\n\n"
        "⚡ Fast Service | 24×7 Support\n"
        "💀 POWERED BY MOHIT™ 🚀"
    )
    markup = get_unlocked_markup(user_id)
    if message_id:
        try:
            bot.edit_message_text(chat_id=chat_id, message_id=message_id, text=text, reply_markup=markup)
            return
        except Exception:
            pass
    bot.send_message(chat_id, text, reply_markup=markup)


def send_contact_msg(chat_id: int) -> None:
    text = (
        "👋 Hello Bhai! Are you trying to contact me? 🤔💬\n\n"
        "Agar koi dikkat ya query hai, toh seedha niche diye gaye button par click karke mujhe message karo! 🚀🔥\n\n"
        "👤 Official Admin: @FZXMOHIT1"
    )
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(types.InlineKeyboardButton(text="📩 Message Admin Now", url="https://t.me/FZXMOHIT1"))
    bot.send_message(chat_id, text, reply_markup=kb)


# --- Command Handlers ---
@bot.message_handler(commands=["start"])
def cmd_start(message: types.Message) -> None:
    user_id = message.from_user.id
    register_user(user_id)

    if not is_user_joined_all(user_id):
        send_force_join_msg(message.chat.id)
        return

    send_unlocked_msg(message.chat.id, user_id)


@bot.message_handler(commands=["contact"])
def cmd_contact(message: types.Message) -> None:
    register_user(message.from_user.id)
    send_contact_msg(message.chat.id)


@bot.message_handler(commands=["broadcast"])
def cmd_broadcast(message: types.Message) -> None:
    user_id = message.from_user.id
    if not is_admin(user_id):
        bot.reply_to(message, "⛔ Yeh command sirf Admin ke liye hai.")
        return

    awaiting_broadcast.add(user_id)
    users_count = len(load_users())
    bot.send_message(
        message.chat.id,
        f"📣 Broadcast Mode ON (Total Users: {users_count})\n\n"
        "Ab apna text ya photo bhejo jo sabhi users ko send karna hai.\n"
        "Cancel karne ke liye /cancel likho.",
    )


@bot.message_handler(commands=["cancel"])
def cmd_cancel(message: types.Message) -> None:
    awaiting_broadcast.discard(message.from_user.id)
    bot.send_message(message.chat.id, "❌ Broadcast cancel kar diya gaya hai.")


# --- Callback Button Handlers (/claim, /contact, /broadcast) ---
@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call: types.CallbackQuery) -> None:
    user_id = call.from_user.id
    register_user(user_id)

    if call.data == "/claim":
        if not is_user_joined_all(user_id):
            bot.answer_callback_query(
                call.id,
                "❌ Bhai pehle dono channels join karo, tabhi access unlock hoga!",
                show_alert=True,
            )
            return

        bot.answer_callback_query(call.id, "✅ Verified! Welcome to MOHIT FZX")
        send_unlocked_msg(call.message.chat.id, user_id, call.message.message_id)
        return

    if call.data == "/contact":
        bot.answer_callback_query(call.id)
        send_contact_msg(call.message.chat.id)
        return

    if call.data == "/broadcast":
        if not is_admin(user_id):
            bot.answer_callback_query(call.id, "⛔ Admin Only!", show_alert=True)
            return

        awaiting_broadcast.add(user_id)
        users_count = len(load_users())
        bot.answer_callback_query(call.id, "📣 Broadcast Mode ON")
        bot.send_message(
            call.message.chat.id,
            f"📣 Broadcast Mode ON (Total Users: {users_count})\n\n"
            "Ab apna text ya photo bhejo jo sabhi users ko send karna hai.\n"
            "Cancel karne ke liye /cancel likho.",
        )
        return


# --- Broadcast Execution & General Messages ---
@bot.message_handler(content_types=["text", "photo"])
def handle_all_messages(message: types.Message) -> None:
    user_id = message.from_user.id
    register_user(user_id)

    if is_admin(user_id) and user_id in awaiting_broadcast:
        awaiting_broadcast.discard(user_id)
        users = load_users()
        sent = 0
        failed = 0

        status = bot.send_message(message.chat.id, f"⏳ Broadcasting to {len(users)} users...")

        for uid in users:
            try:
                if message.content_type == "photo":
                    bot.send_photo(uid, message.photo[-1].file_id, caption=message.caption or "")
                else:
                    bot.send_message(uid, message.text)
                sent += 1
                time.sleep(0.05)
            except Exception:
                failed += 1

        bot.edit_message_text(
            chat_id=message.chat.id,
            message_id=status.message_id,
            text=f"✅ Broadcast Complete!\n\n• Sent: {sent}\n• Failed/Blocked: {failed}",
        )
        return

    if not is_user_joined_all(user_id):
        send_force_join_msg(message.chat.id)
        return

    send_unlocked_msg(message.chat.id, user_id)


if __name__ == "__main__":
    logging.info("MOHIT FZX Bot starting...")
    threading.Thread(target=run_web, daemon=True).start()
    bot.infinity_polling(skip_pending=True)
    
