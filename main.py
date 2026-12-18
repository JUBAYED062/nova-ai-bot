# ⚠️ PROTECTED CODE: নিচের বিদ্যমান কোড, ফাংশন ও Backup/Restore সিস্টেম (users.json, restore_users, backup_users, backup_loop) কোনোভাবে পরিবর্তন করা যাবে না। শুধু নতুন ফিচার আলাদা অংশে যোগ হবে।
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

💎 Pro Plus প্ল্যান (Pro এর সবকিছু + আরও):
• 📅 ১ মাস - ২৯৯৳
• 📅 ৩ মাস - ৫৯৯৳
• 📅 ১ বছর - ৯৯৯৳

🎁 Pro নিলে যতদিনের Pro, ততদিন Key সম্পূর্ণ ফ্রি। Pro Plus নিলেও আলাদা Key লাগে না।
📱 একটি Key একটি Gmail ও একটি ফোনের জন্য।
⚠️ ফ্রি ট্রায়াল ছাড়া Key, Pro বা Pro Plus ছাড়া অ্যাপে ঢোকা যায় না।""",
"""💎 Nova AI এর প্ল্যান সমূহ

🔑 Key:
১ মাস ৫০৳ | ৩ মাস ১২০৳ | ১ বছর ৩০০৳

👑 Pro:
১ মাস ৯৯৳ | ৩ মাস ১৯৯৳ | ১ বছর ৪৯৯৳

💎 Pro Plus (Pro এর সবকিছু আছে):
১ মাস ২৯৯৳ | ৩ মাস ৫৯৯৳ | ১ বছর ৯৯৯৳

🎁 বিশেষ সুবিধা: Pro নিলে যতদিনের Pro নিবেন, ততদিনের জন্য Key ফ্রি পেয়ে যাবেন। Pro Plus চাবি ছাড়াই অ্যাপ খোলে।
📧 একটি Key প্রথমে যে Gmail দিয়ে ব্যবহার হবে সেই Gmail এর জন্য, আর একটি ফোনের জন্য।
⚠️ ফ্রি ট্রায়াল বাদে Key, Pro বা Pro Plus ছাড়া অ্যাপের ভিতরে ঢোকার আর কোনো উপায় নেই।""",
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

⏳ দুই ধরনের ফ্রি ট্রায়াল আছে:
🔑 ৬ ঘণ্টার Key ট্রায়াল
👑 ২৪ ঘণ্টার (১ দিন) Pro ট্রায়াল

☝️ দুটো মিলিয়ে এক Gmail ও এক ফোনে মোট একবারই পাওয়া যায়। একটা মোবাইল বা একটা Gmail এ একবার ট্রায়াল ব্যবহার করলে ওই মোবাইল বা ওই Gmail এ আর কোনো ট্রায়াল পাওয়া যাবে না।

🚫 ফ্রি ট্রায়াল বাদে Key, Pro বা Pro Plus ছাড়া অ্যাপের ভিতরে ঢোকা যায় না।

💬 Key নিতে চাইলে দাম দেখুন বা অ্যাডমিনকে জানান 👉 @jubayed_j1""",
"""⏳ ফ্রি ট্রায়াল: ৬ ঘণ্টার Key ট্রায়াল ও ২৪ ঘণ্টার Pro ট্রায়াল! 🆓

📌 শর্ত ২টি:
1️⃣ এক মোবাইলে একবারই।
2️⃣ এক Gmail এ একবারই।

⚠️ দুই ধরনের ট্রায়াল মিলিয়ে মোট একবার। মোবাইল বা Gmail যেকোনো একটাতে একবার নিলে ওই মোবাইল বা ওই Gmail এ আর ট্রায়াল মিলবে না।

🔒 ট্রায়াল ছাড়া অ্যাপে ঢুকতে হলে Key, Pro বা Pro Plus লাগবে।

😊 ট্রায়াল ব্যবহার করে দেখুন, ভালো লাগলে এরপর Key, Pro বা Pro Plus নিতে পারবেন।""",
]

