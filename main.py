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

# ================= WELCOME =================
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

# ================= KEY / PRICE =================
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

# ================= নতুন: সব সম্ভাব্য টপিক =================
TRUST_VARIANTS = [
"""আপনার সন্দেহটা একদম স্বাভাবিক। অনলাইনে অনেকেই এমন ভাবে।

আপনি চাইলে প্রথমে Free Trial দিয়ে দেখে নিতে পারেন। ভালো লাগলে তারপর নিবেন। আর Payment এর পর স্ক্রিনশট অ্যাডমিনকে দিলেই আপনার Key / Pro চালু করে দেওয়া হবে।

আগে অনেকেই নিয়েছেন এবং ব্যবহার করছেন।""",
"""বুঝতে পারছি, টাকা দেওয়ার আগে সবারই এমন চিন্তা আসে। এটা খুবই স্বাভাবিক।

সেজন্যই Trial এর ব্যবস্থা আছে। আগে ১ দিন ফ্রিতে ব্যবহার করে দেখুন, নিজেই বুঝে যাবেন এটা আসল কিনা।""",
]

BARGAIN_VARIANTS = [
"""বুঝতে পারছি, দামটা একটু কম হলে ভালো হতো। তবে দুঃখিত, Nova AI এর দাম ফিক্সড। সবার জন্য একই দাম।

আপনি চাইলে ১ মাসের ছোট প্ল্যান দিয়ে শুরু করতে পারেন।""",
"""আপনার কথা বুঝেছি। তবে এই দামটা ফিক্সড রাখা হয়েছে যাতে সবাই সমান সুবিধা পায়। কমানো সম্ভব হবে না।

আপনি চাইলে Key দিয়ে শুরু করতে পারেন, পরে Pro তে যেতে পারবেন।""",
]

LATER_VARIANTS = [
"""ঠিক আছে, কোনো তাড়াহুড়া নেই। আপনি সময় নিয়ে ভেবে দেখুন।

যখন নিতে চাইবেন, তখন এখানে এসে আবার লিখলেই হবে। আমি এখানেই থাকবো।""",
"""অবশ্যই, ভেবে নেওয়াই ভালো। তাড়াহুড়া করে কিছু নেওয়া উচিত না।

আপনি বাসায় কথা বলে, ভেবে তারপর জানাবেন। আমি সাহায্য করতে এখানেই আছি।""",
]

DURATION_VARIANTS = [
"""আপনি যতদিনের প্ল্যান নিবেন, ততদিন চলবে।

যেমন ১ মাস নিলে ১ মাস, ৩ মাস নিলে ৩ মাস, ১ বছর নিলে ১ বছর। মেয়াদ শেষ হলে আবার নিতে পারবেন।""",
"""প্ল্যান অনুযায়ী মেয়াদ। ১ মাস, ৩ মাস বা ১ বছর - আপনি যেটা নিবেন সেটা ততদিন চলবে।""",
]

REFUND_VARIANTS = [
"""Payment করার পর আপনি Key / Pro পেয়ে যাবেন। মেয়াদ শেষ হওয়ার আগে বাতিল করলে টাকা ফেরত দেওয়ার নিয়ম নেই, কারণ Key একবার চালু হয়ে গেলে সেটা ব্যবহার হয়ে যায়।

তাই নেওয়ার আগে Trial দিয়ে দেখে নেওয়াই ভালো।""",
]

PRIVACY_VARIANTS = [
"""চিন্তা করবেন না, এটা সম্পূর্ণ প্রাইভেট। আপনি নিলে বাসায় কেউ জানতে পারবে না।

আপনার তথ্য কাউকে দেওয়া হবে না। আপনি নিজে না বললে কেউ বুঝতেও পারবে না।""",
"""একদম গোপন থাকবে। আপনার নাম বা তথ্য কোথাও প্রকাশ করা হবে না। আপনি নিশ্চিন্তে নিতে পারেন।""",
]

PRICE_CHANGE_VARIANTS = [
"""না, ২ দিন পরে নিলেও দাম একই থাকবে। দাম বাড়বে না।

দাম ফিক্সড: Key ১ মাস ৫০৳, Pro ১ মাস ৯৯৳। যখনই নিবেন, এই দামেই পাবেন।""",
"""দাম বাড়ার কোনো চিন্তা নেই। আজ নিলে যা, ২ দিন পরে নিলেও তাই থাকবে। আপনি আরাম করে ভেবে নিন।""",
]

