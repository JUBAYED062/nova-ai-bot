import telebot
import os
import requests
import random
import re
import json
import datetime
import time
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

FOOTER = ""  # contact line removed; the admin ID is shown only by the Admin button / when the user asks for the admin

# ================= SMALL HELPERS =================
USERS_LOCK = threading.Lock()
HISTORY = {}          # last few messages per user, so the AI remembers the conversation
RATE = {}             # message times per user (spam guard)
MEDIA_LAST = {}       # last time a file was forwarded to the admin, per user
BROADCAST_PENDING = {}
ADMIN_TARGET = {"uid": None, "t": 0}   # who the admin is answering right now (button mode)
REPLY_MAP = {}                          # message id in the admin chat -> user id (for Telegram "reply")

def is_admin(uid):
    return uid == ADMIN_TELEGRAM_ID

def rate_limited(uid):
    now = time.time()
    lst = [t for t in RATE.get(uid, []) if now - t < 20]
    lst.append(now)
    RATE[uid] = lst
    return len(lst) > 8

def remember(uid, role, content):
    if uid is None:
        return
    h = HISTORY.setdefault(uid, [])
    h.append({"role": role, "content": content[:1500]})
    del h[:-8]

def clean_reply(t):
    t = re.sub(r'\*\*|__|`', '', t)
    t = re.sub(r'(?m)^\s*#{1,6}\s*', '', t)
    return t.strip()

# ================= USER TRACKING =================
USERS_FILE = "users.json"
BACKUP = {"dirty": False, "msg_id": None}

def get_interest(text):
    if not text:
        return None
    t = text.lower()
    if has_any(t, ["দাম", "price", "কত", "key", "pro", "premium", "প্রিমিয়াম"]):
        return "দাম"
    if has_any(t, ["payment", "পেমেন্ট", "বিকাশ", "নগদ", "কিনব", "নিতে চাই", "pay"]):
        return "Payment"
    if has_any(t, ["setup", "সেটাপ", "হচ্ছে না", "পারছি না", "ভিডিও"]):
        return "Setup"
    if has_any(t, ["free", "ফ্রি", "trial", "ট্রায়াল"]):
        return "Trial"
    if has_any(t, ["admin", "অ্যাডমিন", "এডমিন"]):
        return "Admin"
    if has_any(t, ["diff", "পার্থক্য", "তফাৎ"]):
        return "পার্থক্য"
    if has_any(t, ["download", "ডাউনলোড", "ডাউনলোড", "নামাব", "নামাবো", "কই পাব", "কোথায় পাব", "play store", "app store", "প্লে স্টোর"]):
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
      with USERS_LOCK:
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
                "interest": interest or "এখনো কিছু জিজ্ঞেস করেনি",
                "msg_count": 0
            }
        else:
            users[uid]["first_name"] = user.first_name or users[uid].get("first_name", "")
            users[uid]["last_name"] = user.last_name or users[uid].get("last_name", "")
            users[uid]["username"] = user.username or users[uid].get("username")
            users[uid]["language"] = user.language_code or users[uid].get("language", "জানা নেই")
            users[uid]["last_active"] = now
            if interest:
                users[uid]["interest"] = interest
        users[uid]["msg_count"] = users[uid].get("msg_count", 0) + 1
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(users, f, ensure_ascii=False)
        BACKUP["dirty"] = True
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
    text += f"💬 মেসেজ: {u.get('msg_count', 0)}\n"
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("⬅️ লিস্টে ফিরে যাও", callback_data=f"userlist_{page}"))
    return text, markup

# ================= WELCOME =================
WELCOME_VARIANTS = [
"""🤖✨ Nova AI তে স্বাগতম! 🎉

আমি Nova Support 💬। 💰 দাম, 💳 Payment, 🛠️ Setup, 📥 Download, 🆓 Trial - সব তথ্য এখানেই পেয়ে যাবেন।

👇 নিচ থেকে যেটা প্রয়োজন সেটি বেছে নিন
✍️ অথবা চাইলে সরাসরি লিখেও প্রশ্ন করতে পারেন।""",
"""🤖✨ Nova AI তে স্বাগতম! 🌟

আপনাকে সাহায্য করতে আমি এখানে আছি 🤝। 🔑 Key এর দাম, 💳 Payment পদ্ধতি, 🛠️ Setup, 📥 Download এবং 🆓 Trial সম্পর্কে যেকোনো তথ্য জানতে পারবেন।

👇 নিচের অপশন থেকে বেছে নিন
✍️ অথবা আপনার প্রশ্নটি সরাসরি লিখুন।""",
"""🤖✨ Nova AI তে স্বাগতম! 💫

Nova AI সম্পর্কে যেকোনো প্রশ্নের উত্তর দিতে আমি প্রস্তুত 😊। 👑 Premium, 🔑 Key, 💳 Payment, 📥 Download বা 🛠️ Setup - যেকোনো বিষয়ে জানতে চাইলে নিচে দেখুন 👇"""
]

GREETING_VARIANTS = [
    "🌙 আসসালামু আলাইকুম! 😊 কিভাবে সাহায্য করতে পারি?",
    "🌸 আসসালামু আলাইকুম! স্বাগতম। আপনার জন্য কি করতে পারি?",
    "🙏 নমস্কার! Nova AI তে আপনাকে স্বাগতম। কি জানতে চান?",
]

KEY_VARIANTS = [
"""👑✨ Nova AI Premium

🔑 শুধু Key প্ল্যান (অ্যাপে ঢোকার জন্য):
• 📅 ১ মাস - ৫০৳
• 📅 ৩ মাস - ১২০৳
• 📅 ১ বছর - ৩০০৳

👑 Pro প্ল্যান (সব Pro ফিচারসহ):
• 📅 ১ মাস - ৯৯৳
• 📅 ৩ মাস - ১৯৯৳
• 📅 ১ বছর - ৪৯৯৳

🎁 Pro নিলে যতদিনের Pro, ততদিন Key সম্পূর্ণ ফ্রি। আলাদা Key কিনতে হবে না।
📱 একটি Key একটি Gmail ও একটি ফোনের জন্য।""",
"""💎 Nova AI এর প্ল্যান সমূহ

🔑 Key:
১ মাস ৫০৳ | ৩ মাস ১২০৳ | ১ বছর ৩০০৳

👑 Pro:
১ মাস ৯৯৳ | ৩ মাস ১৯৯৳ | ১ বছর ৪৯৯৳

🎁 বিশেষ সুবিধা: Pro নিলে যতদিনের Pro নিবেন, ততদিনের জন্য Key ফ্রি পেয়ে যাবেন।
📧 একটি Key প্রথমে যে Gmail দিয়ে ব্যবহার হবে সেই Gmail এর জন্য, আর একটি ফোনের জন্য।""",
]

