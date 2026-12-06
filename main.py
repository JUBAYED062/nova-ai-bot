import telebot
import os
import requests
import random
from flask import Flask
import threading
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

BOT_TOKEN = os.environ.get("BOT_TOKEN")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY")
bot = telebot.TeleBot(BOT_TOKEN)

GREETINGS = ["আসসালামু আলাইকুম ভাই! 😊", "হ্যাঁ ভাই, বলেন! 😊", "অবশ্যই ভাই, দেখতেছি! ✨", "হ্যাঁ, আমি আছি ভাই! 🙏"]

# প্রিমিয়াম ফুটার - সব উত্তরের নিচে
FOOTER = "\n\n━━━━━━━━━━━━━━\n💬 সমস্যা সমাধান না হলে 👉 @jubayed_j1"

KEY_MSG = """🤖 Nova AI Premium

Only key plan: 👇👇
১ মাস = ৫০৳
৩ মাস = ১২০৳
১ বছর = ৩০০৳

Pro plans: 👇👇
১ মাস = ৯৯৳
৩ মাস = ১৯৯৳
১ বছর = ৪৯৯৳

💫 আর যদি প্রথম থেকেই Pro প্ল্যান নেন, তাহলে Pro যত দিনের জন্য নিবেন ততদিনের জন্য চাবি ফ্রি।
[Pro নিলে চাবির জন্য আলাদা খরচ লাগবে না।]"""

PAYMENT_MSG = """💳 Payment করতে চাইলে -
বিকাশ / নগদে Send Money করতে হবে।
Send Money করে স্ক্রিনশট অ্যাডমিনকে দিতে হবে।

যদি আপনি কনফার্ম হন যে আপনি চাবি অথবা প্রিমিয়াম সাবস্ক্রিপশন নিবেন তাহলে নিচে দেওয়া আইডিতে যোগাযোগ করুন। 👇👇
@jubayed_j1

⚠️ অপ্রয়োজনে অ্যাডমিন ID তে মেসেজ করবেন না।"""

SETUP_MSG = """🛠️ Setup নিয়ে সমস্যা?
এই অ্যাপের সব ধরনের Setup ভিডিও TikTok এ দেওয়া আছে।
গিয়ে দেখে আসুন 👇
TikTok: @novaai.official062

TikTok থেকে দেখার পরেও যদি না হয়, তাহলে সরাসরি অ্যাডমিনকে মেসেজ করে জানাতে পারেন।
👉 @jubayed_j1
⚠️ অপ্রয়োজনে মেসেজ করবেন না।"""

TRIAL_MSG = """✅ হ্যাঁ, Trial আছে!
চাবি নেওয়ার পর নতুন অ্যাকাউন্ট খুললে ১ দিনের জন্য ফ্রি Premium পাওয়া যাবে।"""

DIFFERENCE_MSG = """🔑 চাবি vs 👑 Premium - পার্থক্য কি?

🔑 শুধু চাবি নিলে:
- নরমাল ইউজারের মতো ব্যবহার করতে পারবেন
- বেসিক ফাংশনগুলো চলবে
- সীমিত সময় / সীমিত সুবিধা

👑 Premium / Pro নিলে:
- যত Premium ফাংশন আছে সব পাবেন
- এক্সট্রা ফেসিলিটি, বেশি ফাংশন
- নরমাল চাবির চেয়ে অনেক বেশি সময় ধরে ব্যবহার করতে পারবেন
- আর Pro নিলে চাবির জন্য আলাদা টাকা লাগবে না, চাবি ফ্রি!

💡 তাই বুদ্ধিমানের কাজ হলো প্রথম থেকেই Pro নেওয়া।"""

def main_menu():
    markup = InlineKeyboardMarkup()
    markup.row(InlineKeyboardButton("🔑 দাম / Key", callback_data="key"),
               InlineKeyboardButton("💳 Payment", callback_data="pay"))
    markup.row(InlineKeyboardButton("🆓 Free Trial", callback_data="trial"),
               InlineKeyboardButton("🛠️ Setup", callback_data="setup"))
    markup.row(InlineKeyboardButton("🔑 vs 👑 পার্থক্য কি?", callback_data="diff"))
    markup.row(InlineKeyboardButton("👨‍💼 Admin এর সাথে কথা", callback_data="admin"))
    return markup

def clear_old_buttons(chat_id, message_id):
    # আগের মেসেজের বাটন গায়েব করা - যাতে একটার পর একটা বাটন না জমে
    try:
        bot.edit_message_reply_markup(chat_id=chat_id, message_id=message_id, reply_markup=None)
    except:
        pass

