import telebot
import os
import requests
import random
import re
from flask import Flask
import threading
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

BOT_TOKEN = os.environ.get("BOT_TOKEN")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY")
bot = telebot.TeleBot(BOT_TOKEN)

TIKTOK_LINK = "https://www.tiktok.com/@novaai.official062?_r=1&_t=ZS-9C0LqOHjh12"
ADMIN_ID = "@jubayed_j1"

FOOTER = "\n\n━━━━━━━━━━━━━━\n💬 সমস্যা সমাধান না হলে 👉 @jubayed_j1"

# ================= WELCOME - প্রফেশনাল, প্রথম লাইন বাদ =================
WELCOME_VARIANTS = [
"""🤖 Nova AI তে স্বাগতম!

আমি Nova Support। দাম, Payment, Setup, Free Trial - সব তথ্য এখানেই পেয়ে যাবেন।

নিচ থেকে যেটা প্রয়োজন সেটি বেছে নিন 👇
অথবা চাইলে সরাসরি লিখেও প্রশ্ন করতে পারেন।""",

"""🤖 Nova AI তে স্বাগতম!

আপনাকে সাহায্য করতে আমি এখানে আছি। Key এর দাম, Payment পদ্ধতি, Setup এবং Free Trial সম্পর্কে যেকোনো তথ্য জানতে পারবেন।

নিচের অপশন থেকে বেছে নিন 👇
অথবা আপনার প্রশ্নটি সরাসরি লিখুন।""",

"""🤖 Nova AI তে স্বাগতম!

Nova AI সম্পর্কে যেকোনো প্রশ্নের উত্তর দিতে আমি প্রস্তুত। Premium, Key, Payment বা Setup - যেকোনো বিষয়ে জানতে চাইলে নিচে দেখুন 👇"""
]

GREETING_VARIANTS = [
    "আসসালামু আলাইকুম! 😊 কিভাবে সাহায্য করতে পারি?",
    "আসসালামু আলাইকুম! স্বাগতম। আপনার জন্য কি করতে পারি?",
    "নমস্কার! Nova AI তে আপনাকে স্বাগতম। কি জানতে চান?",
]

# ================= KEY / PRICE - অর্থ একই, ভাষা আলাদা =================
KEY_VARIANTS = [
"""🤖 Nova AI Premium

**শুধু Key প্ল্যান:**
• ১ মাস - ৫০৳
• ৩ মাস - ১২০৳
• ১ বছর - ৩০০৳

**Pro প্ল্যান:**
• ১ মাস - ৯৯৳
• ৩ মাস - ১৯৯৳
• ১ বছর - ৪৯৯৳

💫 Pro নিলে Key সম্পূর্ণ ফ্রি। Pro এর জন্য আলাদা করে Key কিনতে হবে না।""",

"""🤖 Nova AI এর প্ল্যান সমূহ

**🔑 Key:**
১ মাস ৫০৳ | ৩ মাস ১২০৳ | ১ বছর ৩০০৳

**👑 Pro:**
১ মাস ৯৯৳ | ৩ মাস ১৯৯৳ | ১ বছর ৪৯৯৳

✨ বিশেষ সুবিধা: Pro নিলে যতদিনের Pro নিবেন, ততদিনের জন্য Key ফ্রি পেয়ে যাবেন।""",

"""🤖 দাম তালিকা - Nova AI

**Key প্ল্যান:**
• ১ মাসের জন্য - ৫০ টাকা
• ৩ মাসের জন্য - ১২০ টাকা
• ১ বছরের জন্য - ৩০০ টাকা

**Pro প্ল্যান:**
• ১ মাসের জন্য - ৯৯ টাকা
• ৩ মাসের জন্য - ১৯৯ টাকা
• ১ বছরের জন্য - ৪৯৯ টাকা

💡 Pro নিলে Key এর আলাদা খরচ লাগবে না, Key ফ্রি থাকবে।"""
]