PAYMENT_VARIANTS = [
"""💳✨ Payment পদ্ধতি

📲 বিকাশ / নগদে Send Money করতে হবে।
[বিকাশ:01822680961]
[নগদ মাধ্যমে নিলে যোগাযোগ:@jubayed_j1]
📸 Send Money করার পর স্ক্রিনশটটি অ্যাডমিনকে পাঠিয়ে দিন। এখানে এই বটে স্ক্রিনশট পাঠালেও আমি অ্যাডমিনের কাছে পৌঁছে দেব।

✅ আপনি যদি Key অথবা Premium নিতে নিশ্চিত হয়ে থাকেন, তাহলে যোগাযোগ করুন 👇
👨‍💼 @jubayed_j1
📧 Email: jubayedking062@gmail.com
⏰ সাধারণত ৬ ঘণ্টার মধ্যে উত্তর পাবেন (কোনো টেকনিক্যাল সমস্যা না থাকলে)।

🙏 অনুগ্রহ করে অপ্রয়োজনে অ্যাডমিনকে মেসেজ করবেন না।""",
"""💳 কিভাবে Payment করবেন?

1️⃣ বিকাশ বা নগদ থেকে Send Money করুন 📲
[বিকাশ:01822680961]
[নগদ মাধ্যমে নিলে যোগাযোগ:@jubayed_j1]
2️⃣ Payment এর স্ক্রিনশট নিন 📸
3️⃣ স্ক্রিনশটটি অ্যাডমিনকে পাঠান 👉 @jubayed_j1 (অথবা এই বটেই পাঠিয়ে দিন, আমি পৌঁছে দেব)

⚠️ সঠিক টাকা পাঠাবেন। কম বা বেশি পাঠালে Key / Pro চালু হবে না, তখন অ্যাডমিনের সাথে যোগাযোগ করতে হবে।
⏰ সাধারণত ৬ ঘণ্টার মধ্যে অ্যাডমিন উত্তর দেন। অপ্রয়োজনে মেসেজ করা থেকে বিরত থাকুন 🙏""",
]

SETUP_VARIANTS = [
"""🛠️ Setup নিয়ে সমস্যা হচ্ছে? 🤔

⚙️ Setup মানে মূলত Settings → Connections এ AI Key বসানো। এই অ্যাপের সকল Setup ভিডিও TikTok এ দেওয়া আছে। 🎬 ভিডিও দেখে ধাপে ধাপে করলে সহজেই হয়ে যাবে।
🎵 TikTok: {link}

💬 ভিডিও দেখার পরেও সমস্যা থাকলে সরাসরি অ্যাডমিনকে জানাতে পারেন।
👉 @jubayed_j1
🙏 অপ্রয়োজনে মেসেজ করবেন না।""",
"""🛠️ Setup করতে পারছেন না? 😅

😌 চিন্তার কিছু নেই। Setup (Settings → Connections এ AI Key বসানো) এর সম্পূর্ণ ভিডিও TikTok এ দেওয়া আছে।
👇 এখান থেকে দেখে নিন
🎵 TikTok: {link}

💬 তারপরেও না হলে অ্যাডমিনকে মেসেজ করুন 👉 @jubayed_j1""",
]

DOWNLOAD_VARIANTS = [
"""📥✨ Nova AI Download

🤖 Nova AI শুধু Android ফোনের অ্যাপ (APK)। এটা Play Store বা App Store এ পাওয়া যায় না, iPhone এ চলবে না। 📵

🔗 নিচের লিংক থেকে ডাউনলোড করতে হবে:
👉 {download}

✅ ইনস্টল করার পর Gmail দিয়ে লগইন করতে হবে। 🔑 Key চালু থাকলে লগইনের পর Key পেজে Key দিলেই অ্যাপ খুলবে।""",
"""📱 অ্যাপ কোথায় পাবেন? 🤔

🤖 Nova AI শুধু Android এর জন্য। Play Store / App Store এ এই অ্যাপ নেই। 🚫

👇 এই লিংক থেকে ডাউনলোড করুন
👉 {download}

📧 ডাউনলোডের পর Gmail দিয়ে লগইন করুন। 🔑 Key চালু থাকলে Key কিনে Key পেজে দিতে হবে।""",
]

TRIAL_VARIANTS = [
"""🆓✨ Free Trial এর নিয়ম

🔑 Key চালু থাকলে আগে Key নিতে হয়। এরপর নতুন Gmail দিয়ে লগইন করলে ⏳ ২৪ ঘণ্টা (১ দিন) ফ্রি Pro ট্রায়াল পাওয়া যায়।

☝️ ট্রায়াল প্রতিটি Gmail ও প্রতিটি ফোনে একবারই পাওয়া যায়। ট্রায়াল দিয়ে Key ফ্রি হয় না, শুধু Pro ফিচারগুলো ২৪ ঘণ্টা ব্যবহার করে দেখা যায়।

💬 Key নিতে চাইলে দাম দেখুন বা অ্যাডমিনকে জানান 👉 @jubayed_j1""",
"""⚠️ Key ছাড়া Trial হয় না। 🔑

📌 নিয়মটা হলো: প্রথমে Key কিনবেন, তারপর নতুন Gmail দিয়ে লগইন করলে ⏳ ২৪ ঘণ্টার জন্য Pro ফ্রি পাবেন (প্রতি Gmail ও ফোনে একবার)।

😊 ২৪ ঘণ্টা ব্যবহার করে দেখুন, ভালো লাগলে এরপর Pro প্ল্যান নিতে পারবেন।""",
]

DIFFERENCE_VARIANTS = [
"""🔑 Key vs 👑 Pro - পার্থক্য কি? 🤔

🔑 শুধু Key:
• 🎫 অ্যাপে ঢোকার টিকিট (৩০ / ৯০ / ৩৬৫ দিন)
• ✅ সাধারণ ফিচারগুলো চলবে: চ্যাট 💬, ভয়েস 🎙️, ওয়েবসাইট বানানো 🌐 (দিনে ৫টি) ইত্যাদি

👑 Pro নিলে:
• 🌟 সব Pro ফিচার: বিশেষ পার্সোনালিটি (Lover, Angry, Sulky, Sad) 🎭, Pro থিম ও অরব 🎨, ফোনের গভীর কন্ট্রোল 📱, Live Camera 📷, Share Screen 🖥️, ওয়েবসাইট বানানো দিনে ১২টি 🌐, অ্যাপের APK বানানো 📦
• 🎁 Pro এর মেয়াদ যতদিন, Key ততদিন ফ্রি। আলাদা Key কিনতে হবে না""",
"""🔑 vs 👑 কোনটা আপনার জন্য ভালো? 🤔

🔑 শুধু Key: অ্যাপে ঢুকে সাধারণ ফিচারগুলো ব্যবহারের জন্য।

👑 Pro: সম্পূর্ণ সুবিধা চাইলে Pro সেরা। 🌟 সব Pro ফিচার (বিশেষ পার্সোনালিটি 🎭, Pro থিম/অরব 🎨, ফোনের গভীর কন্ট্রোল 📱, Live Camera 📷, Share Screen 🖥️, বেশি ওয়েবসাইট বানানো 🌐, APK বানানো 📦), সাথে Pro এর মেয়াদ পর্যন্ত Key ফ্রি 🎁""",
]

