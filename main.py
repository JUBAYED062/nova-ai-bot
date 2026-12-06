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

# ================= নতুন: বিশ্বাস, দরদাম, পরে নিবো, কতদিন, রিফান্ড =================
TRUST_VARIANTS = [
"""আপনার সন্দেহটা একদম স্বাভাবিক। অনলাইনে অনেকেই এমন ভাবে।

আপনি চাইলে প্রথমে Free Trial দিয়ে দেখে নিতে পারেন। ভালো লাগলে তারপর নিবেন। আর Payment এর পর স্ক্রিনশট অ্যাডমিনকে দিলেই আপনার Key / Pro চালু করে দেওয়া হবে।

আগে অনেকেই নিয়েছেন এবং ব্যবহার করছেন।""",
"""বুঝতে পারছি, টাকা দেওয়ার আগে সবারই এমন চিন্তা আসে। এটা খুবই স্বাভাবিক।

সেজন্যই Trial এর ব্যবস্থা আছে। আগে ১ দিন ফ্রিতে ব্যবহার করে দেখুন, নিজেই বুঝে যাবেন এটা আসল কিনা।""",
"""আপনার চিন্তাটা আমি বুঝতে পারছি। কেউই না বুঝে টাকা দিতে চায় না।

সবচেয়ে ভালো হবে, প্রথমে Trial নিন। নিজে ব্যবহার করে দেখলেই সব সন্দেহ দূর হয়ে যাবে।"""
]

BARGAIN_VARIANTS = [
"""বুঝতে পারছি, দামটা একটু কম হলে ভালো হতো। তবে দুঃখিত, Nova AI এর দাম ফিক্সড। সবার জন্য একই দাম।

আপনি চাইলে ১ মাসের ছোট প্ল্যান দিয়ে শুরু করতে পারেন।""",
"""আপনার কথা বুঝেছি। তবে এই দামটা ফিক্সড রাখা হয়েছে যাতে সবাই সমান সুবিধা পায়। কমানো সম্ভব হবে না।

আপনি চাইলে Key দিয়ে শুরু করতে পারেন, পরে Pro তে যেতে পারবেন।""",
"""দাম কমানোর অনুরোধটা বুঝতে পারছি। কিন্তু দামটা সবার জন্য ফিক্সড।

একটা বুদ্ধি দিই - ৩ মাসের প্ল্যান নিলে মাস প্রতি খরচ অনেক কম পড়ে।"""
]

LATER_VARIANTS = [
"""ঠিক আছে, কোনো তাড়াহুড়া নেই। আপনি সময় নিয়ে ভেবে দেখুন।

যখন নিতে চাইবেন, তখন এখানে এসে আবার লিখলেই হবে। আমি এখানেই থাকবো।""",
"""অবশ্যই, ভেবে নেওয়াই ভালো। তাড়াহুড়া করে কিছু নেওয়া উচিত না।

আপনি বাসায় কথা বলে, ভেবে তারপর জানাবেন। আমি সাহায্য করতে এখানেই আছি।""",
"""কোনো সমস্যা নেই। আপনি আরাম করে ভাবুন।

পরে যখন মনস্থির করবেন, তখন শুধু লিখবেন - আমি নিতে চাই।"""
]

DURATION_VARIANTS = [
"""আপনি যতদিনের প্ল্যান নিবেন, ততদিন চলবে।

যেমন ১ মাস নিলে ১ মাস, ৩ মাস নিলে ৩ মাস, ১ বছর নিলে ১ বছর। মেয়াদ শেষ হলে আবার নিতে পারবেন।""",
"""প্ল্যান অনুযায়ী মেয়াদ। ১ মাস, ৩ মাস বা ১ বছর - আপনি যেটা নিবেন সেটা ততদিন চলবে।""",
"""মেয়াদটা আপনি নিজেই বেছে নিতে পারবেন। ১ মাস থেকে ১ বছর পর্যন্ত প্ল্যান আছে।"""
]