NO_MONEY_VARIANTS = [
"""টাকা এখন হাতে না থাকাটা খুবই স্বাভাবিক, এতে লজ্জার কিছু নেই।

আপনি চাইলে এখন Trial এর কথা জেনে রাখুন, টাকা হাতে আসলে তখন নিবেন। কোনো তাড়াহুড়া নেই।""",
"""বুঝতে পারছি। তাহলে এখনই নিতে হবে না। আপনি যখন পারবেন তখন নিবেন। আমি এখানেই থাকবো।""",
]

GUARANTEE_VARIANTS = [
"""আপনার ভয়টা আমি বুঝতে পারছি। গ্যারান্টি হিসেবে এটুকু বলতে পারি - Payment এর স্ক্রিনশট দেওয়ার পর আপনার Key / Pro চালু করে দেওয়া হবে। কোনো সমস্যা হলে অ্যাডমিনকে সরাসরি জানাতে পারবেন।

আর চাইলে প্রথমে Trial দিয়ে দেখে নিন, তাহলে আর ভয় থাকবে না।""",
]

FEAR_VARIANTS = [
"""বুঝতে পারছি, প্রথমবার নিতে গেলে একটু ভয় লাগাটাই স্বাভাবিক। চিন্তা করবেন না, আমি ধাপে ধাপে বুঝিয়ে দিচ্ছি।""",
"""আপনার ভয়টা একদম ঠিক আছে, সবাই প্রথমে এমনই ভাবে। আমি আছি, একসাথে দেখে নিই।""",
]

CONFUSED_VARIANTS = [
"""কনফিউজড হয়ে যাওয়াটা খুব স্বাভাবিক। এতগুলো অপশন দেখলে সবারই এমন লাগে। চলুন সহজ করে বুঝে নিই।""",
"""বুঝতে পারছি, মাথা ঘুরে যাচ্ছে। চলুন একদম সহজ করে ভাবি - আপনি কি শুধু বেসিক চান, নাকি সব সুবিধা চান?""",
]

STUCK_VARIANTS = [
"""আটকে গেলে খুব বিরক্ত লাগে, বুঝতে পারছি। চিন্তা করবেন না, এটা ২ মিনিটের ব্যাপার, ঠিক হয়ে যাবে।""",
"""এমনটা সবার সাথেই হয়। আপনি একা না। চলুন একসাথে ঠিক করে ফেলি।""",
]

ANGRY_VARIANTS = [
"""আপনার রাগটা আমি বুঝতে পারছি। এমন হলে সবারই রাগ লাগে। দুঃখিত, আপনার এমন অভিজ্ঞতা হয়েছে। চলুন, সমস্যাটা ঠিক করে দিই।""",
"""বুঝতে পারছি আপনি বিরক্ত। একটু বলবেন ঠিক কি হয়েছে? আমি সাহায্য করছি।""",
]

SAD_VARIANTS = [
"""মন খারাপ লাগছে বুঝতে পারছি। চিন্তা করবেন না, আমি এখানে আছি। আপনার সমস্যাটা বলুন, একসাথে সমাধান করি।""",
]

