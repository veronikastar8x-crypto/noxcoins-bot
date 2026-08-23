import os
import requests
import telebot
from telebot import types

# توكن البوت الخاص بك
TOKEN = "8948997443:AAHZIeUWv8IgL5kw6LYeUXvm9QsshrHEF8w"
bot = telebot.TeleBot(TOKEN)

# بيانات FazerCards API
FAZER_API_KEY = "fc_9b21ef7ed5a0081273d3c777"
FAZER_API_URL = "https://reseller.fazercards.com/api"

headers = {
    "Authorization": f"Bearer {FAZER_API_KEY}",
    "Content-Type": "application/json"
}

PROFIT_MARGIN = 1.07  # نسبة الربح 7%

# أمر البدء /start
@bot.message_handler(commands=['start'])
def send_welcome(message):
    markup = types.InlineKeyboardMarkup(row_width=1)
    item_shop = types.InlineKeyboardButton("🛒 تصفح الألعاب والبطاقات", callback_data="shop")
    item_wallet = types.InlineKeyboardButton("💰 رصيدي والمحفظة", callback_data="wallet")
    item_recharge = types.InlineKeyboardButton("💳 طرق شحن الرصيد", callback_data="recharge")
    markup.add(item_shop, item_wallet, item_recharge)
    
    welcome_text = (
        f"مرحباً بك يا {message.from_user.first_name} في متجر **NoxCoins** للشحن الفوري! 🎮✨\n\n"
        "متجرنا موصول تلقائياً بـ FazerCards لتوفير أحدث المنتجات. اختر من القائمة أدناه:"
    )
    bot.send_message(message.chat.id, welcome_text, reply_markup=markup, parse_mode="Markdown")

# التعامل مع الأزرار التفاعلية
@bot.callback_query_handler(func=lambda call: True)
def callback_query(call):
    if call.data == "shop":
        try:
            response = requests.get(f"{FAZER_API_URL}/products", headers=headers, timeout=10)
            if response.status_code == 200:
                products = response.json()
                markup = types.InlineKeyboardMarkup(row_width=1)
                if products and isinstance(products, list):
                    for p in products[:10]:
                        p_name = p.get('name', 'منتج')
                        base_price = float(p.get('price', 0))
                        final_price = round(base_price * PROFIT_MARGIN, 2)
                        p_id = p.get('id')
                        markup.add(types.InlineKeyboardButton(f"{p_name} — ${final_price}", callback_data=f"buy_{p_id}"))
                markup.add(types.InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main"))
                bot.edit_message_text("🎮 **اختر المنتج المطلوب:**", call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")
            else:
                bot.answer_callback_query(call.id, "عذراً، جاري تحديث المنتجات، حاول لاحقاً.")
        except Exception:
            bot.answer_callback_query(call.id, "حدث خطأ في الاتصال بالموزع.", show_alert=True)
            
    elif call.data == "wallet":
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main"))
        wallet_text = "💰 **محفظتك الشخصية:**\n\n• رصيدك الحالي: **$0.00**\n• العملة: **USD**"
        bot.edit_message_text(wallet_text, call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")
        
    elif call.data == "recharge":
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main"))
        recharge_text = "💳 **شحن الرصيد:**\n\nلإضافة رصيد، يرجى التحويل والتواصل مع الدعم الفني لإضافته لحسابك."
        bot.edit_message_text(recharge_text, call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")
        
    elif call.data == "main":
        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(
            types.InlineKeyboardButton("🛒 تصفح الألعاب والبطاقات", callback_data="shop"),
            types.InlineKeyboardButton("💰 رصيدي والمحفظة", callback_data="wallet"),
            types.InlineKeyboardButton("💳 طرق شحن الرصيد", callback_data="recharge")
        )
        bot.edit_message_text("🎮 **القائمة الرئيسية:**", call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")
        
    elif call.data.startswith("buy_"):
        bot.answer_callback_query(call.id, "عذراً، رصيد محفظتك غير كافٍ. يرجى شحن رصيدك أولاً!", show_alert=True)

print("Bot is running...")
bot.infinity_polling()
