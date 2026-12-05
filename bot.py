
import os
import threading
import time
from urllib.parse import quote

import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from flask import Flask

TOKEN = os.getenv("BOT_TOKEN")
GROUP_LINK = "https://t.me/+waMaNp63RYU2NTY1"

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

last_message_id = None
auto_running = threading.Event()
auto_lock = threading.Lock()


def send_share_button(chat_id):
    global last_message_id

    try:
        if last_message_id is not None:
            try:
                bot.delete_message(chat_id, last_message_id)
            except Exception as e:
                print("Delete error:", e)

        keyboard = InlineKeyboardMarkup()
        share_url = "https://t.me/share/url?url=" + quote(GROUP_LINK)

        keyboard.add(
            InlineKeyboardButton(
                "📤 SHARE YOUR FRIENDS THIS GROUP",
                url=share_url
            )
        )

        msg = bot.send_message(
            chat_id,
            "\u2063",
            reply_markup=keyboard
        )

        last_message_id = msg.message_id

    except Exception as e:
        print("Button error:", e)


def auto_post(chat_id):
    while auto_running.is_set():
        send_share_button(chat_id)

        # Wait for 2 minutes without deleting the button
        for _ in range(120):
            if not auto_running.is_set():
                return
            time.sleep(1)


@bot.message_handler(commands=['start'])
def start(message):
    bot.reply_to(
        message,
        "👋 Welcome!\n\nYour bot is working successfully! ✅"
    )


@bot.message_handler(commands=['autoshare'])
def start_auto(message):
    if message.chat.type not in ["group", "supergroup"]:
        return

    with auto_lock:
        if auto_running.is_set():
            return

        auto_running.set()

    threading.Thread(
        target=auto_post,
        args=(message.chat.id,),
        daemon=True
    ).start()


@bot.message_handler(commands=['stopautoshare'])
def stop_auto(message):
    auto_running.clear()


@app.route('/')
def home():
    return "Bot is Running!"


threading.Thread(
    target=bot.infinity_polling,
    daemon=True
).start()