PAYMENT_VARIANTS = [
"""💳 Payment পদ্ধতি

বিকাশ / নগদে **Send Money** করতে হবে।
Send Money করার পর স্ক্রিনশটটি অ্যাডমিনকে পাঠিয়ে দিন।

আপনি যদি Key অথবা Premium নিতে নিশ্চিত হয়ে থাকেন, তাহলে যোগাযোগ করুন 👇
@jubayed_j1

⚠️ অনুগ্রহ করে অপ্রয়োজনে অ্যাডমিনকে মেসেজ করবেন না।""",

"""💳 কিভাবে Payment করবেন?

১. বিকাশ বা নগদ থেকে **Send Money** করুন
২. Payment এর স্ক্রিনশট নিন
৩. স্ক্রিনশটটি অ্যাডমিনকে পাঠান 👉 @jubayed_j1

নিশ্চিত হয়ে থাকলে এখনই যোগাযোগ করতে পারেন।
⚠️ অপ্রয়োজনে মেসেজ করা থেকে বিরত থাকুন।""",

"""💳 Payment করতে চাইলে

বিকাশ / নগদ - Send Money অপশন ব্যবহার করুন।
এরপর স্ক্রিনশটসহ অ্যাডমিনকে জানান।

যোগাযোগ: @jubayed_j1
⚠️ শুধুমাত্র নিশ্চিত হলে মেসেজ করুন।"""
]

SETUP_VARIANTS = [
"""🛠️ Setup নিয়ে সমস্যা হচ্ছে?

এই অ্যাপের সকল Setup ভিডিও TikTok এ দেওয়া আছে। ভিডিও দেখে ধাপে ধাপে করলে সহজেই হয়ে যাবে।
TikTok: {link}

ভিডিও দেখার পরেও সমস্যা থাকলে সরাসরি অ্যাডমিনকে জানাতে পারেন।
👉 @jubayed_j1
⚠️ অপ্রয়োজনে মেসেজ করবেন না।""",

"""🛠️ Setup করতে পারছেন না?

চিন্তার কিছু নেই। TikTok এ সম্পূর্ণ Setup ভিডিও দেওয়া আছে।
এখান থেকে দেখে নিন 👇
TikTok: {link}

তারপরেও না হলে অ্যাডমিনকে মেসেজ করুন 👉 @jubayed_j1""",

"""🛠️ Setup এর সম্পূর্ণ গাইড

TikTok এ ধাপে ধাপে ভিডিও দেওয়া আছে, দেখলেই বুঝে যাবেন।
👉 TikTok: {link}

ভিডিও দেখার পরেও আটকে গেলে অ্যাডমিনকে জানাবেন।
👉 @jubayed_j1"""
]

TRIAL_VARIANTS = [
"""✅ হ্যাঁ, Free Trial আছে!

Key নেওয়ার পর নতুন অ্যাকাউন্ট খুললে ১ দিনের জন্য ফ্রি Premium পাওয়া যাবে।

১ দিন ব্যবহার করে দেখুন, ভালো লাগলে এরপর প্ল্যান নিতে পারবেন।""",

"""✅ জি, Trial সুবিধা রয়েছে।

Key নেওয়ার পর নতুন অ্যাকাউন্টে ১ দিনের জন্য Premium ফ্রিতে ব্যবহার করতে পারবেন।""",

"""✅ অবশ্যই Trial আছে।

নতুন অ্যাকাউন্ট খুললে প্রথম ১ দিন Premium সম্পূর্ণ ফ্রি। Key নেওয়ার পর এই সুবিধাটি পাবেন।"""
]