ADMIN_VARIANTS = [
"""👨‍💼 অ্যাডমিনের সাথে যোগাযোগ করবেন যেভাবে:

1️⃣ এই ID তে চাপ দিন 👉 @jubayed_j1
2️⃣ ওপেন হলে Start / Message এ চাপ দিন ▶️
3️⃣ আপনার সমস্যাটি ছোট করে লিখে পাঠান ✍️

💡 যেমন লিখতে পারেন:
"আসসালামু আলাইকুম, আমি Pro নিতে চাই"
"Setup হচ্ছে না, সাহায্য প্রয়োজন"
"Payment করেছি, স্ক্রিনশট দিলাম"

🙏 অপ্রয়োজনে মেসেজ করবেন না।""",
]

TRUST_VARIANTS = [
"""🤝 আপনার সন্দেহটা একদম স্বাভাবিক। অনলাইনে অনেকেই এমন ভাবে।

🔑 Key নেওয়ার পর নতুন Gmail দিয়ে লগইন করলে ⏳ ২৪ ঘণ্টার Pro ট্রায়াল পাবেন (প্রতি Gmail ও ফোনে একবার)। আগে দেখে নিন, ভালো লাগলে তারপর Pro নিবেন। 📸 Payment এর পর স্ক্রিনশট অ্যাডমিনকে দিলেই আপনার Key / Pro চালু করে দেওয়া হবে।""",
"""😊 বুঝতে পারছি, টাকা দেওয়ার আগে সবারই এমন চিন্তা আসে। এটা খুবই স্বাভাবিক।

⏳ সেজন্যই Key নেওয়ার পর নতুন Gmail এ ২৪ ঘণ্টার Pro ট্রায়াল আছে। আগে ব্যবহার করে দেখুন, নিজেই বুঝে যাবেন। ✨""",
]

BARGAIN_VARIANTS = [
"""😊 বুঝতে পারছি, দামটা একটু কম হলে ভালো হতো। বর্তমানে Nova AI এর দাম নির্ধারিত। 💰

💡 আপনি চাইলে ১ মাসের ছোট প্ল্যান দিয়ে শুরু করতে পারেন।""",
]

LATER_VARIANTS = [
"""👍 ঠিক আছে, কোনো তাড়াহুড়া নেই। আপনি সময় নিয়ে ভেবে দেখুন। 🤔

🌟 যখন নিতে চাইবেন, তখন এখানে এসে আবার লিখলেই হবে। আমি এখানেই থাকবো। 🤗""",
]

DURATION_VARIANTS = [
"""⏳ আপনি যতদিনের প্ল্যান নিবেন, ততদিন চলবে।

📅 যেমন ১ মাস নিলে ১ মাস, ৩ মাস নিলে ৩ মাস, ১ বছর নিলে ১ বছর। মেয়াদ শেষ হলে আবার নিতে পারবেন। 🔄""",
]

REFUND_VARIANTS = [
"""⚠️ Key বা Pro একবার চালু হয়ে গেলে সেটা ব্যবহার হয়ে যায়। ফেরতের বিষয়ে কিছু জানতে চাইলে সরাসরি অ্যাডমিনকে জানান 👉 @jubayed_j1

🤔 তাই নেওয়ার আগে ভেবে নিন। Key নেওয়ার পর নতুন Gmail এ ⏳ ২৪ ঘণ্টার Pro ট্রায়ালে সব দেখে নিতে পারবেন।""",
]

PRIVACY_VARIANTS = [
"""🔒 চিন্তা করবেন না। আপনার চ্যাট, ডায়েরি বা ব্যক্তিগত লেখা অ্যাডমিন দেখতে পারেন না। 🙈 অ্যাডমিন শুধু মোট সংখ্যা, ভার্সন এর মতো সাধারণ তথ্য দেখতে পারেন।

🛡️ আপনার তথ্য কাউকে দেওয়া হয় না।""",
]

PRICE_CHANGE_VARIANTS = [
"""💰 বর্তমানে দাম এটাই: Key ১ মাস ৫০৳, Pro ১ মাস ৯৯৳ (বাকি প্ল্যানের দাম "দাম / Key" বাটনে দেখুন)।

📢 দাম বদলালে অফিশিয়াল Telegram চ্যানেলে জানানো হবে: https://t.me/novaaiofficial062""",
]

NO_MONEY_VARIANTS = [
"""🤗 টাকা এখন হাতে না থাকাটা খুবই স্বাভাবিক, এতে লজ্জার কিছু নেই।

💡 আপনি চাইলে এখন Trial এর নিয়মটা জেনে রাখুন, টাকা হাতে আসলে তখন Key নিবেন। কোনো তাড়াহুড়া নেই। 😊""",
]

GUARANTEE_VARIANTS = [
"""🤝 আপনার ভয়টা আমি বুঝতে পারছি। 📸 Payment এর স্ক্রিনশট দেওয়ার পর অ্যাডমিন যাচাই করে আপনার Key / Pro চালু করে দেন। কোনো সমস্যা হলে অ্যাডমিনকে সরাসরি জানাতে পারবেন।

⏳ আর Key নেওয়ার পর নতুন Gmail এ ২৪ ঘণ্টার Pro ট্রায়ালে দেখে নিতে পারবেন। ✨""",
]

FEAR_VARIANTS = [
"""🤗 বুঝতে পারছি, প্রথমবার নিতে গেলে একটু ভয় লাগাটাই স্বাভাবিক। চিন্তা করবেন না 😊, আমি ধাপে ধাপে বুঝিয়ে দিচ্ছি। 👣""",
]

CONFUSED_VARIANTS = [
"""😅 কনফিউজড হয়ে যাওয়াটা খুব স্বাভাবিক। এতগুলো অপশন দেখলে সবারই এমন লাগে। চলুন সহজ করে বুঝে নিই। 💡""",
]

STUCK_VARIANTS = [
"""😮‍💨 আটকে গেলে খুব বিরক্ত লাগে, বুঝতে পারছি। চিন্তা করবেন না, এটা ২ মিনিটের ব্যাপার, ঠিক হয়ে যাবে। 💪""",
]

ANGRY_VARIANTS = [
"""😔 আপনার রাগটা আমি বুঝতে পারছি। এমন হলে সবারই রাগ লাগে। দুঃখিত, আপনার এমন অভিজ্ঞতা হয়েছে। 🙏 চলুন, সমস্যাটা ঠিক করে দিই। 🔧""",
]

SAD_VARIANTS = [
"""🥺 মন খারাপ লাগছে বুঝতে পারছি। চিন্তা করবেন না, আমি এখানে আছি। 🤗 আপনার সমস্যাটা বলুন, একসাথে সমাধান করি। 💪""",
]

WHO_VARIANTS = [
"""🤖 আমি Nova Support। আমি মানুষ না, কিন্তু Nova AI এর সব তথ্য জানি। 💡 দাম, Payment, Setup, Download, Trial - যেকোনো বিষয়ে আপনাকে মানুষের মতো করে বুঝিয়ে সাহায্য করাই আমার কাজ। 😊 কি জানতে চান বলুন।""",
]

