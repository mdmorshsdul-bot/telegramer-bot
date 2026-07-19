import os
import sqlite3
import requests
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
import edge_tts

BOT_TOKEN = os.getenv("BOT_TOKEN")

# ডেটাবেজ কানেকশন
conn = sqlite3.connect('users.db', check_same_thread=False)
cursor = conn.cursor()
cursor.execute('CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, voice TEXT)')
conn.commit()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    reply_keyboard = [["👩 নারী কণ্ঠ", "👨 পুরুষ কণ্ঠ"]]
    await update.message.reply_text("মোরশেদুল ভাইয়ের এআই বটের জগতে স্বাগতম! প্রথমে কণ্ঠ সিলেক্ট করুন:",
                                    reply_markup=ReplyKeyboardMarkup(reply_keyboard, one_time_keyboard=True))

async def handle_voice_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    voice = "bn-BD-NabanitaNeural" if "নারী" in update.message.text else "bn-BD-PradeepNeural"
    cursor.execute("INSERT OR REPLACE INTO users VALUES (?, ?)", (user_id, voice))
    conn.commit()
    await update.message.reply_text("কণ্ঠ সেট হয়েছে! এখন আপনার স্ক্রিপ্টটি লিখুন, আমি ফুটেজ ও ভয়েস রেডি করে দিচ্ছি।")

async def generate_content(update: Update, context: ContextTypes.DEFAULT_TYPE):
    script = update.message.text
    user_id = update.message.from_user.id
    
    cursor.execute("SELECT voice FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()
    voice = row[0] if row else "bn-BD-PradeepNeural"

    await update.message.reply_text("🎬 কাজ চলছে... ভয়েস এবং ফুটেজ সংগ্রহ করছি...")

    # ১. ভয়েস জেনারেশন
    voice_file = f"voice_{user_id}.mp3"
    communicate = edge_tts.Communicate(script, voice)
    await communicate.save(voice_file)

    # ২. ফুটেজ খোঁজা (আপাতত সহজ সার্চ)
    query = script.split()[0]
    video_link = f"https://www.pexels.com/search/videos/{query}/"

    # ৩. আউটপুট
    await update.message.reply_audio(audio=open(voice_file, 'rb'), caption="🎙️ আপনার ভয়েসওভার ফাইল")
    await update.message.reply_text(f"🎥 আপনার ভিডিও ফুটেজ দেখার লিংক:\n{video_link}\n\nএই অডিও এবং ফুটেজ দিয়ে ক্যাপকাটে ভিডিও বানিয়ে নিন!")
    os.remove(voice_file)

app = ApplicationBuilder().token(BOT_TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.Text(["👩 নারী কণ্ঠ", "👨 পুরুষ কণ্ঠ"]), handle_voice_selection))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, generate_content))
app.run_polling()
