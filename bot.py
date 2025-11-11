from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
import sqlite3
import datetime
import logging

# تنظیمات
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

TOKEN = "8566235260:AAEqj7nJEyfdZgaenNLyBZD2rh0Q9Au5z3s"
ADMIN_ID = 73240565  # آیدی عددی شما

def init_db():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (user_id INTEGER PRIMARY KEY, 
                  username TEXT,
                  payment_date TEXT,
                  expiry_date TEXT)''')
    conn.commit()
    conn.close()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    await update.message.reply_text(
        f"سلام {user.first_name}! 🤖\n"
        "ربات مدیریت مالی گروه\n\n"
        "💰 /payment - اطلاعات پرداخت\n"
        "📊 /status - وضعیت عضویت\n"
        "👤 /register - ثبت پرداخت (مخصوص مدیر)"
    )

async def payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "💳 **پرداخت ماهانه:**\n\n"
        "💰 مبلغ: 300,000 تومان\n"
        "💳 شماره کارت: 6037-9975-5287-3532\n"
        "🏦 بانک: ملی\n"
        "✍️ به نام: پیام حسینی\n\n"
        "📸 پس از پرداخت، فیش رو برای مدیر ارسال کنید."
    )

async def register(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id != ADMIN_ID:
        await update.message.reply_text("❌ فقط مدیران می‌توانند ثبت پرداخت کنند.")
        return
    
    if not context.args:
        await update.message.reply_text("⚠️ لطفاً آیدی کاربر رو وارد کن:\n/register 123456789")
        return
    
    try:
        target_user_id = int(context.args[0])
        payment_date = datetime.datetime.now().strftime("%Y-%m-%d")
        expiry_date = (datetime.datetime.now() + datetime.timedelta(days=30)).strftime("%Y-%m-%d")
        
        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        c.execute("INSERT OR REPLACE INTO users VALUES (?, ?, ?, ?)", 
                  (target_user_id, "user", payment_date, expiry_date))
        conn.commit()
        conn.close()
        
        await update.message.reply_text(f"✅ پرداخت کاربر {target_user_id} ثبت شد.\n📅 انقضا: {expiry_date}")
        
    except ValueError:
        await update.message.reply_text("❌ آیدی کاربر نامعتبر است.")

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    
    c.execute("SELECT expiry_date FROM users WHERE user_id = ?", (user_id,))
    result = c.fetchone()
    
    if result:
        await update.message.reply_text(f"✅ عضویت شما تا {result[0]} معتبر است")
    else:
        await update.message.reply_text("❌ شما عضویت فعال ندارید\n\nبرای پرداخت از دستور /payment استفاده کنید.")
    
    conn.close()

async def check_expired_users(context: ContextTypes.DEFAULT_TYPE):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    
    expired_date = (datetime.datetime.now() - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    c.execute("SELECT user_id FROM users WHERE expiry_date < ?", (expired_date,))
    expired_users = c.fetchall()
    
    for user in expired_users:
        user_id = user[0]
        try:
            await context.bot.ban_chat_member(
                chat_id=context.job.chat_id,
                user_id=user_id
            )
            c.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
            logger.info(f"کاربر {user_id} به دلیل عدم پرداخت حذف شد")
        except Exception as e:
            logger.error(f"خطا در حذف کاربر {user_id}: {e}")
    
    conn.commit()
    conn.close()

def main():
    init_db()
    app = Application.builder().token(TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("payment", payment))
    app.add_handler(CommandHandler("register", register))
    app.add_handler(CommandHandler("status", status))
    
    print("🤖 ربات مدیریت مالی اجرا شد...")
    app.run_polling()

if __name__ == '__main__':
    main()
