import os
import sqlite3
import asyncio
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters, CallbackContext
import edge_tts
from flask import Flask
from threading import Thread

# Flask সার্ভার
app_flask = Flask(__name__)
@app_flask.route('/')
def home():
    return "Bot is running!"

def run_flask():
    app_flask.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))

# বট সেটিংস
BOT_TOKEN = os.getenv("BOT_TOKEN")
conn = sqlite3.connect('users.db', check_same_thread=False)
cursor = conn.cursor()
cursor.execute('CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, voice TEXT)')
conn.commit()

def start(update, context):
    reply_keyboard = [["👩 নারী কণ্ঠ", "👨 পুরুষ কণ্ঠ"]]
    update.message.reply_text("স্বাগতম! কণ্ঠ সিলেক্ট করুন:", reply_markup=ReplyKeyboardMarkup(reply_keyboard, one_time_keyboard=True))

def handle_voice_selection(update, context):
    user_id = update.message.from_user.id
    voice = "bn-BD-NabanitaNeural" if "নারী" in update.message.text else "bn-BD-PradeepNeural"
    cursor.execute("INSERT OR REPLACE INTO users VALUES (?, ?)", (user_id, voice))
    conn.commit()
    update.message.reply_text("কণ্ঠ সেট হয়েছে! এখন আপনার স্ক্রিপ্টটি লিখুন।")

def generate_content(update, context):
    script = update.message.text
    user_id = update.message.from_user.id
    cursor.execute("SELECT voice FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    voice = row[0] if row else "bn-BD-PradeepNeural"
    update.message.reply_text("🎬 কাজ চলছে...")
    voice_file = f"voice_{user_id}.mp3"
    
    async def save_voice():
        communicate = edge_tts.Communicate(script, voice)
        await communicate.save(voice_file)
    
    asyncio.run(save_voice())
    update.message.reply_audio(audio=open(voice_file, 'rb'))
    os.remove(voice_file)

if __name__ == '__main__':
    Thread(target=run_flask).start()
    
    updater = Updater(token=BOT_TOKEN, use_context=True)
    dp = updater.dispatcher
    
    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(MessageHandler(Filters.text(["👩 নারী কণ্ঠ", "👨 পুরুষ কণ্ঠ"]), handle_voice_selection))
    dp.add_handler(MessageHandler(Filters.text & ~Filters.command, generate_content))
    
    updater.start_polling()
    updater.idle()
    