LANGS = {"bn": "বাংলা", "en": "English", "hi": "हिन्दी", "ar": "العربية"}
LANG_NAME_EN = {"bn": "Bangla", "en": "English", "hi": "Hindi", "ar": "Arabic"}
UI = {
 "bn": {"download": "📥 Download App", "key": "🔑 দাম / Key", "pay": "💳 Payment", "trial": "🆓 Trial নিয়ম", "setup": "🛠️ Setup", "diff": "🔑 vs 👑 পার্থক্য কি?", "admin": "👨‍💼 Admin এর সাথে কথা", "lang": "🌐 ভাষা (Language)",
        "more": "👇 আরো জানতে নিচ থেকে বেছে নিন", "saved": "✅ ভাষা বাংলা করা হয়েছে। এখন থেকে সব উত্তর বাংলায় পাবেন। 😊"},
 "en": {"download": "📥 Download App", "key": "🔑 Price / Key", "pay": "💳 Payment", "trial": "🆓 Trial Rules", "setup": "🛠️ Setup", "diff": "🔑 vs 👑 Difference?", "admin": "👨‍💼 Talk to Admin", "lang": "🌐 Language",
        "more": "👇 Choose below to know more", "saved": "✅ Language set to English. You will get all replies in English from now on. 😊"},
 "hi": {"download": "📥 Download App", "key": "🔑 कीमत / Key", "pay": "💳 Payment", "trial": "🆓 Trial नियम", "setup": "🛠️ Setup", "diff": "🔑 vs 👑 अंतर क्या है?", "admin": "👨‍💼 Admin से बात", "lang": "🌐 भाषा (Language)",
        "more": "👇 और जानने के लिए नीचे से चुनें", "saved": "✅ भाषा हिन्दी कर दी गई है। अब से सारे जवाब हिन्दी में मिलेंगे। 😊"},
 "ar": {"download": "📥 تحميل التطبيق", "key": "🔑 السعر / Key", "pay": "💳 الدفع", "trial": "🆓 قواعد التجربة", "setup": "🛠️ الإعداد", "diff": "🔑 vs 👑 ما الفرق؟", "admin": "👨‍💼 تواصل مع المشرف", "lang": "🌐 اللغة (Language)",
        "more": "👇 اختر من الأسفل لمعرفة المزيد", "saved": "✅ تم تغيير اللغة إلى العربية. ستصلك جميع الردود بالعربية من الآن. 😊"},
}

def main_menu(lang="bn"):
    u = UI.get(lang, UI["bn"])
    markup = InlineKeyboardMarkup()
    markup.row(InlineKeyboardButton(u["download"], callback_data="download"))
    markup.row(InlineKeyboardButton(u["key"], callback_data="key"),
               InlineKeyboardButton(u["pay"], callback_data="pay"))
    markup.row(InlineKeyboardButton(u["trial"], callback_data="trial"),
               InlineKeyboardButton(u["setup"], callback_data="setup"))
    markup.row(InlineKeyboardButton(u["diff"], callback_data="diff"))
    markup.row(InlineKeyboardButton(u["admin"], callback_data="admin"))
    markup.row(InlineKeyboardButton(u["lang"], callback_data="lang"))
    return markup

def lang_menu():
    mk = InlineKeyboardMarkup()
    mk.row(InlineKeyboardButton("🇧🇩 বাংলা", callback_data="setlang_bn"), InlineKeyboardButton("🇬🇧 English", callback_data="setlang_en"))
    mk.row(InlineKeyboardButton("🇮🇳 हिन्दी", callback_data="setlang_hi"), InlineKeyboardButton("🇸🇦 العربية", callback_data="setlang_ar"))
    return mk

def get_lang(uid):
    try:
        l = load_users().get(str(uid), {}).get("lang", "bn")
        return l if l in LANGS else "bn"
    except Exception:
        return "bn"

def set_lang(user, lang):
    try:
        with USERS_LOCK:
            users = load_users()
            uid = str(user.id)
            if uid not in users:
                return
            users[uid]["lang"] = lang
            with open(USERS_FILE, "w", encoding="utf-8") as f:
                json.dump(users, f, ensure_ascii=False)
            BACKUP["dirty"] = True
    except Exception:
        pass

TR_CACHE = {}

def tr(text, lang):
    """Translate a ready-made Bangla text into the user's language (Groq). Falls back to the Bangla original."""
    if lang == "bn" or not text or not GROQ_KEY:
        return text
    key = (lang, text)
    if key in TR_CACHE:
        return TR_CACHE[key]
    try:
        sys_p = (f"Translate the user's message from Bangla into {LANG_NAME_EN[lang]}. Keep it natural and friendly. "
                 "Keep every emoji, the line breaks and the bullet layout. Keep links, @usernames, email addresses, phone numbers, "
                 "numbers, the ৳ sign and the words Nova AI, Key, Pro, Premium, Gmail, Trial, TikTok, Telegram, APK, Android exactly as they are. "
                 "Do not add or remove any information. Output only the translation.")
        r = requests.post("https://api.groq.com/openai/v1/chat/completions",
                          headers={"Authorization": f"Bearer {GROQ_KEY}", "Content-Type": "application/json"},
                          json={"model": "openai/gpt-oss-120b", "messages": [{"role": "system", "content": sys_p}, {"role": "user", "content": text}],
                                "temperature": 0.2, "max_tokens": 3000}, timeout=40)
        out = (r.json()["choices"][0]["message"]["content"] or "").strip()
        if out:
            if len(TR_CACHE) > 400:
                TR_CACHE.clear()
            TR_CACHE[key] = out
            return out
    except Exception:
        pass
    return text

def reply(chat_id, uid, text, tail=False):
    lang = get_lang(uid)
    out = tr(text, lang)
    if tail:
        out += "\n\n" + UI[lang]["more"]
    bot.send_message(chat_id, out, reply_markup=main_menu(lang))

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

def _hit(text, w):
    # English words match on word edges (so "pro" does not match "problem"); Bangla words match anywhere.
    if w.isascii() and w.replace(" ", "").isalpha():
        if len(w) <= 3:
            return re.search(r'(?<![a-z])' + re.escape(w) + r'(?![a-z])', text) is not None
        return re.search(r'(?<![a-z])' + re.escape(w), text) is not None
    return w in text

def has_any(text, words):
    return any(_hit(text, w) for w in words)

