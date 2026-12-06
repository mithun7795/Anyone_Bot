
import os
import hashlib
import threading
from urllib.parse import urlencode

import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from flask import Flask, request, abort

TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise RuntimeError("BOT_TOKEN is missing!")

GROUP_LINK = "https://t.me/+waMaNp63RYU2NTY1"

bot = telebot.TeleBot(TOKEN, threaded=False)
app = Flask(__name__)

POST_TEXT = (
    "👇👇👇\n\n"
    "🌍 SHARE WITH ALL GROUPS!\n"
    "🎬 FIND ALL TYPES OF MOVIES HERE! 🍿🔥\n\n"
    "🌍 ಎಲ್ಲಾ ಗ್ರೂಪ್‌ಗಳಿಗೂ ಶೇರ್ ಮಾಡಿ!\n"
    "🎬 ಎಲ್ಲಾ ತರಹದ ಮೂವಿಗಳು ಇಲ್ಲಿ ಸಿಗುತ್ತವೆ! ❤️"
)

SHARE_TEXT = (
    POST_TEXT
    + "\n\n"
    + GROUP_LINK
    + "\n"
    + GROUP_LINK
    + "\n"
    + GROUP_LINK
)

AUTO_INTERVAL = 300

stop_event = threading.Event()
stop_event.set()

auto_lock = threading.Lock()
last_message_id = None
active_chat_id = None

WEBHOOK_SECRET = hashlib.sha256(TOKEN.encode()).hexdigest()

BASE_URL = os.getenv(
    "RENDER_EXTERNAL_URL",
    "https://anyone-bot.onrender.com"
).rstrip("/")

WEBHOOK_URL = BASE_URL + "/webhook"


def is_admin(message):
    try:
        member = bot.get_chat_member(
            message.chat.id,
            message.from_user.id
        )
        return member.status in ["creator", "administrator"]

    except Exception as e:
        print("ADMIN CHECK ERROR:", repr(e))
        return False


def is_test_message(text):
    value = text.strip().lower()
    return value in ["test", "ಟೆಸ್ಟ್", "/test", "/ಟೆಸ್ಟ್"]


# ಸಾಮಾನ್ಯ ಸದಸ್ಯರ / ಕಮಾಂಡ್ ಡಿಲೀಟ್
# ಟೆಸ್ಟ್ ಮೆಸೇಜ್ ಮಾತ್ರ ಉಳಿಯುತ್ತದೆ
@bot.message_handler(
    content_types=["text"],
    func=lambda message: (
        message.chat.type in ["group", "supergroup"]
        and message.text is not None
        and message.text.strip().startswith("/")
        and not is_test_message(message.text)
        and message.from_user is not None
        and not is_admin(message)
    )
)
def delete_member_commands(message):
    try:
        bot.delete_message(
            message.chat.id,
            message.message_id
        )
        print("MEMBER COMMAND DELETED:", message.message_id)

    except Exception as e:
        print("COMMAND DELETE ERROR:", repr(e))


def delete_old_message(chat_id):
    global last_message_id

    if last_message_id is None:
        return

    old_id = last_message_id
    last_message_id = None

    try:
        bot.delete_message(chat_id, old_id)
        print("OLD SHARE MESSAGE DELETED:", old_id)

    except Exception as e:
        print("DELETE ERROR:", repr(e))


def send_share_button(chat_id):
    global last_message_id

    try:
        keyboard = InlineKeyboardMarkup()

        share_url = "https://t.me/share/url?" + urlencode({
            "text": SHARE_TEXT
        })

        keyboard.add(
            InlineKeyboardButton(
                "📤 SHARE YOUR FRIENDS THIS GROUP",
                url=share_url
            )
        )

        msg = bot.send_message(
            chat_id,
            POST_TEXT,
            reply_markup=keyboard
        )

        last_message_id = msg.message_id
        print("NEW SHARE MESSAGE SENT:", msg.message_id)

    except Exception as e:
        print("SEND MESSAGE ERROR:", repr(e))