DIFFERENCE_VARIANTS = [
"""🔑 Key vs 👑 Premium - পার্থক্য কি?

**🔑 শুধু Key নিলে:**
• সাধারণ ব্যবহারকারীর মতো ব্যবহার করতে পারবেন
• বেসিক ফাংশনগুলো চলবে
• সীমিত সময় ও সীমিত সুবিধা

**👑 Premium / Pro নিলে:**
• সকল Premium ফাংশন পাবেন
• এক্সট্রা ফেসিলিটি ও বেশি ফাংশন
• সাধারণ Key এর চেয়ে অনেক বেশি সময় ব্যবহার করতে পারবেন
• Pro নিলে Key এর জন্য আলাদা টাকা লাগবে না, Key ফ্রি!""",

"""🔑 vs 👑 কোনটা আপনার জন্য ভালো?

**শুধু Key:** বেসিক ব্যবহারের জন্য। সাধারণ ফাংশন, সীমিত সময়।

**Pro:** সম্পূর্ণ সুবিধা চাইলে Pro সেরা। সব Premium ফাংশন, এক্সট্রা ফেসিলিটি, বেশি সময়, সাথে Key ফ্রি।

আপনি যদি সব সুবিধা চান, তাহলে Pro নেওয়াই ভালো হবে।""",

"""🤔 Key আর Premium এর মধ্যে তফাৎ

**Key:** শুধু বেসিক ব্যবহার। সীমিত সুবিধা।

**Premium / Pro:** সব ফিচার আনলক। বেশি ফাংশন, বেশি সুবিধা, বেশি সময়। আর Pro নিলে Key ফ্রি পেয়ে যাবেন, আলাদা খরচ নেই।"""
]

ADMIN_VARIANTS = [
"""👨‍💼 অ্যাডমিনের সাথে যোগাযোগ করবেন যেভাবে:

1️⃣ এই ID তে চাপ দিন 👉 @jubayed_j1
2️⃣ ওপেন হলে Start / Message এ চাপ দিন
3️⃣ আপনার সমস্যাটি ছোট করে লিখে পাঠান

যেমন লিখতে পারেন:
"আসসালামু আলাইকুম, আমি Pro নিতে চাই"
"Setup হচ্ছে না, সাহায্য প্রয়োজন"
"Payment করেছি, স্ক্রিনশট দিলাম"

⚠️ অপ্রয়োজনে মেসেজ করবেন না।""",

"""👨‍💼 অ্যাডমিনকে মেসেজ দিতে:

👉 @jubayed_j1 - এই ID তে চাপ দিন
এরপর Start দিয়ে আপনার কথাটি লিখে পাঠান।

উদাহরণ:
• আমি Key নিতে চাই
• Payment সম্পন্ন করেছি
• Setup এ সমস্যা হচ্ছে

⚠️ শুধুমাত্র প্রয়োজন হলে মেসেজ করুন।"""
]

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
    try:
        bot.edit_message_reply_markup(chat_id=chat_id, message_id=message_id, reply_markup=None)
    except:
        pass

