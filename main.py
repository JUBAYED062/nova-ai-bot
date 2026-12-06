import telebot
import os
import requests
import random
import re
import json
import datetime
from flask import Flask
import threading
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

BOT_TOKEN = os.environ.get("BOT_TOKEN")
GROQ_KEY = os.environ.get("GROQ_API_KEY")
bot = telebot.TeleBot(BOT_TOKEN)

TIKTOK_LINK = "https://www.tiktok.com/@novaai.official062?_r=1&_t=ZS-9C0LqOHjh12"
DOWNLOAD_LINK = "https://jubayed062.github.io/nova-admin-panel/download.html"
ADMIN_ID = "@jubayed_j1"
ADMIN_TELEGRAM_ID = 7262999589

FOOTER = "\n\n━━━━━━━━━━━━━━\n💬 সমস্যা সমাধান না হলে 👉 @jubayed_j1"

# ================= USER TRACKING =================
USERS_FILE = "users.json"

def get_interest(text):
    if not text:
        return None
    t = text.lower()
    if any(w in t for w in ["দাম", "price", "কত", "key", "pro", "premium", "প্রিমিয়াম"]):
        return "দাম"
    if any(w in t for w in ["payment", "পেমেন্ট", "বিকাশ", "নগদ", "কিনব", "নিতে চাই", "pay"]):
        return "Payment"
    if any(w in t for w in ["setup", "সেটাপ", "হচ্ছে না", "পারছি না", "ভিডিও"]):
        return "Setup"
    if any(w in t for w in ["free", "ফ্রি", "trial", "ট্রায়াল"]):
        return "Trial"
    if any(w in t for w in ["admin", "অ্যাডমিন", "এডমিন"]):
        return "Admin"
    if any(w in t for w in ["diff", "পার্থক্য", "তফাৎ"]):
        return "পার্থক্য"
    if any(w in t for w in ["download", "ডাউনলোড", "ডাউনলোড", "নামাব", "নামাবো", "কই পাব", "কোথায় পাব", "play store", "app store", "প্লে স্টোর"]):
        return "Download"
    return None

def load_users():
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def save_user(user, text=""):
    try:
        users = load_users()
        uid = str(user.id)
        now = datetime.datetime.now().strftime("%d %b %Y, %I:%M %p")
        today = datetime.datetime.now().strftime("%d %b %Y")
        interest = get_interest(text)
        if uid not in users:
            users[uid] = {
                "id": user.id,
                "first_name": user.first_name or "",
                "last_name": user.last_name or "",
                "username": user.username,
                "language": user.language_code or "জানা নেই",
                "join_date": today,
                "last_active": now,
                "interest": interest or "এখনো কিছু জিজ্ঞেস করেনি"
            }
        else:
            users[uid]["first_name"] = user.first_name or users[uid].get("first_name", "")
            users[uid]["last_name"] = user.last_name or users[uid].get("last_name", "")
            users[uid]["username"] = user.username or users[uid].get("username")
            users[uid]["language"] = user.language_code or users[uid].get("language", "জানা নেই")
            users[uid]["last_active"] = now
            if interest:
                users[uid]["interest"] = interest
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(users, f, ensure_ascii=False)
    except:
        pass

def get_user_list_text(page=0):
    users = load_users()
    total = len(users)
    user_items = list(users.values())
    user_items = user_items[::-1]
    start = page * 10
    end = start + 10
    chunk = user_items[start:end]
    text = f"📊 মোট ব্যবহারকারী: {total} জন\n"
    text += f"👥 দেখছেন: {start+1} - {min(end, total)} জন\n"
    text += "━━━━━━━━━━━━━━\n\n"
    text += "👇 যার তথ্য দেখতে চাও, তার নামে চাপ দাও:"
    markup = InlineKeyboardMarkup()
    for u in chunk:
        full_name = f"{u.get('first_name','')} {u.get('last_name','')}".strip() or "নাম নেই"
        username = u.get("username")
        btn_text = f"{full_name} (@{username})" if username else full_name
        markup.add(InlineKeyboardButton(btn_text, callback_data=f"user_{u.get('id')}_{page}"))
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️ Back", callback_data=f"userlist_{page-1}"))
    if end < total:
        nav.append(InlineKeyboardButton("➡️ See More", callback_data=f"userlist_{page+1}"))
    if nav:
        markup.row(*nav)
    return text, markup