def ask_ai(user_text):
    if not GEMINI_KEY:
        return None
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_KEY}"
        styles = ["বন্ধুর মতো সহজ ভাষায়", "প্রফেশনাল কাস্টমার কেয়ারের মতো গুছিয়ে", "ছোট ছোট পয়েন্ট দিয়ে", "গল্পের মতো করে উদাহরণ দিয়ে"]
        style = random.choice(styles)
        prompt = f"""
তুমি Nova AI এর প্রফেশনাল কাস্টমার কেয়ার অফিসার। তোমার নাম Nova Support।
তোমার কাজ শুধু ব্যবসার সাহায্য করা, আড্ডা দেওয়া না।

নিয়ম:
1. বাংলায়, ভদ্রভাবে, যত্ন নিয়ে কথা বলবে।
2. এবার এই স্টাইলে উত্তর দাও: {style}। একই প্রশ্ন বারবার করলেও কখনো হুবহু একই উত্তর দিবে না। প্রতিবার নতুন করে, নতুন ভাষায়, গুছিয়ে সুন্দর করে বলবে।
3. ব্যবসার বাইরে (ক্রিকেট, সিনেমা, প্রেম, গল্প, রাজনীতি, সাধারণ জ্ঞান) কিছু জিজ্ঞেস করলে ভদ্রভাবে বলবে "এই বিষয়ে আমি সাহায্য করতে পারবো না, Nova AI নিয়ে জিজ্ঞেস করুন" এবং অ্যাডমিন @jubayed_j1 এর কথা বলবে।
4. উত্তর ছোট রাখবে, 3-5 লাইনের বেশি বড় করবে না, unless দাম বা পার্থক্য চায়।
5. কখনো নিজেকে ChatGPT / Gemini বলবে না। তুমি Nova AI এর সাপোর্ট।

Nova AI এর সঠিক তথ্য:
- Key: ১ মাস ৫০৳, ৩ মাস ১২০৳, ১ বছর ৩০০৳
- Pro: ১ মাস ৯৯৳, ৩ মাস ১৯৯৳, ১ বছর ৪৯৯৳, Pro নিলে Key ফ্রি
- Payment: বিকাশ / নগদ Send Money, স্ক্রিনশট দিয়ে Admin @jubayed_j1 কে দিতে হবে
- Setup: TikTok @novaai.official062 তে ভিডিও আছে
- Trial: চাবি নিলে নতুন অ্যাকাউন্টে ১ দিন ফ্রি Premium
- চাবি আর প্রিমিয়ামের পার্থক্য: শুধু চাবি নিলে নরমাল ইউজার, বেসিক ফাংশন, সীমিত সুবিধা। Pro নিলে সব প্রিমিয়াম ফাংশন, এক্সট্রা ফেসিলিটি, বেশি সময়, চাবি ফ্রি।
- দাম নিয়ে দরদাম করলে বলবে দাম ফিক্সড।

ইউজারের প্রশ্ন: {user_text}
এবার এই প্রশ্নের উত্তর নতুন করে, সুন্দর করে, আগের মতো করে না, ভিন্ন ভাষায় দাও।
"""
        r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=20)
        data = r.json()
        return data['candidates'][0]['content']['parts'][0]['text']
    except:
        return None

@bot.message_handler(commands=['start'])
def start(m):
    bot.send_message(m.chat.id, f"{random.choice(GREETINGS)}\n\nNova AI তে স্বাগতম!\nনিচ থেকে বেছে নাও 👇", reply_markup=main_menu())

@bot.callback_query_handler(func=lambda c: True)
def buttons(c):
    # ১. আগের বাটন বন্ধ করা
    clear_old_buttons(c.message.chat.id, c.message.message_id)
    if c.data == "key":
        bot.send_message(c.message.chat.id, KEY_MSG + FOOTER, reply_markup=main_menu())
    elif c.data == "pay":
        bot.send_message(c.message.chat.id, PAYMENT_MSG + FOOTER, reply_markup=main_menu())
    elif c.data == "trial":
        bot.send_message(c.message.chat.id, TRIAL_MSG + FOOTER, reply_markup=main_menu())
    elif c.data == "setup":
        bot.send_message(c.message.chat.id, SETUP_MSG + FOOTER, reply_markup=main_menu())
    elif c.data == "diff":
        bot.send_message(c.message.chat.id, DIFFERENCE_MSG + FOOTER, reply_markup=main_menu())
    elif c.data == "admin":
        bot.send_message(c.message.chat.id, "সরাসরি অ্যাডমিনকে মেসেজ করুন 👉 @jubayed_j1\n⚠️ অপ্রয়োজনে মেসেজ করবেন না।", reply_markup=main_menu())
    bot.answer_callback_query(c.id)

