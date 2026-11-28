import json
import logging
import os
import threading
import time
from flask import Flask
import telebot
from telebot import types

logging.basicConfig(level=logging.INFO)

# Render / Hosting me Environment Variables set karo:
# BOT_TOKEN -> tera token
# ADMIN_ID  -> tera numeric Telegram user ID (jaise 123456789)
BOT_TOKEN = os.getenv("BOT_TOKEN", "9108762644:AAFsDHPW9UhCgX15F7viXUpobC7jKYiMIcY")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

# Force-Join Channels (Numeric IDs + Invite Links)
# Note: Bot ko dono channels me Admin banana zaroori hai
FORCE_CHANNELS = [
    {
        "chat_id": -1004383355739,
        "url": "https://t.me/+JDuCbUeyvR00ODll",
        "label": "Join Main⚡",
    },
    {
        "chat_id": -1004474453856,
        "url": "https://t.me/+ILptMG11g3c0ZDg1",
        "label": "Join Backup Channel",
    },
]

# Yahan apne OTP panel aur bots ke links update kar lena
PANEL_LINKS = [
    {"text": "🔐 OTP Panel 1", "url": "https://t.me/YourOTPPPanelBot1"},
    {"text": "⚡ OTP Panel 2", "url": "https://t.me/YourOTPPPanelBot2"},
    {"text": "🤖 Main Hub Bot", "url": "https://t.me/All_in_one09_bot"},
    {"text": "📢 Backup Channel", "url": "https://t.me/+ILptMG11g3c0ZDg1"},
]

USERS_FILE = "users.json"
bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

# Broadcast state track karne ke liye: {admin_id}
awaiting_broadcast = set()

# --- Flask Keep-Alive Server ---
web_app = Flask(__name__)


@web_app.route("/")
def home():
    return "Bot is alive!"


def run_web():
    port = int(os.getenv("PORT", 10000))
    web_app.run(host="0.0.0.0", port=port)


# --- User Storage Helpers ---
def load_users() -> set[int]:
    if not os.path.exists(USERS_FILE):
        return set()
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return set(int(uid) for uid in data)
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


# --- Force-Join Helpers ---
def get_missing_channels(user_id: int) -> list[dict]:
    missing = []
    for ch in FORCE_CHANNELS:
        chat_ref = ch["chat_id"]
        try:
            member = bot.get_chat_member(chat_ref, user_id)
            if member.status not in ("creator", "administrator", "member", "restricted"):
                missing.append(ch)
        except Exception as e:
            logging.warning(f"Force-join check failed for {chat_ref}: {e}")
            missing.append(ch)
    return missing


def build_force_join_keyboard(missing_channels: list[dict]) -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup(row_width=1)
    for ch in missing_channels:
        kb.add(types.InlineKeyboardButton(text=f"➕ {ch['label']}", url=ch["url"]))
    kb.add(types.InlineKeyboardButton(text="✅ Joined — Unlock Menu", callback_data="verify_join"))
    return kb


def build_main_menu(user_id: int) -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup(row_width=1)
    for item in PANEL_LINKS:
        kb.add(types.InlineKeyboardButton(text=item["text"], url=item["url"]))

    if is_admin(user_id):
        kb.add(types.InlineKeyboardButton(text="📣 Broadcast", callback_data="start_broadcast"))

    kb.add(types.InlineKeyboardButton(text="🔄 Refresh Menu", callback_data="refresh_menu"))
    return kb


def send_unlocked_panel(chat_id: int, user_id: int, message_id: int | None = None) -> None:
    text = (
        "⚡ <b>PANEL UNLOCKED</b> ⚡\n\n"
        "Neeche se apna OTP panel ya bot link open karo:"
    )
    markup = build_main_menu(user_id)
    if message_id:
        try:
            bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text=text,
                reply_markup=markup,
            )
            return
        except Exception:
            pass
    bot.send_message(chat_id, text, reply_markup=markup)


# --- Bot Handlers ---
@bot.message_handler(commands=["start"])
def handle_start(message: types.Message) -> None:
    user_id = message.from_user.id
    register_user(user_id)

    missing = get_missing_channels(user_id)
    if missing:
        bot.send_message(
            message.chat.id,
            "🔒 <b>Access Locked</b>\n\n"
            "Sare OTP panel links aur bot features use karne ke pehle neeche diye gaye channels join karo, phir <b>Joined — Unlock Menu</b> dabao:",
            reply_markup=build_force_join_keyboard(missing),
        )
        return

    send_unlocked_panel(message.chat.id, user_id)


