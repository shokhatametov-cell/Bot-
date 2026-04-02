import telebot
from telebot import types
import sqlite3

# ===== CONFIG =====
TOKEN = "7210282037:AAEwMxHrBqfo12I733EsilO2BNeQZrljlBQ"
bot = telebot.TeleBot(TOKEN)

ADMIN = 1896321851
BOT_USERNAME = "Shokh_PremiumBot"

CHANNELS = ["@shokh_vss"]
GROUPS = ["@shokh_group"]

# ===== DATABASE =====
conn = sqlite3.connect("startup.db", check_same_thread=False)
cursor = conn.cursor()

# Users table
cursor.execute("""
CREATE TABLE IF NOT EXISTS users(
    user_id INTEGER PRIMARY KEY,
    points INTEGER DEFAULT 0,
    coins INTEGER DEFAULT 0,
    referrals INTEGER DEFAULT 0,
    invited_by INTEGER,
    premium INTEGER DEFAULT 0,
    invited_count INTEGER DEFAULT 0
)
""")

# Invites table
cursor.execute("""
CREATE TABLE IF NOT EXISTS invites(
    invited_user INTEGER UNIQUE,
    inviter INTEGER
)
""")

# Logs table
cursor.execute("""
CREATE TABLE IF NOT EXISTS logs(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    action TEXT
)
""")
conn.commit()

# ===== HELPERS =====
def log(uid, action):
    cursor.execute("INSERT INTO logs(user_id, action) VALUES(?,?)",(uid,action))
    conn.commit()

def get_user(uid):
    cursor.execute("SELECT * FROM users WHERE user_id=?",(uid,))
    return cursor.fetchone()

def add_user(uid, ref=None):
    if not get_user(uid):
        cursor.execute("INSERT INTO users(user_id, invited_by) VALUES(?,?)",(uid,ref))
        conn.commit()
        if ref and ref != uid:
            cursor.execute("SELECT * FROM invites WHERE invited_user=?",(uid,))
            if not cursor.fetchone():
                cursor.execute("INSERT INTO invites VALUES(?,?)",(uid,ref))
                cursor.execute("""
                UPDATE users SET points=points+1, coins=coins+1, referrals=referrals+1 
                WHERE user_id=?
                """,(ref,))
                conn.commit()
                log(ref,f"+1 referral from {uid}")

def add_points(uid, points):
    cursor.execute("UPDATE users SET points=points+?, coins=coins+? WHERE user_id=?",(points, points, uid))
    conn.commit()

def check_sub(uid):
    for ch in CHANNELS + GROUPS:
        try:
            m = bot.get_chat_member(ch, uid)
            if m.status not in ["member","administrator","creator"]:
                return False
        except:
            return False
    return True

# ===== MENU =====
def join_menu(uid):
    kb = types.InlineKeyboardMarkup()
    for ch in CHANNELS:
        kb.add(types.InlineKeyboardButton(f"📢 {ch}", url=f"https://t.me/{ch.replace('@','')}"))
    for gr in GROUPS:
        kb.add(types.InlineKeyboardButton(f"👥 {gr}", url=f"https://t.me/{gr.replace('@','')}"))
    kb.add(types.InlineKeyboardButton("✅ Tekshirish", callback_data="check"))
    bot.send_message(uid,"❌ Iltimos, majburiy obunaga a'zo bo‘ling:", reply_markup=kb)

def menu(uid):
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("👤 Profil", callback_data="profile"),
        types.InlineKeyboardButton("👥 Taklif", callback_data="ref"),
        types.InlineKeyboardButton("💰 Ball sotib olish", callback_data="buy"),
        types.InlineKeyboardButton("📜 Qoidalar", callback_data="rules")
    )
    if uid == ADMIN:
        kb.add(types.InlineKeyboardButton("⚙ Admin Panel", callback_data="admin"))
    bot.send_message(uid,"📋 Asosiy menyu:", reply_markup=kb)

# ===== START COMMAND =====
@bot.message_handler(commands=['start'])
def start(msg):
    uid = msg.chat.id
    args = msg.text.split()
    ref = None
    if len(args) > 1:
        try:
            ref = int(args[1])
        except:
            pass

    add_user(uid, ref)

    if not check_sub(uid):
        join_menu(uid)
        return

    bot.send_message(uid,"🚀 Xush kelibsiz, FINAL STARTUP BOT!")
    menu(uid)

# ===== CALLBACK HANDLER =====
@bot.callback_query_handler(func=lambda c: True)
def cb(c):
    uid = c.message.chat.id
    user = get_user(uid)

    if not user:
        add_user(uid)
        user = get_user(uid)

    if c.data=="check":
        if check_sub(uid):
            menu(uid)
        else:
            join_menu(uid)

    elif c.data=="profile":
        bot.send_message(uid,f"""
👤 Profil
💰 Ball: {user[1]}
🪙 Coin: {user[2]}
👥 Referrallar: {user[3]}
💎 Premium: {user[5]}
""")

    elif c.data=="ref":
        link=f"https://t.me/{BOT_USERNAME}?start={uid}"
        bot.send_message(uid,f"👥 Sizning referral linkingiz:\n{link}")

    elif c.data=="buy":
        bot.send_message(uid,"💵 Ball sotish yoki Premium olish uchun admin bilan bog‘laning: @shoxruxaxi")

    elif c.data=="rules":
        bot.send_message(uid,"📜 Qoidalar:\n- Fake userlar bloklanadi ❌\n- Majburiy obuna zarur ✅")

    elif c.data=="admin" and uid==ADMIN:
        kb = types.InlineKeyboardMarkup()
        kb.add(
            types.InlineKeyboardButton("➕ Ball berish", callback_data="give"),
            types.InlineKeyboardButton("📊 Statistika", callback_data="stat"),
            types.InlineKeyboardButton("📜 Loglar", callback_data="logs")
        )
        bot.send_message(uid,"⚙ Admin Panel", reply_markup=kb)

    elif c.data=="stat":
        cursor.execute("SELECT COUNT(*) FROM users")
        u = cursor.fetchone()[0]
        cursor.execute("SELECT SUM(points) FROM users")
        total = cursor.fetchone()[0] or 0
        bot.send_message(uid,f"👥 Foydalanuvchilar: {u}\n💰 Umumiy ball: {total}")

    elif c.data=="logs":
        cursor.execute("SELECT * FROM logs ORDER BY id DESC LIMIT 10")
        logs = cursor.fetchall()
        text=""
        for l in logs:
            text+=f"{l[1]} -> {l[2]}\n"
        bot.send_message(uid,text)

# ===== GROUP TRACKING =====
@bot.message_handler(content_types=['new_chat_members'])
def join_group(msg):
    inviter = msg.from_user.id
    for u in msg.new_chat_members:
        if u.is_bot or u.id==inviter:
            return
        add_points(inviter, 2)
        log(inviter,f"+2 group add ({u.id})")
        bot.send_message(inviter,"👥 +2 ball (odam qo‘shdingiz)")

@bot.message_handler(content_types=['left_chat_member'])
def leave_group(msg):
    inviter = msg.from_user.id
    user = msg.left_chat_member
    try:
        add_points(inviter, -2)
        log(inviter,f"-2 group leave ({user.id})")
        bot.send_message(inviter,"❌ Odam chiqdi -2 ball")
    except:
        pass

# ===== RUN =====
bot.infinity_polling()