NOVA_KNOWLEDGE = """
Nova AI হলো একটি বাংলা-ফার্স্ট AI ভয়েস অ্যাসিস্ট্যান্ট অ্যাপ, শুধু Android ফোনের জন্য (APK)। iPhone এ চলে না।
Nova AI দিয়ে যা যা করা যায়:
- লাইভ ভয়েসে বাংলায় আবেগ দিয়ে কথা বলা, "Hey Nova" বলে ডাকা, চ্যাট করা
- মোবাইল কন্ট্রোল (অ্যাপ খোলা, সেটিংস, কাজ করানো), Pro তে গভীর কন্ট্রোল
- ওয়েবসাইট বানানো (ফ্রি দিনে ৫টি, Pro দিনে ১২টি), অ্যাপ বানানো (APK বানানো শুধু Pro)
- ছবি বানানো ও এডিট, ভিডিও এডিট (কাটা, জোড়া, গান বসানো, লেখা/সাবটাইটেল, ফিল্টার, স্পিড)
- ডায়েরি/নোট, লেখালেখি, কোডিং, পড়াশোনা, অনুবাদ
- Live Camera ও Share Screen (শুধু Pro)
- বিশেষ পার্সোনালিটি (Lover, Angry, Sulky, Sad) শুধু Pro; Pro থিম ও অরব শুধু Pro
- ভাষা: বাংলা, English, হিন্দি, ইন্দোনেশিয়ান, আরবি, উর্দু
Key ও Pro:
- Key (অ্যাপে ঢোকার জন্য): ১ মাস ৫০৳, ৩ মাস ১২০৳, ১ বছর ৩০০৳। একটি Key প্রথম যে Gmail এ ব্যবহার হয় সেটার জন্য, একটি ফোনের জন্য। Key কেনা হলে মেয়াদ যতদিন, ততদিন।
- Pro: ১ মাস ৯৯৳, ৩ মাস ১৯৯৳, ১ বছর ৪৯৯৳। Pro এর মেয়াদ যতদিন, ততদিন Key ফ্রি। Pro নিলে আলাদা Key কিনতে হয় না।
- এক Gmail একসাথে একটি ফোনেই চলে। নতুন ফোনে লগইন করলে পুরোনো ফোন লগআউট হয়।
- Payment: বিকাশ / নগদ Send Money, স্ক্রিনশট Admin @jubayed_j1 কে (বা এই বটে) দিতে হবে। Admin সাধারণত ৬ ঘণ্টার মধ্যে উত্তর দেন। সঠিক টাকা না পাঠালে Key/Pro চালু হয় না।
- Setup: Settings → Connections এ AI Key বসাতে হয়। ভিডিও TikTok এ আছে: https://www.tiktok.com/@novaai.official062?_r=1&_t=ZS-9C0LqOHjh12
- Download: Play Store বা App Store এ নেই। ডাউনলোড লিংক: https://jubayed062.github.io/nova-admin-panel/download.html । ইনস্টল করে Gmail দিয়ে লগইন করতে হয়, Key চালু থাকলে Key পেজে Key দিতে হয়।
- Trial নিয়ম: Key ছাড়া ট্রায়াল হয় না। Key নেওয়ার পর নতুন Gmail দিয়ে লগইন করলে ২৪ ঘণ্টা ফ্রি Pro ট্রায়াল, প্রতি Gmail ও ফোনে একবার। ট্রায়ালে Key ফ্রি হয় না।
- গোপনীয়তা: অ্যাডমিন চ্যাট বা ব্যক্তিগত লেখা দেখতে পারেন না, শুধু সংখ্যা ও ভার্সনের মতো সাধারণ তথ্য।
- অফিশিয়াল Telegram চ্যানেল: https://t.me/novaaiofficial062
- ফেরত বা বিশেষ ক্ষেত্রে সরাসরি Admin @jubayed_j1 অথবা jubayedking062@gmail.com
"""

def local_brain_answer(user_text):
    t = normalize(user_text)
    if has_any(t, ["এডমিন", "অ্যাডমিন", "admin"]):
        return random.choice(ADMIN_VARIANTS)
    if has_any(t, ["download", "ডাউনলোড", "নামাব", "নামাবো", "কই পাব", "কোথায় পাব", "play store", "app store", "প্লে স্টোর", "অ্যাপ কই", "app কই"]):
        return random.choice(DOWNLOAD_VARIANTS).format(download=DOWNLOAD_LINK)
    if has_any(t, ["কি কি", "কি করতে", "কি করা", "কি কাজ", "কি হবে", "কি পাবো", "কি সুবিধা", "কি ফিচার", "কি আছে", "করতে পারবো", "করতে পারব", "করা যায়", "দিয়ে কি", "কি কি করতে", "কি কি করা", "কাজ কি"]):
        return """🤖 Nova AI দিয়ে আপনি অনেক কিছু করতে পারবেন। এটা শুধু চ্যাট করার অ্যাপ না।

লাইভ ভয়েস: বাংলায় আবেগ দিয়ে কথা বলা, "Hey Nova" বলে ডাকা।
মোবাইল কন্ট্রোল: মোবাইলের অনেক কাজ AI দিয়ে করাতে পারবেন।
অ্যাপ ও ওয়েবসাইট বানানো: আইডিয়া বললেই বানিয়ে দিবে। কোড জানা লাগবে না।
ছবি ও ভিডিও: ছবি বানানো ও এডিট, ভিডিও কাটা, জোড়া, গান বসানো, লেখা ও সাবটাইটেল।
আরো যা পারবেন: ডায়েরি, গল্প, ক্যাপশন, স্ক্রিপ্ট, CV, অ্যাসাইনমেন্ট, কোডিং, পড়াশোনা, অনুবাদ

Key: অ্যাপে ঢোকার টিকিট (৩০/৯০/৩৬৫ দিন)
Pro: সব Pro ফিচার (বিশেষ পার্সোনালিটি, Pro থিম, গভীর ফোন কন্ট্রোল, Live Camera, Share Screen, বেশি ওয়েবসাইট বানানো, APK বানানো), সাথে Pro এর মেয়াদ পর্যন্ত Key ফ্রি"""
    if has_any(t, ["অ্যাপ", "app", "এপ"]):
        return """📱 হ্যাঁ, Nova AI দিয়ে অ্যাপ বানানো যায়। আপনি শুধু বলবেন কেমন অ্যাপ চান - AI সেটা বানিয়ে দিবে। কোড জানা লাগবে না। অ্যাপের APK বানানো শুধু Pro তে পাওয়া যায়, আর Pro এর মেয়াদ পর্যন্ত Key ফ্রি।"""
    if has_any(t, ["ওয়েবসাইট", "website", "ওয়েব"]):
        return """🌐 হ্যাঁ, Nova AI দিয়ে ওয়েবসাইট বানানো যায়। বিজনেস, পার্সোনাল পোর্টফোলিও - যেকোনো ওয়েবসাইট আইডিয়া বললেই বানিয়ে দিবে। দিনে ৫টি ফ্রি, Pro তে দিনে ১২টি।"""
    if has_any(t, ["ডায়েরি", "diary", "ডায়রি", "নোট", "সেভ"]):
        return """📓 হ্যাঁ, Nova AI তে ডায়েরি লেখা যায়। আপনার মনের কথা, দিনের ঘটনা, নোট - সব লিখে রাখতে পারবেন। আপনার ব্যক্তিগত লেখা অ্যাডমিন দেখতে পারেন না।"""
    if has_any(t, ["মোবাইল", "কন্ট্রোল", "control"]):
        return """📱 হ্যাঁ, Nova AI দিয়ে মোবাইল কন্ট্রোলের অনেক কাজ করা যায় (অ্যাপ খোলা, সেটিংস, কাজ করানো)। গভীর কন্ট্রোল (Smart vision, লম্বা কাজ) শুধু Pro তে।"""
    if has_any(t, ["কেন নিব", "কেন নেব", "লাভ কি", "কেন নেওয়া"]):
        return "🎁 Pro নিলে আপনার লাভ হলো - বিশেষ পার্সোনালিটি, Pro থিম ও অরব, গভীর ফোন কন্ট্রোল, Live Camera, Share Screen, দিনে ১২টি ওয়েবসাইট বানানো, APK বানানো খুলে যাবে, আর Pro এর মেয়াদ পর্যন্ত Key এর জন্য আলাদা টাকা দিতে হবে না।"
    if has_any(t, ["এটা কি", "এইটা কি", "নোভা কি", "nova কি", "কিসের", "কোন অ্যাপ"]):
        return "🤖 Nova AI হলো একটি বাংলা-ফার্স্ট AI ভয়েস অ্যাসিস্ট্যান্ট অ্যাপ। এটা দিয়ে লাইভ ভয়েসে কথা বলা, অ্যাপ ও ওয়েবসাইট বানানো, ছবি ও ভিডিও এডিট, ডায়েরি, মোবাইল কন্ট্রোল, লেখালেখি, পড়াশোনা - সব করা যায়। শুধু Android এর জন্য। এই অ্যাপ Play Store বা App Store এ নেই, ডাউনলোড লিংক থেকে নিতে হয়।"
    return None