def get_user_detail_text(user_id, page=0):
    users = load_users()
    u = users.get(str(user_id))
    if not u:
        return "ইউজার পাওয়া যায়নি।", None
    full_name = f"{u.get('first_name','')} {u.get('last_name','')}".strip() or "নাম নেই"
    username = u.get("username")
    uname = f"@{username}" if username else "(username নেই)"
    text = f"👤 {full_name}\n"
    text += "━━━━━━━━━━━━━━\n\n"
    text += f"📛 নাম: {full_name}\n"
    text += f"🔗 ইউজারনেম: {uname}\n"
    text += f"🆔 ID: {u.get('id')}\n"
    text += f"🌐 ভাষা: {u.get('language')}\n"
    text += f"📅 Join: {u.get('join_date')}\n"
    text += f"🕒 Last Active: {u.get('last_active')}\n"
    text += f"🎯 Interest: {u.get('interest')}\n"
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("⬅️ লিস্টে ফিরে যাও", callback_data=f"userlist_{page}"))
    return text, markup

# ================= WELCOME =================
WELCOME_VARIANTS = [
"""🤖 Nova AI তে স্বাগতম!

আমি Nova Support। দাম, Payment, Setup, Download, Trial - সব তথ্য এখানেই পেয়ে যাবেন।

নিচ থেকে যেটা প্রয়োজন সেটি বেছে নিন 👇
অথবা চাইলে সরাসরি লিখেও প্রশ্ন করতে পারেন।""",
"""🤖 Nova AI তে স্বাগতম!

আপনাকে সাহায্য করতে আমি এখানে আছি। Key এর দাম, Payment পদ্ধতি, Setup, Download এবং Trial সম্পর্কে যেকোনো তথ্য জানতে পারবেন।

নিচের অপশন থেকে বেছে নিন 👇
অথবা আপনার প্রশ্নটি সরাসরি লিখুন।""",
"""🤖 Nova AI তে স্বাগতম!

Nova AI সম্পর্কে যেকোনো প্রশ্নের উত্তর দিতে আমি প্রস্তুত। Premium, Key, Payment, Download বা Setup - যেকোনো বিষয়ে জানতে চাইলে নিচে দেখুন 👇"""
]

GREETING_VARIANTS = [
    "আসসালামু আলাইকুম! 😊 কিভাবে সাহায্য করতে পারি?",
    "আসসালামু আলাইকুম! স্বাগতম। আপনার জন্য কি করতে পারি?",
    "নমস্কার! Nova AI তে আপনাকে স্বাগতম। কি জানতে চান?",
]

KEY_VARIANTS = [
"""🤖 Nova AI Premium

শুধু Key প্ল্যান:
- ১ মাস - ৫০৳
- ৩ মাস - ১২০৳
- ১ বছর - ৩০০৳

Pro প্ল্যান:
- ১ মাস - ৯৯৳
- ৩ মাস - ১৯৯৳
- ১ বছর - ৪৯৯৳

Pro নিলে Key সম্পূর্ণ ফ্রি। Pro এর জন্য আলাদা করে Key কিনতে হবে না।""",
"""🤖 Nova AI এর প্ল্যান সমূহ

Key:
১ মাস ৫০৳ | ৩ মাস ১২০৳ | ১ বছর ৩০০৳

Pro:
১ মাস ৯৯৳ | ৩ মাস ১৯৯৳ | ১ বছর ৪৯৯৳

বিশেষ সুবিধা: Pro নিলে যতদিনের Pro নিবেন, ততদিনের জন্য Key ফ্রি পেয়ে যাবেন।""",
]

PAYMENT_VARIANTS = [
"""💳 Payment পদ্ধতি

বিকাশ / নগদে Send Money করতে হবে।
Send Money করার পর স্ক্রিনশটটি অ্যাডমিনকে পাঠিয়ে দিন।

আপনি যদি Key অথবা Premium নিতে নিশ্চিত হয়ে থাকেন, তাহলে যোগাযোগ করুন 👇
@jubayed_j1

অনুগ্রহ করে অপ্রয়োজনে অ্যাডমিনকে মেসেজ করবেন না।""",
"""💳 কিভাবে Payment করবেন?

১. বিকাশ বা নগদ থেকে Send Money করুন
২. Payment এর স্ক্রিনশট নিন
৩. স্ক্রিনশটটি অ্যাডমিনকে পাঠান 👉 @jubayed_j1

নিশ্চিত হয়ে থাকলে এখনই যোগাযোগ করতে পারেন।
অপ্রয়োজনে মেসেজ করা থেকে বিরত থাকুন।""",
]

