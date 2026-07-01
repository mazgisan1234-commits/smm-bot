import telebot
from telebot import types
import json
import os
import google.generativeai as genai

from config import TOKEN, ADMIN_ID, GEMINI_API_KEY

bot = telebot.TeleBot(TOKEN)

# ---------- Gemini AI sozlash ----------
genai.configure(api_key=GEMINI_API_KEY)
ai_model = genai.GenerativeModel("gemini-1.5-flash")

# ---------- Ma'lumotlarni saqlash uchun fayllar ----------
USERS_FILE = "users.json"
ORDERS_FILE = "orders.json"

def load_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

users = load_json(USERS_FILE, [])
orders = load_json(ORDERS_FILE, [])

def add_user(user_id):
    if user_id not in users:
        users.append(user_id)
        save_json(USERS_FILE, users)

# Foydalanuvchi holatini kuzatish (masalan, buyurtma yozayotganda yoki AI bilan suhbatda)
user_state = {}

# ---------- Asosiy menyu ----------
def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("📢 Xizmatlar", "💰 Narxlar")
    markup.add("🖼 Portfolio", "📞 Admin")
    markup.add("🛒 Buyurtma berish", "🤖 AI yordamchi")
    return markup

# ---------- /start ----------
@bot.message_handler(commands=['start'])
def start(message):
    add_user(message.chat.id)
    user_state[message.chat.id] = None
    bot.send_message(
        message.chat.id,
        "Assalomu alaykum!\nM-Pro Marketing botiga xush kelibsiz.",
        reply_markup=main_menu()
    )

# ---------- Admin panel ----------
@bot.message_handler(commands=['admin'])
def admin_panel(message):
    if message.chat.id != ADMIN_ID:
        return
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("📊 Statistika", callback_data="stats"))
    markup.add(types.InlineKeyboardButton("📦 Buyurtmalar", callback_data="orders"))
    markup.add(types.InlineKeyboardButton("📣 Reklama yuborish", callback_data="broadcast"))
    bot.send_message(message.chat.id, "🔧 Admin panel:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    if call.message.chat.id != ADMIN_ID:
        return

    if call.data == "stats":
        bot.send_message(ADMIN_ID, f"👥 Foydalanuvchilar soni: {len(users)}\n📦 Buyurtmalar soni: {len(orders)}")

    elif call.data == "orders":
        if not orders:
            bot.send_message(ADMIN_ID, "Hozircha buyurtmalar yo'q.")
        else:
            text = "📦 So'nggi buyurtmalar:\n\n"
            for o in orders[-10:]:
                text += f"👤 {o['user_id']}: {o['text']}\n\n"
            bot.send_message(ADMIN_ID, text)

    elif call.data == "broadcast":
        user_state[ADMIN_ID] = "broadcast"
        bot.send_message(ADMIN_ID, "✏️ Yubormoqchi bo'lgan reklama matnini yozing:")

# ---------- Asosiy xabarlarni qayta ishlash ----------
@bot.message_handler(func=lambda message: True)
def reply(message):
    chat_id = message.chat.id
    state = user_state.get(chat_id)

    # Admin reklama yuborayotgan bo'lsa
    if chat_id == ADMIN_ID and state == "broadcast":
        sent = 0
        for uid in users:
            try:
                bot.send_message(uid, message.text)
                sent += 1
            except Exception:
                pass
        bot.send_message(ADMIN_ID, f"✅ Reklama {sent} ta foydalanuvchiga yuborildi.")
        user_state[ADMIN_ID] = None
        return

    # Foydalanuvchi buyurtma yozayotgan bo'lsa
    if state == "ordering":
        orders.append({"user_id": chat_id, "text": message.text})
        save_json(ORDERS_FILE, orders)
        bot.send_message(chat_id, "✅ Buyurtmangiz qabul qilindi! Tez orada admin siz bilan bog'lanadi.", reply_markup=main_menu())
        bot.send_message(ADMIN_ID, f"🆕 Yangi buyurtma!\n👤 {chat_id}\n📝 {message.text}")
        user_state[chat_id] = None
        return

    # Foydalanuvchi AI bilan suhbatlashayotgan bo'lsa
    if state == "ai_chat":
        bot.send_chat_action(chat_id, "typing")
        try:
            response = ai_model.generate_content(message.text)
            answer = response.text
        except Exception as e:
            answer = "Kechirasiz, hozir javob bera olmadim. Birozdan keyin qayta urinib ko'ring."
        bot.send_message(chat_id, answer, reply_markup=main_menu())
        user_state[chat_id] = None
        return

    # Menyu tugmalari
    if message.text == "📢 Xizmatlar":
        bot.send_message(chat_id,
                         "✅ Telegram yuritish\n✅ Instagram yuritish\n✅ Reklama\n✅ Dizayn")

    elif message.text == "💰 Narxlar":
        bot.send_message(chat_id,
                         "Narxlar uchun admin bilan bog'laning yoki 🛒 Buyurtma berish orqali so'rov qoldiring.")

    elif message.text == "🖼 Portfolio":
        bot.send_message(chat_id,
                         "Portfolio tez orada qo'shiladi.")

    elif message.text == "📞 Admin":
        bot.send_message(chat_id,
                         "Admin: @Alamut_1090")

    elif message.text == "🛒 Buyurtma berish":
        user_state[chat_id] = "ordering"
        bot.send_message(chat_id, "✏️ Buyurtmangizni batafsil yozib qoldiring (xizmat turi, talablar va h.k.):")

    elif message.text == "🤖 AI yordamchi":
        user_state[chat_id] = "ai_chat"
        bot.send_message(chat_id, "🤖 Savolingizni yozing, AI sizga javob beradi:")

    else:
        bot.send_message(chat_id,
                         "Iltimos, menyudagi tugmalardan birini tanlang.", reply_markup=main_menu())

print("Bot ishga tushdi...")
bot.infinity_polling()