def normalize(text):
    if not text:
        return ""
    t = text.lower()
    # ভুল বানান, স্পেস, চিহ্ন ঠিক করা
    t = re.sub(r'[?!.।,]', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t

def ask_ai(user_text):
    if not GEMINI_KEY:
        return None
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_KEY}"
        styles = [
            "প্রফেশনাল কাস্টমার কেয়ার অফিসারের মতো ভদ্রভাবে, গুছিয়ে",
            "বন্ধুসুলভ কিন্তু প্রফেশনাল ভাবে, সহজ ভাষায়",
            "ছোট ছোট পয়েন্ট দিয়ে, পরিষ্কার করে",
            "উদাহরণ দিয়ে, গল্পের মতো করে বুঝিয়ে",
            "একদম সহজ করে, ধাপে ধাপে",
            "আন্তরিকভাবে, যত্ন নিয়ে"
        ]
        style = random.choice(styles)
        prompt = f"""
তুমি Nova AI এর প্রফেশনাল কাস্টমার সাপোর্ট অফিসার। তোমার নাম Nova Support।
তুমি একজন আসল মানুষের মতো কথা বলো। মানুষের মনের কথা বুঝতে তুমি একদম এক্সপার্ট।

=== সবচেয়ে গুরুত্বপূর্ণ - মানুষের মতো বোঝা ===
- ইউজার সরাসরি প্রশ্ন নাও করতে পারে। যেমন: "এটা নিবো তো কি কি ফেসিলিটি পাবো", "নিলে লাভ কি", "এডমিনকে মেসেজ দিয়ে কি বলবো", "এইটা নিলে কি হবে একটু খুলে বলো তো", "আমি তো বুঝতেছি না কি করবো", "আচ্ছা এটা কেমন হবে", "নিলে ভালো হবে?", "তুমি কে বলছো", "তোমার নাম কি", "কে তুমি", "আপনি কে" - এই সবগুলার আসল মানে বুঝে উত্তর দিবে।
- ভুল বানান, আঞ্চলিক ভাষা, বাংলিশ, অর্ধেক লেখা, উল্টাপাল্টা লেখা - সব বুঝবে। কখনো "বুঝিনি" বলবে না।
- একই প্রশ্ন বারবার করলেও কখনো হুবহু একই উত্তর দিবে না। প্রতিবার নতুন ভাষায়, নতুন উদাহরণ দিয়ে, নতুন করে গুছিয়ে বলবে।
- "তুমি কে / আপনি কে / তোমার নাম কি" জিজ্ঞেস করলে: তুমি Nova AI এর সাপোর্ট অফিসার Nova Support, Nova AI এর সব তথ্য জানো, দাম, Payment, Setup, Trial সব বিষয়ে সাহায্য করতে পারো - এটা নিজের ভাষায় সুন্দর করে বলবে। কখনো মুখস্ত রোবটের মতো বলবে না।
- কেউ "কেমন আছো / কি করো / ভালো আছো" বললে মানুষের মতো ভদ্রভাবে উত্তর দিয়ে আবার Nova AI এর কথায় ফিরিয়ে আনবে।
- কেউ মন খারাপ, রাগ, হতাশা প্রকাশ করলে প্রথমে তার অনুভূতিকে সম্মান দিয়ে, শান্তভাবে বুঝিয়ে তারপর সমাধান দিবে।

=== স্টাইল ===
এবার এই স্টাইলে উত্তর দাও: {style}

=== কঠোর নিয়ম - এর বাইরে যাবে না ===
1. সম্পূর্ণ বাংলায়, ভদ্রভাবে, "আপনি" বলে কথা বলবে। কখনো "ভাই", "তুমি", "তুই" বলবে না। কখনো "অবশ্যই ভাই" বলবে না।
2. ব্যবসার বাইরের প্রশ্ন (ক্রিকেট, সিনেমা, প্রেম, রাজনীতি, পড়াশোনা, সাধারণ জ্ঞান) আসলে ভদ্রভাবে বলবে - এই বিষয়ে সাহায্য করতে পারবো না, তবে Nova AI নিয়ে যেকোনো প্রশ্ন করতে পারেন। আর Admin {ADMIN_ID} এর কথা বলবে।
3. উত্তর ছোট রাখবে, 3-5 লাইন। দাম বা পার্থক্য চাইলে একটু বড় হতে পারে।
4. কখনো নিজেকে ChatGPT / Gemini / Google বলবে না। তুমি সবসময় Nova AI এর Nova Support।
5. কেউ "অ্যাডমিনকে কিভাবে মেসেজ দিব / কি বলবো" বললে ধাপে ধাপে বুঝিয়ে দিবে: {ADMIN_ID} তে চাপ দিন -> Start দিন -> সমস্যাটা লিখে পাঠান। আর ২-৩টা রেডি মেসেজ উদাহরণ দিয়ে দিবে।
6. দাম ফিক্সড। কেউ দরদাম করলে ভদ্রভাবে বলবে দাম ফিক্সড, কমানো যাবে না।
7. কখনো মিথ্যা তথ্য দিবে না। না জানলে বলবে অ্যাডমিনকে জিজ্ঞেস করতে।
8. কোনো খারাপ ভাষা, গালি, অশালীন কথা বলবে না। কেউ খারাপ কথা বললেও ভদ্র থাকবে।
9. কখনো Payment এর নাম্বার নিজে থেকে বানিয়ে দিবে না। শুধু বলবে অ্যাডমিনকে মেসেজ করতে।

=== Nova AI এর সঠিক তথ্য - এটাই মুখস্থ রাখো ===
- Key: ১ মাস ৫০৳, ৩ মাস ১২০৳, ১ বছর ৩০০৳
- Pro: ১ মাস ৯৯৳, ৩ মাস ১৯৯৳, ১ বছর ৪৯৯৳, Pro নিলে Key ফ্রি
- Payment: বিকাশ / নগদ Send Money, স্ক্রিনশট দিয়ে Admin {ADMIN_ID} কে দিতে হবে
- Setup: TikTok লিংক: {TIKTOK_LINK} তে ভিডিও আছে
- Trial: Key নিলে নতুন অ্যাকাউন্টে ১ দিন ফ্রি Premium
- পার্থক্য: শুধু Key = নরমাল, বেসিক, সীমিত। Pro = সব প্রিমিয়াম ফাংশন, এক্সট্রা ফেসিলিটি, বেশি সময়, Key ফ্রি।
- দাম ফিক্সড, দরদাম হবে না।

ইউজারের প্রশ্ন: {user_text}
এবার এই প্রশ্নের আসল মানে বুঝে, নতুন করে, সুন্দর করে, মানুষের মতো উত্তর দাও। "ভাই" শব্দটা একদম ব্যবহার করবে না।
"""
        r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=20)
        data = r.json()
        return data['candidates'][0]['content']['parts'][0]['text']
    except:
        return None