@bot.message_handler(func=lambda m: True)
def handle_all(m):
    text = m.text.lower() if m.text else ""
    text = text.replace("?", "").replace("!", "").replace(".", "")

    diff_words = ["পার্থক্য", "পার্থক", "তফাৎ", "তফাত", "difference", "পার্থক্য কি", "কি পার্থক্য", "শুধু চাবি নিলে", "শুধু চাবি", "চাবি নিলে কি", "চাবি নিলে কি হবে", "প্রিমিয়াম নিলে কি", "প্রিমিয়াম নিলে কি হবে", "প্রিমিয়াম নিলে কি কি", "কি কি সুবিধা", "কি সুবিধা", "সুবিধা কি", "কোনটা ভালো", "কোনটা নিবো", "কোনটা নেবো", "কোনটা ভালো হবে", "চাবি ভালো নাকি", "প্রিমিয়াম ভালো", "extra", "এক্সট্রা", "ফেসিলিটি", "facility", "ফাংশন", "function", "বেশি সুবিধা"]
    if any(w in text for w in diff_words):
        ai = ask_ai(m.text + " - চাবি আর প্রিমিয়ামের পার্থক্য বুঝিয়ে বলো")
        if ai:
            bot.send_message(m.chat.id, ai + "\n\n" + DIFFERENCE_MSG + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, DIFFERENCE_MSG + FOOTER, reply_markup=main_menu())
        return

    payment_words = ["payment", "পেমেন্ট", "পে", "pay", "কিনবো", "কিনতে", "কিনব", "কিনি", "কয় টাকা", "কত টাকা", "টাকা", "বিকাশ", "নগদ", "buy", "kinbo", "নেবো", "নিবো", "নিতে", "নিব", "নেব", "কেমনে নিবো", "কিভাবে নেব", "কিভাবে নিব", "এটা কিভাবে নেবো", "এটা নিবো", "নিতে চাই", "নেওয়া", "অর্ডার", "order", "কনফার্ম", "confirm", "send money", "পেমেন্ট করবো", "কিভাবে কিনবো", "কিনতে চাই", "লাগবে", "আমার লাগবে", "আমি নিবো", "দরকার", "চাই ভাই"]
    if any(w in text for w in payment_words):
        ai = ask_ai(m.text + " - Payment কিভাবে করবো এইটা বুঝিয়ে বলো")
        if ai:
            bot.send_message(m.chat.id, ai + "\n\n" + PAYMENT_MSG + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, PAYMENT_MSG + FOOTER, reply_markup=main_menu())
        return

    setup_words = ["setup", "সেটাপ", "সেট আপ", "পারছি না", "পারছিনা", "হচ্ছে না", "হচ্ছেনা", "কাজ করছে না", "চলছে না", "ঢুকতে পারছি না", "ঢুকছে না", "লগইন", "login", "ওপেন হচ্ছে না", "খুলছে না", "এরর", "error", "আটকে গেছে", "ভিডিও", "টিউটোরিয়াল", "কিভাবে চালাবো", "সেটিং", "সমস্যা", "problem", "হেল্প", "help", "বুঝতেছি না"]
    if any(w in text for w in setup_words):
        ai = ask_ai(m.text + " - Setup সমস্যা, TikTok ভিডিও দেখতে বলো")
        if ai:
            bot.send_message(m.chat.id, ai + "\n\n" + SETUP_MSG + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, SETUP_MSG + FOOTER, reply_markup=main_menu())
        return

    trial_words = ["free", "ফ্রি", "ফ্রিতে", "trial", "ট্রায়াল", "ফ্রি আছে", "বিনামূল্যে", "টাকা ছাড়া", "ফ্রি ট্রায়াল", "১ দিন", "এক দিন", "test", "টেস্ট"]
    if any(w in text for w in trial_words):
        ai = ask_ai(m.text + " - Free Trial আছে কিনা বুঝিয়ে বলো")
        if ai:
            bot.send_message(m.chat.id, ai + "\n\n" + TRIAL_MSG + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, TRIAL_MSG + FOOTER, reply_markup=main_menu())
        return

    admin_words = ["admin", "অ্যাডমিন", "এডমিন", "মালিক", "ওনার", "owner", "যোগাযোগ", "কন্টাক্ট", "contact"]
    if any(w in text for w in admin_words):
        bot.send_message(m.chat.id, "সরাসরি অ্যাডমিনকে মেসেজ করুন 👉 @jubayed_j1", reply_markup=main_menu())
        return

    key_words = ["চাবি", "key", "premium", "প্রিমিয়াম", "pro", "প্রো", "দাম", "price", "plan", "প্ল্যান", "প্যাকেজ", "অফার", "সাবস্ক্রিপশন", "কত", "কয়", "খরচ", "ব্যবহার", "কিভাবে", "কেমনে", "নোভা", "nova", "সুবিধা", "কি পাবো", "ভাই", "হাই", "hi", "hello", "হ্যালো", "সালাম"]
    if any(w in text for w in key_words):
        bot.send_message(m.chat.id, KEY_MSG + FOOTER, reply_markup=main_menu())
        return

    ai_reply = ask_ai(m.text)
    if ai_reply:
        bot.send_message(m.chat.id, ai_reply + FOOTER + "\n\nআরো জানতে নিচ থেকে বেছে নাও 👇", reply_markup=main_menu())
    else:
        bot.send_message(m.chat.id, "এইটা আমি ঠিক বুঝিনি 😅\nসরাসরি অ্যাডমিনকে জিজ্ঞেস করো 👉 @jubayed_j1", reply_markup=main_menu())

app = Flask(__name__)
@app.route('/')
def home():
    return "Bot is Running!"

def run_bot():
    bot.polling(non_stop=True)

threading.Thread(target=run_bot).start()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