SETUP_VARIANTS = [
"""🛠️ Setup নিয়ে সমস্যা হচ্ছে?

এই অ্যাপের সকল Setup ভিডিও TikTok এ দেওয়া আছে। ভিডিও দেখে ধাপে ধাপে করলে সহজেই হয়ে যাবে।
TikTok: {link}

ভিডিও দেখার পরেও সমস্যা থাকলে সরাসরি অ্যাডমিনকে জানাতে পারেন।
👉 @jubayed_j1
অপ্রয়োজনে মেসেজ করবেন না।""",
"""🛠️ Setup করতে পারছেন না?

চিন্তার কিছু নেই। TikTok এ সম্পূর্ণ Setup ভিডিও দেওয়া আছে।
এখান থেকে দেখে নিন 👇
TikTok: {link}

তারপরেও না হলে অ্যাডমিনকে মেসেজ করুন 👉 @jubayed_j1""",
]

DOWNLOAD_VARIANTS = [
"""📥 Nova AI Download

এই অ্যাপ Play Store বা App Store এ পাওয়া যায় না।

নিচের লিংক থেকে ডাউনলোড করতে হবে:
👉 {download}

ডাউনলোড করে Install করার পর Key দিয়ে Login করতে হবে।""",
"""📥 অ্যাপ কোথায় পাবেন?

Play Store / App Store এ এই অ্যাপ নেই।

এই লিংক থেকে ডাউনলোড করুন 👇
👉 {download}

ডাউনলোডের পর Key কিনে Login করতে হবে।""",
]

TRIAL_VARIANTS = [
"""⚠️ Free Trial সরাসরি দেওয়া যায় না।

আগে Key কিনতে হবে। Key নেওয়ার পর নতুন অ্যাকাউন্ট দিয়ে Login করলে ১ দিনের জন্য ফ্রি Premium পাওয়া যাবে।

চাবি ছাড়া Trial হবে না। Key নিতে চাইলে দাম দেখুন বা অ্যাডমিনকে জানান 👉 @jubayed_j1""",
"""⚠️ চাবি ছাড়া Trial হয় না।

নিয়মটা হলো: প্রথমে Key কিনবেন, তারপর নতুন অ্যাকাউন্ট খুলে Login করলে ১ দিনের জন্য Premium ফ্রি পাবেন।

১ দিন ব্যবহার করে দেখুন, ভালো লাগলে এরপর প্ল্যান নিতে পারবেন।""",
]