REFUND_VARIANTS = [
"""Payment করার পর আপনি Key / Pro পেয়ে যাবেন। মেয়াদ শেষ হওয়ার আগে বাতিল করলে টাকা ফেরত দেওয়ার নিয়ম নেই, কারণ Key একবার চালু হয়ে গেলে সেটা ব্যবহার হয়ে যায়।

তাই নেওয়ার আগে Trial দিয়ে দেখে নেওয়াই ভালো।""",
"""এই বিষয়ে একটু পরিষ্কার করে বলি - Key চালু হয়ে যাওয়ার পর সেটা ফেরত নেওয়া যায় না। তাই আগে Trial দেখে নিন, নিশ্চিত হয়ে তারপর নিন।

কোনো সমস্যা হলে অ্যাডমিনকে জানাবেন।"""
]

FEAR_VARIANTS = [
"""বুঝতে পারছি, প্রথমবার নিতে গেলে একটু ভয় লাগাটাই স্বাভাবিক। চিন্তা করবেন না, আমি ধাপে ধাপে বুঝিয়ে দিচ্ছি।""",
"""আপনার ভয়টা একদম ঠিক আছে, সবাই প্রথমে এমনই ভাবে। আমি আছি, একসাথে দেখে নিই।""",
"""ভয় পাওয়ার কিছু নেই। আপনি একা না, অনেকেই প্রথমে এমন ভেবেছেন, পরে দেখেছেন বিষয়টা অনেক সহজ।"""
]

CONFUSED_VARIANTS = [
"""কনফিউজড হয়ে যাওয়াটা খুব স্বাভাবিক। এতগুলো অপশন দেখলে সবারই এমন লাগে। চলুন সহজ করে বুঝে নিই।""",
"""আরে, এতে কনফিউজড হওয়ার কিছু নেই। আমি আপনার জায়গায় থাকলে ঠিক এভাবেই ভাবতাম। একটু খুলে বলছি।""",
"""বুঝতে পারছি, মাথা ঘুরে যাচ্ছে। চলুন একদম সহজ করে ভাবি - আপনি কি শুধু বেসিক চান, নাকি সব সুবিধা চান?"""
]

STUCK_VARIANTS = [
"""আটকে গেলে খুব বিরক্ত লাগে, বুঝতে পারছি। চিন্তা করবেন না, এটা ২ মিনিটের ব্যাপার, ঠিক হয়ে যাবে।""",
"""এমনটা সবার সাথেই হয়। আপনি একা না। চলুন একসাথে ঠিক করে ফেলি।""",
"""আটকে গেছেন শুনে খারাপ লাগলো। আপনি ঠিক কোন জায়গায় আটকে গেছেন একটু বলবেন? আমি ধাপে ধাপে বলে দিচ্ছি।"""
]

ANGRY_VARIANTS = [
"""আপনার রাগটা আমি বুঝতে পারছি। এমন হলে সবারই রাগ লাগে। দুঃখিত, আপনার এমন অভিজ্ঞতা হয়েছে। চলুন, সমস্যাটা ঠিক করে দিই।""",
"""বুঝতে পারছি আপনি বিরক্ত। আপনার জায়গায় থাকলে আমিও এমনই ভাবতাম। একটু বলবেন ঠিক কি হয়েছে? আমি সাহায্য করছি।""",
"""দুঃখিত, আপনাকে এমন ঝামেলায় পড়তে হয়েছে। আপনার কথাটা মন দিয়ে শুনছি, বলুন কি হয়েছে।"""
]

SAD_VARIANTS = [
"""মন খারাপ লাগছে বুঝতে পারছি। চিন্তা করবেন না, আমি এখানে আছি। আপনার সমস্যাটা বলুন, একসাথে সমাধান করি।""",
"""আপনার মন খারাপটা আমি বুঝতে পারছি। এমন সময়ে কারো সাথে কথা বললে ভালো লাগে। বলুন, কি হয়েছে?""",
]

