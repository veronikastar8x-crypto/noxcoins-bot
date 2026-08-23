import telebot
from telebot import types
import requests

TELEGRAM_TOKEN = "8948997443:AAHZIeUWv8IgL5kw6LYeUXvm9QsshrHEF8w"
FAZER_API_KEY = "fc_9b21ef7ed5a0081273d3c777"
FAZER_API_BASE = "https://api.fzr.cards"

bot = telebot.TeleBot(TELEGRAM_TOKEN)
DEFAULT_PROFIT_MARGIN = 1.07 

@bot.message_handler(commands=['start'])
def send_welcome(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    item_shop = types.KeyboardButton("🛒 المتجر والألعاب")
    item_balance = types.KeyboardButton("💰 رصيدي والمحفظة")
    markup.add(item_shop, item_balance)
    bot.reply_to(message, "مرحباً بك في متجر NoxCoins للشحن الفوري! 🎮✨\nاختر من القائمة أدناه:", reply_markup=markup)

@bot.message_handler(func=lambda message: message.text == "🛒 المتجر والألعاب")
def show_shop(message):
    original_price = 10.00 
    final_price = round(original_price * DEFAULT_PROFIT_MARGIN, 2)
    bot.send_message(message.chat.id, f"🎮 شحن جواهر\n💰 السعر: {final_price} $ (شامل نسبة الأرباح 7%)\n\nالبوت متصل وجاهز!")

print("Bot is running...")
bot.infinity_polling()
