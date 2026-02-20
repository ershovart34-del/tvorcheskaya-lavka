from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, ContextTypes

BOT_TOKEN = '8076060517:AAFwlHTTWsccaED2mB1rcNhKGfDtM3POgJk'  # Вставьте ваш токен
APP_URL = 'https://ersho@ssh.localhost.run'

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    
    keyboard = [[InlineKeyboardButton("🚀 Открыть Творческую лавку", web_app={"url": APP_URL})]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        f"👋 Привет, {user.first_name}!\n\n"
        f"🎨 Добро пожаловать в Творческую лавку!",
        reply_markup=reply_markup
    )

def main():
    application = Application.builder().token(BOT_TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    print("✅ Бот запущен!")
    application.run_polling()

if __name__ == '__main__':
    main()