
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

auto_running = False
auto_lock = threading.Lock()


def send_share_button(chat_id):
    global last_message_id

    try:
        if last_message_id:
            try:
                bot.delete_message(chat_id, last_message_id)
            except Exception:
                pass

        keyboard = InlineKeyboardMarkup()
        share_url = "https://t.me/share/url?url=" + quote(GROUP_LINK)
        keyboard.add(
            InlineKeyboardButton("📤 SHARE", url=share_url)
        )

        msg = bot.send_message(
            chat_id,
            "📤 SHARE",
            reply_markup=keyboard
        )
        last_message_id = msg.message_id

    except Exception as e:
        print("Share button error:", e)


last_message_id = None


def auto_post(chat_id):
    global auto_running

    while auto_running:
        send_share_button(chat_id)
        time.sleep(120)


@bot.message_handler(commands=['start'])
def start(message):
    keyboard = InlineKeyboardMarkup()
    share_url = "https://t.me/share/url?url=" + quote(GROUP_LINK)
    keyboard.add(
        InlineKeyboardButton("📤 SHARE", url=share_url)
    )

    bot.send_message(
        message.chat.id,
        "👋 Welcome!\n\nYour bot is working successfully! ✅",
        reply_markup=keyboard
    )


@bot.message_handler(commands=['autoshare'])
def start_auto(message):
    global auto_running

    if message.chat.type not in ["group", "supergroup"]:
        bot.reply_to(message, "ಈ ಕಮಾಂಡ್ ಅನ್ನು ನಿಮ್ಮ ಗ್ರೂಪ್‌ನಲ್ಲಿ ಕಳುಹಿಸಿ.")
        return

    with auto_lock:
        if auto_running:
            bot.reply_to(message, "Auto SHARE ಈಗಾಗಲೇ ಚಾಲನೆಯಲ್ಲಿದೆ.")
            return

        auto_running = True

    bot.reply_to(message, "✅ ಪ್ರತಿ 2 ನಿಮಿಷಕ್ಕೆ SHARE ಬಟನ್ ಬರುತ್ತದೆ.")
    threading.Thread(
        target=auto_post,
        args=(message.chat.id,),
        daemon=True
    ).start()


@bot.message_handler(commands=['stopautoshare'])
def stop_auto(message):
    global auto_running
    auto_running = False
    bot.reply_to(message, "Auto SHARE ನಿಲ್ಲಿಸಲಾಗಿದೆ.")


@app.route('/')
def home():
    return "Bot is Running!"


threading.Thread(
    target=bot.infinity_polling,
    daemon=True
).start()