def auto_post(chat_id):
    while not stop_event.is_set():

        delete_old_message(chat_id)

        if stop_event.is_set():
            break

        send_share_button(chat_id)

        if stop_event.wait(AUTO_INTERVAL):
            break

    print("AUTO SHARE THREAD STOPPED")


@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(
        message,
        "👋 Welcome!\n\nYour bot is working successfully! ✅"
    )


@bot.message_handler(commands=["autoshare"])
def start_auto(message):
    global last_message_id, active_chat_id

    print("AUTOSHARE COMMAND RECEIVED")

    if message.chat.type not in ["group", "supergroup"]:
        bot.reply_to(
            message,
            "❌ Please use this command in the group."
        )
        return

    with auto_lock:
        if not stop_event.is_set():
            bot.reply_to(
                message,
                "⚠️ Auto SHARE is already running!"
            )
            return

        last_message_id = None
        active_chat_id = message.chat.id
        stop_event.clear()

        bot.reply_to(
            message,
            "✅ Auto SHARE started!"
        )

        threading.Thread(
            target=auto_post,
            args=(active_chat_id,),
            daemon=True
        ).start()


@bot.message_handler(commands=["stopautoshare"])
def stop_auto(message):
    stop_event.set()

    bot.reply_to(
        message,
        "🛑 Auto SHARE stopped."
    )


# JOIN message delete
@bot.message_handler(content_types=["new_chat_members"])
def delete_join_message(message):
    if message.chat.type not in ["group", "supergroup"]:
        return

    try:
        bot.delete_message(
            message.chat.id,
            message.message_id
        )
        print("JOIN MESSAGE DELETED:", message.message_id)

    except Exception as e:
        print("JOIN MESSAGE DELETE ERROR:", repr(e))


# LEFT message delete
@bot.message_handler(content_types=["left_chat_member"])
def delete_left_message(message):
    if message.chat.type not in ["group", "supergroup"]:
        return

    try:
        bot.delete_message(
            message.chat.id,
            message.message_id
        )
        print("LEFT MESSAGE DELETED:", message.message_id)

    except Exception as e:
        print("LEFT MESSAGE DELETE ERROR:", repr(e))


# /// ಅಥವಾ 👈 ಇರುವ ಮೆಸೇಜ್ ಡಿಲೀಟ್
@bot.message_handler(
    content_types=["text"],
    func=lambda message: (
        message.chat.type in ["group", "supergroup"]
        and message.text is not None
        and ("///" in message.text or "👈" in message.text)
    )
)
def delete_unwanted_text(message):
    try:
        bot.delete_message(
            message.chat.id,
            message.message_id
        )
        print("UNWANTED MESSAGE DELETED:", message.message_id)

    except Exception as e:
        print("UNWANTED MESSAGE DELETE ERROR:", repr(e))


@app.route("/")
def home():
    return "Bot is Running!", 200


@app.route("/webhook", methods=["POST"])
def webhook():
    secret = request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token"
    )

    if secret != WEBHOOK_SECRET:
        abort(403)

    try:
        update = telebot.types.Update.de_json(
            request.get_data().decode("utf-8")
        )

        if update.message:
            print(
                "WEBHOOK MESSAGE:",
                update.message.text,
                "CHAT TYPE:",
                update.message.chat.type
            )

        bot.process_new_updates([update])

        return "OK", 200

    except Exception as e:
        print("Webhook error:", repr(e))
        return "ERROR", 500


try:
    bot.remove_webhook()

    result = bot.set_webhook(
        url=WEBHOOK_URL,
        secret_token=WEBHOOK_SECRET,
        allowed_updates=["message"]
    )

    print("Webhook setup result:", result)
    print("Webhook URL:", WEBHOOK_URL)

except Exception as e:
    print("Webhook setup error:", repr(e))
