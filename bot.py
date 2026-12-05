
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

# IMPORTANT: Run handlers synchronously inside webhook
bot = telebot.TeleBot(TOKEN, threaded=False)
app = Flask(__name__)

POST_TEXT = (
    "🎬 MOVIE LOVERS, THIS IS FOR YOU! 🔥\n\n"
    "🍿 Find All Types of Movies in One Place!\n"
    "🚀 Join Our Group, Search Your Favourite Movie & Enjoy!\n\n"
    "🎥 ಮೂವಿ ಪ್ರಿಯರೇ, ನಿಮಗಾಗಿಯೇ ಈ ಗ್ರೂಪ್!\n"
    "❤️ ಎಲ್ಲಾ ತರಹದ ಮೂವಿಗಳು ಒಂದೇ ಜಾಗದಲ್ಲಿ!\n"
    "🔍 ಗ್ರೂಪ್‌ಗೆ Join ಆಗಿ, ನಿಮಗೆ ಬೇಕಾದ ಮೂವಿಯನ್ನು Search ಮಾಡಿ!\n\n"
    "👇 JOIN NOW 👇"
)

# SHARE message: group link appears 3 times
SHARE_TEXT = (
    POST_TEXT
    + "\n\n"
    + GROUP_LINK
    + "\n"
    + GROUP_LINK
)

AUTO_INTERVAL = 5 * 60 * 60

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


def send_share_button(chat_id):
    global last_message_id

    try:
        if last_message_id is not None:
            try:
                bot.delete_message(chat_id, last_message_id)
            except Exception as e:
                print("Delete error:", e)

        keyboard = InlineKeyboardMarkup()

        share_url = "https://t.me/share/url?" + urlencode({
            "url": GROUP_LINK,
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
        print("Share message sent:", msg.message_id)

    except Exception as e:
        print("Send message error:", e)


def auto_post(chat_id):
    while not stop_event.is_set():
        send_share_button(chat_id)

        if stop_event.wait(AUTO_INTERVAL):
            break


@bot.message_handler(commands=["start"])
def start(message):
    print("START COMMAND RECEIVED:", message.chat.id)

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
    bot.reply_to(message, "🛑 Auto SHARE stopped.")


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
        print("Webhook error:", e)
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
    print("Webhook setup error:", e)
