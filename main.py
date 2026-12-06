import telebot
import os
from flask import Flask
import threading

BOT_TOKEN = os.environ.get("BOT_TOKEN")
bot = telebot.TeleBot(BOT_TOKEN)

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

@bot.message_handler(commands=['start'])
def start(m):
    bot.reply_to(m, "👋 Nova AI তে স্বাগতম!\n\nলিখুন:\n🔑 চাবি / Premium এর দাম\n💳 Payment কিভাবে করবো\n🆓 Free / Trial আছে?\n🛠️ Setup পারছি না")

@bot.message_handler(func=lambda m: True)
def handle_all(m):
    text = m.text.lower() if m.text else ""
    text = text.replace("?", "").replace("!", "").replace(".", "")

    # 1. PAYMENT - সবচেয়ে আগে চেক করবে, কারণ "নেবো" মানে কিনতে চায়
    payment_words = ["payment", "পেমেন্ট", "পে", "pay", "কিনবো", "কিনতে", "কিনব", "কিনি", "কিনবো ভাই", "কয় টাকা", "কত টাকা", "টাকা", "বিকাশ", "নগদ", "buy", "kinbo", "kinte", "kinbo bhai", "নেবো", "নিবো", "নিতে", "নিব", "নেব", "নিবো ভাই", "নেবো ভাই", "কেমনে নিবো", "কেমনে নেবো", "কেমন করে নিবো", "কিভাবে নেব", "কিভাবে নিব", "এটি কিভাবে নেবো", "এটা কিভাবে নেবো", "এটা কিভাবে নিবো", "এটা নেবো", "এটা নিবো", "এটি নিবো", "নিতে চাই", "নিতে চাই ভাই", "নেওয়া", "নেওয়া", "নিবো কিভাবে", "নেবো কিভাবে", "অর্ডার", "order", "কনফার্ম", "confirm", "পাঠাবো", "পাঠাব", "send money", "send", "পেমেন্ট করবো", "পেমেন্ট কিভাবে", "কিভাবে পেমেন্ট", "কিভাবে কিনবো", "কিভাবে কিনব", "কেমনে কিনবো", "কিনতে চাই", "নিতে চাই", "লাগবে", "আমার লাগবে", "আমি নিবো", "আমি নেবো", "দরকার", "চাই ভাই"]
    if any(w in text for w in payment_words):
        bot.reply_to(m, PAYMENT_MSG)
        return

    # 2. SETUP
    setup_words = ["setup", "সেটাপ", "সেট আপ", "set up", "পারছি না", "পারছিনা", "হচ্ছে না", "হচ্ছেনা", "হচ্ছে না ভাই", "কাজ করছে না", "কাজ করেনা", "কাজ করতেছে না", "চলছে না", "চলতেছে না", "ঢুকতে পারছি না", "ঢুকছে না", "লগইন", "login", "log in", "ওপেন হচ্ছে না", "খুলছে না", "খুলতেছে না", "এরর", "error", "আটকে গেছে", "আটকে গেছে ভাই", "ভিডিও", "video", "টিউটোরিয়াল", "tutorial", "কিভাবে চালাবো", "কিভাবে চালাব", "কেমনে চালাবো", "ইউজ করবো কিভাবে", "ব্যবহার করবো কিভাবে", "সেটিং", "setting", "সমস্যা", "problem", "প্রবলেম", "হেল্প", "help", "বুঝতেছি না", "বুঝছি না", "বুঝতে পারছি না"]
    if any(w in text for w in setup_words):
        bot.reply_to(m, SETUP_MSG)
        return

    # 3. FREE / TRIAL
    trial_words = ["free", "ফ্রি", "ফ্রিতে", "ফ্রী", "trial", "ট্রায়াল", "ট্রাইল", "ফ্রি আছে", "ফ্রিতে পাওয়া যাবে", "বিনামূল্যে", "টাকা ছাড়া", "টাকা লাগবে না", "ফ্রি ট্রায়াল", "1 দিন", "১ দিন", "এক দিন", "test", "টেস্ট", "চেক করতে চাই", "দেখতে চাই"]
    if any(w in text for w in trial_words):
        bot.reply_to(m, TRIAL_MSG)
        return

    # 4. ADMIN
    admin_words = ["admin", "অ্যাডমিন", "এডমিন", "মালিক", "ওনার", "owner", "তোমার মালিক", "কার সাথে কথা বলবো", "মানুষের সাথে কথা", "যোগাযোগ", "কন্টাক্ট", "contact", "আইডি", "id"]
    if any(w in text for w in admin_words):
        bot.reply_to(m, "সরাসরি অ্যাডমিনকে মেসেজ করুন 👉 @jubayed_j1\n⚠️ অপ্রয়োজনে মেসেজ করবেন না।")
        return

    # 5. KEY / PREMIUM / PRICE - সবশেষে, কারণ এটা সবচেয়ে সাধারণ
    key_words = ["চাবি", "চাবির", "key", "keys", "কি", "কী", "premium", "প্রিমিয়াম", "প্রিমিয়াম", "প্রিমিয়াম", "pro", "প্রো", "দাম", "price", "plan", "প্ল্যান", "প্লান", "প্যাকেজ", "package", "অফার", "offer", "সাবস্ক্রিপশন", "subscription", "কত", "কয়", "কত টাকা", "মূল্য", "খরচ", "ব্যবহার", "কিভাবে", "কেমনে", "কি করে", "কীভাবে", "কাজ কি", "কি কাজ", "কিসের", "নোভা", "nova", "ai", "এআই", "সুবিধা", "বেনিফিট", "benefit", "কি কি পাবো", "কি পাবো", "কী পাবো", "ভাই", "বলেন", "বলো", "আছে", "হাই", "hi", "hello", "হ্যালো", "আসসালামু", "সালাম"]
    if any(w in text for w in key_words):
        bot.reply_to(m, KEY_MSG)
        return

    # 6. কিছুই না মিললে
    bot.reply_to(m, "বুঝতে পারিনি 😅\nলিখুন:\n🔑 চাবির দাম\n💳 Payment কিভাবে করবো\n🆓 Free Trial আছে?\n🛠️ Setup পারছি না")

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