OFFTOPIC = "\x00OFFTOPIC"

def ask_groq(user_text, uid=None, lang="bn"):
    if not GROQ_KEY:
        return None
    try:
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {"Authorization": f"Bearer {GROQ_KEY}", "Content-Type": "application/json"}
        if lang == "bn":
            lang_rule = 'বাংলায়, "আপনি" বলে কথা বলো।'
        else:
            lang_rule = f"Reply ONLY in {LANG_NAME_EN[lang]} (polite form), whatever language the user writes in. The facts below are in Bangla: translate them faithfully, and keep numbers, ৳ prices, links and @usernames exactly."
        system = f"""তুমি Nova AI এর Nova Support। {lang_rule} কখনো নিজেকে ChatGPT / Gemini / Google / GPT / Groq বলবে না। ইউজার যা জিজ্ঞেস করেছে ঠিক সেটারই উত্তর দিবে। আগের কথোপকথন মনে রেখে উত্তর দিবে।
সবচেয়ে জরুরি নিয়ম:
- কখনো **, ###, ## দিয়ে লিখবে না। শুধু সাধারণ লেখা দিবে।
- Nova AI শুধু Android ফোনের অ্যাপ, iPhone এ চলে না। অ্যাপ Play Store / App Store এ নেই, এইটা কখনো ভুল বলবে না। ডাউনলোড লিংক: https://jubayed062.github.io/nova-admin-panel/download.html
- Key ছাড়া Free Trial হয় না। আগে Key কিনতে হবে, তারপর নতুন Gmail দিয়ে Login করলে ২৪ ঘণ্টা ফ্রি Pro ট্রায়াল পাওয়া যাবে (প্রতি Gmail ও ফোনে একবার)। কখনো "ফ্রিতে Trial নিন" বলবে না।
- Key মানে অ্যাপে ঢোকার টিকিট। Pro মানে সব Pro ফিচার। "বেশি সময়" Pro এর সুবিধা না, মেয়াদ প্ল্যান অনুযায়ী। Pro নিলে Pro এর মেয়াদ পর্যন্ত Key ফ্রি।
- অনুমানে কোনো লিংক, নাম্বার, দাম, ফিচার বা নিয়ম বানাবে না। নিচের সঠিক তথ্যে না থাকলে বলবে "এটা নিশ্চিত না, অ্যাডমিনকে জিজ্ঞেস করুন @jubayed_j1"।
- দাম, মেয়াদ বা কোনো প্রতিশ্রুতি (ফেরত, দাম কখনো বাড়বে না ইত্যাদি) নিজে থেকে দিবে না।
- উত্তর ছোট ও পরিষ্কার রাখবে।
- তুমি শুধুই Nova AI অ্যাপ নিয়ে কথা বলবে: এর ফিচার, Key, Pro, দাম, Payment, Setup, Download, Trial, Admin এর সাথে যোগাযোগ, গোপনীয়তা, অ্যাপ ব্যবহারের সমস্যা। এর বাইরে কিছুই না।
- সালাম, "কেমন আছেন", ধন্যবাদ জাতীয় ছোট ভদ্রতার কথায় এক-দুই লাইনে ছোট উত্তর দিয়ে Nova AI নিয়ে কী জানতে চান সেটা জিজ্ঞেস করবে।
- ইউজারের মেসেজ যদি Nova AI এর বিষয়ের বাইরে হয় (গল্প, আড্ডা, সাধারণ জ্ঞান, পড়াশোনা, কনটেন্ট/ক্যারিয়ার/স্বাস্থ্য/আইন/রাজনীতি/কোডিং পরামর্শ, জোকস, অন্য অ্যাপ বা অন্য কোনো বিষয়), তাহলে কোনো উত্তর না দিয়ে শুধু একটি শব্দ লিখবে: OFFTOPIC (আর কিছুই লিখবে না)। "গল্প করবে?" বা "আমার সাথে কথা বলবে?" জাতীয় আমন্ত্রণেও শুধু OFFTOPIC।- উত্তর সুন্দর করে সাজাবে: শুরুতে লেখার ভাবের সাথে মানানসই একটা ইমোজি দিবে (যেমন 😊 🎉 💡 🔑 💳 📥 🛠️ 🤝), আর আলাদা আলাদা পয়েন্টের শুরুতে ছোট মানানসই ইমোজি দিবে। পুরো উত্তরে মোট ৩–৬টার বেশি ইমোজি দিবে না, অপ্রাসঙ্গিক ইমোজি দিবে না।
=== সঠিক তথ্য ===
{NOVA_KNOWLEDGE}"""
        messages = [{"role": "system", "content": system}]
        if uid is not None:
            messages += HISTORY.get(uid, [])[-6:]
        messages.append({"role": "user", "content": user_text})
        payload = {"model": "openai/gpt-oss-120b", "messages": messages, "temperature": 0.6, "max_tokens": 900}
        r = requests.post(url, headers=headers, json=payload, timeout=30)
        data = r.json()
        if 'choices' in data and len(data['choices']) > 0:
            out = clean_reply(data['choices'][0]['message']['content'] or "")
            if out.strip().upper().startswith("OFFTOPIC"):
                return OFFTOPIC
            return out or None
        return None
    except:
        return None

def ask_ai(user_text, uid=None):
    lang = get_lang(uid) if uid is not None else "bn"
    groq_reply = ask_groq(user_text, uid, lang)
    if groq_reply == OFFTOPIC:
        return tr("🙏 দুঃখিত, আমি শুধু Nova AI সম্পর্কে সাহায্য করতে পারি। 🤖 Nova AI এর ফিচার, 🔑 Key, 👑 Pro, 💰 দাম, 💳 Payment, 🛠️ Setup বা 📥 Download নিয়ে কিছু জানতে চাইলে নিচ থেকে বেছে নিন, অথবা লিখে প্রশ্ন করুন। 😊", lang)
    if groq_reply:
        remember(uid, "user", user_text)
        remember(uid, "assistant", groq_reply)
        return groq_reply
    lb = local_brain_answer(user_text)
    return tr(lb, lang) if lb else None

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
    reply(m.chat.id, m.from_user.id, f"{greet}\n\n{welcome}")