DIFFERENCE_VARIANTS = [
"""🔑 Key vs 👑 Pro vs 💎 Pro Plus - পার্থক্য কি? 🤔

🔑 শুধু Key:
• 🎫 অ্যাপে ঢোকার টিকিট (৩০ / ৯০ / ৩৬৫ দিন)
• ✅ সাধারণ ফিচারগুলো চলবে: চ্যাট 💬, ভয়েস 🎙️, ওয়েবসাইট বানানো 🌐 (দিনে ৫টি) ইত্যাদি

👑 Pro নিলে:
• 🌟 সব Pro ফিচার: বিশেষ পার্সোনালিটি (Lover, Angry, Sulky, Sad) 🎭, Pro থিম ও অরব 🎨, ফোনের গভীর কন্ট্রোল 📱, Live Camera 📷, Share Screen 🖥️, ওয়েবসাইট বানানো দিনে ১২টি 🌐, App Maker দিয়ে দিনে ২টি অ্যাপ (APK) বিল্ড 📦
• 🎁 Pro এর মেয়াদ যতদিন, Key ততদিন ফ্রি। আলাদা Key কিনতে হবে না

💎 Pro Plus নিলে:
• ✅ Pro এর সবকিছু, সাথে App Maker দিয়ে দিনে ৫টি অ্যাপ (APK) বিল্ড, সকালের ব্রিফিং ☀️, অটো-রিপ্লাই 💬 (WhatsApp, Messenger, Telegram ইত্যাদিতে)
• 🎁 চাবি ছাড়াই অ্যাপ খোলে
• 📌 Pro Plus নিলে Pro-ও পাওয়া যায়""",
"""🔑 vs 👑 vs 💎 কোনটা আপনার জন্য ভালো? 🤔

🔑 শুধু Key: অ্যাপে ঢুকে সাধারণ ফিচারগুলো ব্যবহারের জন্য।

👑 Pro: সম্পূর্ণ সুবিধা চাইলে Pro। 🌟 সব Pro ফিচার (বিশেষ পার্সোনালিটি 🎭, Pro থিম/অরব 🎨, ফোনের গভীর কন্ট্রোল 📱, Live Camera 📷, Share Screen 🖥️, বেশি ওয়েবসাইট বানানো 🌐, দিনে ২টি অ্যাপ বিল্ড 📦), সাথে Pro এর মেয়াদ পর্যন্ত Key ফ্রি 🎁

💎 Pro Plus: Pro এর সবকিছু + দিনে ৫টি অ্যাপ বিল্ড 📦, সকালের ব্রিফিং ☀️, অটো-রিপ্লাই 💬। চাবি ছাড়াই অ্যাপ খোলে।""",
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
অ্যাপে ঢোকার নিয়ম (খুব জরুরি): ফ্রি ট্রায়াল বাদে চাবি (Key), Pro বা Pro Plus ছাড়া অ্যাপের ভিতরে ঢোকার আর কোনো উপায় নেই। Pro বা Pro Plus থাকলে আলাদা Key লাগে না। সাধারণ ইউজারের জন্য সার্ভারে পৌঁছানো না গেলে অ্যাপ বন্ধ হয়ে যায়।
Nova AI দিয়ে যা যা করা যায়:
- লাইভ ভয়েসে বাংলায় আবেগ দিয়ে কথা বলা, "Hey Nova" বলে ডাকা, চ্যাট করা
- মোবাইল কন্ট্রোল (অ্যাপ খোলা, সেটিংস, কাজ করানো), Pro তে গভীর কন্ট্রোল
- ওয়েবসাইট বানানো (Pro ছাড়া দিনে ৫টি, Pro দিনে ১২টি), App Maker দিয়ে অ্যাপ (APK) বানানো (নিচে বিস্তারিত)
- ছবি বানানো ও এডিট, ভিডিও এডিট (কাটা, জোড়া, গান বসানো, লেখা/সাবটাইটেল, ফিল্টার, স্পিড)
- ডায়েরি/নোট, লেখালেখি, কোডিং, পড়াশোনা, অনুবাদ
- Live Camera ও Share Screen (Pro ও Pro Plus)
- বিশেষ পার্সোনালিটি (Lover, Angry, Sulky অর্থাৎ অভিমানী, Sad) Live voice এ, খুব তীব্র ও বাস্তবসম্মত; Pro থিম ও অরব। এগুলো Pro ও Pro Plus এ
- ভাষা: বাংলা, English, হিন্দি, ইন্দোনেশিয়ান, আরবি, উর্দু। Settings → চেহারা ও ভাষা অনুযায়ী Nova উত্তর ও কথা বলে; ভাষা সব Gmail এ একই থাকে
প্ল্যান ও দাম (BDT):
- Key (অ্যাপে ঢোকার জন্য): ৩০ দিন ৫০৳, ৯০ দিন ১২০৳, ৩৬৫ দিন ৩০০৳। একটি Key প্রথম যে Gmail এ ব্যবহার হয় সেটার সাথে বাঁধা, এক Key এক ফোনে। Key কেনা হলে মেয়াদ যতদিন, ততদিন।
- Pro: ৩০ দিন ৯৯৳, ৯০ দিন ১৯৯৳, ৩৬৫ দিন ৪৯৯৳। Pro এর মেয়াদ যতদিন, ততদিন Key ফ্রি। Pro নিলে আলাদা Key কিনতে হয় না।
- Pro Plus: ৩০ দিন ২৯৯৳, ৯০ দিন ৫৯৯৳, ৩৬৫ দিন ৯৯৯৳। Pro Plus এ Pro এর সবকিছু আছে। Pro Plus ও চাবি ছাড়াই অ্যাপ খোলে।
- Pro Plus নিলে Pro-ও পাওয়া যায়। অ্যাডমিন Pro বা Pro Plus এর একটা তুললে অন্যটা যায় না। চাবিও আলাদা: Pro/Pro Plus তুললে চাবি যায় না।
- এক Gmail একসাথে একটি ফোনেই চলে। নতুন ফোনে লগইন করলে পুরোনো ফোন লগআউট হয়।
- কিনতে: Telegram @jubayed_j1 বা jubayedking062@gmail.com, সাথে অ্যাপের "Your ID" পাঠাতে হয়।
- Payment: বিকাশ / নগদ Send Money, স্ক্রিনশট Admin @jubayed_j1 কে (বা এই বটে) দিতে হবে। Admin সাধারণত ৬ ঘণ্টার মধ্যে উত্তর দেন। সঠিক টাকা না পাঠালে Key/Pro/Pro Plus চালু হয় না।
- Setup: Settings → Connections এ AI Key বসাতে হয়। ভিডিও TikTok এ আছে: https://www.tiktok.com/@novaai.official062?_r=1&_t=ZS-9C0LqOHjh12
- Download: Play Store বা App Store এ নেই। ডাউনলোড লিংক: https://jubayed062.github.io/nova-admin-panel/download.html । ইনস্টল করে Gmail দিয়ে লগইন করতে হয়, Key চালু থাকলে Key পেজে Key দিতে হয়।
- ফ্রি ট্রায়াল: ৬ ঘণ্টার Key ট্রায়াল ও ২৪ ঘণ্টার Pro ট্রায়াল, দুটো মিলিয়ে এক Gmail ও এক ফোনে মোট একবারই। ৬ ঘণ্টার Key ট্রায়ালের শর্ত: এক মোবাইলে একবার ও এক Gmail এ একবার। মোবাইল বা Gmail যেকোনো একটাতে একবার ব্যবহার করলে ওই মোবাইল বা ওই Gmail এ আর কোনো ট্রায়াল পাওয়া যাবে না। ২৪ ঘণ্টার Pro ট্রায়াল: Key নেওয়ার পর নতুন Gmail দিয়ে লগইন করলে, প্রতি Gmail ও ফোনে একবার। Pro ট্রায়ালে Key ফ্রি হয় না। ট্রায়াল কীভাবে চালু করতে হয় তা তথ্যে নেই, জিজ্ঞেস করলে বলবে "এটা নিশ্চিত না, অ্যাডমিনকে জিজ্ঞেস করুন @jubayed_j1"।
- গোপনীয়তা: অ্যাডমিন চ্যাট বা ব্যক্তিগত লেখা দেখতে পারেন না, শুধু সংখ্যা ও ভার্সনের মতো সাধারণ তথ্য।
- অফিশিয়াল Telegram চ্যানেল: https://t.me/novaaiofficial062
- ফেরত বা বিশেষ ক্ষেত্রে সরাসরি Admin @jubayed_j1 অথবা jubayedking062@gmail.com
নতুন ফিচার (v1.9.5 এর পরে, এখন অ্যাপে আছে; ভবিষ্যতের ফিচার নিয়ে কিছু বলবে না):
- App Maker (Pro Plus এর ফিচার): বললেই আসল অ্যাপ (APK) বানায়, সার্ভারে বিল্ড হয়। ছবি যোগ করা যায়; অ্যাপ বন্ধ করলেও কাজ চলে ও আবার ফেরে; নমুনা আইডিয়ার বাটন; বানানো অ্যাপ শেয়ার; ব্যর্থ হলে "Try again"; আগের ভার্সনে ফেরা; "স্ক্রিনশটের মতো বানাও"। দিনে Pro তে ২টা, Pro Plus এ ৫টা বিল্ড; ফ্রি পারে না।
- চ্যাটে ভিডিও পাঠিয়ে প্রশ্ন করা: Nova ছবি ও (প্রথম ৯০ সেকেন্ডের) শব্দ বুঝে উত্তর দেয় (Gemini/Groq Key লাগে)।
- লিংক পড়া: চ্যাটে বা Live voice এ লিংক দিলে Nova পেজ পড়ে বলে।
- কন্টাক্ট/চ্যাট নামে খোঁজা: ডাকনামে ডাকা যায় (মা = Ma/Mom/Mother)। Telegram/WhatsApp চ্যাট খোঁজা ঠিক করা হয়েছে; মেসেজ বক্সে ভুল করে টাইপ করে না।
- YouTube: গান খুললে বিজ্ঞাপন এড়িয়ে আসল ভিডিও খোলে; "থাকব নাকি যাব" প্রতিবার আলাদা কথায় জিজ্ঞেস করে।
- সকালের ব্রিফিং (Pro Plus): সকাল ৪–১১টায় প্রথম লাইভ কথায়, দিনে একবার।
- অটো-রিপ্লাই (Pro Plus): WhatsApp, Messenger, Telegram, Instagram, Viber, Signal, Discord, imo, LINE, SMS এ। ডিফল্ট শুধু WhatsApp। ইউজার নির্দিষ্ট মিনিট (ডিফল্ট ৫) চ্যাট না খুললে তবেই উত্তর দেয়। জরুরি শব্দ থাকলে সাথে সাথে "মালিককে জানাচ্ছি" বলে ও মালিককে নোটিফিকেশন দেয়। উত্তর দেওয়ার পর মালিক নির্দিষ্ট ঘণ্টা (ডিফল্ট ৩) না দেখলে মনে করিয়ে দেয়। প্রতি উত্তর নতুন ভঙ্গিতে, শেষে Nova র সই (personal assistant)। একই ব্যক্তির জন্য বিরতি (মিনিট) ও দিনে সর্বোচ্চ উত্তর সংখ্যা সেটিংসে বেছে নেওয়া যায়। একসাথে অনেকে মেসেজ দিলে কেউ বাদ যায় না। ফোনে ইন্টারনেট না থাকলে উত্তর যায় না, ইন্টারনেট এলে সবাইকে লাইনে দিয়ে দেয়। imo র নোটিফিকেশনে Reply বাটন না থাকলে Nova উত্তর দিতে পারে না (হিস্ট্রিতে লেখা থাকে)। Nova উত্তর দেওয়ার পর মালিক চ্যাট খুললে চ্যাট আবার "নতুন" ধরা হয়; না খুললে সে আবার লিখলে "দুঃখিত, তিনি এখনো ব্যস্ত" ধরনের উত্তর যায়।
- Teach Nova: কী বলতে হবে (যেমন "স্কুলে আছি") ও সময় (From/Until, ঘড়ির মতো বেছে নেওয়া) শেখানো যায়; সময় শেষে হিস্ট্রিতে চলে যায়। ভয়েসেও বলা যায়, Nova নিজে শুরু ও শেষের সময় জিজ্ঞেস করে।
- অচেনা নম্বরের কল: Nova বলে দেয় কে ফোন করেছে / চুপ করায় / কেটে SMS পাঠায় (কল-স্ক্রিনিং রোল ও অনুমতি লাগে)।
- Nova নোটিফিকেশন সাউন্ড: ৬টা বিল্ট-ইন, ফোনের নিজের, বা নিজের অডিও ফাইল; বন্ধও করা যায়।
- Quick Settings টাইল "Nova": ওপর থেকে নামিয়ে এক ট্যাপে Nova খোলে। (স্থায়ী নোটিফিকেশন আর নেই।)
- প্রতিটা Gmail এর সেটিং, নোট, রিমাইন্ডার, SOS আলাদা (শুধু API Key ও ভাষা সবার জন্য এক)।
- Hey Nova সংবেদনশীলতা (৫ ধাপ) ও "শুধু চার্জে শুনবে" অপশন (Settings → Assistant)।
- সহকারীর নাম বদল: Profile → Account → Assistant name (ডিফল্ট Nova; খারাপ শব্দ নেয় না)।
- নিচের সেটিংস বাটনে "Pro Plus · N left" বা "Pro · N left" দেখায়। সব নতুন ডায়ালগ/ব্যানার একই সলিড স্টাইলে।
- অ্যাডমিন প্যানেলে Real Pro ও Real Pro Plus ট্যাব আছে; তুললে প্রায় ১৫ সেকেন্ডে অ্যাপে কার্যকর হয়।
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
Pro: সব Pro ফিচার (বিশেষ পার্সোনালিটি, Pro থিম, গভীর ফোন কন্ট্রোল, Live Camera, Share Screen, বেশি ওয়েবসাইট বানানো, দিনে ২টি অ্যাপ বিল্ড), সাথে Pro এর মেয়াদ পর্যন্ত Key ফ্রি
Pro Plus: Pro এর সবকিছু + দিনে ৫টি অ্যাপ বিল্ড, সকালের ব্রিফিং, অটো-রিপ্লাই। চাবি ছাড়াই অ্যাপ খোলে
ফ্রি ট্রায়াল বাদে Key, Pro বা Pro Plus ছাড়া অ্যাপে ঢোকা যায় না।"""
    if has_any(t, ["অ্যাপ", "app", "এপ"]):
        return """📱 হ্যাঁ, Nova AI দিয়ে অ্যাপ বানানো যায়। আপনি শুধু বলবেন কেমন অ্যাপ চান - AI সেটা বানিয়ে দিবে। কোড জানা লাগবে না। Nova এর App Maker দিয়ে আসল অ্যাপ (APK) বানানো যায়: দিনে Pro তে ২টি ও Pro Plus এ ৫টি বিল্ড করা যায়, ফ্রিতে পারে না। Pro এর মেয়াদ পর্যন্ত Key ফ্রি।"""
    if has_any(t, ["ওয়েবসাইট", "website", "ওয়েব"]):
        return """🌐 হ্যাঁ, Nova AI দিয়ে ওয়েবসাইট বানানো যায়। বিজনেস, পার্সোনাল পোর্টফোলিও - যেকোনো ওয়েবসাইট আইডিয়া বললেই বানিয়ে দিবে। Pro ছাড়া দিনে ৫টি, Pro তে দিনে ১২টি।"""
    if has_any(t, ["ডায়েরি", "diary", "ডায়রি", "নোট", "সেভ"]):
        return """📓 হ্যাঁ, Nova AI তে ডায়েরি লেখা যায়। আপনার মনের কথা, দিনের ঘটনা, নোট - সব লিখে রাখতে পারবেন। আপনার ব্যক্তিগত লেখা অ্যাডমিন দেখতে পারেন না।"""
    if has_any(t, ["মোবাইল", "কন্ট্রোল", "control"]):
        return """📱 হ্যাঁ, Nova AI দিয়ে মোবাইল কন্ট্রোলের অনেক কাজ করা যায় (অ্যাপ খোলা, সেটিংস, কাজ করানো)। গভীর কন্ট্রোল (Smart vision, লম্বা কাজ) শুধু Pro তে।"""
    if has_any(t, ["কেন নিব", "কেন নেব", "লাভ কি", "কেন নেওয়া"]):
        return "🎁 Pro নিলে আপনার লাভ হলো - বিশেষ পার্সোনালিটি, Pro থিম ও অরব, গভীর ফোন কন্ট্রোল, Live Camera, Share Screen, দিনে ১২টি ওয়েবসাইট বানানো, দিনে ২টি অ্যাপ বিল্ড করা যাবে, আর Pro এর মেয়াদ পর্যন্ত Key এর জন্য আলাদা টাকা দিতে হবে না।"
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
- অ্যাপে ঢোকার নিয়ম: ফ্রি ট্রায়াল বাদে চাবি (Key), Pro বা Pro Plus ছাড়া অ্যাপের ভিতরে ঢোকার আর কোনো উপায় নেই। কখনো "ফ্রিতে অ্যাপ চলে" বা "Key ছাড়াও ঢোকা যায়" বলবে না (ফ্রি ট্রায়াল ছাড়া)।
- ফ্রি ট্রায়াল: ৬ ঘণ্টার Key ট্রায়াল ও ২৪ ঘণ্টার Pro ট্রায়াল, দুটো মিলিয়ে এক Gmail ও এক ফোনে মোট একবারই। এক মোবাইলে একবার ও এক Gmail এ একবার; মোবাইল বা Gmail যেকোনো একটাতে একবার নিলে ওই মোবাইল বা Gmail এ আর কোনো ট্রায়াল পাওয়া যাবে না। এই নিয়মের বাইরে কোনো ট্রায়াল, সময় বা শর্ত নিজে বানিয়ে বলবে না।
- Key মানে অ্যাপে ঢোকার টিকিট। Pro মানে সব Pro ফিচার। Pro Plus মানে Pro এর সবকিছু + আরও (App Maker এ বেশি বিল্ড, সকালের ব্রিফিং, অটো-রিপ্লাই), আর Pro Plus চাবি ছাড়াই অ্যাপ খোলে। "বেশি সময়" Pro এর সুবিধা না, মেয়াদ প্ল্যান অনুযায়ী। Pro নিলে Pro এর মেয়াদ পর্যন্ত Key ফ্রি।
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
    sent_ok = False
    try:
        bot.copy_message(target, m.chat.id, m.message_id)
        bot.send_message(m.chat.id, "✅ পাঠানো হয়েছে (শুধু ওই ইউজারকে)।")
        sent_ok = True
    except Exception as e:
        bot.send_message(m.chat.id, "❌ পাঠানো যায়নি (ইউজার বট ব্লক করে থাকতে পারে)।")
    if via_button:
        ADMIN_TARGET["uid"] = None
        _rep_finish(not sent_ok)     # sent: Cancel button disappears | failed: reply button comes back on the notice
    return True

# ---- helpers for the reply buttons (new) ----
def _rep_restore_note():
    """put the '✉️ reply to this user' button back on the original notice"""
    try:
        if ADMIN_TARGET.get("note_mid"):
            mk = ADMIN_TARGET.get("note_mk")
            if mk is None:
                mk = InlineKeyboardMarkup()
                mk.row(InlineKeyboardButton("✉️ শুধু এই ইউজারকে উত্তর দাও", callback_data=f"rep_{ADMIN_TARGET['note_uid']}"))
            bot.edit_message_reply_markup(ADMIN_TARGET["note_chat"], ADMIN_TARGET["note_mid"], reply_markup=mk)
    except Exception:
        pass

def _rep_finish(restore_note, note=None):
    """remove the Cancel button of the prompt (or replace its text); optionally bring the reply button back on the notice"""
    try:
        if ADMIN_TARGET.get("prompt_mid"):
            if note:
                bot.edit_message_text(note, ADMIN_TARGET["prompt_chat"], ADMIN_TARGET["prompt_mid"], reply_markup=None)
            else:
                bot.edit_message_reply_markup(ADMIN_TARGET["prompt_chat"], ADMIN_TARGET["prompt_mid"], reply_markup=None)
    except Exception:
        pass
    if restore_note:
        _rep_restore_note()
    else:
        try:
            if ADMIN_TARGET.get("note_uid"):
                nx_pending_done(ADMIN_TARGET["note_uid"], "replied")     # a real reply was delivered: remove from the Payment waiting list
        except Exception:
            pass
    for k in ("note_mid", "note_chat", "note_uid", "note_mk", "prompt_mid", "prompt_chat", "token"):
        ADMIN_TARGET.pop(k, None)

def _rep_expire(token):
    if ADMIN_TARGET.get("token") == token and ADMIN_TARGET.get("uid"):
        ADMIN_TARGET["uid"] = None
        _rep_finish(True, "⏱ ১০ মিনিট পার হয়ে গেছে, উত্তর বাতিল হয়েছে। দরকার হলে আবার বাটন চাপুন।")

def _rep_abort():
    if ADMIN_TARGET.get("uid") or ADMIN_TARGET.get("prompt_mid"):
        ADMIN_TARGET["uid"] = None
        _rep_finish(True)

@bot.callback_query_handler(func=lambda c: c.data.startswith("rep_"))
def reply_target_button(c):
    if not is_admin(c.from_user.id):
        bot.answer_callback_query(c.id)
        return
    if c.data == "rep_cancel":
        ADMIN_TARGET["uid"] = None
        try:
            bot.edit_message_reply_markup(c.message.chat.id, c.message.message_id, reply_markup=None)   # Cancel button disappears
        except Exception:
            pass
        _rep_finish(True)       # reply button comes back on the notice
        bot.send_message(c.message.chat.id, "বাতিল করা হয়েছে।")
        bot.answer_callback_query(c.id)
        return
    try:
        uid = int(c.data.split("_", 1)[1])
    except Exception:
        bot.answer_callback_query(c.id)
        return
    if ADMIN_TARGET.get("prompt_mid"):
        _rep_finish(True)       # a new press closes the previous prompt first
    ADMIN_TARGET["uid"] = uid
    ADMIN_TARGET["t"] = time.time()
    ADMIN_TARGET["note_chat"], ADMIN_TARGET["note_mid"], ADMIN_TARGET["note_uid"] = c.message.chat.id, c.message.message_id, uid
    ADMIN_TARGET["note_mk"] = getattr(c.message, "reply_markup", None)
    try:
        bot.edit_message_reply_markup(c.message.chat.id, c.message.message_id, reply_markup=None)   # the pressed button disappears
    except Exception:
        pass
    u = load_users().get(str(uid), {})
    name = f"{u.get('first_name','')} {u.get('last_name','')}".strip() or str(uid)
    ck = InlineKeyboardMarkup()
    ck.row(InlineKeyboardButton("❌ বাতিল", callback_data="rep_cancel"))
    prompt = bot.send_message(c.message.chat.id, f"✍️ এখন আপনি যা পাঠাবেন (লেখা / ছবি / ফাইল) শুধু {name} পাবেন। ১০ মিনিটের মধ্যে একটি মেসেজ পাঠান।", reply_markup=ck)
    ADMIN_TARGET["prompt_mid"], ADMIN_TARGET["prompt_chat"], ADMIN_TARGET["token"] = prompt.message_id, c.message.chat.id, ADMIN_TARGET["t"]
    tm = threading.Timer(600, _rep_expire, args=(ADMIN_TARGET["t"],))
    tm.daemon = True
    tm.start()
    bot.answer_callback_query(c.id)

# =====================================================================================
# CHANNEL TOOLS — NEW BLOCK. Added only; no existing line above or below was changed.
# Optional Render env vars:
#   CHANNEL_ID       default @novaaiofficial062
#   STORAGE_CHAT_ID  id of a private group where the bot is admin (keeps channel_data.json backup)
#   LATE_GRACE_MIN   default 30 (how late a scheduled post may still be sent after a bot downtime)
# This block has its OWN backup file (channel_data.json), pinned in the STORAGE chat and restored
# at start. It never touches users.json or the admin-chat backup above.
# =====================================================================================
import io as _cio
from datetime import datetime as _cdt, timedelta as _ctd, timezone as _ctz
from telebot import types as _tt

def _env_int(name, default=None):
    try:
        v = os.environ.get(name)
        return int(v) if v not in (None, "") else default
    except Exception:
        return default

CHANNEL = os.environ.get("CHANNEL_ID") or "@novaaiofficial062"
STORAGE_CHAT = _env_int("STORAGE_CHAT_ID")
LATE_GRACE = _env_int("LATE_GRACE_MIN", 30) * 60
CH_FILE = "channel_data.json"
BD = _ctz(_ctd(hours=6))                       # Bangladesh time (no DST)
CH_LOCK = threading.RLock()
CH_BK_LOCK = threading.Lock()
CH_DATA = {"v": 1, "next_id": 1, "schedules": [], "posts": []}
CH_BK = {"dirty": False, "msg_id": None, "last_err": "", "last": 0}
CH_STATE = {}                                  # admin's current step (in memory only)
CH_ALBUMS = {}                                 # album pieces being collected
CH_ALB_LOCK = threading.Lock()
CH_LINK = ("https://t.me/" + CHANNEL.lstrip("@")) if str(CHANNEL).startswith("@") else None
_B = InlineKeyboardButton

_BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
_BN2EN = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_MONTHS = ["জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন", "জুলাই", "আগস্ট", "সেপ্টেম্বর", "অক্টোবর", "নভেম্বর", "ডিসেম্বর"]
_DAYS = ["সোমবার", "মঙ্গলবার", "বুধবার", "বৃহস্পতিবার", "শুক্রবার", "শনিবার", "রবিবার"]
_STATUS = {"pending": "⏳ অপেক্ষায়", "sending": "🔄 পাঠানো হচ্ছে", "failed": "❌ ব্যর্থ", "missed": "⚠️ সময় পেরিয়ে গেছে", "unknown": "❓ নিশ্চিত নয়"}

# ---------------- basic helpers ----------------
def bn(n):
    return str(n).translate(_BN)

def ch_now():
    return _cdt.now(BD)

def short(e, n=300):
    return str(getattr(e, "description", None) or e)[:n]

def fmt_when(ts):
    d = _cdt.fromtimestamp(ts, BD)
    h = d.hour
    per = "রাত" if (h >= 19 or h < 4) else "ভোর" if h < 6 else "সকাল" if h < 12 else "দুপুর" if h < 15 else "বিকাল" if h < 17 else "সন্ধ্যা"
    return f"{_DAYS[d.weekday()]}, {bn(d.day)} {_MONTHS[d.month-1]} {bn(d.year)}, {per} {bn('%02d' % (h % 12 or 12))}:{bn('%02d' % d.minute)}"

def fmt_left(ts):
    s = int(ts - time.time())
    if s <= 0:
        return "এখনই"
    d, r = divmod(s, 86400)
    h, r = divmod(r, 3600)
    m = r // 60
    parts = []
    if d: parts.append(f"{bn(d)} দিন")
    if h: parts.append(f"{bn(h)} ঘণ্টা")
    if m or not parts: parts.append(f"{bn(m)} মিনিট")
    return " ".join(parts) + " পরে"

def ch_get(iid):
    for it in CH_DATA["schedules"]:
        if it["id"] == iid:
            return it
    return None

def ch_notify(text, mk=None):
    try:
        bot.send_message(ADMIN_TELEGRAM_ID, text[:4000], reply_markup=mk, disable_web_page_preview=True)
    except Exception as e:
        print("ch_notify failed:", repr(e), flush=True)

# ---------------- storage + backup ----------------
def ch_save():
    with CH_LOCK:
        try:
            tmp = CH_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(CH_DATA, f, ensure_ascii=False)
            os.replace(tmp, CH_FILE)
        except Exception as e:
            print("ch_save failed:", repr(e), flush=True)
        CH_BK["dirty"] = True

def ch_backup_now():
    if not STORAGE_CHAT:
        return False
    with CH_BK_LOCK:
        try:
            with CH_LOCK:
                raw = json.dumps(CH_DATA, ensure_ascii=False).encode("utf-8")
                CH_BK["dirty"] = False
            buf = _cio.BytesIO(raw)
            buf.name = CH_FILE
            sent = bot.send_document(STORAGE_CHAT, buf, caption="🗂 Channel data backup (auto). Do not delete.", disable_notification=True)
            try:
                bot.pin_chat_message(STORAGE_CHAT, sent.message_id, disable_notification=True)
            except Exception as e:
                CH_BK["last_err"] = "pin: " + short(e, 150)
            old = CH_BK.get("msg_id")
            if old:
                try:
                    bot.delete_message(STORAGE_CHAT, old)
                except Exception:
                    pass
            CH_BK["msg_id"] = sent.message_id
            CH_BK["last"] = time.time()
            return True
        except Exception as e:
            CH_BK["dirty"] = True
            CH_BK["last_err"] = short(e, 200)
            print("channel backup failed:", repr(e), flush=True)
            return False

def ch_restore():
    global CH_DATA
    try:
        with open(CH_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict) and "schedules" in d:
            CH_DATA = d
            CH_DATA.setdefault("posts", [])
            CH_DATA.setdefault("next_id", 1 + max([i["id"] for i in d["schedules"]] or [0]))
            _nx_norm()
            return
    except Exception:
        pass
    if not STORAGE_CHAT:
        return
    try:
        pm = bot.get_chat(STORAGE_CHAT).pinned_message
        if pm and pm.document and pm.document.file_name == CH_FILE:
            data = bot.download_file(bot.get_file(pm.document.file_id).file_path)
            d = json.loads(data.decode("utf-8"))
            if isinstance(d, dict) and "schedules" in d:
                CH_DATA = d
                CH_DATA.setdefault("posts", [])
                CH_DATA.setdefault("next_id", 1 + max([i["id"] for i in d["schedules"]] or [0]))
                CH_BK["msg_id"] = pm.message_id
                _nx_norm()
                ch_save()
                CH_BK["dirty"] = False
                print("channel data restored from backup", flush=True)
    except Exception as e:
        print("channel restore failed:", repr(e), flush=True)

# ---------------- time parsing (Bangladesh time) ----------------
def parse_when(text):
    t = (text or "").translate(_BN2EN).lower()
    now = ch_now()
    # relative: "30 মিনিট পর", "in 2 hours"
    if re.search(r"(পর|পরে|later|after|from now|\bin\b)", t):
        m = re.search(r"(\d+(?:\.\d+)?)\s*(মিনিট|min|ঘণ্টা|ঘন্টা|hour|hr)", t)
        if m:
            n = float(m.group(1))
            mins = n * 60 if m.group(2)[0] in "ঘh" else n
            return (now + _ctd(minutes=mins)).replace(second=0, microsecond=0)
    # mark period words first (so "সকাল"/"বিকাল" are not mistaken for "কাল")
    for w, tok in (("সকাল", " xam "), ("ভোর", " xam "), ("বিকাল", " xpm "), ("বিকেল", " xpm "), ("সন্ধ্যা", " xpm "), ("সন্ধা", " xpm "), ("দুপুর", " xnoon "), ("রাত", " xnight ")):
        t = t.replace(w, tok)
    t = re.sub(r"(?<![a-z])p\.?m(?![a-z])", " xpm ", t)
    t = re.sub(r"(?<![a-z])a\.?m(?![a-z])", " xam ", t)
    date = None
    year_given = True
    m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", t)
    if m:
        date = (int(m.group(1)), int(m.group(2)), int(m.group(3)))
        t = t.replace(m.group(0), " ")
    else:
        m = re.search(r"(\d{1,2})\s*[/\-.]\s*(\d{1,2})\s*[/\-.]\s*(\d{4})", t)
        if m:
            date = (int(m.group(3)), int(m.group(2)), int(m.group(1)))
            t = t.replace(m.group(0), " ")
        else:
            names = [(n.lower()[:3], i + 1) for i, n in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])]
            m = re.search(r"(\d{1,2})\s*(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*", t)
            if m:
                date = (now.year, [n for n in names if n[0] == m.group(2)][0][1], int(m.group(1)))
                year_given = False
                t = t.replace(m.group(0), " ")
            else:
                for i, name in enumerate(_MONTHS):
                    m = re.search(r"(\d{1,2})\s*" + name, t)
                    if m:
                        date = (now.year, i + 1, int(m.group(1)))
                        year_given = False
                        t = t.replace(m.group(0), " ")
                        break
    off, explicit_day = 0, False
    if date is None:
        if re.search(r"পরশু|day after tomorrow", t):
            off, explicit_day = 2, True
        elif re.search(r"কাল|tomorrow", t):
            off, explicit_day = 1, True
        elif re.search(r"আজ|today", t):
            explicit_day = True
    h = mi = None
    mt = re.search(r"(\d{1,2})\s*[:.]\s*(\d{2})", t)
    if mt:
        h, mi = int(mt.group(1)), int(mt.group(2))
    else:
        mt = re.search(r"(\d{1,2})\s*(?:টা|টায়|বাজে|xam|xpm|xnoon|xnight)", t) or re.search(r"(?:xam|xpm|xnoon|xnight)\s*(\d{1,2})", t)
        if mt:
            h, mi = int(mt.group(1)), (30 if "সাড়ে" in t else 0)
    if h is None:
        return None
    if h >= 13 or h == 0:
        pass
    elif "xnoon" in t:
        h = h + 12 if h <= 5 else h
    elif "xnight" in t:
        h = 0 if h == 12 else (h + 12 if h >= 6 else h)
    elif "xpm" in t:
        h = h + 12 if h < 12 else h
    elif "xam" in t:
        h = 0 if h == 12 else h
    if h > 23 or mi > 59:
        return None
    try:
        if date:
            dt = _cdt(date[0], date[1], date[2], h, mi, tzinfo=BD)
            if dt <= now and not year_given:
                dt = dt.replace(year=dt.year + 1)
        else:
            dt = (now + _ctd(days=off)).replace(hour=h, minute=mi, second=0, microsecond=0)
            if off == 0 and not explicit_day and dt <= now + _ctd(seconds=30):
                dt += _ctd(days=1)
    except Exception:
        return None
    return dt if dt > now else None

def ch_ai_json(system, user, max_tokens=800):
    if not GROQ_KEY:
        return None
    try:
        r = requests.post("https://api.groq.com/openai/v1/chat/completions",
                          headers={"Authorization": f"Bearer {GROQ_KEY}", "Content-Type": "application/json"},
                          json={"model": "openai/gpt-oss-120b", "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}], "temperature": 0.1, "max_tokens": max_tokens},
                          timeout=25)
        txt = r.json()["choices"][0]["message"]["content"] or ""
        m = re.search(r"\{.*\}", txt, re.S)
        return json.loads(m.group(0)) if m else None
    except Exception:
        return None

def ch_parse_time_any(text):
    dt = parse_when(text)
    if dt:
        return dt
    now = ch_now()
    j = ch_ai_json(f"Current time in Bangladesh (UTC+6) is {now.strftime('%Y-%m-%d %H:%M')}. Convert the user's date/time (Bangla or English) to JSON only: {{\"datetime\": \"YYYY-MM-DD HH:MM\"}} in Bangladesh time, or {{\"datetime\": null}} if unclear.", text or "")
    try:
        if j and j.get("datetime"):
            dt = _cdt.strptime(j["datetime"], "%Y-%m-%d %H:%M").replace(tzinfo=BD)
            return dt if dt > now else None
    except Exception:
        pass
    return None

# ---------------- sending + failure handling ----------------
def _ch_media_group(al):
    cls = {"photo": _tt.InputMediaPhoto, "video": _tt.InputMediaVideo, "document": _tt.InputMediaDocument, "audio": _tt.InputMediaAudio}
    cap = al.get("caption") or None
    return [cls[x["t"]](x["id"], caption=(cap if i == 0 else None)) for i, x in enumerate(al["items"])]

def _ch_do_send(it):
    """returns the list of message ids created in the channel"""
    quiet = not it["opts"].get("snd", True)
    if it["kind"] == "poll":
        p = it["poll"]
        return [bot.send_poll(CHANNEL, p["q"], p["opts"], is_anonymous=True, allows_multiple_answers=bool(p.get("multi")), disable_notification=quiet).message_id]
    if it["kind"] == "album":
        return [x.message_id for x in bot.send_media_group(CHANNEL, _ch_media_group(it["album"]), disable_notification=quiet)]
    return [bot.copy_message(CHANNEL, it["src_chat"], it["src_msg"], disable_notification=quiet).message_id]

def _ch_broadcast(it):
    users = load_users()
    ok = fail = skipped = 0
    blocked = set(CH_DATA.get("blocked", []))
    for u in list(users.values()):
        if u.get("id") in blocked:
            skipped += 1
            continue
        try:
            if it["kind"] == "poll":
                bot.send_message(u.get("id"), "🗳 " + it["poll"]["q"] + "\n" + "\n".join("• " + o for o in it["poll"]["opts"]))
            elif it["kind"] == "album":
                bot.send_media_group(u.get("id"), _ch_media_group(it["album"]))
            else:
                bot.copy_message(u.get("id"), it["src_chat"], it["src_msg"])
            ok += 1
        except Exception as e:
            fail += 1
            _nx_mark_blocked(e, u.get("id"))
        time.sleep(0.07)
    ch_notify(f"👥 Bot-এর ইউজারদের পাঠানো শেষ: ✅ {bn(ok)} জন, ❌ {bn(fail)} জন" + (f"\n🚫 ব্লক/বন্ধ হিসেবে বাদ: {bn(skipped)} জন" if skipped else ""))

def ch_try_send(iid):
    with CH_LOCK:
        it = ch_get(iid)
        if not it or it["status"] not in ("pending", "failed", "missed", "unknown"):
            return
        it["status"] = "sending"
        it["tries"] = it.get("tries", 0) + 1
        ch_save()
    ch_backup_now()                      # state is saved BEFORE sending, so a crash can never cause a double post
    try:
        mids = _ch_do_send(it)
    except Exception as e:
        ch_handle_fail(iid, e)
        return
    ch_after_success(iid, mids)

def ch_after_success(iid, mids):
    notes = []
    mid = mids[0]
    with CH_LOCK:
        it = dict(ch_get(iid) or {})
    if not it:
        return
    post = {"mid": mid, "mids": list(mids), "label": it["label"], "ts": int(time.time()), "ptype": it.get("ptype", "other"), "pinned": False}
    if it["opts"].get("pin"):
        try:
            bot.pin_chat_message(CHANNEL, mid, disable_notification=True)
            post["pinned"] = True
        except Exception as e:
            notes.append("📌 পিন করা যায়নি: " + short(e, 120))
    with CH_LOCK:
        cur = ch_get(iid)
        CH_DATA["posts"].insert(0, post)
        del CH_DATA["posts"][300:]
        if cur and it.get("repeat"):
            step = 86400 if it["repeat"] == "daily" else 604800
            nxt = cur.get("base_ts", cur["ts"])
            while nxt <= time.time() + 60:
                nxt += step
            cur.update({"ts": nxt, "base_ts": nxt, "status": "pending", "tries": 0, "ai_tries": 0, "last_error": ""})
        elif cur:
            CH_DATA["schedules"].remove(cur)
        ch_save()
    ch_backup_now()
    link = f"\n🔗 {CH_LINK}/{mid}" if CH_LINK else ""
    ch_notify(f"✅ চ্যানেলে পোস্ট হয়েছে: {it['label']}{link}" + ("\n" + "\n".join(notes) if notes else "") + (f"\n🔁 পরের বার: {fmt_when(ch_get(iid)['ts'])}" if it.get("repeat") and ch_get(iid) else ""))
    if it["opts"].get("usr"):
        _ch_broadcast(it)
    if not it.get("repeat") and it.get("own_copy") and STORAGE_CHAT:
        try:
            bot.delete_message(STORAGE_CHAT, it["src_msg"])
        except Exception:
            pass

def _ch_fail_markup(iid):
    mk = InlineKeyboardMarkup()
    mk.row(_B("🔁 আবার চেষ্টা করো", callback_data=f"ch:sny:{iid}"), _B("⏰ নতুন সময়", callback_data=f"ch:et:{iid}"))
    mk.row(_B("🗑 ডিলিট", callback_data=f"ch:dly:{iid}"))
    return mk

def ch_handle_fail(iid, e):
    code = getattr(e, "error_code", None)
    desc = short(e, 400)
    low = desc.lower()
    status, retry_in, explain = "failed", None, ""
    with CH_LOCK:
        it = ch_get(iid)
        if not it:
            return
        tries, ai_tries = it.get("tries", 1), it.get("ai_tries", 0)
    pre_send = isinstance(e, requests.exceptions.ConnectTimeout) or any(k in low for k in ("failed to establish a new connection", "name or service not known", "temporary failure in name resolution"))
    if code == 429:
        ra = 5
        try:
            ra = int(e.result_json["parameters"]["retry_after"])
        except Exception:
            pass
        if tries < 4:
            retry_in = min(ra, 300) + 2
            explain = f"Telegram এখন ধীর হতে বলেছে, {bn(retry_in)} সেকেন্ড পরে নিজেই আবার চেষ্টা হবে।"
    elif pre_send:
        if tries < 4:
            retry_in, explain = 60, "ইন্টারনেট/কানেকশন সমস্যায় পাঠানোই শুরু হয়নি, ১ মিনিট পরে নিজেই আবার চেষ্টা হবে।"
    elif code is None or code >= 500:
        status = "unknown"       # may or may not have been delivered: never auto-resend
        explain = "নেটওয়ার্ক/সার্ভার টাইমআউট হয়েছে, পোস্টটা চ্যানেলে গিয়ে থাকতেও পারে। তাই নিজে আবার পাঠাইনি। আগে চ্যানেল দেখে নিন।"
    else:
        known = None
        if any(k in low for k in ("not enough rights", "chat_write_forbidden", "have no rights", "need administrator rights", "bot is not a member", "chat not found", "forbidden")):
            known = "Bot চ্যানেলে Admin নয় বা 'Post messages' অনুমতি নেই। চ্যানেল → Administrators → Bot → Post Messages চালু করুন।"
        elif "message to copy not found" in low or "message can't be copied" in low:
            known = "যে মেসেজটা পাঠানোর কথা সেটা মুছে গেছে বা কপি করা যাচ্ছে না। নতুন করে পোস্ট সেভ করুন।"
        if known:
            explain = known
        else:
            j = ch_ai_json("You diagnose errors of a Telegram bot posting to a channel. Reply ONLY JSON: {\"transient\": true|false, \"reason_bn\": \"1-2 short Bangla sentences for the admin with the exact fix\"}. transient=true only if simply trying again later is likely to work.", f"Telegram error {code}: {desc}\nPost kind: {it['kind']}")
            explain = (j or {}).get("reason_bn") or "কারণ বোঝা যায়নি।"
            if j and j.get("transient") and ai_tries < 1 and tries < 4:
                retry_in = 90
                explain += " (আরেকবার নিজে চেষ্টা করব)"
    with CH_LOCK:
        it = ch_get(iid)
        if not it:
            return
        it["last_error"] = f"{code or ''} {desc}"[:300]
        if retry_in:
            it["status"], it["ts"] = "pending", int(time.time()) + retry_in
            if not (code == 429 or pre_send):
                it["ai_tries"] = ai_tries + 1
        else:
            it["status"] = status
        ch_save()
    ch_backup_now()
    if retry_in:
        ch_notify(f"⚠️ পোস্ট #{bn(iid)} পাঠানো যায়নি।\n{explain}")
    else:
        ch_notify(f"❌ পোস্ট #{bn(iid)} ({it['label']}) পাঠানো হয়নি।\n\nকারণ: {explain}\n\n🧾 {desc[:200]}", _ch_fail_markup(iid))

def ch_scheduler_loop():
    while True:
        try:
            now = time.time()
            due, missed = [], []
            with CH_LOCK:
                for it in CH_DATA["schedules"]:
                    if it["status"] == "pending" and it["ts"] <= now:
                        if now - it["ts"] > LATE_GRACE:
                            if it.get("repeat"):
                                step = 86400 if it["repeat"] == "daily" else 604800
                                nxt = it.get("base_ts", it["ts"])
                                while nxt <= now:
                                    nxt += step
                                it["ts"] = it["base_ts"] = nxt
                            else:
                                it["status"] = "missed"
                            missed.append((it["id"], it["label"], it["status"]))
                        else:
                            due.append(it["id"])
                if missed:
                    ch_save()
            for iid, label, st in missed:
                if st == "missed":
                    ch_notify(f"⚠️ পোস্ট #{bn(iid)} ({label}) সময়মতো যায়নি (Bot বন্ধ ছিল)। নিজে থেকে পাঠাইনি।", _ch_fail_markup(iid))
                else:
                    ch_notify(f"⚠️ পুনরাবৃত্ত পোস্ট #{bn(iid)} ({label}) এবারের সময়ে যায়নি, পরের সময়ের জন্য ঠিক করা আছে।")
            for iid in due:
                threading.Thread(target=ch_try_send, args=(iid,), daemon=True).start()
            nx_tick()
            if CH_BK["dirty"] and STORAGE_CHAT and time.time() - CH_BK["last"] > 60:
                ch_backup_now()
        except Exception as e:
            print("scheduler error:", repr(e), flush=True)
        time.sleep(15)

def ch_init():
    try:
        ch_restore()
    except Exception as e:
        print("ch_init restore error:", repr(e), flush=True)
    try:
        _nx_norm()
        st_load()
        nx_stats_restore()
        nx_apply_faq()
    except Exception as e:
        print("ch_init tools2 error:", repr(e), flush=True)
    stuck = []
    with CH_LOCK:
        for it in CH_DATA["schedules"]:
            if it["status"] == "sending":
                it["status"] = "unknown"
                stuck.append(it)
        if stuck:
            ch_save()
    threading.Thread(target=ch_scheduler_loop, daemon=True).start()
    for it in stuck:
        ch_notify(f"❓ পোস্ট #{bn(it['id'])} ({it['label']}) পাঠানোর সময় Bot বন্ধ হয়েছিল। চ্যানেল দেখে নিন, গিয়ে থাকলে ডিলিট করুন।", _ch_fail_markup(it["id"]))

# ---------------- item creation ----------------
def ch_label(m):
    ct = m.content_type
    cap = (m.text or m.caption or "").strip().replace("\n", " ")
    icon = {"text": "📝", "photo": "🖼", "video": "🎬", "document": "📎", "audio": "🎵", "voice": "🎤", "animation": "🎞", "sticker": "😀", "video_note": "⭕", "poll": "🗳", "location": "📍", "contact": "👤"}.get(ct, "📦")
    return f"{icon} {cap[:50]}" if cap else f"{icon} {ct}"

def ch_ptype(m):
    ct = m.content_type
    return "text" if ct == "text" else ("caption" if ct in ("photo", "video", "document", "audio", "voice", "animation") else "other")

def _ch_media_of(m):
    ct = m.content_type
    if ct == "photo":
        return "photo", m.photo[-1].file_id
    if ct in ("video", "document", "audio"):
        return ct, getattr(m, ct).file_id
    return None, None

def ch_album_add(m):
    uid, gid = m.from_user.id, m.media_group_id
    t, fid = _ch_media_of(m)
    if not t:
        bot.send_message(m.chat.id, "⚠️ অ্যালবামে শুধু ছবি, ভিডিও, ফাইল বা অডিও দেওয়া যায়।")
        return
    with CH_ALB_LOCK:
        a = CH_ALBUMS.setdefault((uid, gid), {"items": [], "caption": "", "chat": m.chat.id, "timer": None})
        a["items"].append((m.message_id, t, fid))
        if m.caption and not a["caption"]:
            a["caption"] = m.caption
        if a["timer"]:
            a["timer"].cancel()
        a["timer"] = threading.Timer(1.5, ch_album_done, args=(uid, gid))
        a["timer"].daemon = True
        a["timer"].start()

def ch_album_done(uid, gid):
    with CH_ALB_LOCK:
        a = CH_ALBUMS.pop((uid, gid), None)
    st = CH_STATE.get(uid)
    if not a or not st or st.get("mode") != "await_content":
        return
    items = sorted(a["items"])
    types = {t for _, t, _ in items}
    mk = InlineKeyboardMarkup()
    mk.row(_B("❌ বাতিল", callback_data="ch:x"))
    try:
        if len(items) > 10 or len(items) < 2:
            bot.send_message(a["chat"], "⚠️ অ্যালবামে ২–১০টি আইটেম থাকতে হবে। আবার পাঠান।", reply_markup=mk)
            return
        if len(types) > 1 and not types <= {"photo", "video"}:
            bot.send_message(a["chat"], "⚠️ ফাইল বা অডিও অন্য ধরনের সাথে মেশানো যায় না। ছবি+ভিডিও একসাথে চলে, ফাইল শুধু ফাইলের সাথে, অডিও শুধু অডিওর সাথে। আবার পাঠান।", reply_markup=mk)
            return
        cap = a["caption"][:1000]
        d = {"kind": "album", "album": {"items": [{"t": t, "id": f} for _, t, f in items], "caption": cap},
             "label": f"🖼 অ্যালবাম ({bn(len(items))}টি)" + (": " + cap[:40].replace("\n", " ") if cap else ""), "ptype": "caption",
             "opts": {"snd": True, "pin": False, "usr": False}, "repeat": ""}
        CH_STATE[uid] = {"mode": "draft", "draft": d}
        bot.send_message(a["chat"], ch_draft_text(d), reply_markup=ch_draft_markup(d))
    except Exception as e:
        print("album error:", repr(e), flush=True)

def ch_create_item(d, ts, immediate=False):
    src_chat, src_msg, own, warn = d.get("src_chat"), d.get("src_msg"), False, ""
    if d["kind"] == "copy" and STORAGE_CHAT and not immediate:
        try:
            src_msg = bot.copy_message(STORAGE_CHAT, src_chat, src_msg).message_id
            src_chat, own = STORAGE_CHAT, True
        except Exception as e:
            warn = "⚠️ Storage-এ কপি হয়নি (" + short(e, 100) + "). আপনার চ্যাটের মূল মেসেজটি ডিলিট করবেন না।"
    with CH_LOCK:
        iid = CH_DATA["next_id"]
        CH_DATA["next_id"] = iid + 1
        it = {"id": iid, "kind": d["kind"], "src_chat": src_chat, "src_msg": src_msg, "own_copy": own, "label": d["label"], "ptype": d.get("ptype", "other"),
              "poll": d.get("poll"), "album": d.get("album"), "ts": int(ts), "base_ts": int(ts), "repeat": "" if immediate else d.get("repeat", ""), "opts": dict(d["opts"]),
              "status": "pending", "tries": 0, "ai_tries": 0, "last_error": "", "created": int(time.time())}
        CH_DATA["schedules"].append(it)
        ch_save()
    ch_backup_now()
    return it, warn

# ---------------- UI ----------------
def ch_menu_text():
    n = sum(1 for i in CH_DATA["schedules"])
    t = f"📣 চ্যানেল কন্ট্রোল\n{CHANNEL}\n\n⏳ সেভ করা পোস্ট: {bn(n)}টি\n🕒 এখন: {fmt_when(time.time())}"
    if not STORAGE_CHAT:
        t += "\n\n⚠️ STORAGE_CHAT_ID সেট নেই, তাই শিডিউলের Backup চালু নেই (নতুন Deploy হলে শিডিউল হারাবে)।"
    return t

def ch_menu_markup():
    mk = InlineKeyboardMarkup()
    mk.row(_B("📝 নতুন পোস্ট", callback_data="ch:new"), _B("🗳 পোল", callback_data="ch:poll"))
    mk.row(_B("📋 শিডিউল তালিকা", callback_data="ch:list"), _B("🗂 সাম্প্রতিক পোস্ট", callback_data="ch:posts"))
    mk.row(_B("📊 চ্যানেল তথ্য", callback_data="ch:info"), _B("🔍 পারমিশন চেক", callback_data="ch:perm"))
    mk.row(_B("💾 Backup এখনই", callback_data="ch:bk"), _B("ℹ️ সাহায্য", callback_data="ch:help"))
    mk.row(_B("🧰 আরও টুল (Payment, FAQ, সারাংশ…)", callback_data="nx:menu"))
    return mk

def ch_back():
    mk = InlineKeyboardMarkup()
    mk.row(_B("⬅️ মেনু", callback_data="ch:menu"))
    return mk

def ch_show(c, text, mk=None):
    try:
        bot.edit_message_text(text[:4000], c.message.chat.id, c.message.message_id, reply_markup=mk, disable_web_page_preview=True)
    except Exception as e:
        if "not modified" in str(e).lower():
            return
        bot.send_message(c.message.chat.id, text[:4000], reply_markup=mk, disable_web_page_preview=True)

def ch_draft_text(d):
    kind = {"poll": "🗳 পোল", "album": "🖼 অ্যালবাম"}.get(d["kind"], "📝 পোস্ট")
    return f"{kind}: {d['label']}\n\nনিচের সেটিং ঠিক করে 'এখনই পোস্ট' বা 'শিডিউল' চাপুন।"

def ch_draft_markup(d):
    o = d["opts"]
    mk = InlineKeyboardMarkup()
    mk.row(_B("🔔 সাউন্ড: " + ("ON" if o["snd"] else "OFF"), callback_data="ch:o:snd"), _B("📌 পিন: " + ("ON" if o["pin"] else "OFF"), callback_data="ch:o:pin"))
    mk.row(_B("👥 ইউজারদেরও: " + ("ON" if o["usr"] else "OFF"), callback_data="ch:o:usr"), _B("🔁 " + {"": "পুনরাবৃত্তি নেই", "daily": "প্রতিদিন", "weekly": "প্রতি সপ্তাহ"}[d["repeat"]], callback_data="ch:o:rep"))
    mk.row(_B("📤 এখনই পোস্ট", callback_data="ch:go:now"), _B("⏰ শিডিউল", callback_data="ch:go:sch"))
    mk.row(_B("❌ বাতিল", callback_data="ch:x"))
    return mk

PAGE = 10                                      # every history/list shows 10 items, then "See more"

def ch_clamp(off, total):
    try:
        off = max(0, int(off or 0))
    except Exception:
        off = 0
    return off if off < total else max(0, ((total - 1) // PAGE) * PAGE)

def ch_pager_row(mk, prefix, off, total):
    btns = []
    if off > 0:
        btns.append(_B(f"⬆️ আগের {bn(PAGE)}টা", callback_data=f"{prefix}:{max(0, off - PAGE)}"))
    if off + PAGE < total:
        btns.append(_B("⬇️ আরও দেখুন (See more)", callback_data=f"{prefix}:{off + PAGE}"))
    if btns:
        mk.row(*btns)

def ch_range(off, total):
    return f"{bn(off + 1)}–{bn(min(off + PAGE, total))} / মোট {bn(total)}"

def ch_short_date(ts):
    d = _cdt.fromtimestamp(ts, BD)
    return f"{bn(d.day)} {_MONTHS[d.month - 1][:3]}"

def ch_list_view(off=0):
    items = sorted(CH_DATA["schedules"], key=lambda i: i["ts"])
    if not items:
        return "📋 কোনো শিডিউল পোস্ট সেভ নেই।", ch_back()
    off = ch_clamp(off, len(items))
    t = f"📋 সেভ করা পোস্ট ({ch_range(off, len(items))}):\n"
    mk = InlineKeyboardMarkup()
    for it in items[off:off + PAGE]:
        rep = " 🔁" if it.get("repeat") else ""
        t += f"\n#{bn(it['id'])} {_STATUS.get(it['status'], it['status'])}{rep}\n   {fmt_when(it['ts'])}\n   {it['label']}\n"
        mk.row(_B(f"🔎 #{it['id']} {it['label'][:28]}", callback_data=f"ch:i:{it['id']}:{off}"))
    ch_pager_row(mk, "ch:list", off, len(items))
    mk.row(_B("⬅️ মেনু", callback_data="ch:menu"))
    return t, mk


def ch_item_view(it, off=0):
    t = (f"🔎 পোস্ট #{bn(it['id'])}\n{it['label']}\n\n⏰ {fmt_when(it['ts'])} ({fmt_left(it['ts'])})\n"
         f"📌 অবস্থা: {_STATUS.get(it['status'], it['status'])}\n"
         f"🔁 পুনরাবৃত্তি: {({'': 'নেই', 'daily': 'প্রতিদিন', 'weekly': 'প্রতি সপ্তাহ'})[it.get('repeat', '')]}\n"
         f"🔔 সাউন্ড: {'ON' if it['opts'].get('snd') else 'OFF'} | 📌 পিন: {'ON' if it['opts'].get('pin') else 'OFF'} | 👥 ইউজার: {'ON' if it['opts'].get('usr') else 'OFF'}")
    if it.get("last_error"):
        t += f"\n\n🧾 শেষ ত্রুটি: {it['last_error'][:200]}"
    mk = InlineKeyboardMarkup()
    mk.row(_B("👁 প্রিভিউ", callback_data=f"ch:pv:{it['id']}"), _B("⏰ সময় বদলাও", callback_data=f"ch:et:{it['id']}"))
    mk.row(_B("📤 এখনই পাঠাও", callback_data=f"ch:sn:{it['id']}"), _B("🗑 ডিলিট", callback_data=f"ch:dl:{it['id']}"))
    mk.row(_B("⬅️ তালিকা", callback_data=f"ch:list:{off}"))
    return t, mk


def ch_posts_view(off=0):
    posts = CH_DATA["posts"]
    if not posts:
        return "🗂 Bot দিয়ে এখনো কোনো পোস্ট করা হয়নি।", ch_back()
    off = ch_clamp(off, len(posts))
    mk = InlineKeyboardMarkup()
    for p in posts[off:off + PAGE]:
        mk.row(_B(f"{'📌 ' if p.get('pinned') else ''}{ch_short_date(p['ts'])} · {p['label'][:26]}", callback_data=f"ch:p:{p['mid']}:{off}"))
    ch_pager_row(mk, "ch:posts", off, len(posts))
    mk.row(_B("⬅️ মেনু", callback_data="ch:menu"))
    return f"🗂 Bot-এর করা সাম্প্রতিক পোস্ট ({ch_range(off, len(posts))}) — একটা বেছে নিন:", mk


def ch_help_text():
    return ("ℹ️ ব্যবহার:\n"
            "• /channel — মূল মেনু\n• /schedule — নতুন শিডিউল পোস্ট\n• /scheduled — সেভ করা তালিকা\n• /cancel — চলমান ধাপ বাতিল\n• /chatid — এই চ্যাটের ID দেখায়\n"
            "• /tools — আরও টুলের মেনু\n• /pending — Payment অপেক্ষায়\n• /templates — তৈরি উত্তর\n• /faq — AI-কে তথ্য শেখানো\n• /unanswered — উত্তর না পাওয়া প্রশ্ন\n• /feedback — 👎 পাওয়া উত্তর\n• /summary — আজকের সারাংশ\n• /cleanup — ব্লক করা ইউজার চিহ্নিত করা\n\n"
            "⏰ সময় লেখার নমুনা (বাংলাদেশ সময়):\n• কাল রাত ৯:৩০\n• আজ বিকাল ৫টা\n• ২৫/১২/২০২৬ ১০:৩০ AM\n• 2026-12-25 21:30\n• ৩০ মিনিট পর\n• ২ ঘণ্টা পরে\n\n"
            "🗳 পোল: প্রথম লাইনে প্রশ্ন, পরের লাইনগুলোতে অপশন (২–১০টি)। একাধিক উত্তর চাইলে শেষে [multi] লিখুন।\n\n"
            "📷 ছবি/ভিডিও/ফাইল/টেক্সট যেকোনো কিছু পাঠালেই হবে।\n🖼 অ্যালবাম: একসাথে ২–১০টি ছবি/ভিডিও (ছবি ও ভিডিও মেশানো যাবে) বা শুধু ফাইল বা শুধু অডিও একবারে সিলেক্ট করে পাঠান। ক্যাপশন যেকোনো একটাতে দিলেই হবে।")

def ch_ask_time(c_or_m, state, mk_extra=None):
    txt = "⏰ কখন পোস্ট হবে? লিখুন (বাংলাদেশ সময়)।\nযেমন: কাল রাত ৯:৩০ / আজ বিকাল ৫টা / ২৫/১২/২০২৬ ১০:৩০ AM / ৩০ মিনিট পর"
    mk = InlineKeyboardMarkup()
    mk.row(_B("❌ বাতিল", callback_data="ch:x"))
    return txt, mk

def ch_confirm_time_view(ts, edit=False):
    t = f"⏰ সময়: {fmt_when(ts)}\n({fmt_left(ts)})\n\nঠিক আছে?"
    mk = InlineKeyboardMarkup()
    mk.row(_B("✅ হ্যাঁ", callback_data="ch:etok" if edit else "ch:tok"), _B("✏️ অন্য সময়", callback_data="ch:tre"))
    mk.row(_B("❌ বাতিল", callback_data="ch:x"))
    return t, mk

# ---------------- handlers (registered before the catch-all handlers below) ----------------
def _ch_admin_private(m):
    return m.chat.type == "private" and is_admin(m.from_user.id)

@bot.message_handler(commands=["channel"])
def ch_cmd_channel(m):
    if not _ch_admin_private(m):
        return
    CH_STATE.pop(m.from_user.id, None)
    bot.send_message(m.chat.id, ch_menu_text(), reply_markup=ch_menu_markup())

@bot.message_handler(commands=["schedule"])
def ch_cmd_schedule(m):
    if not _ch_admin_private(m):
        return
    _rep_abort()
    CH_STATE[m.from_user.id] = {"mode": "await_content"}
    mk = InlineKeyboardMarkup()
    mk.row(_B("❌ বাতিল", callback_data="ch:x"))
    bot.send_message(m.chat.id, "📝 যে পোস্টটা চ্যানেলে দিতে চান সেটা এখানে পাঠান (লেখা / ছবি / ভিডিও / ফাইল যেকোনো কিছু)।", reply_markup=mk)

@bot.message_handler(commands=["scheduled"])
def ch_cmd_scheduled(m):
    if not _ch_admin_private(m):
        return
    t, mk = ch_list_view()
    bot.send_message(m.chat.id, t[:4000], reply_markup=mk)

@bot.message_handler(commands=["cancel"])
def ch_cmd_cancel(m):
    if not is_admin(m.from_user.id):
        return
    CH_STATE.pop(m.from_user.id, None)
    bot.send_message(m.chat.id, "বাতিল করা হয়েছে।")

@bot.message_handler(commands=["chatid"])
def ch_cmd_chatid(m):
    if not is_admin(m.from_user.id):
        return
    bot.send_message(m.chat.id, f"🆔 এই চ্যাটের ID: {m.chat.id}")

_CH_TYPES = ["text", "photo", "video", "document", "audio", "voice", "animation", "sticker", "video_note", "poll", "location", "contact"]

@bot.message_handler(func=lambda m: m.chat.type == "private" and is_admin(m.from_user.id) and m.from_user.id in CH_STATE, content_types=_CH_TYPES)
def ch_flow(m):
    uid = m.from_user.id
    st = CH_STATE.get(uid) or {}
    mode = st.get("mode")
    mk_cancel = InlineKeyboardMarkup()
    mk_cancel.row(_B("❌ বাতিল", callback_data="ch:x"))
    try:
        if mode == "await_content":
            if getattr(m, "media_group_id", None):
                ch_album_add(m)
                return
            d = {"kind": "copy", "src_chat": m.chat.id, "src_msg": m.message_id, "label": ch_label(m), "ptype": ch_ptype(m),
                 "opts": {"snd": True, "pin": False, "usr": False}, "repeat": ""}
            CH_STATE[uid] = {"mode": "draft", "draft": d}
            bot.send_message(m.chat.id, ch_draft_text(d), reply_markup=ch_draft_markup(d))
        elif mode == "await_poll":
            lines = [l.strip() for l in (m.text or "").split("\n") if l.strip()]
            multi = False
            if lines and lines[-1].lower() == "[multi]":
                multi, lines = True, lines[:-1]
            if len(lines) < 3 or len(lines) > 11 or len(lines[0]) > 300 or any(len(o) > 100 for o in lines[1:]):
                bot.send_message(m.chat.id, "⚠️ প্রথম লাইনে প্রশ্ন, তারপর ২–১০টি অপশন (প্রতিটা আলাদা লাইনে) লিখুন।", reply_markup=mk_cancel)
                return
            d = {"kind": "poll", "poll": {"q": lines[0], "opts": lines[1:], "multi": multi}, "label": "🗳 " + lines[0][:50], "ptype": "other",
                 "opts": {"snd": True, "pin": False, "usr": False}, "repeat": ""}
            CH_STATE[uid] = {"mode": "draft", "draft": d}
            bot.send_message(m.chat.id, ch_draft_text(d), reply_markup=ch_draft_markup(d))
        elif mode in ("await_time", "await_etime"):
            dt = ch_parse_time_any(m.text or "")
            if not dt:
                bot.send_message(m.chat.id, "⚠️ সময়টা বুঝতে পারিনি বা অতীতের সময়। আবার লিখুন (যেমন: কাল রাত ৯:৩০)।", reply_markup=mk_cancel)
                return
            st["ts"] = int(dt.timestamp())
            st["mode"] = "confirm_time" if mode == "await_time" else "confirm_etime"
            t, mk = ch_confirm_time_view(st["ts"], edit=(mode == "await_etime"))
            bot.send_message(m.chat.id, t, reply_markup=mk)
        elif mode == "await_edit_text":
            new = m.text or m.caption or ""
            if not new.strip():
                bot.send_message(m.chat.id, "⚠️ নতুন লেখা পাঠান।", reply_markup=mk_cancel)
                return
            p = st["post"]
            if p.get("ptype") == "text":
                bot.edit_message_text(new, CHANNEL, p["mid"])
            else:
                bot.edit_message_caption(caption=new, chat_id=CHANNEL, message_id=p["mid"])
            CH_STATE.pop(uid, None)
            bot.send_message(m.chat.id, "✅ চ্যানেলের পোস্ট এডিট হয়েছে।", reply_markup=ch_back())
        elif mode and mode.startswith("nx_"):
            nx_flow(m, st)
        else:
            CH_STATE.pop(uid, None)
    except Exception as e:
        bot.send_message(m.chat.id, "❌ হয়নি: " + short(e, 250), reply_markup=ch_back())

def _ch_answer(c, text=None):
    try:
        bot.answer_callback_query(c.id, text)
    except Exception:
        pass

@bot.callback_query_handler(func=lambda c: c.data.startswith("ch:"))
def ch_callbacks(c):
    if not is_admin(c.from_user.id):
        _ch_answer(c)
        return
    uid = c.from_user.id
    p = c.data.split(":")
    act = p[1]
    arg = p[2] if len(p) > 2 else None
    st = CH_STATE.get(uid) or {}
    d = st.get("draft")
    try:
        if act == "menu":
            CH_STATE.pop(uid, None)
            ch_show(c, ch_menu_text(), ch_menu_markup())
        elif act == "x":
            CH_STATE.pop(uid, None)
            ch_show(c, "বাতিল করা হয়েছে।", ch_back())
        elif act == "new":
            _rep_abort()
            CH_STATE[uid] = {"mode": "await_content"}
            mk = InlineKeyboardMarkup()
            mk.row(_B("❌ বাতিল", callback_data="ch:x"))
            ch_show(c, "📝 যে পোস্টটা চ্যানেলে দিতে চান সেটা এখানে পাঠান (লেখা / ছবি / ভিডিও / ফাইল যেকোনো কিছু)।", mk)
        elif act == "poll":
            _rep_abort()
            CH_STATE[uid] = {"mode": "await_poll"}
            mk = InlineKeyboardMarkup()
            mk.row(_B("❌ বাতিল", callback_data="ch:x"))
            ch_show(c, "🗳 পোল পাঠান:\nপ্রথম লাইনে প্রশ্ন, পরের লাইনগুলোতে অপশন (২–১০টি)।\nএকাধিক উত্তর চাইলে শেষ লাইনে [multi] লিখুন।", mk)
        elif act == "o":
            if not d:
                _ch_answer(c, "সেশন শেষ, /channel দিন")
                return
            if arg == "rep":
                d["repeat"] = {"": "daily", "daily": "weekly", "weekly": ""}[d["repeat"]]
            else:
                d["opts"][arg] = not d["opts"][arg]
            ch_show(c, ch_draft_text(d), ch_draft_markup(d))
        elif act == "go":
            if not d:
                _ch_answer(c, "সেশন শেষ, /channel দিন")
                return
            if arg == "now":
                mk = InlineKeyboardMarkup()
                mk.row(_B("✅ হ্যাঁ, এখনই পোস্ট করো", callback_data="ch:go:now2"), _B("⬅️ ফিরে যাও", callback_data="ch:back"))
                ch_show(c, f"চ্যানেলে এখনই পোস্ট হবে:\n{d['label']}\n\nনিশ্চিত?", mk)
            elif arg == "now2":
                it, _w = ch_create_item(d, time.time(), immediate=True)
                CH_STATE.pop(uid, None)
                ch_show(c, "📤 পাঠানো হচ্ছে… ফলাফল আলাদা মেসেজে জানাব।", ch_back())
                threading.Thread(target=ch_try_send, args=(it["id"],), daemon=True).start()
            elif arg == "sch":
                st["mode"] = "await_time"
                txt, mk = ch_ask_time(c, st)
                ch_show(c, txt, mk)
        elif act == "back":
            if d:
                ch_show(c, ch_draft_text(d), ch_draft_markup(d))
        elif act == "tre":
            st["mode"] = "await_time" if st.get("draft") else "await_etime"
            txt, mk = ch_ask_time(c, st)
            ch_show(c, txt, mk)
        elif act == "tok":
            if not d or not st.get("ts"):
                _ch_answer(c, "সেশন শেষ, /channel দিন")
                return
            if st["ts"] <= time.time():
                ch_show(c, "⚠️ সময় পেরিয়ে গেছে, আবার সময় দিন।", ch_back())
                st["mode"] = "await_time"
                return
            it, warn = ch_create_item(d, st["ts"])
            CH_STATE.pop(uid, None)
            ch_show(c, f"✅ সেভ হয়েছে (#{bn(it['id'])})\n{it['label']}\n⏰ {fmt_when(it['ts'])}\n({fmt_left(it['ts'])})" + ("\n\n" + warn if warn else ""), ch_back())
        elif act == "etok":
            it = ch_get(st.get("iid")) if st.get("iid") else None
            if not it or not st.get("ts"):
                _ch_answer(c, "সেশন শেষ, /channel দিন")
                return
            with CH_LOCK:
                it.update({"ts": st["ts"], "base_ts": st["ts"], "status": "pending", "tries": 0, "ai_tries": 0, "last_error": ""})
                ch_save()
            ch_backup_now()
            CH_STATE.pop(uid, None)
            ch_show(c, f"✅ সময় বদলানো হয়েছে (#{bn(it['id'])})\n⏰ {fmt_when(it['ts'])}", ch_back())
        elif act == "list":
            t, mk = ch_list_view(arg)
            ch_show(c, t, mk)
        elif act == "i":
            it = ch_get(int(arg))
            if not it:
                ch_show(c, "পোস্টটা আর নেই।", ch_back())
            else:
                t, mk = ch_item_view(it, int(p[3]) if len(p) > 3 else 0)
                ch_show(c, t, mk)
        elif act == "pv":
            it = ch_get(int(arg))
            if it:
                if it["kind"] == "poll":
                    bot.send_message(c.message.chat.id, "🗳 " + it["poll"]["q"] + "\n" + "\n".join("• " + o for o in it["poll"]["opts"]))
                elif it["kind"] == "album":
                    bot.send_media_group(c.message.chat.id, _ch_media_group(it["album"]))
                else:
                    bot.copy_message(c.message.chat.id, it["src_chat"], it["src_msg"])
        elif act == "et":
            it = ch_get(int(arg))
            if not it:
                ch_show(c, "পোস্টটা আর নেই।", ch_back())
            else:
                CH_STATE[uid] = {"mode": "await_etime", "iid": it["id"]}
                txt, mk = ch_ask_time(c, CH_STATE[uid])
                ch_show(c, f"#{bn(it['id'])} {it['label']}\n\n" + txt, mk)
        elif act in ("sn", "sny"):
            it = ch_get(int(arg))
            if not it:
                ch_show(c, "পোস্টটা আর নেই।", ch_back())
            elif act == "sn":
                mk = InlineKeyboardMarkup()
                mk.row(_B("✅ হ্যাঁ, এখনই পাঠাও", callback_data=f"ch:sny:{it['id']}"), _B("⬅️ ফিরে যাও", callback_data=f"ch:i:{it['id']}"))
                ch_show(c, f"চ্যানেলে এখনই পোস্ট হবে:\n{it['label']}\n\nনিশ্চিত?", mk)
            else:
                with CH_LOCK:
                    if it["status"] in ("failed", "missed", "unknown"):
                        it["status"] = "pending"
                    it["tries"] = 0
                    ch_save()
                ch_show(c, "📤 পাঠানো হচ্ছে… ফলাফল আলাদা মেসেজে জানাব।", ch_back())
                threading.Thread(target=ch_try_send, args=(it["id"],), daemon=True).start()
        elif act in ("dl", "dly"):
            it = ch_get(int(arg))
            if not it:
                ch_show(c, "পোস্টটা আর নেই।", ch_back())
            elif act == "dl":
                mk = InlineKeyboardMarkup()
                mk.row(_B("🗑 হ্যাঁ, ডিলিট", callback_data=f"ch:dly:{it['id']}"), _B("⬅️ ফিরে যাও", callback_data=f"ch:i:{it['id']}"))
                ch_show(c, f"ডিলিট করবেন?\n#{bn(it['id'])} {it['label']}\n{fmt_when(it['ts'])}", mk)
            else:
                with CH_LOCK:
                    if it in CH_DATA["schedules"]:
                        CH_DATA["schedules"].remove(it)
                    ch_save()
                ch_backup_now()
                if it.get("own_copy") and STORAGE_CHAT:
                    try:
                        bot.delete_message(STORAGE_CHAT, it["src_msg"])
                    except Exception:
                        pass
                ch_show(c, f"🗑 ডিলিট হয়েছে (#{bn(it['id'])})। এটা আর পাঠানো হবে না।", ch_back())
        elif act == "posts":
            t, mk = ch_posts_view(arg)
            ch_show(c, t, mk)
        elif act in ("p", "pd", "pdy", "pp", "pu", "pe"):
            mid = int(arg)
            off = int(p[3]) if len(p) > 3 else 0
            post = next((x for x in CH_DATA["posts"] if x["mid"] == mid), None)
            if not post:
                ch_show(c, "পোস্টটা তালিকায় নেই।", ch_back())
            elif act == "p":
                mk = InlineKeyboardMarkup()
                mk.row(_B("📌 পিন", callback_data=f"ch:pp:{mid}:{off}"), _B("📍 আনপিন", callback_data=f"ch:pu:{mid}:{off}"))
                row = [_B("🗑 ডিলিট", callback_data=f"ch:pd:{mid}:{off}")]
                if post.get("ptype") in ("text", "caption"):
                    row.insert(0, _B("✏️ লেখা এডিট", callback_data=f"ch:pe:{mid}:{off}"))
                mk.row(*row)
                mk.row(_B("⬅️ তালিকা", callback_data=f"ch:posts:{off}"))
                ch_show(c, f"🗂 {post['label']}\n" + (f"🔗 {CH_LINK}/{mid}" if CH_LINK else ""), mk)
            elif act == "pd":
                mk = InlineKeyboardMarkup()
                mk.row(_B("🗑 হ্যাঁ, চ্যানেল থেকে মুছো", callback_data=f"ch:pdy:{mid}:{off}"), _B("⬅️ ফিরে যাও", callback_data=f"ch:p:{mid}:{off}"))
                ch_show(c, f"চ্যানেল থেকে মুছে ফেলবেন?\n{post['label']}", mk)
            elif act == "pdy":
                bot.delete_message(CHANNEL, mid)
                for x in (post.get("mids") or [])[1:]:
                    try:
                        bot.delete_message(CHANNEL, x)
                    except Exception:
                        pass
                with CH_LOCK:
                    CH_DATA["posts"].remove(post)
                    ch_save()
                t, mk = ch_posts_view(off)
                ch_show(c, "🗑 চ্যানেল থেকে মুছে ফেলা হয়েছে।\n\n" + t, mk)
            elif act == "pp":
                bot.pin_chat_message(CHANNEL, mid, disable_notification=True)
                post["pinned"] = True
                ch_save()
                _ch_answer(c, "📌 পিন হয়েছে")
            elif act == "pu":
                bot.unpin_chat_message(CHANNEL, mid)
                post["pinned"] = False
                ch_save()
                _ch_answer(c, "📍 আনপিন হয়েছে")
            elif act == "pe":
                CH_STATE[uid] = {"mode": "await_edit_text", "post": post}
                mk = InlineKeyboardMarkup()
                mk.row(_B("❌ বাতিল", callback_data="ch:x"))
                ch_show(c, "✏️ নতুন লেখাটা পাঠান (পুরোনো লেখার জায়গায় বসবে)।", mk)
        elif act == "info":
            ch = bot.get_chat(CHANNEL)
            try:
                cnt = bot.get_chat_member_count(CHANNEL)
            except Exception:
                cnt = "?"
            ch_show(c, f"📊 {ch.title}\n👥 Subscriber: {bn(cnt)}\n🔗 {CH_LINK or CHANNEL}\n\n{(ch.description or '')[:300]}", ch_back())
        elif act == "perm":
            lines = []
            try:
                me = bot.get_me()
                cm = bot.get_chat_member(CHANNEL, me.id)
                if cm.status in ("administrator", "creator"):
                    ok = lambda v: "✅" if v else "❌"
                    lines += ["📣 চ্যানেল: Bot Admin ✅", f"{ok(getattr(cm, 'can_post_messages', True))} পোস্ট করা", f"{ok(getattr(cm, 'can_edit_messages', True))} এডিট ও পিন করা", f"{ok(getattr(cm, 'can_delete_messages', True))} ডিলিট করা"]
                else:
                    lines.append("📣 চ্যানেল: ❌ Bot Admin নয়। চ্যানেল → Administrators → Add → আপনার Bot।")
            except Exception as e:
                lines.append("📣 চ্যানেল চেক হয়নি: " + short(e, 120))
            if STORAGE_CHAT:
                try:
                    sm = bot.get_chat_member(STORAGE_CHAT, bot.get_me().id)
                    lines.append("💾 Storage গ্রুপ: " + ("Bot Admin ✅" if sm.status in ("administrator", "creator") else "❌ Bot Admin নয় (Pin করতে Admin লাগবে)"))
                except Exception as e:
                    lines.append("💾 Storage গ্রুপ চেক হয়নি: " + short(e, 120))
            else:
                lines.append("💾 STORAGE_CHAT_ID সেট নেই।")
            ch_show(c, "\n".join(lines), ch_back())
        elif act == "bk":
            try:
                nx_stats_snapshot()
            except Exception:
                pass
            ok = ch_backup_now()
            ch_show(c, "💾 Backup হয়েছে ✅" if ok else "💾 Backup হয়নি। " + (CH_BK["last_err"] or ("STORAGE_CHAT_ID সেট নেই" if not STORAGE_CHAT else "")), ch_back())
        elif act == "help":
            ch_show(c, ch_help_text(), ch_back())
    except Exception as e:
        try:
            bot.send_message(c.message.chat.id, "❌ হয়নি: " + short(e, 250), reply_markup=ch_back())
        except Exception:
            pass
    _ch_answer(c)

# =====================================================================================
# NOVA TOOLS 2 — NEW BLOCK. Added only; no existing line was edited for these features.
#   💳 Payment tracking + 5h reminder   📋 ready replies   📊 daily summary   ❓ FAQ for the AI
#   ⚠️ health alerts   👍/👎 feedback   🧹 blocked-user cleanup
# Where an old function must be observed, a thin wrapper is defined HERE (it calls the original untouched).
# Switch any part off from Render without touching code:  DISABLE_FEATURES = payments,templates,summary,faq,alerts,feedback,cleanup,tracking
# Optional env: PAY_REMIND_HOURS (default 5), SUMMARY_TIME (default 22:00, Bangladesh time)
# =====================================================================================
OFF = set(x.strip() for x in (os.environ.get("DISABLE_FEATURES") or "").lower().split(",") if x.strip())
PAY_REMIND_H = _env_int("PAY_REMIND_HOURS", 5)

def _hhmm(s, d):
    try:
        h, m = str(s).split(":")
        return "%02d:%02d" % (int(h), int(m))
    except Exception:
        return d

SUMMARY_TIME = _hhmm(os.environ.get("SUMMARY_TIME") or "22:00", "22:00")
STATS_FILE = "nova_stats.json"              # local only (questions / ratings log); the daily numbers are kept in the backed-up file
ST = {"qlog": [], "fb": [], "next": 1}
ST_LOCK = threading.Lock()
ST_D = {"dirty": False, "t": 0}
_TL = threading.local()
_AL = {"init": time.time()}
GROQ_STAT = {"fail": 0}
_RS_HIST = []                              # (time, restart count) samples
_BASE_KNOWLEDGE = NOVA_KNOWLEDGE
_SEED_TPL = ["✅ আপনার Payment যাচাই হয়েছে। ধন্যবাদ! 😊",
             "🙏 ধন্যবাদ আপনাকে। আর কিছু জানার থাকলে নির্দ্বিধায় লিখুন।",
             "📸 স্ক্রিনশটটা স্পষ্ট বোঝা যাচ্ছে না, দয়া করে আরেকবার পাঠাবেন?"]

def _on(name):
    return name not in OFF

def _dstr(ts):
    return _cdt.fromtimestamp(ts, BD).strftime("%Y-%m-%d")

def fmt_ago(ts):
    s = max(0, int(time.time() - ts))
    h, r = divmod(s, 3600)
    m = r // 60
    return (f"{bn(h)} ঘণ্টা " if h else "") + f"{bn(m)} মিনিট আগে"

# ---------------- data normalisation (also for old backups that do not have the new keys) ----------------
def _nx_norm():
    with CH_LOCK:
        CH_DATA.setdefault("templates", [])
        CH_DATA.setdefault("tpl_next", 1)
        CH_DATA.setdefault("verify_tpl", None)
        CH_DATA.setdefault("pending", [])
        CH_DATA.setdefault("faq", [])
        CH_DATA.setdefault("faq_next", 1)
        CH_DATA.setdefault("blocked", [])
        CH_DATA.setdefault("daily", {})
        CH_DATA.setdefault("cleanup_ts", 0)
        CH_DATA.setdefault("last_summary", "")
        CH_DATA.setdefault("stats_backup", True)
        CH_DATA.setdefault("stats_snap", None)
        if not CH_DATA["templates"] and not CH_DATA.get("seeded"):
            for t in _SEED_TPL:
                CH_DATA["templates"].append({"id": CH_DATA["tpl_next"], "text": t})
                CH_DATA["tpl_next"] += 1
            CH_DATA["verify_tpl"] = CH_DATA["templates"][0]["id"]
            CH_DATA["seeded"] = True
            ch_save()

def st_load():
    global ST
    try:
        with open(STATS_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict) and "qlog" in d:
            ST = d
            ST.setdefault("fb", [])
            ST.setdefault("next", 1 + max([x["id"] for x in ST["qlog"]] or [0]))
    except Exception:
        pass

def st_save(force=False):
    if not ST_D["dirty"] and not force:
        return
    with ST_LOCK:
        try:
            tmp = STATS_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(ST, f, ensure_ascii=False)
            os.replace(tmp, STATS_FILE)
        except Exception as e:
            print("stats save failed:", repr(e), flush=True)
        ST_D["dirty"] = False
        ST_D["t"] = time.time()

def nx_stats_snapshot():
    """copy the latest questions/ratings into the backed-up data (only when the option is ON)"""
    if not CH_DATA.get("stats_backup", True):
        return False
    with ST_LOCK:
        snap = {"t": int(time.time()), "next": ST["next"],
                "qlog": [dict(x, a=(x.get("a") or "")[:200]) for x in ST["qlog"][-300:]], "fb": list(ST["fb"][-300:])}
    with CH_LOCK:
        CH_DATA["stats_snap"] = snap
        ch_save()
    return True

def nx_stats_restore():
    """after a fresh deploy the local log is empty: bring it back from the backup"""
    global ST
    snap = CH_DATA.get("stats_snap")
    if CH_DATA.get("stats_backup", True) and snap and not ST["qlog"] and not ST["fb"]:
        ST = {"qlog": list(snap.get("qlog", [])), "fb": list(snap.get("fb", [])), "next": snap.get("next", 1)}
        ST_D["dirty"] = True
        return True
    return False

def nx_qlog_add(uid, q, stt, a=""):
    with ST_LOCK:
        rid = ST["next"]
        ST["next"] = rid + 1
        rec = {"id": rid, "t": int(time.time()), "uid": uid, "q": (q or "")[:160], "st": stt, "a": (a or "")[:500]}
        ST["qlog"].append(rec)
        cut = time.time() - 7 * 86400
        if len(ST["qlog"]) > 600 or ST["qlog"][0]["t"] < cut:
            ST["qlog"] = [x for x in ST["qlog"] if x["t"] >= cut][-600:]
        if len(ST["fb"]) > 500:
            ST["fb"] = ST["fb"][-500:]
        ST_D["dirty"] = True
    return rec

def _rec(rid):
    for x in ST["qlog"]:
        if x["id"] == rid:
            return x
    return None

# ---------------- observers around the old AI functions (originals are called unchanged) ----------------
_orig_ask_groq, _orig_ask_ai, _orig_fallback_reply, _orig_main_menu = ask_groq, ask_ai, fallback_reply, main_menu

if _on("tracking"):
    def ask_groq(user_text, uid=None, lang="bn"):
        r = _orig_ask_groq(user_text, uid, lang)
        try:
            if GROQ_KEY:
                GROQ_STAT["fail"] = GROQ_STAT["fail"] + 1 if r is None else 0
            _TL.groq = "off" if r == OFFTOPIC else ("none" if r is None else "ok")
        except Exception:
            pass
        return r

    def ask_ai(user_text, uid=None):
        _TL.groq, _TL.rec, _TL.fb = None, None, None
        res = _orig_ask_ai(user_text, uid)
        try:
            g = getattr(_TL, "groq", None)
            stt = "off" if g == "off" else ("ai" if (g == "ok" and res) else ("local" if res else "none"))
            rec = nx_qlog_add(uid, user_text, stt, res if stt in ("ai", "local") else "")
            _TL.rec = rec
            if res and stt in ("ai", "local") and _on("feedback"):
                _TL.fb = (rec["id"], time.time())
        except Exception:
            pass
        return res

    def fallback_reply(text):
        r = _orig_fallback_reply(text)
        try:
            rec = getattr(_TL, "rec", None)
            if rec is not None:
                rec["st"] = "rule" if r else "unanswered"
                ST_D["dirty"] = True
        except Exception:
            pass
        return r

    def main_menu(lang="bn"):
        mk = _orig_main_menu(lang)
        try:
            fb = getattr(_TL, "fb", None)
            if fb and time.time() - fb[1] < 20:
                mk.row(_B("👍", callback_data=f"fb:u:{fb[0]}"), _B("👎", callback_data=f"fb:d:{fb[0]}"))
                _TL.fb = None
        except Exception:
            pass
        return mk

@bot.callback_query_handler(func=lambda c: c.data.startswith("fb:"))
def nx_fb_cb(c):
    try:
        _, v, rid = c.data.split(":")
        rid = int(rid)
        with ST_LOCK:
            ST["fb"] = [x for x in ST["fb"] if not (x["rid"] == rid and x["uid"] == c.from_user.id)]
            ST["fb"].append({"t": int(time.time()), "rid": rid, "v": 1 if v == "u" else -1, "uid": c.from_user.id})
            ST_D["dirty"] = True
        try:
            bot.edit_message_reply_markup(c.message.chat.id, c.message.message_id, reply_markup=_orig_main_menu(get_lang(c.from_user.id)))
        except Exception:
            pass
        bot.answer_callback_query(c.id, "ধন্যবাদ! 🙏")
    except Exception:
        try:
            bot.answer_callback_query(c.id)
        except Exception:
            pass

# ---------------- 💳 payment tracking ----------------
@bot.message_handler(func=lambda m: not is_admin(m.from_user.id), content_types=["photo", "document"])
def nx_media(m):
    """runs the ORIGINAL handle_media first, then notes a pending payment if the file was forwarded to the admin"""
    prev = MEDIA_LAST.get(m.from_user.id, 0)
    try:
        handle_media(m)
    finally:
        try:
            if _on("payments") and MEDIA_LAST.get(m.from_user.id, 0) != prev:
                nx_pending_add(m)
        except Exception as e:
            print("pending add failed:", repr(e), flush=True)

def nx_pending_add(m):
    u = m.from_user
    now = int(time.time())
    name = f"{u.first_name or ''} {u.last_name or ''}".strip() or "নাম নেই"
    with CH_LOCK:
        p = next((x for x in CH_DATA["pending"] if x["uid"] == u.id and x["status"] == "pending"), None)
        if p:
            p["n"] += 1
            p["last"] = now
        else:
            CH_DATA["pending"].append({"uid": u.id, "name": name, "uname": u.username or "", "ts": now, "last": now, "n": 1, "rem": 0,
                                       "status": "pending", "cap": (m.caption or "")[:80]})
        done = [x for x in CH_DATA["pending"] if x["status"] != "pending"]
        if len(done) > 30:
            for x in done[:-30]:
                CH_DATA["pending"].remove(x)
        ch_save()

def nx_pending_done(uid, how):
    with CH_LOCK:
        changed = False
        for p in CH_DATA["pending"]:
            if p["uid"] == uid and p["status"] == "pending":
                p["status"], p["done_ts"], p["how"] = "done", int(time.time()), how
                changed = True
        if changed:
            ch_save()
    return changed

def nx_pending_card(p):
    t = (f"💳 Payment অপেক্ষায়\n👤 {p['name']}" + (f" @{p['uname']}" if p.get("uname") else " (username নেই)") + f"\n🆔 {p['uid']}\n"
         f"🕒 এসেছে: {fmt_when(p['ts'])}\n⏳ {fmt_ago(p['ts'])}\n📎 {bn(p['n'])}টি ছবি/ফাইল" + (f"\n📝 {p['cap']}" if p.get("cap") else ""))
    mk = InlineKeyboardMarkup()
    mk.row(_B("✅ যাচাই হয়েছে (পাঠাও)", callback_data=f"nx:pv:{p['uid']}"), _B("📋 তৈরি উত্তর", callback_data=f"nx:tp:{p['uid']}"))
    mk.row(_B("✉️ নিজে লিখে উত্তর", callback_data=f"rep_{p['uid']}"), _B("🗑 বাদ দাও", callback_data=f"nx:pd:{p['uid']}"))
    return t, mk

def nx_send_pending(chat, off=0):
    items = sorted([p for p in CH_DATA["pending"] if p["status"] == "pending"], key=lambda p: p["ts"])
    if not items:
        bot.send_message(chat, "💳 কোনো Payment অপেক্ষায় নেই ✅", reply_markup=ch_back())
        return
    off = ch_clamp(off, len(items))
    bot.send_message(chat, f"💳 অপেক্ষায় ({ch_range(off, len(items))}), পুরোনো আগে")
    for p in items[off:off + PAGE]:
        t, mk = nx_pending_card(p)
        bot.send_message(chat, t, reply_markup=mk)
    if off + PAGE < len(items):
        mk = InlineKeyboardMarkup()
        mk.row(_B("⬇️ আরও দেখুন (See more)", callback_data=f"nx:pl:{off + PAGE}"))
        bot.send_message(chat, f"আরও {bn(len(items) - off - PAGE)} জন আছে", reply_markup=mk)


# ---------------- 📋 ready replies ----------------
def nx_tpl(tid):
    return next((x for x in CH_DATA["templates"] if x["id"] == tid), None)

def nx_user_name(uid):
    u = load_users().get(str(uid), {})
    return (f"{u.get('first_name', '')} {u.get('last_name', '')}".strip() or str(uid))

def _nx_mark_blocked(e, uid):
    code = getattr(e, "error_code", None)
    d = str(getattr(e, "description", e)).lower()
    if code == 403 or "deactivated" in d or "chat not found" in d:
        with CH_LOCK:
            b = set(CH_DATA.get("blocked", []))
            b.add(uid)
            CH_DATA["blocked"] = sorted(b)
            ch_save()

def nx_send_to_user(uid, text):
    try:
        reply(uid, uid, text)        # old helper: translates to the user's language and adds the menu
        return True, ""
    except Exception as e:
        _nx_mark_blocked(e, uid)
        return False, short(e, 120)

def nx_tpl_list_view(uid=None):
    mk = InlineKeyboardMarkup()
    t = "📋 তৈরি উত্তর"
    if uid:
        t += f" ({nx_user_name(uid)}-কে পাঠাতে একটা বেছে নিন)"
        for x in CH_DATA["templates"]:
            mk.row(_B(("✅ " if x["id"] == CH_DATA.get("verify_tpl") else "") + x["text"][:40], callback_data=f"nx:ts:{uid}:{x['id']}"))
        mk.row(_B("⬅️ ফিরে যাও", callback_data="nx:pl"))
    else:
        t += "\n\n"
        for x in CH_DATA["templates"]:
            mark = " ✅(যাচাই-বার্তা)" if x["id"] == CH_DATA.get("verify_tpl") else ""
            t += f"#{bn(x['id'])}{mark}\n{x['text']}\n\n"
            mk.row(_B(f"✅ #{x['id']} যাচাই-বার্তা বানাও", callback_data=f"nx:tv:{x['id']}"), _B(f"🗑 #{x['id']}", callback_data=f"nx:td:{x['id']}"))
        mk.row(_B("➕ নতুন তৈরি উত্তর", callback_data="nx:ta"))
        mk.row(_B("⬅️ আরও টুল", callback_data="nx:menu"))
    return t, mk

# ---------------- ❓ FAQ that the AI learns ----------------
def nx_apply_faq():
    global NOVA_KNOWLEDGE
    items = CH_DATA.get("faq", [])
    if not items or not _on("faq"):
        NOVA_KNOWLEDGE = _BASE_KNOWLEDGE
        return
    lines = []
    for x in items:
        lines.append(f"- প্রশ্ন: {x['q']}\n  উত্তর: {x['a']}" if x.get("q") else f"- {x['a']}")
    NOVA_KNOWLEDGE = _BASE_KNOWLEDGE + "\n\n(অ্যাডমিনের যোগ করা অতিরিক্ত সঠিক তথ্য, এগুলোও সঠিক বলে ধরবে)\n" + "\n".join(lines)

def _faq_parse(text):
    t = (text or "").strip()
    if "|" in t:
        q, a = t.split("|", 1)
    elif "\n" in t:
        q, a = t.split("\n", 1)
    else:
        q, a = "", t
    return q.strip()[:200], a.strip()[:800]

def nx_faq_add(q, a):
    with CH_LOCK:
        if len(CH_DATA["faq"]) >= 40:
            return "⚠️ সর্বোচ্চ ৪০টি FAQ রাখা যায়। আগে কিছু ডিলিট করুন।"
        if sum(len(x.get("q", "")) + len(x["a"]) for x in CH_DATA["faq"]) + len(q) + len(a) > 6000:
            return "⚠️ FAQ-এর মোট লেখা অনেক বেড়ে গেছে। কিছু ডিলিট বা ছোট করুন।"
        CH_DATA["faq"].append({"id": CH_DATA["faq_next"], "q": q, "a": a})
        CH_DATA["faq_next"] += 1
        ch_save()
    nx_apply_faq()
    return ""

def nx_faq_view(off=0):
    items = list(reversed(CH_DATA["faq"]))
    t = "❓ FAQ: AI এই তথ্যগুলো সঠিক ধরে উত্তর দেয়।\n\n"
    mk = InlineKeyboardMarkup()
    if not items:
        t += "এখনো কিছু যোগ করা নেই।\n"
    else:
        off = ch_clamp(off, len(items))
        t = f"❓ FAQ: AI এই তথ্যগুলো সঠিক ধরে উত্তর দেয় ({ch_range(off, len(items))})\n\n"
        for x in items[off:off + PAGE]:
            t += f"#{bn(x['id'])} " + (f"প্রশ্ন: {x['q'][:100]}\n   উত্তর: {x['a'][:120]}\n\n" if x.get("q") else f"{x['a'][:150]}\n\n")
            mk.row(_B(f"🗑 #{x['id']} ডিলিট", callback_data=f"nx:fd:{x['id']}:{off}"))
        ch_pager_row(mk, "nx:fl", off, len(items))
    mk.row(_B("➕ নতুন FAQ", callback_data="nx:fa"))
    mk.row(_B("⬅️ আরও টুল", callback_data="nx:menu"))
    return t, mk


def nx_mark_resolved(q, rid=None):
    """after the admin taught the right answer: the question leaves the 'unanswered' and 👎 lists"""
    k = (q or "").strip().lower()
    with ST_LOCK:
        for x in ST["qlog"]:
            if x["q"].strip().lower() == k and x["st"] == "unanswered":
                x["st"] = "faq"
        for f in ST["fb"]:
            r = _rec(f["rid"])
            if f["rid"] == rid or (r and r["q"].strip().lower() == k):
                f["done"] = True
        ST_D["dirty"] = True

def nx_unanswered_view(off=0):
    seen, rows = {}, []
    for x in reversed(ST["qlog"]):
        if x["st"] != "unanswered":
            continue
        k = x["q"].strip().lower()
        if k in seen:
            seen[k]["n"] += 1
            continue
        seen[k] = {"rec": x, "n": 1}
        rows.append(seen[k])
    if not rows:
        return "📭 উত্তর না-পাওয়া কোনো প্রশ্ন নেই ✅ (গত ৭ দিন)", ch_back_tools()
    off = ch_clamp(off, len(rows))
    mk = InlineKeyboardMarkup()
    t = f"📭 Bot যে প্রশ্নের উত্তর দিতে পারেনি, গত ৭ দিন ({ch_range(off, len(rows))}):\n\n"
    for r in rows[off:off + PAGE]:
        x = r["rec"]
        t += f"#{bn(x['id'])} {x['q'][:120]}" + (f"  ({bn(r['n'])} বার)" if r["n"] > 1 else "") + "\n"
        mk.row(_B(f"➕ #{x['id']} উত্তর শেখাও", callback_data=f"nx:uf:{x['id']}:ul"))
    ch_pager_row(mk, "nx:ul", off, len(rows))
    mk.row(_B("⬅️ আরও টুল", callback_data="nx:menu"))
    return t, mk


def nx_bad_view(off=0):
    """👎 answers that still need a fix (a fixed one disappears from here)"""
    ups = sum(1 for x in ST["fb"] if x["v"] > 0)
    downs = [x for x in ST["fb"] if x["v"] < 0]
    items, seen = [], set()
    for f in reversed(downs):
        if f.get("done"):
            continue
        r = _rec(f["rid"])
        k = r["q"].strip().lower() if r else None
        if not r or k in seen:
            continue
        seen.add(k)
        items.append(r)
    t = f"👍 {bn(ups)}   👎 {bn(len(downs))}  (গত ৭ দিন)\n🛠 ঠিক করা বাকি: {bn(len(items))}টি\n\n"
    mk = InlineKeyboardMarkup()
    if not items:
        t += "ঠিক করার মতো 👎 পাওয়া উত্তর নেই ✅"
    else:
        off = ch_clamp(off, len(items))
        t += f"({ch_range(off, len(items))})\n\n"
        for r in items[off:off + PAGE]:
            t += f"#{bn(r['id'])} ❓ {r['q'][:100]}\n🤖 {r['a'][:120]}\n\n"
            mk.row(_B(f"➕ #{r['id']} সঠিক উত্তর শেখাও", callback_data=f"nx:uf:{r['id']}:bl"))
        ch_pager_row(mk, "nx:bl", off, len(items))
    mk.row(_B("⬅️ আরও টুল", callback_data="nx:menu"))
    return t, mk


def ch_back_tools():
    mk = InlineKeyboardMarkup()
    mk.row(_B("⬅️ আরও টুল", callback_data="nx:menu"))
    return mk

# ---------------- 📊 daily summary ----------------
def nx_day_numbers(day):
    qs = [x for x in ST["qlog"] if _dstr(x["t"]) == day]
    fbs = [x for x in ST["fb"] if _dstr(x["t"]) == day]
    top = {}
    for x in qs:
        k = x["q"].strip().lower()[:60]
        top[k] = top.get(k, 0) + 1
    return {"q": len(qs), "ai": sum(1 for x in qs if x["st"] in ("ai", "local", "rule", "faq")), "off": sum(1 for x in qs if x["st"] == "off"),
            "un": sum(1 for x in qs if x["st"] == "unanswered"), "up": sum(1 for x in fbs if x["v"] > 0), "down": sum(1 for x in fbs if x["v"] < 0),
            "top": sorted(top.items(), key=lambda kv: -kv[1])[:5]}

def nx_summary_text(day=None):
    day = day or ch_now().strftime("%Y-%m-%d")
    n = nx_day_numbers(day)
    users = load_users()
    today = datetime.datetime.now().strftime("%d %b %Y")
    joined = sum(1 for u in users.values() if u.get("join_date") == today)
    active = sum(1 for u in users.values() if str(u.get("last_active", "")).startswith(today))
    blocked = set(CH_DATA.get("blocked", []))
    pend = sorted([p for p in CH_DATA["pending"] if p["status"] == "pending"], key=lambda p: p["ts"])
    soon = sum(1 for it in CH_DATA["schedules"] if it["status"] == "pending" and it["ts"] < time.time() + 86400)
    t = (f"📊 আজকের সারাংশ ({bn(day)})\n\n👥 মোট ইউজার: {bn(len(users))}"
         + (f" (ব্লক/বন্ধ: {bn(len(blocked))})" if blocked else "") + f"\n🆕 আজ নতুন: {bn(joined)}   🟢 আজ সক্রিয়: {bn(active)}\n\n"
         f"💬 আজ প্রশ্ন: {bn(n['q'])}\n   ✅ উত্তর দেওয়া: {bn(n['ai'])}\n   🚫 বিষয়ের বাইরে: {bn(n['off'])}\n   ❓ উত্তর পাইনি: {bn(n['un'])}\n")
    if n["top"]:
        t += "\n🔥 বেশি জিজ্ঞাসিত:\n" + "\n".join(f"{bn(i + 1)}) {k} ({bn(v)} বার)" for i, (k, v) in enumerate(n["top"])) + "\n"
    t += f"\n👍 {bn(n['up'])}   👎 {bn(n['down'])}\n💳 Payment অপেক্ষায়: {bn(len(pend))}" + (f" (সবচেয়ে পুরোনো: {fmt_ago(pend[0]['ts'])})" if pend else "")
    t += f"\n⏰ আগামী ২৪ ঘণ্টায় শিডিউল: {bn(soon)}টি"
    if users and time.time() - CH_DATA.get("cleanup_ts", 0) > 14 * 86400:
        t += "\n\n🧹 অনেকদিন ব্লক-পরিষ্কার হয়নি। /cleanup চালাতে পারেন।"
    return t

def nx_summary_markup():
    mk = InlineKeyboardMarkup()
    mk.row(_B("📭 উত্তর না পাওয়া", callback_data="nx:ul"), _B("💳 Payment তালিকা", callback_data="nx:pl"))
    return mk

def nx_summary_send():
    day = ch_now().strftime("%Y-%m-%d")
    n = nx_day_numbers(day)
    with CH_LOCK:
        CH_DATA["daily"][day] = {k: n[k] for k in ("q", "ai", "off", "un", "up", "down")}
        for k in sorted(CH_DATA["daily"])[:-60]:
            CH_DATA["daily"].pop(k, None)
        CH_DATA["last_summary"] = day
        ch_save()
    nx_stats_snapshot()
    ch_notify(nx_summary_text(day), nx_summary_markup())

# ---------------- 🧹 blocked-user cleanup ----------------
CLEAN = {"running": False}

def nx_cleanup_run(chat):
    if CLEAN["running"]:
        return
    CLEAN["running"] = True
    try:
        ids = [int(u) for u in load_users().keys() if int(u) != ADMIN_TELEGRAM_ID]
        blocked, ok = set(), 0
        for uid in ids:
            for attempt in (0, 1):
                try:
                    bot.send_chat_action(uid, "typing")
                    ok += 1
                except Exception as e:
                    code = getattr(e, "error_code", None)
                    d = str(getattr(e, "description", e)).lower()
                    if code == 429 and attempt == 0:
                        try:
                            time.sleep(min(int(e.result_json["parameters"]["retry_after"]), 30) + 1)
                        except Exception:
                            time.sleep(5)
                        continue
                    if code == 403 or "deactivated" in d or "chat not found" in d:
                        blocked.add(uid)
                break
            time.sleep(0.06)
        with CH_LOCK:
            CH_DATA["blocked"] = sorted(blocked)
            CH_DATA["cleanup_ts"] = int(time.time())
            ch_save()
        bot.send_message(chat, f"🧹 পরিষ্কার শেষ\n✅ সক্রিয়: {bn(ok)} জন\n🚫 ব্লক/বন্ধ: {bn(len(blocked))} জন\n\nইউজার ডেটা মোছা হয়নি, শুধু চিহ্নিত করা হয়েছে। Channel-এর 'ইউজারদেরও পাঠাও' এখন এদের বাদ দেবে।", reply_markup=ch_back_tools())
    except Exception as e:
        try:
            bot.send_message(chat, "❌ পরিষ্কার করা যায়নি: " + short(e, 200))
        except Exception:
            pass
    finally:
        CLEAN["running"] = False

# ---------------- ⚠️ alerts, reminders, daily summary: run from the scheduler loop ----------------
def nx_alert(key, text, cool):
    if time.time() - _AL.get(key, 0) < cool:
        return
    _AL[key] = time.time()
    ch_notify(text)

def nx_tick():
    now = time.time()
    if _on("payments"):
        due = []
        with CH_LOCK:
            for p in CH_DATA["pending"]:
                if p["status"] != "pending":
                    continue
                age = now - p["ts"]
                if (p["rem"] == 0 and age > PAY_REMIND_H * 3600) or (p["rem"] == 1 and age > 12 * 3600):
                    p["rem"] += 1
                    due.append(dict(p))
            if due:
                ch_save()
        for p in due:
            t, mk = nx_pending_card(p)
            ch_notify(("⏰ রিমাইন্ডার: ইউজার অনেকক্ষণ অপেক্ষায়!\n\n" if p["rem"] == 1 else "⚠️ ১২ ঘণ্টার বেশি হয়ে গেছে!\n\n") + t, mk)
    if _on("summary"):
        d = ch_now()
        if d.strftime("%H:%M") >= SUMMARY_TIME and CH_DATA.get("last_summary") != d.strftime("%Y-%m-%d"):
            nx_summary_send()
    if _on("alerts"):
        try:
            cur = BACKUP.get("msg_id")
            if cur != _AL.get("bk_id"):
                _AL["bk_id"], _AL["bk_t"] = cur, now
            if BACKUP.get("dirty") and now - _AL.get("bk_t", _AL["init"]) > 1800:
                nx_alert("bk", "⚠️ ইউজার ডেটার (users.json) Backup ৩০ মিনিটের বেশি সময় ধরে হচ্ছে না। অ্যাডমিন চ্যাটে Pin করা ফাইল দেখুন।", 6 * 3600)
            if STORAGE_CHAT and CH_BK["dirty"] and now - max(CH_BK["last"], _AL["init"]) > 900:
                nx_alert("chbk", "⚠️ Channel Backup (Storage গ্রুপ) হচ্ছে না। কারণ: " + (CH_BK["last_err"] or "জানা নেই") + "\nBot গ্রুপের Admin কি না দেখুন (/channel → 🔍 পারমিশন চেক)।", 6 * 3600)
            bs = globals().get("BOT_STATE") or {}
            r = bs.get("restarts", 0)
            hist = _RS_HIST
            hist.append((now, r))
            del hist[:-200]
            old = [x for x in hist if now - x[0] >= 1800]
            base = old[-1][1] if old else hist[0][1]
            if r - base >= 3:
                nx_alert("rs", f"⚠️ Bot ৩০ মিনিটে {bn(r - base)} বার Restart হয়েছে।\nশেষ ত্রুটি: {str(bs.get('last_error', ''))[:200]}", 3600)
            if GROQ_KEY and GROQ_STAT["fail"] >= 5:
                nx_alert("groq", f"⚠️ AI (Groq) পরপর {bn(GROQ_STAT['fail'])} বার ব্যর্থ। Bot এখন নিজস্ব ব্রেইনে চলছে। Key বা লিমিট দেখুন (/check)।", 3 * 3600)
        except Exception as e:
            print("alert check error:", repr(e), flush=True)
    if ST_D["dirty"] and now - ST_D["t"] > 45:
        st_save()
    snap = CH_DATA.get("stats_snap") or {}
    if CH_DATA.get("stats_backup", True) and ST["qlog"] and now - snap.get("t", 0) > 6 * 3600 and snap.get("next") != ST["next"]:
        nx_stats_snapshot()                  # every 6 hours, only if something new happened

# ---------------- admin UI ----------------
def nx_menu_markup():
    npend = sum(1 for p in CH_DATA["pending"] if p["status"] == "pending")
    mk = InlineKeyboardMarkup()
    mk.row(_B(f"💳 Payment তালিকা ({bn(npend)})", callback_data="nx:pl"), _B("📋 তৈরি উত্তর", callback_data="nx:tl"))
    mk.row(_B("❓ FAQ (AI-র তথ্য)", callback_data="nx:fl"), _B("📭 উত্তর না পাওয়া", callback_data="nx:ul"))
    mk.row(_B("👎 খারাপ রেটিং", callback_data="nx:bl"), _B("🧹 ব্লক পরিষ্কার", callback_data="nx:cu"))
    mk.row(_B("📊 আজকের সারাংশ", callback_data="nx:sm"), _B("💾 প্রশ্ন/রেটিং Backup: " + ("ON" if CH_DATA.get("stats_backup", True) else "OFF"), callback_data="nx:sb"))
    mk.row(_B("⬅️ মেনু", callback_data="ch:menu"))
    return mk

def _nx_adm(m):
    return m.chat.type == "private" and is_admin(m.from_user.id)

@bot.message_handler(commands=["tools"])
def nx_cmd_tools(m):
    if _nx_adm(m):
        bot.send_message(m.chat.id, "🧰 আরও টুল", reply_markup=nx_menu_markup())

@bot.message_handler(commands=["pending"])
def nx_cmd_pending(m):
    if _nx_adm(m):
        nx_send_pending(m.chat.id)

@bot.message_handler(commands=["templates"])
def nx_cmd_templates(m):
    if _nx_adm(m):
        t, mk = nx_tpl_list_view()
        bot.send_message(m.chat.id, t[:4000], reply_markup=mk)

@bot.message_handler(commands=["faq"])
def nx_cmd_faq(m):
    if _nx_adm(m):
        t, mk = nx_faq_view()
        bot.send_message(m.chat.id, t[:4000], reply_markup=mk)

@bot.message_handler(commands=["unanswered"])
def nx_cmd_unanswered(m):
    if _nx_adm(m):
        t, mk = nx_unanswered_view()
        bot.send_message(m.chat.id, t[:4000], reply_markup=mk)

@bot.message_handler(commands=["feedback"])
def nx_cmd_feedback(m):
    if _nx_adm(m):
        t, mk = nx_bad_view()
        bot.send_message(m.chat.id, t[:4000], reply_markup=mk)

@bot.message_handler(commands=["summary"])
def nx_cmd_summary(m):
    if _nx_adm(m):
        bot.send_message(m.chat.id, nx_summary_text(), reply_markup=nx_summary_markup())

@bot.message_handler(commands=["cleanup"])
def nx_cmd_cleanup(m):
    if _nx_adm(m):
        bot.send_message(m.chat.id, "🧹 ইউজারদের চেক করা শুরু হলো (১–২ মিনিট লাগতে পারে)। শেষ হলে জানাব।")
        threading.Thread(target=nx_cleanup_run, args=(m.chat.id,), daemon=True).start()

def nx_flow(m, st):
    """text steps of the new tools (called from ch_flow)"""
    uid = m.from_user.id
    mode = st.get("mode")
    mk = InlineKeyboardMarkup()
    mk.row(_B("❌ বাতিল", callback_data="ch:x"))
    txt = (m.text or "").strip()
    if not txt:
        bot.send_message(m.chat.id, "⚠️ লেখা পাঠান।", reply_markup=mk)
        return
    if mode == "nx_tpl_add":
        if len(CH_DATA["templates"]) >= 12 or len(txt) > 500:
            bot.send_message(m.chat.id, "⚠️ সর্বোচ্চ ১২টি তৈরি উত্তর, প্রতিটি ৫০০ অক্ষরের মধ্যে। আগে কিছু ডিলিট করুন বা ছোট করুন।", reply_markup=mk)
            return
        with CH_LOCK:
            CH_DATA["templates"].append({"id": CH_DATA["tpl_next"], "text": txt})
            CH_DATA["tpl_next"] += 1
            ch_save()
        CH_STATE.pop(uid, None)
        t, kb = nx_tpl_list_view()
        bot.send_message(m.chat.id, "✅ যোগ হয়েছে।\n\n" + t[:3900], reply_markup=kb)
    elif mode == "nx_faq_add":
        q, a = _faq_parse(txt)
        if not a:
            bot.send_message(m.chat.id, "⚠️ উত্তরটা লিখুন।", reply_markup=mk)
            return
        err = nx_faq_add(q, a)
        if err:
            bot.send_message(m.chat.id, err, reply_markup=mk)
            return
        CH_STATE.pop(uid, None)
        t, kb = nx_faq_view()
        bot.send_message(m.chat.id, "✅ AI এখন থেকে এটা জানবে।\n\n" + t[:3900], reply_markup=kb)
    elif mode == "nx_faq_ans":
        err = nx_faq_add(st.get("q", ""), txt[:800])
        if err:
            bot.send_message(m.chat.id, err, reply_markup=mk)
            return
        nx_mark_resolved(st.get("q", ""), st.get("rid"))
        CH_STATE.pop(uid, None)
        back = InlineKeyboardMarkup()
        if st.get("from") in ("ul", "bl"):
            back.row(_B("⬅️ তালিকায় ফিরে যান", callback_data=f"nx:{st['from']}"))
        back.row(_B("⬅️ আরও টুল", callback_data="nx:menu"))
        bot.send_message(m.chat.id, "✅ শিখে নিয়েছি। এই প্রশ্নটা এখন তালিকা থেকে সরে গেছে, AI এই ধরনের প্রশ্নে এই তথ্য ব্যবহার করবে।", reply_markup=back)
    else:
        CH_STATE.pop(uid, None)

def nx_ask_text(c, mode, text, **extra):
    CH_STATE[c.from_user.id] = dict({"mode": mode}, **extra)
    mk = InlineKeyboardMarkup()
    mk.row(_B("❌ বাতিল", callback_data="ch:x"))
    ch_show(c, text, mk)

@bot.callback_query_handler(func=lambda c: c.data.startswith("nx:"))
def nx_callbacks(c):
    if not is_admin(c.from_user.id):
        _ch_answer(c)
        return
    p = c.data.split(":")
    act = p[1]
    a1 = p[2] if len(p) > 2 else None
    a2 = p[3] if len(p) > 3 else None
    try:
        if act == "menu":
            ch_show(c, "🧰 আরও টুল", nx_menu_markup())
        elif act == "pl":
            if a1:
                try:
                    bot.edit_message_reply_markup(c.message.chat.id, c.message.message_id, reply_markup=None)    # the pressed See-more button goes away
                except Exception:
                    pass
            nx_send_pending(c.message.chat.id, a1)
        elif act in ("pv", "ts"):
            uid = int(a1)
            tid = CH_DATA.get("verify_tpl") if act == "pv" else int(a2)
            tpl = nx_tpl(tid)
            if not tpl:
                ch_show(c, "⚠️ যাচাই-বার্তা সেট করা নেই। /templates থেকে একটা বেছে নিন।", ch_back_tools())
            else:
                mk = InlineKeyboardMarkup()
                mk.row(_B("✅ পাঠাও", callback_data=f"nx:tsy:{uid}:{tid}"), _B("⬅️ ফিরে যাও", callback_data=f"nx:tp:{uid}"))
                ch_show(c, f"✉️ {nx_user_name(uid)}-কে এই মেসেজ যাবে:\n\n{tpl['text']}", mk)
        elif act == "tsy":
            uid, tpl = int(a1), nx_tpl(int(a2))
            ok, err = nx_send_to_user(uid, tpl["text"]) if tpl else (False, "মেসেজ নেই")
            if ok:
                nx_pending_done(uid, "template")
                ch_show(c, f"✅ {nx_user_name(uid)}-কে পাঠানো হয়েছে। Payment তালিকা থেকে সরানো হলো।", ch_back_tools())
            else:
                ch_show(c, f"❌ পাঠানো যায়নি ({err})। ইউজার Bot ব্লক করে থাকতে পারে।", ch_back_tools())
        elif act == "tp":
            t, mk = nx_tpl_list_view(int(a1))
            ch_show(c, t, mk)
        elif act == "pd":
            nx_pending_done(int(a1), "dismissed")
            ch_show(c, "🗑 তালিকা থেকে বাদ দেওয়া হয়েছে (ইউজারকে কিছু পাঠানো হয়নি)।", ch_back_tools())
        elif act == "tl":
            t, mk = nx_tpl_list_view()
            ch_show(c, t, mk)
        elif act == "ta":
            nx_ask_text(c, "nx_tpl_add", "📋 নতুন তৈরি উত্তরের লেখাটা পাঠান।")
        elif act == "td":
            with CH_LOCK:
                CH_DATA["templates"] = [x for x in CH_DATA["templates"] if x["id"] != int(a1)]
                if CH_DATA.get("verify_tpl") == int(a1):
                    CH_DATA["verify_tpl"] = CH_DATA["templates"][0]["id"] if CH_DATA["templates"] else None
                ch_save()
            t, mk = nx_tpl_list_view()
            ch_show(c, t, mk)
        elif act == "tv":
            with CH_LOCK:
                CH_DATA["verify_tpl"] = int(a1)
                ch_save()
            t, mk = nx_tpl_list_view()
            ch_show(c, t, mk)
        elif act == "fl":
            t, mk = nx_faq_view(a1)
            ch_show(c, t, mk)
        elif act == "fa":
            nx_ask_text(c, "nx_faq_add", "❓ নতুন তথ্য পাঠান।\nনিয়ম: 'প্রশ্ন | উত্তর' (এক মেসেজে), অথবা প্রথম লাইনে প্রশ্ন, পরের লাইনে উত্তর। শুধু একটা তথ্য লিখলেও চলবে।")
        elif act == "fd":
            with CH_LOCK:
                CH_DATA["faq"] = [x for x in CH_DATA["faq"] if x["id"] != int(a1)]
                ch_save()
            nx_apply_faq()
            t, mk = nx_faq_view(a2)
            ch_show(c, t, mk)
        elif act == "ul":
            t, mk = nx_unanswered_view(a1)
            ch_show(c, t, mk)
        elif act == "bl":
            t, mk = nx_bad_view(a1)
            ch_show(c, t, mk)
        elif act == "uf":
            r = _rec(int(a1))
            if not r:
                ch_show(c, "প্রশ্নটা আর লগে নেই।", ch_back_tools())
            else:
                nx_ask_text(c, "nx_faq_ans", f"❓ প্রশ্ন: {r['q']}\n\nএর সঠিক উত্তরটা লিখে পাঠান, AI এটা শিখে নেবে।", q=r["q"], rid=r["id"], **{"from": a2 or "ul"})
        elif act == "cu":
            ch_show(c, "🧹 ইউজারদের চেক করা শুরু হলো (১–২ মিনিট লাগতে পারে)। শেষ হলে জানাব।", ch_back_tools())
            threading.Thread(target=nx_cleanup_run, args=(c.message.chat.id,), daemon=True).start()
        elif act == "sm":
            ch_show(c, nx_summary_text(), nx_summary_markup())
        elif act == "sb":
            with CH_LOCK:
                CH_DATA["stats_backup"] = not CH_DATA.get("stats_backup", True)
                if not CH_DATA["stats_backup"]:
                    CH_DATA["stats_snap"] = None
                ch_save()
            if CH_DATA["stats_backup"]:
                nx_stats_snapshot()
            ch_show(c, "💾 প্রশ্ন ও রেটিংয়ের Backup এখন " + ("ON ✅ (প্রতি ৬ ঘণ্টায় এবং দৈনিক সারাংশের সময় সেভ হয়)" if CH_DATA["stats_backup"] else "OFF ❌ (পুরোনো Backup কপি মুছে ফেলা হয়েছে)"), nx_menu_markup())
    except Exception as e:
        try:
            bot.send_message(c.message.chat.id, "❌ হয়নি: " + short(e, 250), reply_markup=ch_back_tools())
        except Exception:
            pass
    _ch_answer(c)

ch_init()
# ===================== END OF CHANNEL TOOLS BLOCK =====================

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