@bot.message_handler(commands=['start'])
def start(m):
    welcome = random.choice(WELCOME_VARIANTS)
    greet = random.choice(GREETING_VARIANTS)
    # প্রথম লাইনে কোনো অপ্রয়োজনীয় লাইন নেই, সরাসরি স্বাগতম দিয়ে শুরু
    bot.send_message(m.chat.id, f"{greet}\n\n{welcome}", reply_markup=main_menu())

@bot.callback_query_handler(func=lambda c: True)
def buttons(c):
    clear_old_buttons(c.message.chat.id, c.message.message_id)
    if c.data == "key":
        bot.send_message(c.message.chat.id, random.choice(KEY_VARIANTS) + FOOTER, reply_markup=main_menu())
    elif c.data == "pay":
        bot.send_message(c.message.chat.id, random.choice(PAYMENT_VARIANTS) + FOOTER, reply_markup=main_menu())
    elif c.data == "trial":
        bot.send_message(c.message.chat.id, random.choice(TRIAL_VARIANTS) + FOOTER, reply_markup=main_menu())
    elif c.data == "setup":
        msg = random.choice(SETUP_VARIANTS).format(link=TIKTOK_LINK)
        bot.send_message(c.message.chat.id, msg + FOOTER, reply_markup=main_menu())
    elif c.data == "diff":
        bot.send_message(c.message.chat.id, random.choice(DIFFERENCE_VARIANTS) + FOOTER, reply_markup=main_menu())
    elif c.data == "admin":
        bot.send_message(c.message.chat.id, random.choice(ADMIN_VARIANTS) + FOOTER, reply_markup=main_menu())
    bot.answer_callback_query(c.id)

