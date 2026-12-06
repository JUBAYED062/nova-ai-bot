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
    if any(w in text for w in ["payment", "পেমেন্ট", "কিনবো", "কিনতে", "কয় টাকা", "কত টাকা", "টাকা", "বিকাশ", "নগদ", "buy", "kinbo"]):
        bot.reply_to(m, PAYMENT_MSG)
    elif any(w in text for w in ["free", "ফ্রি", "trial", "ট্রায়াল", "ফ্রিতে"]):
        bot.reply_to(m, TRIAL_MSG)
    elif any(w in text for w in ["setup", "সেটাপ", "পারছি না", "হচ্ছে না", "হচ্ছেনা", "কাজ করছে না"]):
        bot.reply_to(m, SETUP_MSG)
    elif any(w in text for w in ["চাবি", "key", "premium", "প্রিমিয়াম", "ব্যবহার", "কিভাবে", "pro", "প্রো", "দাম", "price", "plan", "প্ল্যান"]):
        bot.reply_to(m, KEY_MSG)
    elif any(w in text for w in ["admin", "অ্যাডমিন"]):
        bot.reply_to(m, "সরাসরি অ্যাডমিনকে মেসেজ করুন 👉 @jubayed_j1\n⚠️ অপ্রয়োজনে মেসেজ করবেন না।")
    else:
        bot.reply_to(m, "বুঝতে পারিনি 😅\nলিখুন: চাবির দাম / Payment / Setup / Free Trial")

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