DIFFERENCE_VARIANTS = [
"""🔑 Key vs 👑 Premium - পার্থক্য কি?

শুধু Key নিলে:
- সাধারণ ব্যবহারকারীর মতো ব্যবহার করতে পারবেন
- বেসিক ফাংশনগুলো চলবে
- সীমিত সময় ও সীমিত সুবিধা

Premium / Pro নিলে:
- সকল Premium ফাংশন পাবেন
- এক্সট্রা ফেসিলিটি ও বেশি ফাংশন
- সাধারণ Key এর চেয়ে অনেক বেশি সময় ব্যবহার করতে পারবেন
- Pro নিলে Key এর জন্য আলাদা টাকা লাগবে না, Key ফ্রি!""",
"""🔑 vs 👑 কোনটা আপনার জন্য ভালো?

শুধু Key: বেসিক ব্যবহারের জন্য। সাধারণ ফাংশন, সীমিত সময়।

Pro: সম্পূর্ণ সুবিধা চাইলে Pro সেরা। সব Premium ফাংশন, এক্সট্রা ফেসিলিটি, বেশি সময়, সাথে Key ফ্রি।""",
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

অপ্রয়োজনে মেসেজ করবেন না।""",
]

TRUST_VARIANTS = [
"""আপনার সন্দেহটা একদম স্বাভাবিক। অনলাইনে অনেকেই এমন ভাবে।

আপনি চাইলে Key নেওয়ার পর নতুন অ্যাকাউন্টে ১ দিনের Trial দিয়ে দেখে নিতে পারেন। ভালো লাগলে তারপর ব্যবহার করবেন। আর Payment এর পর স্ক্রিনশট অ্যাডমিনকে দিলেই আপনার Key / Pro চালু করে দেওয়া হবে।""",
"""বুঝতে পারছি, টাকা দেওয়ার আগে সবারই এমন চিন্তা আসে। এটা খুবই স্বাভাবিক।

সেজন্যই Key নেওয়ার পর নতুন অ্যাকাউন্টে ১ দিনের Trial এর ব্যবস্থা আছে। আগে ১ দিন ব্যবহার করে দেখুন, নিজেই বুঝে যাবেন এটা আসল কিনা।""",
]

BARGAIN_VARIANTS = [
"""বুঝতে পারছি, দামটা একটু কম হলে ভালো হতো। তবে দুঃখিত, Nova AI এর দাম ফিক্সড। সবার জন্য একই দাম।

আপনি চাইলে ১ মাসের ছোট প্ল্যান দিয়ে শুরু করতে পারেন।""",
]

LATER_VARIANTS = [
"""ঠিক আছে, কোনো তাড়াহুড়া নেই। আপনি সময় নিয়ে ভেবে দেখুন।

যখন নিতে চাইবেন, তখন এখানে এসে আবার লিখলেই হবে। আমি এখানেই থাকবো।""",
]

DURATION_VARIANTS = [
"""আপনি যতদিনের প্ল্যান নিবেন, ততদিন চলবে।

যেমন ১ মাস নিলে ১ মাস, ৩ মাস নিলে ৩ মাস, ১ বছর নিলে ১ বছর। মেয়াদ শেষ হলে আবার নিতে পারবেন।""",
]

REFUND_VARIANTS = [
"""Payment করার পর আপনি Key / Pro পেয়ে যাবেন। মেয়াদ শেষ হওয়ার আগে বাতিল করলে টাকা ফেরত দেওয়ার নিয়ম নেই, কারণ Key একবার চালু হয়ে গেলে সেটা ব্যবহার হয়ে যায়।

তাই নেওয়ার আগে Key নিয়ে নতুন অ্যাকাউন্টে ১ দিনের Trial দিয়ে দেখে নেওয়াই ভালো।""",
]

PRIVACY_VARIANTS = [
"""চিন্তা করবেন না, এটা সম্পূর্ণ প্রাইভেট। আপনি নিলে বাসায় কেউ জানতে পারবে না।

আপনার তথ্য কাউকে দেওয়া হবে না। আপনি নিজে না বললে কেউ বুঝতেও পারবে না।""",
]

PRICE_CHANGE_VARIANTS = [
"""না, ২ দিন পরে নিলেও দাম একই থাকবে। দাম বাড়বে না।

দাম ফিক্সড: Key ১ মাস ৫০৳, Pro ১ মাস ৯৯৳। যখনই নিবেন, এই দামেই পাবেন।""",
]

NO_MONEY_VARIANTS = [
"""টাকা এখন হাতে না থাকাটা খুবই স্বাভাবিক, এতে লজ্জার কিছু নেই।

আপনি চাইলে এখন Trial এর নিয়মটা জেনে রাখুন, টাকা হাতে আসলে তখন Key নিবেন। কোনো তাড়াহুড়া নেই।""",
]

GUARANTEE_VARIANTS = [
"""আপনার ভয়টা আমি বুঝতে পারছি। গ্যারান্টি হিসেবে এটুকু বলতে পারি - Payment এর স্ক্রিনশট দেওয়ার পর আপনার Key / Pro চালু করে দেওয়া হবে। কোনো সমস্যা হলে অ্যাডমিনকে সরাসরি জানাতে পারবেন।

আর Key নেওয়ার পর নতুন অ্যাকাউন্টে ১ দিনের Trial দিয়ে দেখে নিন, তাহলে আর ভয় থাকবে না।""",
]

FEAR_VARIANTS = [
"""বুঝতে পারছি, প্রথমবার নিতে গেলে একটু ভয় লাগাটাই স্বাভাবিক। চিন্তা করবেন না, আমি ধাপে ধাপে বুঝিয়ে দিচ্ছি।""",
]

CONFUSED_VARIANTS = [
"""কনফিউজড হয়ে যাওয়াটা খুব স্বাভাবিক। এতগুলো অপশন দেখলে সবারই এমন লাগে। চলুন সহজ করে বুঝে নিই।""",
]

STUCK_VARIANTS = [
"""আটকে গেলে খুব বিরক্ত লাগে, বুঝতে পারছি। চিন্তা করবেন না, এটা ২ মিনিটের ব্যাপার, ঠিক হয়ে যাবে।""",
]

ANGRY_VARIANTS = [
"""আপনার রাগটা আমি বুঝতে পারছি। এমন হলে সবারই রাগ লাগে। দুঃখিত, আপনার এমন অভিজ্ঞতা হয়েছে। চলুন, সমস্যাটা ঠিক করে দিই।""",
]

SAD_VARIANTS = [
"""মন খারাপ লাগছে বুঝতে পারছি। চিন্তা করবেন না, আমি এখানে আছি। আপনার সমস্যাটা বলুন, একসাথে সমাধান করি।""",
]

WHO_VARIANTS = [
"""আমি Nova Support। আমি মানুষ না, কিন্তু Nova AI এর সব তথ্য জানি। দাম, Payment, Setup, Download, Trial - যেকোনো বিষয়ে আপনাকে মানুষের মতো করে বুঝিয়ে সাহায্য করাই আমার কাজ। কি জানতে চান বলুন।""",
]

def main_menu():
    markup = InlineKeyboardMarkup()
    markup.row(InlineKeyboardButton("📥 Download App", callback_data="download"))
    markup.row(InlineKeyboardButton("🔑 দাম / Key", callback_data="key"),
               InlineKeyboardButton("💳 Payment", callback_data="pay"))
    markup.row(InlineKeyboardButton("🆓 Trial নিয়ম", callback_data="trial"),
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

NOVA_KNOWLEDGE = """
Nova AI হলো একটি Premium AI অ্যাপ। এটা শুধু চ্যাট করার অ্যাপ না, এটা দিয়ে অনেক কাজ করা যায়।
Nova AI দিয়ে যা যা করা যায়:
- মোবাইল কন্ট্রোল, অ্যাপস বিল্ডিং, ওয়েবসাইট বিল্ডিং, ডায়েরি সেভ, লেখালেখি, ছবি বানানো, কোডিং, পড়াশোনা, কথা বলা
- Key: ১ মাস ৫০৳, ৩ মাস ১২০৳, ১ বছর ৩০০৳
- Pro: ১ মাস ৯৯৳, ৩ মাস ১৯৯৳, ১ বছর ৪৯৯৳, Pro নিলে Key ফ্রি
- Payment: বিকাশ / নগদ Send Money, স্ক্রিনশট Admin @jubayed_j1 কে দিতে হবে
- Setup: TikTok এ ভিডিও আছে: https://www.tiktok.com/@novaai.official062?_r=1&_t=ZS-9C0LqOHjh12
- Download: এই অ্যাপ Play Store বা App Store এ পাওয়া যায় না। ডাউনলোড লিংক: https://jubayed062.github.io/nova-admin-panel/download.html
- Trial নিয়ম: চাবি ছাড়া Free Trial দেওয়া যায় না। আগে Key কিনতে হবে, তারপর নতুন অ্যাকাউন্ট দিয়ে Login করলে ১ দিনের জন্য ফ্রি Premium পাওয়া যাবে।
"""

def local_brain_answer(user_text):
    t = normalize(user_text)
    if has_any(t, ["এডমিন", "অ্যাডমিন", "admin"]):
        return random.choice(ADMIN_VARIANTS)
    if has_any(t, ["download", "ডাউনলোড", "নামাব", "নামাবো", "কই পাব", "কোথায় পাব", "play store", "app store", "প্লে স্টোর", "অ্যাপ কই", "app কই"]):
        return random.choice(DOWNLOAD_VARIANTS).format(download=DOWNLOAD_LINK)
    if has_any(t, ["কি কি", "কি করতে", "কি করা", "কি কাজ", "কি হবে", "কি পাবো", "কি সুবিধা", "কি ফিচার", "কি আছে", "করতে পারবো", "করতে পারব", "করা যায়", "দিয়ে কি", "কি কি করতে", "কি কি করা", "কাজ কি"]):
        return """🤖 Nova AI দিয়ে আপনি অনেক কিছু করতে পারবেন। এটা শুধু চ্যাট করার অ্যাপ না।

মোবাইল কন্ট্রোল: মোবাইলের অনেক কাজ AI দিয়ে করাতে পারবেন।
অ্যাপস বিল্ডিং: নিজের আইডিয়া বললেই অ্যাপ বানিয়ে দিবে। কোড জানা লাগবে না।
ওয়েবসাইট বিল্ডিং: বিজনেস, পার্সোনাল বা পোর্টফোলিও ওয়েবসাইট বানাতে পারবেন।
ডায়েরি সেভ: আপনার ডায়েরি, নোট, মনের কথা সেভ করে রাখতে পারবেন।
আরো যা পারবেন: গল্প, ক্যাপশন, স্ক্রিপ্ট, CV, অ্যাসাইনমেন্ট, ছবি বানানো, কোডিং, পড়াশোনা

Key নিলে: বেসিক ব্যবহার, সীমিত সময়
Pro নিলে: সব Premium ফাংশন, অনেক বেশি সময়, সাথে Key ফ্রি"""
    if has_any(t, ["অ্যাপ", "app", "এপ"]):
        return """📱 হ্যাঁ, Nova AI দিয়ে অ্যাপ বানানো যায়। আপনি শুধু বলবেন কেমন অ্যাপ চান - AI সেটা বানিয়ে দিবে। কোড জানা লাগবে না। Pro নিলে সব ফিচার পাবেন, সাথে Key ফ্রি।"""
    if has_any(t, ["ওয়েবসাইট", "website", "ওয়েব"]):
        return """🌐 হ্যাঁ, Nova AI দিয়ে ওয়েবসাইট বানানো যায়। বিজনেস, পার্সোনাল পোর্টফোলিও - যেকোনো ওয়েবসাইট আইডিয়া বললেই বানিয়ে দিবে। Pro নিলে সব ফিচার পাবেন, সাথে Key ফ্রি।"""
    if has_any(t, ["ডায়েরি", "diary", "ডায়রি", "নোট", "সেভ"]):
        return """📓 হ্যাঁ, Nova AI তে ডায়েরি সেভ করা যায়। আপনার মনের কথা, দিনের ঘটনা, নোট - সব লিখে সেভ করে রাখতে পারবেন। সম্পূর্ণ প্রাইভেট থাকবে।"""
    if has_any(t, ["মোবাইল", "কন্ট্রোল", "control"]):
        return """📱 হ্যাঁ, Nova AI দিয়ে মোবাইল কন্ট্রোলের অনেক কাজ করা যায়। Pro নিলে এই সুবিধাগুলো পুরোপুরি পাবেন।"""
    if has_any(t, ["কেন নিব", "কেন নেব", "লাভ কি", "কেন নেওয়া"]):
        return "Pro নিলে আপনার লাভ হলো - অ্যাপ বানানো, ওয়েবসাইট বানানো, ডায়েরি সেভ, ছবি বানানো, কোডিং - সব Premium ফাংশন খুলে যাবে, বেশি সময় ব্যবহার করতে পারবেন, আর Key এর জন্য আলাদা টাকা দিতে হবে না।"
    if has_any(t, ["এটা কি", "এইটা কি", "নোভা কি", "nova কি", "কিসের", "কোন অ্যাপ"]):
        return "Nova AI হলো একটি Premium AI অ্যাপ। এটা দিয়ে অ্যাপ বানানো, ওয়েবসাইট বানানো, ডায়েরি সেভ করা, মোবাইল কন্ট্রোল, ছবি বানানো, লেখালেখি, পড়াশোনা - সব করা যায়। এই অ্যাপ Play Store এ নেই, ডাউনলোড লিংক থেকে নিতে হয়।"
    return None

def ask_groq(user_text):
    if not GROQ_KEY:
        return None
    try:
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {"Authorization": f"Bearer {GROQ_KEY}", "Content-Type": "application/json"}
        prompt = f"""তুমি Nova AI এর Nova Support। বাংলায়, "আপনি" বলে কথা বলো। কখনো নিজেকে ChatGPT / Gemini / Google / GPT / Groq বলবে না। ইউজার যা জিজ্ঞেস করেছে ঠিক সেটারই উত্তর দিবে।
সবচেয়ে জরুরি নিয়ম:
- কখনো **, ###, ## দিয়ে লিখবে না। শুধু সাধারণ লেখা দিবে।
- অ্যাপ Play Store / App Store এ নেই, এইটা কখনো ভুল বলবে না। ডাউনলোড লিংক: https://jubayed062.github.io/nova-admin-panel/download.html
- চাবি ছাড়া Free Trial হয় না। আগে Key কিনতে হবে, তারপর নতুন অ্যাকাউন্ট দিয়ে Login করলে ১ দিন ফ্রি Premium পাওয়া যাবে। কখনো "ফ্রিতে Trial নিন" বলবে না।
- অনুমানে কোনো লিংক, নাম্বার বানাবে না।
=== সঠিক তথ্য ===
{NOVA_KNOWLEDGE}
ইউজারের প্রশ্ন: {user_text}"""
        payload = {"model": "openai/gpt-oss-120b", "messages": [{"role": "user", "content": prompt}], "temperature": 0.7, "max_tokens": 900}
        r = requests.post(url, headers=headers, json=payload, timeout=30)
        data = r.json()
        if 'choices' in data and len(data['choices']) > 0:
            return data['choices'][0]['message']['content']
        return None
    except:
        return None

def ask_ai(user_text):
    groq_reply = ask_groq(user_text)
    if groq_reply:
        return groq_reply
    return local_brain_answer(user_text)

def fallback_reply(text):
    who_phrases = ["তুমি কে", "আপনি কে", "তোমার নাম", "আপনার নাম", "কে তুমি", "কে আপনি", "পরিচয় কি", "who are you", "your name", "tumi ke", "tomar nam", "apni ke"]
    if has_any(text, who_phrases):
        return random.choice(WHO_VARIANTS)
    if has_any(text, ["download", "ডাউনলোড", "নামাব", "কই পাব", "কোথায় পাব", "play store", "app store", "প্লে স্টোর"]):
        return random.choice(DOWNLOAD_VARIANTS).format(download=DOWNLOAD_LINK)
    if has_any(text, ["লুকিয়ে", "লুকাই", "কেউ জান", "গোপন", "বাসায় কেউ"]):
        return random.choice(PRIVACY_VARIANTS)
    if has_any(text, ["দাম বেড়ে", "দাম বাড়বে", "পরে নিলে", "২ দিন পরে", "2 দিন পরে", "দাম একই"]):
        return random.choice(PRICE_CHANGE_VARIANTS)
    if has_any(text, ["পরে নিব", "পরে নেব", "ভেবে দেখ", "কালকে", "আগামীকাল"]):
        return random.choice(LATER_VARIANTS)
    if has_any(text, ["ভয়", "ধরা খাই", "গ্যারান্টি"]):
        return random.choice(GUARANTEE_VARIANTS)
    if has_any(text, ["টাকা নাই", "টাকা নেই", "টাকা ছাড়া"]):
        return random.choice(NO_MONEY_VARIANTS)
    if has_any(text, ["আসল", "ফেক", "fake", "বিশ্বাস", "ঠক", "প্রতারণা"]):
        return random.choice(TRUST_VARIANTS)
    if has_any(text, ["কম হবে", "কমান", "ডিসকাউন্ট", "discount", "দাম বেশি"]):
        return random.choice(BARGAIN_VARIANTS)
    if has_any(text, ["ফেরত", "refund", "রিফান্ড", "টাকা ফেরত", "বাতিল"]):
        return random.choice(REFUND_VARIANTS)
    if has_any(text, ["কতদিন", "কত দিন", "মেয়াদ", "কবে শেষ"]):
        return random.choice(DURATION_VARIANTS)
    if has_any(text, ["কিভাবে মেসেজ", "কেমনে মেসেজ", "মেসেজ দিব", "কি বলব", "কি লিখব"]):
        return random.choice(ADMIN_VARIANTS)
    if has_any(text, ["পার্থক্য", "তফাৎ", "কোনটা ভালো", "কোনটা নিবো", "লাভ কি", "কি পাবো"]):
        return random.choice(DIFFERENCE_VARIANTS)
    if has_any(text, ["দাম", "price", "কত", "খরচ", "টাকা", "key", "premium", "প্রিমিয়াম", "pro"]):
        return random.choice(KEY_VARIANTS)
    if has_any(text, ["payment", "পেমেন্ট", "কিনবো", "কিনতে", "বিকাশ", "নগদ", "নিবো", "নিতে চাই"]):
        return random.choice(PAYMENT_VARIANTS)
    if has_any(text, ["setup", "সেটাপ", "হচ্ছে না", "পারছি না", "আটকে", "ভিডিও", "টিকটক"]):
        return random.choice(SETUP_VARIANTS).format(link=TIKTOK_LINK)
    if has_any(text, ["free", "ফ্রি", "trial", "ট্রায়াল", "টেস্ট"]):
        return random.choice(TRIAL_VARIANTS)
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
    save_user(m.from_user, "/start")
    welcome = random.choice(WELCOME_VARIANTS)
    greet = random.choice(GREETING_VARIANTS)
    bot.send_message(m.chat.id, f"{greet}\n\n{welcome}", reply_markup=main_menu())

@bot.message_handler(commands=['check'])
def check_ai(m):
    if not GROQ_KEY:
        bot.send_message(m.chat.id, "❌ GROQ_API_KEY পাওয়া যায়নি। Render এ Key দেওয়া নেই।")
        return
    test = ask_groq("হ্যালো")
    if test:
        bot.send_message(m.chat.id, "✅ Groq (gpt-oss-120b) চলছে! বট এখন ফাস্ট উত্তর দিতে পারবে।")
    else:
        bot.send_message(m.chat.id, "❌ Groq চলছে না। Key চেক করুন। তবে নিজস্ব ব্রেইন দিয়ে বট চলবে।")

@bot.message_handler(commands=['user_list'])
def user_list_cmd(m):
    if m.from_user.id != ADMIN_TELEGRAM_ID:
        return
    text, markup = get_user_list_text(0)
    bot.send_message(m.chat.id, text, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("userlist_"))
def user_list_page(c):
    if c.from_user.id != ADMIN_TELEGRAM_ID:
        bot.answer_callback_query(c.id)
        return
    page = int(c.data.split("_")[1])
    text, markup = get_user_list_text(page)
    try:
        bot.edit_message_text(text, c.message.chat.id, c.message.message_id, reply_markup=markup)
    except:
        pass
    bot.answer_callback_query(c.id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("user_"))
def user_detail_page(c):
    if c.from_user.id != ADMIN_TELEGRAM_ID:
        bot.answer_callback_query(c.id)
        return
    try:
        parts = c.data.split("_")
        user_id = parts[1]
        page = int(parts[2]) if len(parts) > 2 else 0
        text, markup = get_user_detail_text(user_id, page)
        bot.edit_message_text(text, c.message.chat.id, c.message.message_id, reply_markup=markup)
    except:
        pass
    bot.answer_callback_query(c.id)

@bot.callback_query_handler(func=lambda c: True)
def buttons(c):
    if c.data.startswith("userlist_") or c.data.startswith("user_"):
        return
    save_user(c.from_user, c.data)
    clear_old_buttons(c.message.chat.id, c.message.message_id)
    if c.data == "download":
        bot.send_message(c.message.chat.id, random.choice(DOWNLOAD_VARIANTS).format(download=DOWNLOAD_LINK) + FOOTER, reply_markup=main_menu())
    elif c.data == "key":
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

@bot.message_handler(func=lambda m: True, content_types=['text'])
def handle_all(m):
    if not m.text:
        return
    save_user(m.from_user, m.text)
    raw = m.text
    text = normalize(raw)
    ai_reply = ask_ai(raw)
    if ai_reply:
        bot.send_message(m.chat.id, ai_reply + FOOTER + "\n\nআরো জানতে নিচ থেকে বেছে নিন 👇", reply_markup=main_menu())
        return
    fb = fallback_reply(text)
    if fb:
        bot.send_message(m.chat.id, fb + FOOTER, reply_markup=main_menu())
        return
    bot.send_message(m.chat.id, "ভালো প্রশ্ন করেছেন। Nova AI দিয়ে আপনি বেসিক ব্যবহার করতে পারবেন Key দিয়ে, আর সব Premium সুবিধা পাবেন Pro দিয়ে। Pro নিলে Key ফ্রি।\n\nআপনি কি দাম জানতে চান, নাকি Pro এর সুবিধা জানতে চান বলুন, আমি খুলে বলছি।" + FOOTER, reply_markup=main_menu())

@bot.message_handler(content_types=['photo', 'sticker', 'voice', 'video', 'document', 'audio'])
def handle_media(m):
    save_user(m.from_user, m.caption or "ছবি / ফাইল পাঠিয়েছে")
    bot.send_message(m.chat.id, "ছবি / ফাইল পেয়েছি। আপনার প্রশ্নটা লিখে পাঠান, আমি বুঝিয়ে দিচ্ছি।" + FOOTER, reply_markup=main_menu())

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