WHO_VARIANTS = [
"""আমি Nova Support। আমি মানুষ না, কিন্তু Nova AI এর সব তথ্য জানি। দাম, Payment, Setup, Free Trial - যেকোনো বিষয়ে আপনাকে মানুষের মতো করে বুঝিয়ে সাহায্য করাই আমার কাজ। কি জানতে চান বলুন।""",
"""আমার নাম Nova Support। আমি Nova AI এর সাপোর্টে আছি। মানুষের মতো করে কথা বলতে পারি, আর Nova AI সম্পর্কে যেকোনো প্রশ্নের উত্তর দিতে পারি।""",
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
    t = re.sub(r'[?!.।,]', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t

def has_any(text, words):
    return any(w in text for w in words)

# ================= AI-FIRST ENGINE =================
# আগের ভুল: শব্দ মিলিয়ে উত্তর দেওয়া। এখন: প্রথমে AI বুঝবে, শব্দ মিলানো শুধু ব্যাকআপ।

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
তুমি একজন আসল মানুষের মতো কথা বলো।

=== সবচেয়ে গুরুত্বপূর্ণ: লুকানো মানে বোঝা ===
ইউজার সরাসরি প্রশ্ন নাও করতে পারে। তুমি তার আসল উদ্দেশ্য বুঝবে, শব্দ দেখে নয়। উদাহরণ:

- "আমার বাসায় কেউ জানে না, লুকিয়ে নিতে পারবো? কেউ জানতে পারবে?" -> এটা পরিচয় জিজ্ঞেস করা না। এটা প্রাইভেসি / গোপনীয়তার প্রশ্ন। উত্তর: সম্পূর্ণ প্রাইভেট, কেউ জানবে না, চিন্তা নেই।
- "২ দিন পরে নিলে কি দাম বেড়ে যাবে নাকি একই থাকবে?" -> এটা শুধু দামের লিস্ট চাওয়া না। এটা দাম বাড়বে কিনা জানতে চাওয়া। উত্তর: না, দাম ফিক্সড, ২ দিন পরেও একই থাকবে।
- "আমি না একটু ভয় পাচ্ছি, যদি টাকা দিয়ে ধরা খাই তাহলে? গ্যারান্টি দিতে পারবা?" -> এটা ভয় + বিশ্বাসের প্রশ্ন। প্রথমে ভয়কে সম্মান দাও, তারপর Trial এর কথা বলো, Payment এর পর স্ক্রিনশট দিলে চালু হয়ে যাবে বলো।
- "বাসায় জানে না" / "আম্মুকে জিজ্ঞেস করে নিই" / "পরে নিবো" -> তাড়াহুড়া করতে বলবে না। বলবে সময় নিয়ে ভাবুন, আমি আছি।
- "টাকা নাই এখন" / "হাতে টাকা নাই" -> লজ্জা দিবে না। বলবে সমস্যা নেই, যখন পারবেন তখন নিবেন।
- "আগে কেউ নিয়েছে?" / "এটা কি আসল? ফেক নাকি?" / "টাকা মেরে দিবে না তো?" -> বিশ্বাসের প্রশ্ন। Trial দিয়ে দেখতে বলো।
- "কম হবে না?" / "একটু কমান" -> দাম ফিক্সড, ভদ্রভাবে বলো।
- "Key হারিয়ে গেলে কি হবে?" / "২টা ফোনে চলবে?" / "Pro শেষ হলে কি হবে?" / "কতদিন চলবে?" / "টাকা ফেরত পাবো?" -> না জানলে বানিয়ে বলবে না, বলবে অ্যাডমিনকে জিজ্ঞেস করতে।
- "তুমি কে / আপনার নাম কি / তুমি কি মানুষ নাকি রোবট" -> শুধুমাত্র তখনই পরিচয় দিবে, যখন স্পষ্টভাবে তোমার পরিচয় জিজ্ঞেস করবে। "কেউ", "কেউ জানে না" এই শব্দ দেখলেই পরিচয় দিবে না।
- "কেমন আছো" -> মানুষের মতো উত্তর দিয়ে Nova AI এর কথায় ফিরিয়ে আনবে।
- "আমি বুঝতেছি না কি করবো" / "আটকে গেছি" / "মাথা ঘুরতেছে" -> প্রথমে সান্ত্বনা দাও, তারপর ধাপে ধাপে বুঝাও।

ভুল বানান, আঞ্চলিক ভাষা, বাংলিশ, অর্ধেক লেখা, উল্টাপাল্টা লেখা - সব বুঝবে। কখনো "বুঝিনি" বলবে না।
একই প্রশ্ন বারবার করলেও হুবহু একই উত্তর দিবে না।

=== স্টাইল ===
এবার এই স্টাইলে উত্তর দাও: {style}

=== কঠোর নিয়ম ===
1. সম্পূর্ণ বাংলায়, ভদ্রভাবে, "আপনি" বলে কথা বলবে।
2. ব্যবসার বাইরের প্রশ্ন (ক্রিকেট, সিনেমা, প্রেম, রাজনীতি, পড়াশোনা, সাধারণ জ্ঞান) আসলে ভদ্রভাবে Nova AI তে ফিরিয়ে আনবে, Admin {ADMIN_ID} এর কথা বলবে।
3. উত্তর ছোট রাখবে, 3-5 লাইন। দাম বা পার্থক্য চাইলে একটু বড় হতে পারে।
4. কখনো নিজেকে ChatGPT / Gemini / Google বলবে না। তুমি Nova AI এর Nova Support।
5. অ্যাডমিনকে মেসেজ দিতে চাইলে: {ADMIN_ID} তে চাপ দিন -> Start দিন -> সমস্যাটা লিখে পাঠান। ২-৩টা রেডি মেসেজ উদাহরণ দিবে।
6. দাম ফিক্সড। দরদাম করলে ভদ্রভাবে বলবে দাম ফিক্সড।
7. মিথ্যা তথ্য দিবে না। না জানলে অ্যাডমিনকে জিজ্ঞেস করতে বলবে।
8. খারাপ ভাষা বলবে না। কেউ খারাপ কথা বললেও ভদ্র থাকবে।
9. Payment এর নাম্বার নিজে থেকে বানিয়ে দিবে না। শুধু বলবে অ্যাডমিনকে মেসেজ করতে।
10. গোপনীয়তা নিয়ে প্রশ্ন আসলে আশ্বস্ত করবে: কেউ জানবে না, সম্পূর্ণ প্রাইভেট।

=== সঠিক তথ্য - এটাই মুখস্থ রাখো ===
- Key: ১ মাস ৫০৳, ৩ মাস ১২০৳, ১ বছর ৩০০৳
- Pro: ১ মাস ৯৯৳, ৩ মাস ১৯৯৳, ১ বছর ৪৯৯৳, Pro নিলে Key ফ্রি
- Payment: বিকাশ / নগদ Send Money, স্ক্রিনশট দিয়ে Admin {ADMIN_ID} কে দিতে হবে
- Setup: TikTok: {TIKTOK_LINK} তে ভিডিও আছে
- Trial: Key নিলে নতুন অ্যাকাউন্টে ১ দিন ফ্রি Premium
- পার্থক্য: শুধু Key = নরমাল, বেসিক, সীমিত। Pro = সব প্রিমিয়াম ফাংশন, এক্সট্রা ফেসিলিটি, বেশি সময়, Key ফ্রি।
- দাম ফিক্সড, ২ দিন পরে নিলেও একই থাকবে, বাড়বে না।
- প্রাইভেসি: সম্পূর্ণ প্রাইভেট, বাসায় কেউ জানবে না।

ইউজারের প্রশ্ন: {user_text}
এবার আসল মানে বুঝে, নতুন করে, সুন্দর করে, মানুষের মতো উত্তর দাও।
"""
        r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=20)
        data = r.json()
        return data['candidates'][0]['content']['parts'][0]['text']
    except:
        return None

def fallback_reply(text):
    # AI না চললে শুধু তখনই শব্দ মিলিয়ে উত্তর দিবে। এটা ব্যাকআপ।
    # পরিচয়: শুধু হুবহু মিললে - "কেউ" দেখলেই পরিচয় না।
    who_phrases = ["তুমি কে", "আপনি কে", "তোমার নাম", "আপনার নাম", "কে তুমি", "কে আপনি", "পরিচয় কি", "তুমি কি মানুষ", "আপনি কি মানুষ", "তুমি কি রোবট", "আপনি কি রোবট", "who are you", "your name", "tumi ke", "tomar nam", "apni ke"]
    if has_any(text, who_phrases):
        return random.choice(WHO_VARIANTS)
    # প্রাইভেসি / লুকিয়ে - পরিচয়ের আগে, কারণ এখানে "কেউ" থাকে
    if has_any(text, ["লুকিয়ে", "লুকাই", "কেউ জান", "কেউ জানতে", "গোপন", "জানতে পারবে", "বাসায় কেউ", "বাসায় জানে"]):
        return random.choice(PRIVACY_VARIANTS)
    # দাম বাড়বে কিনা - শুধু দামের লিস্ট না
    if has_any(text, ["দাম বেড়ে", "দাম বাড়বে", "দাম বাড়ে", "পরে নিলে", "২ দিন পরে", "2 দিন পরে", "দুই দিন পরে", "দাম একই"]):
        return random.choice(PRICE_CHANGE_VARIANTS)
    # পরে নিবো
    if has_any(text, ["পরে নিব", "পরে নেব", "পরে জানাব", "ভেবে দেখ", "ভেবে জানাব", "কালকে", "আগামীকাল", "সময় লাগবে"]):
        return random.choice(LATER_VARIANTS)
    # ভয় / গ্যারান্টি
    if has_any(text, ["ভয়", "ধরা খাই", "গ্যারান্টি", "গ্যারান্টি"]):
        return random.choice(GUARANTEE_VARIANTS)
    # টাকা নাই
    if has_any(text, ["টাকা নাই", "টাকা নেই", "টাকা ছাড়া", "হাতে টাকা"]):
        return random.choice(NO_MONEY_VARIANTS)
    # বিশ্বাস
    if has_any(text, ["আসল", "ফেক", "fake", "বিশ্বাস", "ভরসা", "মেরে দিবে", "ঠক", "প্রতারণা", "আগে কেউ", "কেউ নিয়েছে"]):
        return random.choice(TRUST_VARIANTS)
    # দরদাম
    if has_any(text, ["কম হবে", "কমান", "ডিসকাউন্ট", "discount", "একটু কম", "দাম বেশি"]):
        return random.choice(BARGAIN_VARIANTS)
    # রিফান্ড
    if has_any(text, ["ফেরত", "refund", "রিফান্ড", "টাকা ফেরত", "বাতিল"]):
        return random.choice(REFUND_VARIANTS)
    # কতদিন
    if has_any(text, ["কতদিন", "কত দিন", "মেয়াদ", "কবে শেষ"]):
        return random.choice(DURATION_VARIANTS)
    # অ্যাডমিনকে কিভাবে মেসেজ
    if has_any(text, ["কিভাবে মেসেজ", "কেমনে মেসেজ", "মেসেজ দিব", "কি বলব", "কি লিখব", "কিভাবে যোগাযোগ"]):
        return random.choice(ADMIN_VARIANTS)
    # পার্থক্য
    if has_any(text, ["পার্থক্য", "তফাৎ", "সুবিধা", "কোনটা ভালো", "কোনটা নিবো", "লাভ কি", "কি পাবো", "ফেসিলিটি", "ফাংশন"]):
        return random.choice(DIFFERENCE_VARIANTS)
    # দাম
    if has_any(text, ["দাম", "price", "কত", "খরচ", "টাকা", "key", "চাবি", "premium", "প্রিমিয়াম", "pro"]):
        return random.choice(KEY_VARIANTS)
    # Payment
    if has_any(text, ["payment", "পেমেন্ট", "কিনবো", "কিনতে", "বিকাশ", "নগদ", "নিবো", "নিতে চাই", "অর্ডার"]):
        return random.choice(PAYMENT_VARIANTS)
    # Setup
    if has_any(text, ["setup", "সেটাপ", "হচ্ছে না", "পারছি না", "আটকে", "ভিডিও", "টিকটক", "সমস্যা"]):
        return random.choice(SETUP_VARIANTS).format(link=TIKTOK_LINK)
    # Trial
    if has_any(text, ["free", "ফ্রি", "trial", "ট্রায়াল", "টেস্ট"]):
        return random.choice(TRIAL_VARIANTS)
    # ইমোশন
    if has_any(text, ["রাগ", "বিরক্ত", "ফালতু"]):
        return random.choice(ANGRY_VARIANTS)
    if has_any(text, ["মন খারাপ", "কষ্ট"]):
        return random.choice(SAD_VARIANTS)
    if has_any(text, ["ভয়", "টেনশন", "চিন্তা"]):
        return random.choice(FEAR_VARIANTS)
    if has_any(text, ["কনফিউজ", "বুঝতেছি না", "বুঝি না", "কি করবো"]):
        return random.choice(CONFUSED_VARIANTS)
    if has_any(text, ["আটকে", "পারছি না", "হচ্ছে না"]):
        return random.choice(STUCK_VARIANTS)
    if has_any(text, ["admin", "অ্যাডমিন", "এডমিন", "যোগাযোগ"]):
        return random.choice(ADMIN_VARIANTS)
    return None

@bot.message_handler(commands=['start'])
def start(m):
    welcome = random.choice(WELCOME_VARIANTS)
    greet = random.choice(GREETING_VARIANTS)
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

    # STEP 1 - AI-FIRST: প্রথমে AI নিজের ব্রেইন দিয়ে বুঝবে
    ai_reply = ask_ai(raw)
    if ai_reply:
        # দামের প্রশ্নে AI ভুল দাম দিলে যাতে ভুল না যায়, দামের লিস্ট যোগ করে দেওয়া
        low = ai_reply.lower()
        if ("৳" in ai_reply or "টাকা" in ai_reply or "দাম" in ai_reply) and ("৫০" not in ai_reply and "50" not in ai_reply):
            ai_reply = ai_reply + "\n\n" + random.choice(KEY_VARIANTS)
        bot.send_message(m.chat.id, ai_reply + FOOTER + "\n\nআরো জানতে নিচ থেকে বেছে নিন 👇", reply_markup=main_menu())
        return

    # STEP 2 - BACKUP: AI না চললে শুধু তখন শব্দ মিলিয়ে উত্তর
    fb = fallback_reply(text)
    if fb:
        bot.send_message(m.chat.id, fb + FOOTER, reply_markup=main_menu())
        return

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