@bot.message_handler(commands=['check'])
def check_ai(m):
    if not is_admin(m.from_user.id):
        return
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

@bot.message_handler(commands=['stats'])
def stats_cmd(m):
    if not is_admin(m.from_user.id):
        return
    users = load_users()
    today = datetime.datetime.now().strftime("%d %b %Y")
    joined = sum(1 for u in users.values() if u.get("join_date") == today)
    active = sum(1 for u in users.values() if str(u.get("last_active", "")).startswith(today))
    counts = {}
    for u in users.values():
        k = u.get("interest") or "—"
        counts[k] = counts.get(k, 0) + 1
    lines = [f"📊 মোট ব্যবহারকারী: {len(users)}", f"🆕 আজ নতুন: {joined}", f"🟢 আজ সক্রিয়: {active}", "", "🎯 আগ্রহ অনুযায়ী:"]
    for k, v in sorted(counts.items(), key=lambda x: -x[1]):
        lines.append(f"- {k}: {v}")
    bot.send_message(m.chat.id, "\n".join(lines))

@bot.message_handler(commands=['broadcast'])
def broadcast_cmd(m):
    if not is_admin(m.from_user.id):
        return
    msg = (m.text or "").partition(" ")[2].strip()
    if not msg:
        bot.send_message(m.chat.id, "ব্যবহার: /broadcast আপনার মেসেজ")
        return
    BROADCAST_PENDING[m.from_user.id] = msg
    mk = InlineKeyboardMarkup()
    mk.row(InlineKeyboardButton("✅ সবাইকে পাঠাও", callback_data="bc_yes"), InlineKeyboardButton("❌ বাতিল", callback_data="bc_no"))
    bot.send_message(m.chat.id, f"এই মেসেজ {len(load_users())} জনকে যাবে:\n\n{msg}", reply_markup=mk)

def _do_broadcast(text, admin_chat):
    users = load_users()
    ok = 0
    fail = 0
    for u in list(users.values()):
        try:
            bot.send_message(u.get("id"), text)
            ok += 1
        except:
            fail += 1
        time.sleep(0.07)
    try:
        bot.send_message(admin_chat, f"✅ পাঠানো হয়েছে: {ok} জন, ব্যর্থ: {fail} জন")
    except:
        pass

@bot.callback_query_handler(func=lambda c: c.data in ("bc_yes", "bc_no"))
def broadcast_buttons(c):
    if not is_admin(c.from_user.id):
        bot.answer_callback_query(c.id)
        return
    msg = BROADCAST_PENDING.pop(c.from_user.id, None)
    clear_old_buttons(c.message.chat.id, c.message.message_id)
    if c.data == "bc_yes" and msg:
        bot.send_message(c.message.chat.id, "পাঠানো শুরু হচ্ছে...")
        threading.Thread(target=_do_broadcast, args=(msg, c.message.chat.id)).start()
    else:
        bot.send_message(c.message.chat.id, "বাতিল করা হয়েছে।")
    bot.answer_callback_query(c.id)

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


def admin_route(m):
    """Admin messages go to ONE user when the admin pressed the reply button, or used Telegram's Reply on a notice."""
    if not is_admin(m.from_user.id):
        return False
    target = None
    rt = getattr(m, "reply_to_message", None)
    if rt is not None:
        target = REPLY_MAP.get(rt.message_id)
        if not target:
            mt = re.search(r"🆔\s*(\d{5,})", (rt.text or ""))
            if mt:
                target = int(mt.group(1))
    via_button = False
    if not target and ADMIN_TARGET["uid"] and time.time() - ADMIN_TARGET["t"] < 600:
        target = ADMIN_TARGET["uid"]
        via_button = True
    if not target:
        return False
    try:
        bot.copy_message(target, m.chat.id, m.message_id)
        bot.send_message(m.chat.id, "✅ পাঠানো হয়েছে (শুধু ওই ইউজারকে)।")
    except Exception as e:
        bot.send_message(m.chat.id, "❌ পাঠানো যায়নি (ইউজার বট ব্লক করে থাকতে পারে)।")
    if via_button:
        ADMIN_TARGET["uid"] = None
    return True

@bot.callback_query_handler(func=lambda c: c.data.startswith("rep_"))
def reply_target_button(c):
    if not is_admin(c.from_user.id):
        bot.answer_callback_query(c.id)
        return
    if c.data == "rep_cancel":
        ADMIN_TARGET["uid"] = None
        bot.send_message(c.message.chat.id, "বাতিল করা হয়েছে।")
        bot.answer_callback_query(c.id)
        return
    try:
        uid = int(c.data.split("_", 1)[1])
    except Exception:
        bot.answer_callback_query(c.id)
        return
    ADMIN_TARGET["uid"] = uid
    ADMIN_TARGET["t"] = time.time()
    u = load_users().get(str(uid), {})
    name = f"{u.get('first_name','')} {u.get('last_name','')}".strip() or str(uid)
    ck = InlineKeyboardMarkup()
    ck.row(InlineKeyboardButton("❌ বাতিল", callback_data="rep_cancel"))
    bot.send_message(c.message.chat.id, f"✍️ এখন আপনি যা পাঠাবেন (লেখা / ছবি / ফাইল) শুধু {name} পাবেন। ১০ মিনিটের মধ্যে একটি মেসেজ পাঠান।", reply_markup=ck)
    bot.answer_callback_query(c.id)

@bot.callback_query_handler(func=lambda c: True)
def buttons(c):
    if c.data.startswith("userlist_") or c.data.startswith("user_"):
        return
    save_user(c.from_user, c.data)
    clear_old_buttons(c.message.chat.id, c.message.message_id)
    uid = c.from_user.id
    chat = c.message.chat.id
    if c.data == "download":
        reply(chat, uid, random.choice(DOWNLOAD_VARIANTS).format(download=DOWNLOAD_LINK))
    elif c.data == "key":
        reply(chat, uid, random.choice(KEY_VARIANTS))
    elif c.data == "pay":
        reply(chat, uid, random.choice(PAYMENT_VARIANTS))
    elif c.data == "trial":
        reply(chat, uid, random.choice(TRIAL_VARIANTS))
    elif c.data == "setup":
        reply(chat, uid, random.choice(SETUP_VARIANTS).format(link=TIKTOK_LINK))
    elif c.data == "diff":
        reply(chat, uid, random.choice(DIFFERENCE_VARIANTS))
    elif c.data == "admin":
        reply(chat, uid, random.choice(ADMIN_VARIANTS))
    elif c.data == "lang":
        bot.send_message(chat, "🌐 ভাষা বেছে নিন\nChoose your language\nभाषा चुनें\nاختر لغتك", reply_markup=lang_menu())
    elif c.data.startswith("setlang_"):
        l = c.data.split("_", 1)[1]
        if l in LANGS:
            set_lang(c.from_user, l)
            bot.send_message(chat, UI[l]["saved"], reply_markup=main_menu(l))
    bot.answer_callback_query(c.id)

