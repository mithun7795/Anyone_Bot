
import os
import threading
from urllib.parse import urlencode

import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from flask import Flask

TOKEN = os.getenv("BOT_TOKEN")
GROUP_LINK = "https://t.me/+waMaNp63RYU2NTY1"

bot = telebot.TeleBot(TOKEN)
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

AUTO_INTERVAL = 18000  # 5 HOURS

stop_event = threading.Event()
auto_lock = threading.Lock()
last_message_id = None
active_chat_id = None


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
            "text": POST_TEXT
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
        print("Button error:", e)


def auto_post(chat_id):
    while not stop_event.is_set():
        send_share_button(chat_id)

        if stop_event.wait(AUTO_INTERVAL):
            break


@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(
        message,
        "👋 Welcome!\n\nYour bot is working successfully! ✅"
    )


@bot.message_handler(commands=["autoshare"])
def start_auto(message):
    global last_message_id, active_chat_id

    if message.chat.type not in ["group", "supergroup"]:
        return

    with auto_lock:
        if not stop_event.is_set():
            return

        last_message_id = None
        active_chat_id = message.chat.id
        stop_event.clear()

        threading.Thread(
            target=auto_post,
            args=(active_chat_id,),
            daemon=True
        ).start()


@bot.message_handler(commands=["stopautoshare"])
def stop_auto(message):
    stop_event.set()
    bot.reply_to(message, "Auto SHARE stopped.")


@app.route("/")
def home():
    return "Bot is Running!"


threading.Thread(
    target=bot.infinity_polling,
    daemon=True
).start()
