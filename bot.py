import os
import logging
import requests
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, CallbackQueryHandler

# إعدادات التسجيل لمتابعة الأخطاء
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# توكن البوت الخاص بك
BOT_TOKEN = os.getenv("BOT_TOKEN", "8948997443:AAHZIeUWv8IgL5kw6LYeUXvm9QsshrHEF8w")

# بيانات FazerCards API
FAZER_API_KEY = "fc_9b21ef7ed5a0081273d3c777"
FAZER_API_URL = "https://reseller.fazercards.com/api"

headers = {
    "Authorization": f"Bearer {FAZER_API_KEY}",
    "Content-Type": "application/json"
}

# نسبة الأرباح الإضافية (مثلاً 1.07 تعني زيادة 7% ربح لك)
PROFIT_MARGIN = 1.07

# دالة لجلب الألعاب والمنتجات من FazerCards API
def fetch_products():
    try:
        response = requests.get(f"{FAZER_API_URL}/products", headers=headers, timeout=10)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        logging.error(f"Error fetching products: {e}")
    return []

# أمر البداية /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_name = update.effective_user.first_name
    welcome_text = (
        f"مرحباً بك يا {user_name} في متجر **NoxCoins** للشحن الفوري! 🎮✨\n\n"
        "متجرنا موصول تلقائياً بـ FazerCards لتوفير أحدث الألعاب والبطاقات بأفضل الأسعار.\n"
        "اختر من القائمة أدناه للبدء:"
    )
    
    keyboard = [
        [InlineKeyboardButton("🛒 تصفح الألعاب والبطاقات", callback_data="shop_menu")],
        [InlineKeyboardButton("💰 رصيدي والمحفظة", callback_data="wallet_menu")],
        [InlineKeyboardButton("💳 طرق شحن الرصيد", callback_data="recharge_menu")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    if update.message:
        await update.message.reply_text(welcome_text, reply_markup=reply_markup, parse_mode="Markdown")
    elif update.callback_query:
        await update.callback_query.message.edit_text(welcome_text, reply_markup=reply_markup, parse_mode="Markdown")

# قائمة المتجر وجلب المنتجات الحقيقية
async def shop_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    # جلب المنتجات من الفازر كاردز
    products = fetch_products()
    
    keyboard = []
    if products and isinstance(products, list):
        for p in products[:12]: # عرض أول 12 منتجاً
            p_name = p.get('name', 'منتج رقمي')
            base_price = float(p.get('price', 0))
            final_price = round(base_price * PROFIT_MARGIN, 2)
            p_id = p.get('id')
            keyboard.append([InlineKeyboardButton(f"{p_name} — ${final_price}", callback_data=f"buy_{p_id}")])
    else:
        # عناصر احتياطية في حال لم تتوفر بيانات فورية من الـ API
        keyboard.append([InlineKeyboardButton("💎 شحن شدات ببجي (عروض)", callback_data="buy_pubg")])
        keyboard.append([InlineKeyboardButton("🔥 جواهر فري فاير", callback_data="buy_ff")])
    
    keyboard.append([InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main_menu")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.message.edit_text("🎮 **اختر المنتج المطلوب للشحن الفوري:**", reply_markup=reply_markup, parse_mode="Markdown")

# لوحة المحفظة
async def wallet_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    wallet_text = (
        "💰 **محفظتك الشخصية:**\n\n"
        "• رصيدك الحالي: **$0.00**\n"
        "• العملة: **USD**\n\n"
        "اشحن رصيدك لتتمكن من الشراء والاستلام الفوري الآلي."
    )
    keyboard = [
        [InlineKeyboardButton("💳 شحن الرصيد الآن", callback_data="recharge_menu")],
        [InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main_menu")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.message.edit_text(wallet_text, reply_markup=reply_markup, parse_mode="Markdown")

# قائمة طرق الدفع والشحن
async def recharge_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    recharge_text = (
        "💳 **طرق شحن الرصيد والدفع:**\n\n"
        "لإضافة رصيد إلى محفظتك، يرجى التحويل ثم إرسال الإيصال للدعم:\n"
        "• تحويل بنكي / تطبيقات الدفع الرقمية\n\n"
        "تواصل مع الإدارة لاعتماد رصيدك فوراً:"
    )
    keyboard = [
        [InlineKeyboardButton("📞 التواصل مع الدعم الفني", url="https://t.me/YourUsername")],
        [InlineKeyboardButton("🔙 القائمة الرئيسية", callback_data="main_menu")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.message.edit_text(recharge_text, reply_markup=reply_markup, parse_mode="Markdown")

# معالجة تفاعلات الأزرار
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data
    
    if data == "shop_menu":
        await shop_menu(update, context)
    elif data == "wallet_menu":
        await wallet_menu(update, context)
    elif data == "recharge_menu":
        await recharge_menu(update, context)
    elif data == "main_menu":
        await start(update, context)
    elif data.startswith("buy_"):
        await query.answer("عذراً، رصيد محفظتك غير كافٍ. يرجى شحن الرصيد أولاً!", show_alert=True)

def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))
    
    print("Bot is running with FazerCards API...")
    app.run_polling()

if __name__ == "__main__":
    main()