@bot.message_handler(commands=["broadcast"])
def handle_broadcast_cmd(message: types.Message) -> None:
    user_id = message.from_user.id
    if not is_admin(user_id):
        bot.reply_to(message, "⛔ Yeh command sirf Admin ke liye hai.")
        return
    awaiting_broadcast.add(user_id)
    bot.send_message(
        message.chat.id,
        "📣 <b>Broadcast Mode On</b>\n\n"
        "Ab jo text ya photo bhejega, woh sabhi registered users ko send ho jayega.\n"
        "Cancel karne ke liye <code>/cancel</code> bhejo.",
    )


@bot.message_handler(commands=["cancel"])
def handle_cancel(message: types.Message) -> None:
    user_id = message.from_user.id
    awaiting_broadcast.discard(user_id)
    bot.send_message(message.chat.id, "❌ Broadcast mode cancelled.")


@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call: types.CallbackQuery) -> None:
    user_id = call.from_user.id
    register_user(user_id)

    if call.data == "verify_join":
        missing = get_missing_channels(user_id)
        if missing:
            bot.answer_callback_query(
                call.id,
                "❌ Abhi sab channels join nahi hue hain!",
                show_alert=True,
            )
            try:
                bot.edit_message_reply_markup(
                    chat_id=call.message.chat.id,
                    message_id=call.message.message_id,
                    reply_markup=build_force_join_keyboard(missing),
                )
            except Exception:
                pass
            return

        bot.answer_callback_query(call.id, "✅ Verified! Menu unlocked.")
        send_unlocked_panel(call.message.chat.id, user_id, call.message.message_id)
        return

    if call.data == "refresh_menu":
        missing = get_missing_channels(user_id)
        if missing:
            bot.answer_callback_query(call.id, "🔒 Pehle channels join karo.", show_alert=True)
            return
        bot.answer_callback_query(call.id, "🔄 Updated")
        send_unlocked_panel(call.message.chat.id, user_id, call.message.message_id)
        return

    if call.data == "start_broadcast":
        if not is_admin(user_id):
            bot.answer_callback_query(call.id, "⛔ Admin only!", show_alert=True)
            return
        awaiting_broadcast.add(user_id)
        bot.answer_callback_query(call.id, "📣 Send broadcast message")
        bot.send_message(
            call.message.chat.id,
            "📣 <b>Broadcast Message Bhejo</b>\n\n"
            "Apna text ya photo yahan send karo (cancel ke liye <code>/cancel</code> likho).",
        )
        return


@bot.message_handler(content_types=["text", "photo"])
def handle_messages(message: types.Message) -> None:
    user_id = message.from_user.id
    register_user(user_id)

    if is_admin(user_id) and user_id in awaiting_broadcast:
        awaiting_broadcast.discard(user_id)
        users = load_users()
        sent = 0
        failed = 0

        status_msg = bot.send_message(
            message.chat.id,
            f"⏳ Broadcasting to <b>{len(users)}</b> users...",
        )

        for uid in users:
            try:
                if message.content_type == "photo":
                    file_id = message.photo[-1].file_id
                    bot.send_photo(uid, file_id, caption=message.caption or "")
                else:
                    bot.send_message(uid, message.text)
                sent += 1
                time.sleep(0.05)
            except Exception:
                failed += 1

        bot.edit_message_text(
            chat_id=message.chat.id,
            message_id=status_msg.message_id,
            text=(
                "✅ <b>Broadcast Complete</b>\n\n"
                f"• Sent: <b>{sent}</b>\n"
                f"• Failed / Blocked: <b>{failed}</b>"
            ),
        )
        return

    missing = get_missing_channels(user_id)
    if missing:
        bot.send_message(
            message.chat.id,
            "🔒 Pehle required channels join karo:",
            reply_markup=build_force_join_keyboard(missing),
        )
        return

    send_unlocked_panel(message.chat.id, user_id)


if __name__ == "__main__":
    logging.info("Bot starting...")
    threading.Thread(target=run_web, daemon=True).start()
    bot.infinity_polling(skip_pending=True)
    
