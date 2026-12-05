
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
    "Share this in all groups and get all types of movies! 🎬\n\n"
    "ಎಲ್ಲಾ ಗ್ರೂಪ್‌ಗಳಿಗೂ ಶೇರ್ ಮಾಡಿ, ಎಲ್ಲಾ ತರಹದ ಮೂವಿಗಳು ಸಿಗುತ್ತವೆ! 🎬"
)

SHARE_TEXT = POST_TEXT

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
                print("Old message delete:", e)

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
        print("Share button error:", e)


def auto_post(chat_id):
    while not stop_event.is_set():
        send_share_button(chat_id)

        if stop_event.wait(120):
            break


@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(
        message,
        "👋 Welcome!\n\nYour bot is working successfully! ✅"
    )


@bot.message_handler(commands=["autoshare"])
def start_auto(message):
    global active_chat_id, last_message_id

    if message.chat.type not in ["group", "supergroup"]:
        return

    with auto_lock:
        if not stop_event.is_set():
            bot.reply_to(message, "Auto SHARE ಈಗಾಗಲೇ ಚಾಲನೆಯಲ್ಲಿದೆ.")
            return

        active_chat_id = message.chat.id
        last_message_id = None
        stop_event.clear()

        threading.Thread(
            target=auto_post,
            args=(active_chat_id,),
            daemon=True
        ).start()


@bot.message_handler(commands=["stopautoshare"])
def stop_auto(message):
    stop_event.set()
    bot.reply_to(message, "Auto SHARE ನಿಲ್ಲಿಸಲಾಗಿದೆ.")


@app.route("/")
def home():
    return "Bot is Running!"


threading.Thread(
    target=bot.infinity_polling,
    daemon=True
).start()
