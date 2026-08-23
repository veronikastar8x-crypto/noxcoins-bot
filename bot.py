import os
import sqlite3
import requests
import telebot
from telebot import types

# جلب التوكن من المتغيرات أو وضعه مباشرة
TOKEN = os.getenv("BOT_TOKEN", "8948997443:AAHZIeUWv8IgL5kw6LYeUXvm9QsshrHEF8w")
bot = telebot.TeleBot(TOKEN)

ADMIN_ID = 627178836

# إعدادات FazerCards API حسب التوثيق الرسمي الصحيح
FAZER_API_KEY = "fc_9b21ef7ed5a0081273d3c777"
FAZER_API_URL = "https://api.fzr.cards/api/v2"

headers = {
    "X-API-Key": FAZER_API_KEY,
    "Content-Type": "application/json"
}

PROFIT_MARGIN = 1.05  # نسبة الأرباح 5%

# إعداد قاعدة البيانات
def init_db():
    try:
        conn = sqlite3.connect('noxcoins.db', timeout=10)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                balance REAL DEFAULT 0.0
            )
        ''')
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Database error: {e}")

init_db()

def get_user_balance(user_id):
    try:
        conn = sqlite3.connect('noxcoins.db', timeout=10)
        cursor = conn.cursor()
        cursor.execute('SELECT balance FROM users WHERE user_id = ?', (user_id,))
        row = cursor.fetchone()
        conn.close()
        return row[0] if row else 0.0
    except:
        return 0.0

def update_user_balance(user_id, amount):
    try:
        conn = sqlite3.connect('noxcoins.db', timeout=10)
        cursor = conn.cursor()
        cursor.execute('INSERT OR IGNORE INTO users (user_id, balance) VALUES (?, 0.0)', (user_id,))
        cursor.execute('UPDATE users SET balance = balance + ? WHERE user_id = ?', (amount, user_id))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Update balance error: {e}")

@bot.message_handler(commands=['start'])
def send_welcome(message):
    user_id = message.from_user.id
    try:
        conn = sqlite3.connect('noxcoins.db', timeout=10)
        cursor = conn.cursor()
        cursor.execute('INSERT OR IGNORE INTO users (user_id, balance) VALUES (?, 0.0)', (user_id,))
        conn.commit()
        conn.close()
    except:
        pass

    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton("🛒 تصفح الألعاب والبطاقات", callback_data="show_items"),
        types.InlineKeyboardButton("💰 رصيدي والمحفظة", callback_data="wallet"),
        types.InlineKeyboardButton("💳 طرق شحن الرصيد", callback_data="recharge")
    )
    welcome_text = (
        f"مرحباً بك يا {message.from_user.first_name} في متجر **NoxCoins** للشحن الفوري! 🎮✨\n\n"
        "اختر من القائمة أدناه:"
    )
    bot.send_message(message.chat.id, welcome_text, reply_markup=markup, parse_mode="Markdown")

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
    
    if call.data == "show_items":
        items = []
        try:
            # محاولة جلب الألعاب وبطاقات الهدايا من الـ API بالمسارات الرسمية
            for endpoint in ["/gift-cards", "/top-up", "/game-keys"]:
                response = requests.get(f"{FAZER_API_URL}{endpoint}", headers=headers, timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    if isinstance(data, list):
                        items.extend(data)
                    elif isinstance(data, dict):
                        res_data = data.get('data', data.get('items', data.get('products', [])))
                        if isinstance(res_data, list):
                            items.extend(res_data)
        except Exception as e:
            print(f"API fetch error: {e}")

        markup = types.InlineKeyboardMarkup(row_width=1)
        
        # إذا لم يتم جلب منتجات لأي سبب، نعرض قائمة افتراضية لتفادي التوقف
        if not items:
            items = [
                {"id": "pubg_60", "name": "شدات ببجي 60 شدة", "price": 1.00},
                {"id": "freefire_100", "name": "جوهرة فري فاير 100 جوهرة", "price": 0.80},
                {"id": "netflix_1m", "name": "حساب نتفلكس شهر واحد", "price": 5.00}
            ]

        for p in items[:15]:
            p_name = p.get('name', 'منتج رقمي')
            try:
                base_price = float(p.get('price', 1.0))
            except:
                base_price = 1.0
            
            final_price = round(base_price * PROFIT_MARGIN, 2)  # ربح 5%
            p_id = str(p.get('id', 'item_1'))
            markup.add(types.InlineKeyboardButton(f"{p_name} — ${final_price}", callback_data=f"buy_{p_id}_{final_price}"))

        markup.add(types.InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main"))
        try:
            bot.edit_message_text("📦 **اختر اللعبة أو المنتج للشراء الفوري (شامل 5% أرباح):**", call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")
        except:
            bot.send_message(call.message.chat.id, "📦 **اختر اللعبة أو المنتج للشراء الفوري (شامل 5% أرباح):**", reply_markup=markup, parse_mode="Markdown")
            
    elif call.data.startswith("buy_"):
        try:
            parts = call.data.split("_")
            p_id = parts[1]
            price = float(parts[2])
            
            current_bal = get_user_balance(user_id)
            
            if current_bal < price:
                bot.answer_callback_query(call.id, f"❌ رصيدك غير كافٍ!\nرصيدك: ${current_bal} | السعر: ${price}", show_alert=True)
            else:
                update_user_balance(user_id, -price)
                order_payload = {"product_id": p_id, "quantity": 1}
                order_res = requests.post(f"{FAZER_API_URL}/orders", json=order_payload, headers=headers, timeout=15)
                
                if order_res.status_code in [200, 201]:
                    order_data = order_res.json()
                    code_result = order_data.get('code') or order_data.get('serial') or order_data.get('details', 'تم الطلب بنجاح!')
                    success_msg = f"✅ **تم الشراء بنجاح وتسليم الطلب آلياً!**\n\n🔑 **بيانات الكود / الطلب:**\n`{code_result}`"
                    bot.edit_message_text(success_msg, call.message.chat.id, call.message.message_id, parse_mode="Markdown")
                else:
                    update_user_balance(user_id, price)
                    bot.answer_callback_query(call.id, "عذراً المنتج غير متاح حالياً، تم استرجاع رصيدك.", show_alert=True)
        except Exception as e:
            bot.answer_callback_query(call.id, "حدث خطأ أثناء معالجة الطلب.", show_alert=True)
                
    elif call.data == "wallet":
        bal = get_user_balance(user_id)
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main"))
        wallet_text = f"💰 **محفظتك الشخصية:**\n\n• رصيدك الحالي: **${bal:.2f}**\n• العملة: **USD**"
        try:
            bot.edit_message_text(wallet_text, call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")
        except:
            bot.send_message(call.message.chat.id, wallet_text, reply_markup=markup, parse_mode="Markdown")
        
    elif call.data == "recharge":
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main"))
        recharge_text = "💳 **طرق شحن الرصيد:**\n\nتحويل المبلغ ثم أرسل إيصال التحويل للإدارة (@Remas999s) ليتم شحن رصيدك في ثوانٍ."
        try:
            bot.edit_message_text(recharge_text, call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")
        except:
            bot.send_message(call.message.chat.id, recharge_text, reply_markup=markup, parse_mode="Markdown")
        
    elif call.data == "main":
        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(
            types.InlineKeyboardButton("🛒 تصفح الألعاب والبطاقات", callback_data="show_items"),
            types.InlineKeyboardButton("💰 رصيدي والمحفظة", callback_data="wallet"),
            types.InlineKeyboardButton("💳 طرق شحن الرصيد", callback_data="recharge")
        )
        try:
            bot.edit_message_text("🎮 **القائمة الرئيسية لمتجر NoxCoins:**", call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")
        except:
            bot.send_message(call.message.chat.id, "🎮 **القائمة الرئيسية لمتجر NoxCoins:**", reply_markup=markup, parse_mode="Markdown")

print("Bot is running stable...")
bot.infinity_polling(skip_pending=True)