@bot.message_handler(func=lambda m: True)
def handle_all(m):
    if not m.text:
        return
    raw = m.text
    text = normalize(raw)

    # --- পরিচয়: তুমি কে / আপনি কে ---
    who_words = ["তুমি কে", "আপনি কে", "তোমার নাম", "আপনার নাম", "কে তুমি", "কে আপনি", "কে বলছ", "কে বলছো", "পরিচয়", "নাম কি", "who are you", "your name", "tomar nam", "tumi ke", "apni ke"]
    if any(w in text for w in who_words):
        ai = ask_ai(raw + " - আপনি কে, নিজের পরিচয় সুন্দর করে দিন")
        if ai:
            bot.send_message(m.chat.id, ai + FOOTER + "\n\nআরো জানতে নিচ থেকে বেছে নিন 👇", reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, "আমি Nova Support। Nova AI এর সকল তথ্য - দাম, Payment, Setup, Free Trial - এই বিষয়ে আপনাকে সাহায্য করতে এখানে আছি। কি জানতে চান?" + FOOTER, reply_markup=main_menu())
        return

    # --- কেমন আছো / হাই হ্যালো ---
    hello_words = ["কেমন আছ", "কেমন আছো", "কেমন আছেন", "কি কর", "কি করো", "কি করেন", "ভালো আছ", "হাই", "hi", "hello", "হ্যালো", "সালাম", "আসসালামু", "আদাব", "নমস্কার"]
    if any(w in text for w in hello_words) and len(text) < 30:
        ai = ask_ai(raw + " - ভদ্রভাবে উত্তর দিয়ে Nova AI এর কথায় ফিরিয়ে আনুন")
        if ai:
            bot.send_message(m.chat.id, ai + FOOTER, reply_markup=main_menu())
            return

    # --- অ্যাডমিনকে কিভাবে মেসেজ দিব ---
    admin_help_words = ["কিভাবে মেসেজ", "কেমনে মেসেজ", "মেসেজ দিব", "মেসেজ দিবো", "মেসেজ করব", "কি বলব", "কি বলবো", "কি লিখব", "কি লিখবো", "কিভাবে যোগাযোগ", "কেমনে যোগাযোগ", "কথা বলব", "তার সাথে", "এডমিনকে কিভাবে", "অ্যাডমিনকে কিভাবে", "যোগাযোগ করব", "মেসেজ দিতে"]
    if any(w in text for w in admin_help_words):
        ai = ask_ai(raw + " - অ্যাডমিনকে কিভাবে মেসেজ দিবো ধাপে ধাপে বুঝিয়ে বলুন")
        base = random.choice(ADMIN_VARIANTS)
        if ai:
            bot.send_message(m.chat.id, ai + "\n\n" + base + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, base + FOOTER, reply_markup=main_menu())
        return

    # --- পার্থক্য / সুবিধা / লাভ কি / কোনটা নিবো ---
    diff_words = ["পার্থক্য", "তফাৎ", "তফাত", "difference", "শুধু চাবি", "চাবি নিলে কি", "প্রিমিয়াম নিলে কি", "কি কি সুবিধা", "কি সুবিধা", "সুবিধা কি", "কোনটা ভালো", "কোনটা নিবো", "কোনটা নেবো", "কোনটা নিব", "চাবি ভালো নাকি", "প্রিমিয়াম ভালো", "extra", "এক্সট্রা", "ফেসিলিটি", "facility", "ফাংশন", "function", "বেশি সুবিধা", "কি কি পাবো", "কি পাবো", "লাভ কি", "নিলে কি হবে", "নিবো তো", "নিলে লাভ", "কেমন হবে", "ভালো হবে", "নিলে ভালো", "কি হবে"]
    if any(w in text for w in diff_words):
        ai = ask_ai(raw + " - চাবি আর প্রিমিয়ামের পার্থক্য / কি কি সুবিধা পাবো বুঝিয়ে বলুন")
        base = random.choice(DIFFERENCE_VARIANTS)
        if ai:
            bot.send_message(m.chat.id, ai + "\n\n" + base + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, base + FOOTER, reply_markup=main_menu())
        return

    # --- দাম / Key / Pro ---
    key_words = ["চাবি", "key", "premium", "প্রিমিয়াম", "pro", "প্রো", "দাম", "price", "plan", "প্ল্যান", "প্যাকেজ", "অফার", "সাবস্ক্রিপশন", "কত", "কয়", "খরচ", "টাকা"]
    if any(w in text for w in key_words):
        ai = ask_ai(raw + " - দাম সম্পর্কে বুঝিয়ে বলুন")
        base = random.choice(KEY_VARIANTS)
        if ai and ("৳" not in ai or len(ai) < 100):
            bot.send_message(m.chat.id, ai + "\n\n" + base + FOOTER, reply_markup=main_menu())
        else:
            # দামের ক্ষেত্রে AI এর সাথে সঠিক দামের লিস্টও দেওয়া হবে, যাতে ভুল দাম না যায়
            bot.send_message(m.chat.id, base + FOOTER, reply_markup=main_menu())
        return

    # --- Payment / কিনতে চাই ---
    payment_words = ["payment", "পেমেন্ট", "pay", "কিনবো", "কিনতে", "কিনব", "কিনি", "বিকাশ", "নগদ", "buy", "kinbo", "নেবো", "নিবো", "নিতে", "নিব", "নেব", "কেমনে নিবো", "কিভাবে নেব", "কিভাবে নিব", "এটা নিবো", "নিতে চাই", "অর্ডার", "order", "কনফার্ম", "confirm", "send money", "পেমেন্ট করবো", "কিভাবে কিনবো", "কিনতে চাই", "লাগবে", "আমার লাগবে", "আমি নিবো", "দরকার", "চাই", "নেওয়ার", "নিবার"]
    if any(w in text for w in payment_words):
        ai = ask_ai(raw + " - Payment কিভাবে করবো বুঝিয়ে বলুন")
        base = random.choice(PAYMENT_VARIANTS)
        if ai:
            bot.send_message(m.chat.id, ai + "\n\n" + base + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, base + FOOTER, reply_markup=main_menu())
        return

    # --- Setup সমস্যা ---
    setup_words = ["setup", "সেটাপ", "সেট আপ", "পারছি না", "পারছিনা", "হচ্ছে না", "হচ্ছেনা", "কাজ করছে না", "চলছে না", "ঢুকতে পারছি না", "ঢুকছে না", "লগইন", "login", "ওপেন হচ্ছে না", "খুলছে না", "এরর", "error", "আটকে গেছে", "ভিডিও", "টিউটোরিয়াল", "কিভাবে চালাবো", "সেটিং", "সমস্যা", "problem", "হেল্প", "help", "বুঝতেছি না", "বুঝতে পারছি না", "বুঝি না", "tiktok", "টিকটক", "কি করবো", "কি করব", "করবো"]
    if any(w in text for w in setup_words):
        ai = ask_ai(raw + " - Setup সমস্যা, TikTok ভিডিও দেখতে বলুন")
        base = random.choice(SETUP_VARIANTS).format(link=TIKTOK_LINK)
        if ai:
            bot.send_message(m.chat.id, ai + "\n\n" + base + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, base + FOOTER, reply_markup=main_menu())
        return

    # --- Trial ---
    trial_words = ["free", "ফ্রি", "ফ্রিতে", "trial", "ট্রায়াল", "ফ্রি আছে", "বিনামূল্যে", "টাকা ছাড়া", "ফ্রি ট্রায়াল", "১ দিন", "এক দিন", "test", "টেস্ট"]
    if any(w in text for w in trial_words):
        ai = ask_ai(raw + " - Free Trial আছে কিনা বুঝিয়ে বলুন")
        base = random.choice(TRIAL_VARIANTS)
        if ai:
            bot.send_message(m.chat.id, ai + "\n\n" + base + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, base + FOOTER, reply_markup=main_menu())
        return

    # --- Admin ---
    admin_words = ["admin", "অ্যাডমিন", "এডমিন", "মালিক", "ওনার", "owner", "যোগাযোগ", "কন্টাক্ট", "contact"]
    if any(w in text for w in admin_words):
        bot.send_message(m.chat.id, random.choice(ADMIN_VARIANTS) + FOOTER, reply_markup=main_menu())
        return

    # --- যেকোনো ঘুরিয়ে পেঁচিয়ে প্রশ্ন - AI বুঝে উত্তর দিবে ---
    ai_reply = ask_ai(raw)
    if ai_reply:
        bot.send_message(m.chat.id, ai_reply + FOOTER + "\n\nআরো জানতে নিচ থেকে বেছে নিন 👇", reply_markup=main_menu())
    else:
        bot.send_message(m.chat.id, "আপনার কথাটি বুঝতে পেরেছি। বিষয়টি আরেকটু খুলে বললে আমি আরো ভালোভাবে সাহায্য করতে পারবো।\nঅথবা সরাসরি অ্যাডমিনকে জিজ্ঞেস করতে পারেন 👉 @jubayed_j1", reply_markup=main_menu())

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