WHO_VARIANTS = [
"""আমি Nova Support। আমি মানুষ না, কিন্তু Nova AI এর সব তথ্য জানি। দাম, Payment, Setup, Free Trial - যেকোনো বিষয়ে আপনাকে মানুষের মতো করে বুঝিয়ে সাহায্য করাই আমার কাজ। কি জানতে চান বলুন।""",
"""আমার নাম Nova Support। আমি Nova AI এর সাপোর্টে আছি। মানুষের মতো করে কথা বলতে পারি, আর Nova AI সম্পর্কে যেকোনো প্রশ্নের উত্তর দিতে পারি। আপনার কি জানতে ইচ্ছা করছে?""",
"""আমি Nova AI এর Nova Support। আমি কোনো মানুষ নই, তবে আপনাকে মানুষের মতো করে সাহায্য করার জন্য তৈরি। Premium, Key, Payment - যেকোনো বিষয়ে জিজ্ঞেস করতে পারেন।"""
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

# ================= EMOTION + INTENT ENGINE =================
def get_emotion_reply(text):
    # রাগ
    if has_any(text, ["রাগ", "বিরক্ত", "ফালতু", "বাজে", "ধুর", "বাল", "চিট", "প্রতারনা", "প্রতারণা", "ঠক", "বাটপার"]):
        return random.choice(ANGRY_VARIANTS)
    # মন খারাপ
    if has_any(text, ["মন খারাপ", "খারাপ লাগ", "কষ্ট", "কান্না", "হতাশ", "ভালো লাগছে না"]):
        return random.choice(SAD_VARIANTS)
    # ভয়
    if has_any(text, ["ভয়", "ভয় লাগ", "ভয় পাচ্ছি", "টেনশন", "চিন্তা", "সাহস", "ডর"]):
        return random.choice(FEAR_VARIANTS)
    # কনফিউজড
    if has_any(text, ["কনফিউজ", "কনফিউস", "বুঝতেছি না", "বুঝতে পারছি না", "বুঝি না", "বুঝছি না", "মাথা ঘুর", "কি করবো", "কি করব", "বুঝলাম না"]):
        return random.choice(CONFUSED_VARIANTS)
    # আটকে গেছি
    if has_any(text, ["আটকে", "আটকায়", "আটকাই", "হচ্ছে না", "হচ্ছেনা", "পারছি না", "পারছিনা", "চলছে না", "ঢুকছে না", "খুলছে না"]):
        return random.choice(STUCK_VARIANTS)
    return None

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

=== মানুষের মতো বোঝা ===
- ইউজার সরাসরি প্রশ্ন নাও করতে পারে। "এটা নিবো তো কি কি ফেসিলিটি পাবো", "নিলে লাভ কি", "এডমিনকে মেসেজ দিয়ে কি বলবো", "আমি তো বুঝতেছি না কি করবো", "বাসায় কেউ জানে না", "পরে নিবো", "টাকা মেরে দিবে না তো", "এটা কি আসল", "আগে কেউ নিয়েছে", "কতদিন চলবে", "কম হবে না" - সবগুলার আসল মানে বুঝে উত্তর দিবে।
- ভুল বানান, আঞ্চলিক ভাষা, বাংলিশ, অর্ধেক লেখা - সব বুঝবে। কখনো "বুঝিনি" বলবে না।
- একই প্রশ্ন বারবার করলেও হুবহু একই উত্তর দিবে না। প্রতিবার নতুন ভাষায় বলবে।
- "তুমি কে / আপনি কে / তোমার নাম কি / তুমি কি মানুষ" জিজ্ঞেস করলে: তুমি Nova AI এর Nova Support, মানুষ না কিন্তু মানুষের মতো সাহায্য করো - এটা নিজের ভাষায় বলবে।
- কেউ "কেমন আছো" বললে মানুষের মতো উত্তর দিয়ে Nova AI এর কথায় ফিরিয়ে আনবে।
- কেউ মন খারাপ, রাগ, ভয়, কনফিউশন প্রকাশ করলে প্রথমে তার অনুভূতিকে সম্মান দিয়ে, শান্তভাবে বুঝিয়ে তারপর সমাধান দিবে।

=== স্টাইল ===
এবার এই স্টাইলে উত্তর দাও: {style}

=== কঠোর নিয়ম ===
1. সম্পূর্ণ বাংলায়, ভদ্রভাবে, "আপনি" বলে কথা বলবে। কখনো "ভাই" বলবে না।
2. ব্যবসার বাইরের প্রশ্ন (ক্রিকেট, সিনেমা, প্রেম, রাজনীতি, পড়াশোনা, সাধারণ জ্ঞান) আসলে ভদ্রভাবে Nova AI তে ফিরিয়ে আনবে, Admin {ADMIN_ID} এর কথা বলবে।
3. উত্তর ছোট রাখবে, 3-5 লাইন। দাম বা পার্থক্য চাইলে একটু বড় হতে পারে।
4. কখনো নিজেকে ChatGPT / Gemini / Google বলবে না। তুমি Nova AI এর Nova Support।
5. অ্যাডমিনকে মেসেজ দিতে চাইলে: {ADMIN_ID} তে চাপ দিন -> Start দিন -> সমস্যাটা লিখে পাঠান। ২-৩টা রেডি মেসেজ উদাহরণ দিবে।
6. দাম ফিক্সড। দরদাম করলে ভদ্রভাবে বলবে দাম ফিক্সড।
7. মিথ্যা তথ্য দিবে না। না জানলে অ্যাডমিনকে জিজ্ঞেস করতে বলবে।
8. খারাপ ভাষা বলবে না। কেউ খারাপ কথা বললেও ভদ্র থাকবে।
9. Payment এর নাম্বার নিজে থেকে বানিয়ে দিবে না।

=== সঠিক তথ্য ===
- Key: ১ মাস ৫০৳, ৩ মাস ১২০৳, ১ বছর ৩০০৳
- Pro: ১ মাস ৯৯৳, ৩ মাস ১৯৯৳, ১ বছর ৪৯৯৳, Pro নিলে Key ফ্রি
- Payment: বিকাশ / নগদ Send Money, স্ক্রিনশট দিয়ে Admin {ADMIN_ID} কে দিতে হবে
- Setup: TikTok: {TIKTOK_LINK} তে ভিডিও আছে
- Trial: Key নিলে নতুন অ্যাকাউন্টে ১ দিন ফ্রি Premium
- পার্থক্য: শুধু Key = নরমাল, বেসিক, সীমিত। Pro = সব প্রিমিয়াম ফাংশন, এক্সট্রা ফেসিলিটি, বেশি সময়, Key ফ্রি।

ইউজারের প্রশ্ন: {user_text}
এবার আসল মানে বুঝে, নতুন করে, সুন্দর করে, মানুষের মতো উত্তর দাও।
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
    emo = get_emotion_reply(text)
    emo_prefix = (emo + "\n\n") if emo else ""

    # --- 1. পরিচয়: তুমি আসলে কে / তুমি কি মানুষ / নাম কি - ভেঙে বুঝবে ---
    if (("কে" in text or "নাম" in text or "পরিচয়" in text or "মানুষ" in text or "রোবট" in text) and has_any(text, ["তুমি", "তোমার", "আপনি", "আপনার", "কে", "নাম", "পরিচয়", "মানুষ", "রোবট", "bot"])) or has_any(text, ["who are you", "your name", "tumi ke", "tomar nam", "apni ke"]):
        ai = ask_ai(raw + " - আপনি কে, নিজের পরিচয় মানুষের মতো সুন্দর করে দিন")
        base = random.choice(WHO_VARIANTS)
        if ai:
            bot.send_message(m.chat.id, emo_prefix + ai + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, emo_prefix + base + FOOTER, reply_markup=main_menu())
        return

    # --- 2. হাই / কেমন আছেন ---
    if has_any(text, ["কেমন আছ", "কেমন আছো", "কেমন আছেন", "কি কর", "কি করো", "কি করেন", "ভালো আছ", "হাই", "hello", "হ্যালো", "সালাম", "আসসালামু", "আদাব", "নমস্কার"]) and len(text) < 35:
        ai = ask_ai(raw + " - ভদ্রভাবে উত্তর দিয়ে Nova AI এর কথায় ফিরিয়ে আনুন")
        if ai:
            bot.send_message(m.chat.id, ai + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, "আসসালামু আলাইকুম! আমি ভালো আছি, ধন্যবাদ। আপনি কেমন আছেন? Nova AI সম্পর্কে কি জানতে চান বলুন।" + FOOTER, reply_markup=main_menu())
        return

    # --- 3. বিশ্বাস / ফেক কিনা / টাকা মেরে দিবে কিনা / আগে কেউ নিয়েছে ---
    if has_any(text, ["আসল", "ফেক", "fake", "নকল", "বিশ্বাস", "ভরসা", "মেরে দিবে", "মেরে দেবে", "ঠক", "প্রতারনা", "প্রতারণা", "চিট", "বাটপার", "আগে কেউ", "কেউ নিয়েছে", "কেউ নিছে", "সত্যি", "সত্যি তো", "রিয়েল", "real", "চুরি"]):
        ai = ask_ai(raw + " - এটা আসল কিনা, বিশ্বাস করা যায় কিনা বুঝিয়ে বলুন")
        base = random.choice(TRUST_VARIANTS)
        if ai:
            bot.send_message(m.chat.id, emo_prefix + ai + "\n\n" + base + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, emo_prefix + base + FOOTER, reply_markup=main_menu())
        return

    # --- 4. দরদাম / কম হবে না ---
    if has_any(text, ["কম হবে", "কম হবে না", "কম করেন", "কম রাখ", "কমান", "ডিসকাউন্ট", "discount", "কম দাম", "একটু কম", "৫০ টাকা", "কম নেন", "দাম বেশি", "বেশি হয়ে", "কমাই", "ছাড়"]):
        ai = ask_ai(raw + " - দাম ফিক্সড, ভদ্রভাবে দরদাম হবে না বুঝিয়ে বলুন")
        base = random.choice(BARGAIN_VARIANTS)
        if ai:
            bot.send_message(m.chat.id, emo_prefix + ai + "\n\n" + base + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, emo_prefix + base + FOOTER, reply_markup=main_menu())
        return

    # --- 5. পরে নিবো / ভেবে দেখি / বাসায় জানে না / বাসায় জিজ্ঞেস করি ---
    if has_any(text, ["পরে নিব", "পরে নেব", "পরে জানাব", "ভেবে দেখ", "ভেবে জানাব", "বাসায়", "বাসার", "আম্মু", "আব্বু", "বাবা", "মা কে", "পরে কথা", "এখন না", "কালকে", "কাল নিব", "আগামীকাল", "সময় লাগবে", "সময় নিয়ে"]):
        ai = ask_ai(raw + " - পরে নিবে / ভেবে দেখবে, তাড়াহুড়া না করে বুঝিয়ে বলুন")
        base = random.choice(LATER_VARIANTS)
        if ai:
            bot.send_message(m.chat.id, emo_prefix + ai + "\n\n" + base + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, emo_prefix + base + FOOTER, reply_markup=main_menu())
        return

    # --- 6. কতদিন চলবে / কবে শেষ / মেয়াদ ---
    if has_any(text, ["কতদিন", "কত দিন", "কবে শেষ", "মেয়াদ", "কতদিন চলবে", "কত দিন চলবে", "কতক্ষণ", "কতক্ষন", "কত মাস", "শেষ হয়ে", "শেষ হলে"]):
        ai = ask_ai(raw + " - কতদিন চলবে বুঝিয়ে বলুন")
        base = random.choice(DURATION_VARIANTS)
        if ai:
            bot.send_message(m.chat.id, emo_prefix + ai + "\n\n" + base + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, emo_prefix + base + FOOTER, reply_markup=main_menu())
        return

    # --- 7. রিফান্ড / টাকা ফেরত ---
    if has_any(text, ["ফেরত", "ফেরৎ", "refund", "রিফান্ড", "টাকা ফেরত", "বাতিল", "ক্যানসেল", "cancel", "ফেরত পাব"]):
        ai = ask_ai(raw + " - রিফান্ড নিয়ে বুঝিয়ে বলুন")
        base = random.choice(REFUND_VARIANTS)
        if ai:
            bot.send_message(m.chat.id, emo_prefix + ai + "\n\n" + base + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, emo_prefix + base + FOOTER, reply_markup=main_menu())
        return

    # --- 8. অ্যাডমিনকে কিভাবে মেসেজ দিব ---
    if has_any(text, ["কিভাবে মেসেজ", "কেমনে মেসেজ", "মেসেজ দিব", "মেসেজ দিবো", "মেসেজ করব", "কি বলব", "কি বলবো", "কি লিখব", "কি লিখবো", "কিভাবে যোগাযোগ", "কেমনে যোগাযোগ", "কথা বলব", "তার সাথে", "এডমিনকে কিভাবে", "অ্যাডমিনকে কিভাবে", "যোগাযোগ করব", "মেসেজ দিতে"]):
        ai = ask_ai(raw + " - অ্যাডমিনকে কিভাবে মেসেজ দিবো ধাপে ধাপে বুঝিয়ে বলুন")
        base = random.choice(ADMIN_VARIANTS)
        if ai:
            bot.send_message(m.chat.id, emo_prefix + ai + "\n\n" + base + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, emo_prefix + base + FOOTER, reply_markup=main_menu())
        return

    # --- 9. পার্থক্য / সুবিধা / লাভ কি / কোনটা নিবো ---
    if has_any(text, ["পার্থক্য", "তফাৎ", "তফাত", "difference", "শুধু চাবি", "চাবি নিলে কি", "প্রিমিয়াম নিলে কি", "কি কি সুবিধা", "কি সুবিধা", "সুবিধা কি", "কোনটা ভালো", "কোনটা নিবো", "কোনটা নেবো", "কোনটা নিব", "চাবি ভালো নাকি", "প্রিমিয়াম ভালো", "extra", "এক্সট্রা", "ফেসিলিটি", "facility", "ফাংশন", "function", "বেশি সুবিধা", "কি কি পাবো", "কি পাবো", "লাভ কি", "নিলে কি হবে", "নিবো তো", "নিলে লাভ", "কেমন হবে", "ভালো হবে", "নিলে ভালো", "কি হবে", "কি লাভ"]):
        ai = ask_ai(raw + " - চাবি আর প্রিমিয়ামের পার্থক্য / কি কি সুবিধা পাবো বুঝিয়ে বলুন")
        base = random.choice(DIFFERENCE_VARIANTS)
        if ai:
            bot.send_message(m.chat.id, emo_prefix + ai + "\n\n" + base + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, emo_prefix + base + FOOTER, reply_markup=main_menu())
        return

    # --- 10. দাম / Key / Pro ---
    if has_any(text, ["চাবি", "key", "premium", "প্রিমিয়াম", "pro", "প্রো", "দাম", "price", "plan", "প্ল্যান", "প্যাকেজ", "অফার", "সাবস্ক্রিপশন", "কত", "কয়", "খরচ", "টাকা"]):
        ai = ask_ai(raw + " - দাম সম্পর্কে বুঝিয়ে বলুন")
        base = random.choice(KEY_VARIANTS)
        if ai and ("৳" not in ai or len(ai) < 100):
            bot.send_message(m.chat.id, emo_prefix + ai + "\n\n" + base + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, emo_prefix + base + FOOTER, reply_markup=main_menu())
        return

    # --- 11. Payment / কিনতে চাই ---
    if has_any(text, ["payment", "পেমেন্ট", "pay", "কিনবো", "কিনতে", "কিনব", "কিনি", "বিকাশ", "নগদ", "buy", "kinbo", "নেবো", "নিবো", "নিতে", "নিব", "নেব", "কেমনে নিবো", "কিভাবে নেব", "কিভাবে নিব", "এটা নিবো", "নিতে চাই", "অর্ডার", "order", "কনফার্ম", "confirm", "send money", "পেমেন্ট করবো", "কিভাবে কিনবো", "কিনতে চাই", "লাগবে", "আমার লাগবে", "আমি নিবো", "দরকার", "চাই", "নেওয়ার", "নিবার", "নিতে চাইতেছি", "নিতে চাইতেছি"]):
        ai = ask_ai(raw + " - Payment কিভাবে করবো বুঝিয়ে বলুন")
        base = random.choice(PAYMENT_VARIANTS)
        if ai:
            bot.send_message(m.chat.id, emo_prefix + ai + "\n\n" + base + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, emo_prefix + base + FOOTER, reply_markup=main_menu())
        return

    # --- 12. Setup সমস্যা ---
    if has_any(text, ["setup", "সেটাপ", "সেট আপ", "পারছি না", "পারছিনা", "হচ্ছে না", "হচ্ছেনা", "কাজ করছে না", "চলছে না", "ঢুকতে পারছি না", "ঢুকছে না", "লগইন", "login", "ওপেন হচ্ছে না", "খুলছে না", "এরর", "error", "আটকে গেছে", "ভিডিও", "টিউটোরিয়াল", "কিভাবে চালাবো", "সেটিং", "সমস্যা", "problem", "হেল্প", "help", "বুঝতেছি না", "বুঝতে পারছি না", "বুঝি না", "tiktok", "টিকটক", "কি করবো", "কি করব", "করবো", "আটকে", "আটকায়"]):
        ai = ask_ai(raw + " - Setup সমস্যা, TikTok ভিডিও দেখতে বলুন")
        base = random.choice(SETUP_VARIANTS).format(link=TIKTOK_LINK)
        if ai:
            bot.send_message(m.chat.id, emo_prefix + ai + "\n\n" + base + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, emo_prefix + base + FOOTER, reply_markup=main_menu())
        return

    # --- 13. Trial ---
    if has_any(text, ["free", "ফ্রি", "ফ্রিতে", "trial", "ট্রায়াল", "ফ্রি আছে", "বিনামূল্যে", "টাকা ছাড়া", "ফ্রি ট্রায়াল", "১ দিন", "এক দিন", "test", "টেস্ট", "টাকা নাই", "টাকা নেই", "টাকা ছাড়া"]):
        ai = ask_ai(raw + " - Free Trial আছে কিনা বুঝিয়ে বলুন")
        base = random.choice(TRIAL_VARIANTS)
        if ai:
            bot.send_message(m.chat.id, emo_prefix + ai + "\n\n" + base + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, emo_prefix + base + FOOTER, reply_markup=main_menu())
        return

    # --- 14. Admin ---
    if has_any(text, ["admin", "অ্যাডমিন", "এডমিন", "মালিক", "ওনার", "owner", "যোগাযোগ", "কন্টাক্ট", "contact"]):
        bot.send_message(m.chat.id, emo_prefix + random.choice(ADMIN_VARIANTS) + FOOTER, reply_markup=main_menu())
        return

    # --- 15. শুধু ইমোশন (ভয় / কনফিউজড / রাগ / মন খারাপ) - কোনো টপিক না মিললে ---
    if emo:
        ai = ask_ai(raw + " - ইউজারের অনুভূতিকে সম্মান দিয়ে, মানুষের মতো করে সান্ত্বনা দিয়ে Nova AI এর কথায় ফিরিয়ে আনুন")
        if ai:
            bot.send_message(m.chat.id, ai + FOOTER, reply_markup=main_menu())
        else:
            bot.send_message(m.chat.id, emo + "\n\nআপনি চাইলে দাম, Payment, Setup বা Trial - যেকোনো বিষয়ে জিজ্ঞেস করতে পারেন।" + FOOTER, reply_markup=main_menu())
        return

    # --- 16. যেকোনো ঘুরিয়ে পেঁচিয়ে প্রশ্ন - AI বুঝে উত্তর দিবে ---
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