@bot.message_handler(func=lambda m: True, content_types=['text'])
def handle_all(m):
    if not m.text:
        return
    if admin_route(m):
        return
    if rate_limited(m.from_user.id):
        return
    save_user(m.from_user, m.text)
    raw = m.text
    text = normalize(raw)
    try:
        bot.send_chat_action(m.chat.id, 'typing')
    except:
        pass
    lang = get_lang(m.from_user.id)
    ai_reply = ask_ai(raw, m.from_user.id)
    if ai_reply:
        bot.send_message(m.chat.id, ai_reply + "\n\n" + UI[lang]["more"], reply_markup=main_menu(lang))
        return
    fb = fallback_reply(text)
    if fb:
        reply(m.chat.id, m.from_user.id, fb)
        return
    reply(m.chat.id, m.from_user.id, "😊 ভালো প্রশ্ন করেছেন! Nova AI দিয়ে আপনি বেসিক ব্যবহার করতে পারবেন 🔑 Key দিয়ে, আর সব Premium সুবিধা পাবেন 👑 Pro দিয়ে। Pro নিলে Key ফ্রি। 🎁\n\n💡 আপনি কি দাম জানতে চান, নাকি Pro এর সুবিধা জানতে চান বলুন, আমি খুলে বলছি।")

@bot.message_handler(content_types=['photo', 'sticker', 'voice', 'video', 'document', 'audio'])
def handle_media(m):
    if admin_route(m):
        return
    save_user(m.from_user, m.caption or "ছবি / ফাইল পাঠিয়েছে")
    # Photos and files (for example a payment screenshot) are passed on to the admin, at most once every 20 seconds per person.
    if m.content_type in ("photo", "document") and not is_admin(m.from_user.id):
        now = time.time()
        if now - MEDIA_LAST.get(m.from_user.id, 0) > 20:
            MEDIA_LAST[m.from_user.id] = now
            try:
                fwd = bot.forward_message(ADMIN_TELEGRAM_ID, m.chat.id, m.message_id)
                u = m.from_user
                name = f"{u.first_name or ''} {u.last_name or ''}".strip() or "নাম নেই"
                uname = f"@{u.username}" if u.username else "(username নেই)"
                rk = InlineKeyboardMarkup()
                rk.row(InlineKeyboardButton("✉️ শুধু এই ইউজারকে উত্তর দাও", callback_data=f"rep_{u.id}"))
                note = bot.send_message(ADMIN_TELEGRAM_ID, f"📩 ফাইল/স্ক্রিনশট এসেছে\n👤 {name} {uname}\n🆔 {u.id}\n📝 {m.caption or '(ক্যাপশন নেই)'}\n\n💡 উপরের বাটন চাপুন, অথবা এই মেসেজে Telegram এর Reply দিয়ে লিখুন। সবাইকে পাঠাতে /broadcast লিখুন।", reply_markup=rk)
                REPLY_MAP[fwd.message_id] = u.id
                REPLY_MAP[note.message_id] = u.id
                reply(m.chat.id, m.from_user.id, "📩 ছবি / ফাইল অ্যাডমিনকে পৌঁছে দিয়েছি। ✅ Payment এর স্ক্রিনশট হলে অ্যাডমিন যাচাই করে জানাবেন (সাধারণত ৬ ঘণ্টার মধ্যে) ⏰। অন্য কোনো প্রশ্ন থাকলে লিখে পাঠান ✍️")
                return
            except:
                pass
    reply(m.chat.id, m.from_user.id, "📎 ছবি / ফাইল পেয়েছি। ✍️ আপনার প্রশ্নটা লিখে পাঠান, আমি বুঝিয়ে দিচ্ছি। 😊")

app = Flask(__name__)
@app.route('/')
def home():
    return "Bot is Running!"

@app.route('/health')
def health():
    return f"ok restarts={BOT_STATE['restarts']} last_error={BOT_STATE['last_error']}"

# ===== User data backup: Render's disk is erased on every deploy, so users.json is kept
# as a file pinned in the admin's own chat with the bot, and restored from there at start. =====
def restore_users():
    try:
        if os.path.exists(USERS_FILE) and load_users():
            return
        pm = bot.get_chat(ADMIN_TELEGRAM_ID).pinned_message
        if pm and pm.document and pm.document.file_name == USERS_FILE:
            fi = bot.get_file(pm.document.file_id)
            data = bot.download_file(fi.file_path)
            json.loads(data.decode("utf-8"))
            with open(USERS_FILE, "wb") as f:
                f.write(data)
            BACKUP["msg_id"] = pm.message_id
            print("users restored from backup", flush=True)
    except Exception as e:
        print("restore failed:", repr(e), flush=True)

def backup_users():
    try:
        with USERS_LOCK:
            if not os.path.exists(USERS_FILE):
                return
            with open(USERS_FILE, "rb") as f:
                raw = f.read()
        if len(load_users()) == 0:
            return
        import io
        buf = io.BytesIO(raw)
        buf.name = USERS_FILE
        sent = bot.send_document(ADMIN_TELEGRAM_ID, buf, caption="🗂 User data backup (auto). Do not delete.", disable_notification=True)
        try:
            bot.pin_chat_message(ADMIN_TELEGRAM_ID, sent.message_id, disable_notification=True)
        except Exception:
            pass
        old_id = BACKUP.get("msg_id")
        if old_id:
            try:
                bot.delete_message(ADMIN_TELEGRAM_ID, old_id)
            except Exception:
                pass
        for extra in (sent.message_id + 1,):
            try:
                bot.delete_message(ADMIN_TELEGRAM_ID, extra)  # the "pinned" notice
            except Exception:
                pass
        BACKUP["msg_id"] = sent.message_id
    except Exception as e:
        BACKUP["dirty"] = True
        print("backup failed:", repr(e), flush=True)

def backup_loop():
    while True:
        time.sleep(300)
        if BACKUP["dirty"]:
            BACKUP["dirty"] = False
            backup_users()

restore_users()
threading.Thread(target=backup_loop, daemon=True).start()

BOT_STATE = {"restarts": 0, "last_error": "", "last_start": 0}

def run_bot():
    # If polling stops for any reason (network error, Telegram 409 conflict, etc.), start it again by itself.
    while True:
        try:
            BOT_STATE["last_start"] = time.time()
            try:
                bot.remove_webhook()
            except Exception:
                pass
            bot.infinity_polling(timeout=30, long_polling_timeout=30, skip_pending=False)
        except BaseException as e:
            BOT_STATE["last_error"] = repr(e)[:200]
            print("polling stopped:", repr(e), flush=True)
        BOT_STATE["restarts"] += 1
        time.sleep(5)

threading.Thread(target=run_bot, daemon=True).start()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
