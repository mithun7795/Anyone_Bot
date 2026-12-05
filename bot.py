import os
import threading
import telebot
from flask import Flask

TOKEN = os.getenv("BOT_TOKEN")

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

@bot.message_handler(commands=['start'])
def start(message):
    bot.reply_to(
        message,
        "👋 Welcome!\n\nYour bot is working successfully! ✅"
    )

@app.route('/')
def home():
    return "Bot is Running!"

threading.Thread(
    target=bot.infinity_polling,
    daemon=True
).start()
