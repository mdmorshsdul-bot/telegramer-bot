import os
import sqlite3
import requests
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
import edge_tts
from flask import Flask
from threading import Thread

# Flask সার্ভার যা Render কে খুশি রাখবে
app_flask = Flask(__name__)
@app_flask.route('/')
def home():
    return "Bot is running!"

def run_flask():
    app_flask.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))

# বাকি আগের কোড...
BOT_TOKEN = os.getenv("BOT_TOKEN")
conn = sqlite3.connect('users.db', check_same_thread=False)
cursor = conn.cursor()
cursor.execute('CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, voice TEXT)')
conn.commit()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    reply_keyboard = [["👩 নারী কণ্ঠ", "👨 পুরুষ কণ্ঠ"]]
    await update.message.reply_text("স্বাগতম! কণ্ঠ সিলেক্ট করুন:", reply_markup=ReplyKeyboardMarkup(reply_keyboard, one_time_keyboard=True))

async def handle_voice_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    voice = "bn-BD-NabanitaNeural" if "নারী" in update.message.text else "bn-BD-PradeepNeural"
    cursor.execute("INSERT OR REPLACE INTO users VALUES (?, ?)", (user_id, voice))
    conn.commit()
    await update.message.reply_text("কণ্ঠ সেট হয়েছে! এখন আপনার স্ক্রিপ্টটি লিখুন।")

async def generate_content(update: Update, context: ContextTypes.DEFAULT_TYPE):
    script = update.message.text
    user_id = update.message.from_user.id
    cursor.execute("SELECT voice FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    voice = row[0] if row else "bn-BD-PradeepNeural"
    await update.message.reply_text("🎬 কাজ চলছে...")
    voice_file = f"voice_{user_id}.mp3"
    communicate = edge_tts.Communicate(script, voice)
    await communicate.save(voice_file)
    await update.message.reply_audio(audio=open(voice_file, 'rb'))
    os.remove(voice_file)

if __name__ == '__main__':
    # Flask থ্রেড চালু করা
    Thread(target=run_flask).start()
    # বট চালু করা
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.Text(["👩 নারী কণ্ঠ", "👨 পুরুষ কণ্ঠ"]), handle_voice_selection))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, generate_content))
    app.run_polling()
    
