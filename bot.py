import os
import sqlite3
import requests
import telebot
from telebot import types

# توكن البوت الخاص بك
TOKEN = "8948997443:AAHZIeUWv8IgL5kw6LYeUXvm9QsshrHEF8w"
bot = telebot.TeleBot(TOKEN)

# معرف الأدمن الخاص بك
ADMIN_ID = 627178836

# بيانات FazerCards API
FAZER_API_KEY = "fc_9b21ef7ed5a0081273d3c777"
FAZER_API_URL = "https://api.fzr.cards/api/v2"

headers = {
    "Authorization": f"Bearer {FAZER_API_KEY}",
    "Content-Type": "application/json"
}

PROFIT_MARGIN = 1.05  # نسبة الأرباح 5%

# إعداد قاعدة البيانات المحلية لحفظ رصيد العملاء
def init_db():
    conn = sqlite3.connect('noxcoins.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            balance REAL DEFAULT 0.0
        )
    ''')
    conn.commit()
    conn.close()

init_db()

def get_user_balance(user_id):
    conn = sqlite3.connect('noxcoins.db')
    cursor = conn.cursor()
    cursor.execute('SELECT balance FROM users WHERE user_id = ?', (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else 0.0

def update_user_balance(user_id, amount):
    conn = sqlite3.connect('noxcoins.db')
    cursor = conn.cursor()
    cursor.execute('INSERT OR IGNORE INTO users (user_id, balance) VALUES (?, 0.0)', (user_id,))
    cursor.execute('UPDATE users SET balance = balance + ? WHERE user_id = ?', (amount, user_id))
    conn.commit()
    conn.close()

# أمر بدء البوت /start
@bot.message_handler(commands=['start'])
def send_welcome(message):
    conn = sqlite3.connect('noxcoins.db')
    cursor = conn.cursor()
    cursor.execute('INSERT OR IGNORE INTO users (user_id, balance) VALUES (?, 0.0)', (message.from_user.id,))
    conn.commit()
    conn.close()

    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton("🛒 تصفح الألعاب والبطاقات", callback_data="show_items"),
        types.InlineKeyboardButton("💰 رصيدي والمحفظة", callback_data="wallet"),
        types.InlineKeyboardButton("💳 طرق شحن الرصيد", callback_data="recharge")
    )
    welcome_text = (
        f"مرحباً بك يا {message.from_user.first_name} في متجر **NoxCoins** للشحن الفوري! 🎮✨\n\n"
        "متجرنا موصول تلقائياً بـ FazerCards لتوفير أحدث المنتجات.\nاختر من القائمة أدناه:"
    )
    bot.send_message(message.chat.id, welcome_text, reply_markup=markup, parse_mode="Markdown")

# أمر المدير لشحن رصيد العميل: /add المعرف المبلغ (مثال: /add 627178836 50)
@bot.message_handler(commands=['add'])
def add_balance(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "عذراً، هذا الأمر مخصص للإدارة فقط.")
        return
    try:
        parts = message.text.split()
        target_user_id = int(parts[1])
        amount = float(parts[2])
        update_user_balance(target_user_id, amount)
        new_bal = get_user_balance(target_user_id)
        bot.reply_to(message, f"تم بنجاح! تم إضافة {amount}$ للمستخدم `{target_user_id}`.\nرصيده الحالي: {new_bal}$", parse_mode="Markdown")
        try:
            bot.send_message(target_user_id, f"🎉 تم شحن محفظتك بمبلغ **${amount}** بنجاح!\nرصيدك الحالي الآن: **${new_bal}**", parse_mode="Markdown")
        except:
            pass
    except Exception as e:
        bot.reply_to(message, "خطأ في الصيغة. استخدم الأمر هكذا:\n`/add معرف_المستخدم المبلغ`", parse_mode="Markdown")

@bot.callback_query_handler(func=lambda call: True)
def callback_query(call):
    user_id = call.from_user.id
    
    if call.data == "shop_categories" or call.data == "show_items":
        try:
            # محاولة جلب المنتجات من المسار الأساسي للمتجر/المنتجات في الـ API
            response = requests.get(f"{FAZER_API_URL}/products", headers=headers, timeout=10)
            if response.status_code != 200:
                response = requests.get(f"{FAZER_API_URL}/gift-cards", headers=headers, timeout=10)
                
            if response.status_code == 200:
                data = response.json()
                items = data.get('data', []) if isinstance(data, dict) else data
                markup = types.InlineKeyboardMarkup(row_width=1)
                
                if items and isinstance(items, list):
                    for p in items[:10]: # عرض أول 10 منتجات لتجنب الازدحام
                        p_name = p.get('name', 'منتج رقمي')
                        base_price = float(p.get('price', 1.0))
                        final_price = round(base_price * PROFIT_MARGIN, 2)
                        p_id = p.get('id')
                        markup.add(types.InlineKeyboardButton(f"{p_name} — ${final_price}", callback_data=f"buy_{p_id}_{final_price}"))
                else:
                    markup.add(types.InlineKeyboardButton("🔄 عودة للقائمة الرئيسية", callback_data="main"))
                    bot.edit_message_text("⚠️ عذراً، لا توجد منتجات متاحة حالياً في الموزع.", call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")
                    return

                markup.add(types.InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main"))
                bot.edit_message_text("📦 **اختر اللعبة أو المنتج للشراء الفوري (شامل 5% أرباح):**", call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")
            else:
                markup = types.InlineKeyboardMarkup()
                markup.add(types.InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main"))
                bot.edit_message_text("⚠️ عذراً، لم نتمكن من جلب المنتجات من المصدر حالياً. حاول لاحقاً.", call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")
        except Exception as e:
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main"))
            bot.edit_message_text("❌ حدث خطأ في الاتصال بالسيرفر.", call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")
            
    elif call.data.startswith("buy_"):
        parts = call.data.split("_")
        p_id = parts[1]
        price = float(parts[2])
        
        current_bal = get_user_balance(user_id)
        
        if current_bal < price:
            bot.answer_callback_query(call.id, f"❌ رصيدك غير كافٍ!\nرصيدك: ${current_bal} | السعر: ${price}", show_alert=True)
        else:
            update_user_balance(user_id, -price)
            try:
                order_payload = {"product_id": p_id, "quantity": 1}
                order_res = requests.post(f"{FAZER_API_URL}/orders", json=order_payload, headers=headers, timeout=15)
                
                if order_res.status_code in [200, 201]:
                    order_data = order_res.json()
                    code_result = order_data.get('code') or order_data.get('serial') or order_data.get('details', 'تم الطلب بنجاح!')
                    
                    success_msg = f"✅ **تم الشراء بنجاح وتسليم الطلب آلياً!**\n\n🔑 **بيانات الكود / الطلب:**\n`{code_result}`"
                    bot.edit_message_text(success_msg, call.message.chat.id, call.message.message_id, parse_mode="Markdown")
                else:
                    update_user_balance(user_id, price)
                    bot.answer_callback_query(call.id, "عذراً حدث خطأ مؤقت، تم إعادة المبلغ لمحفظتك.", show_alert=True)
            except:
                update_user_balance(user_id, price)
                bot.answer_callback_query(call.id, "خطأ بالاتصال، تم استرجاع رصيدك.", show_alert=True)
                
    elif call.data == "wallet":
        bal = get_user_balance(user_id)
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main"))
        wallet_text = f"💰 **محفظتك الشخصية:**\n\n• رصيدك الحالي: **${bal:.2f}**\n• العملة: **USD**"
        bot.edit_message_text(wallet_text, call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")
        
    elif call.data == "recharge":
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main"))
        recharge_text = "💳 **طرق شحن الرصيد:**\n\nتحويل المبلغ ثم أرسل إيصال التحويل للإدارة (@Remas999s) ليتم شحن رصيدك في ثوانٍ."
        bot.edit_message_text(recharge_text, call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")
        
    elif call.data == "main":
        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(
            types.InlineKeyboardButton("🛒 تصفح الألعاب والبطاقات", callback_data="show_items"),
            types.InlineKeyboardButton("💰 رصيدي والمحفظة", callback_data="wallet"),
            types.InlineKeyboardButton("💳 طرق شحن الرصيد", callback_data="recharge")
        )
        bot.edit_message_text("🎮 **القائمة الرئيسية لمتجر NoxCoins:**", call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")

print("Bot is running fully automated...")
bot.infinity_polling()
