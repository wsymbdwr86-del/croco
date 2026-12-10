"""
Black CROCO (@blackcroco_bot) - Standalone Dual Telegram Bot
يشمل: قائمة الأدمن، البونص الترحيبي، الأكواد، الحظر وفك الحظر، إحصائيات المستخدمين، وإدارة طلبات الشحن والسحب عبر البوت الثاني.
المتطلبات: pip install pyTelegramBotAPI
"""
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
import telebot
from telebot import types

MAIN_BOT_TOKEN = "YOUR_MAIN_BOT_TOKEN"
FINANCE_BOT_TOKEN = "YOUR_SECOND_FINANCE_BOT_TOKEN"
FINANCE_ADMIN_CHAT_ID = "7110803688"
ADMIN_IDS = {"7110803688"}
CURRENCY = "ل.س"

bot = telebot.TeleBot(MAIN_BOT_TOKEN)
finance_bot = telebot.TeleBot(FINANCE_BOT_TOKEN) if FINANCE_BOT_TOKEN and "YOUR_" not in FINANCE_BOT_TOKEN else None

DB_FILE = "croco_bot_data.json"
LOCK = threading.Lock()

def load_data():
    if not os.path.exists(DB_FILE):
        return {
            "welcome_bonus_enabled": True,
            "welcome_bonus_amount": 10000000,
            "users": {},
            "codes": {},
            "requests": []
        }
    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_data(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def main_menu(uid):
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("💰 رصيدي والإحصائيات", callback_data="balance"),
        types.InlineKeyboardButton("🎁 استرداد كود", callback_data="redeem"),
        types.InlineKeyboardButton("💳 شحن رصيد", callback_data="deposit"),
        types.InlineKeyboardButton("💸 سحب أرباح", callback_data="withdraw"),
    )
    if str(uid) in ADMIN_IDS:
        kb.add(types.InlineKeyboardButton("👑 قائمة الأدمن", callback_data="admin_menu"))
    return kb

def admin_menu():
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("🎁 البونص الترحيبي", callback_data="adm_bonus"),
        types.InlineKeyboardButton("🎟 إنشاء كود هدية", callback_data="adm_code"),
        types.InlineKeyboardButton("📢 الاشتراك الإجباري", callback_data="adm_fsub"),
        types.InlineKeyboardButton("🚫 حظر مستخدم", callback_data="adm_ban"),
        types.InlineKeyboardButton("✅ فك الحظر", callback_data="adm_unban"),
        types.InlineKeyboardButton("👤 إحصائيات مستخدم", callback_data="adm_user_stats"),
        types.InlineKeyboardButton("📊 إحصائيات البوت", callback_data="adm_stats"),
    )
    return kb

def check_subscription(uid):
    if str(uid) in ADMIN_IDS:
        return []
    data = load_data()
    if not data.get("fsub_enabled", True):
        return []
    missing = []
    for ch in data.get("channels", []):
        try:
            member = bot.get_chat_member(ch["id"], int(uid))
            if member.status not in ("member", "administrator", "creator"):
                missing.append(ch)
        except Exception:
            missing.append(ch)
    return missing

def send_fsub_gate(chat_id, missing):
    kb = types.InlineKeyboardMarkup()
    for ch in missing:
        kb.add(types.InlineKeyboardButton(f"📢 اشترك في {ch['title']}", url=ch["link"]))
    kb.add(types.InlineKeyboardButton("🔄 تحققت من الاشتراك", callback_data="check_fsub"))
    bot.send_message(chat_id, "📢 يجب الاشتراك في القنوات التالية أولاً لاستخدام البوت:", reply_markup=kb)

@bot.message_handler(commands=["start"])
def cmd_start(msg):
    uid = str(msg.from_user.id)
    missing = check_subscription(uid)
    if missing:
        return send_fsub_gate(msg.chat.id, missing)
    with LOCK:
        data = load_data()
        u = data["users"].get(uid)
        if u and u.get("banned"):
            return bot.reply_to(msg, f"⛔ حسابك محظور.\nالسبب: {u.get('ban_reason', 'مخالفة القوانين')}")
        bonus_txt = ""
        if not u:
            bonus = data["welcome_bonus_amount"] if data["welcome_bonus_enabled"] else 0
            data["users"][uid] = {
                "username": f"@{msg.from_user.username}" if msg.from_user.username else uid,
                "first_name": msg.from_user.first_name or "لاعب",
                "balance": bonus,
                "welcome_bonus": bonus,
                "deposited": 0,
                "withdrawn": 0,
                "used_codes": [],
                "banned": False,
                "ban_reason": "",
            }
            save_data(data)
            if bonus > 0:
                bonus_txt = f"\n\n🎁 تم إضافة بونص ترحيبي لحسابك بقيمة +{bonus}{CURRENCY}!"
        bal = data["users"][uid]["balance"]
    bot.send_message(msg.chat.id, f"أهلاً بك في AZAR CROCO (@Croro1246bot)!{bonus_txt}\nرصيدك: {bal}{CURRENCY}", reply_markup=main_menu(uid))

@bot.message_handler(commands=["admin"])
def cmd_admin(msg):
    uid = str(msg.from_user.id)
    if uid not in ADMIN_IDS:
        return bot.reply_to(msg, "⛔ هذا الأمر للأدمن فقط.")
    bot.send_message(msg.chat.id, "👑 قائمة أدمن AZAR CROCO:", reply_markup=admin_menu())

@bot.callback_query_handler(func=lambda c: True)
def on_cb(call):
    uid = str(call.from_user.id)
    data = load_data()
    u = data["users"].get(uid)
    if u and u.get("banned"):
        return bot.answer_callback_query(call.id, "⛔ حسابك محظور", show_alert=True)
    bot.answer_callback_query(call.id)

    if call.data == "check_fsub":
        missing = check_subscription(uid)
        if missing:
            return send_fsub_gate(call.message.chat.id, missing)
        return bot.send_message(call.message.chat.id, "✅ تم التحقق! اضغط /start للمتابعة.", reply_markup=main_menu(uid))

    if not call.data.startswith("adm_") and call.data != "admin_menu":
        missing = check_subscription(uid)
        if missing:
            return send_fsub_gate(call.message.chat.id, missing)

    if call.data == "balance" and u:
        txt = (
            f"👤 إحصائياتك ({u['username']})\n"
            f"💰 الرصيد: {u['balance']}{CURRENCY}\n"
            f"🎁 البونص الترحيبي: {u.get('welcome_bonus', 0)}{CURRENCY}\n"
            f"💳 الشحن: {u['deposited']}{CURRENCY} | 💸 السحب: {u['withdrawn']}{CURRENCY}"
        )
        bot.send_message(call.message.chat.id, txt, reply_markup=main_menu(uid))
    elif call.data == "redeem":
        m = bot.send_message(call.message.chat.id, "🎁 أرسل كود الهدية الآن:")
        bot.register_next_step_handler(m, process_redeem)
    elif call.data in ("deposit", "withdraw"):
        req_type = call.data
        m = bot.send_message(call.message.chat.id, f"أرسل المبلغ المطلوب بالـ {CURRENCY}:")
        bot.register_next_step_handler(m, lambda msg: process_fin_amount(msg, req_type))
    elif call.data == "admin_menu" and uid in ADMIN_IDS:
        bot.send_message(call.message.chat.id, "👑 قائمة الأدمن:", reply_markup=admin_menu())
    elif call.data == "adm_fsub" and uid in ADMIN_IDS:
        m = bot.send_message(call.message.chat.id, "أرسل معرف القناة لإضافتها (مثال: @channel) أو أرسل 'off' لإيقاف الاشتراك الإجباري:")
        bot.register_next_step_handler(m, adm_manage_fsub)
    elif call.data == "adm_bonus" and uid in ADMIN_IDS:
        m = bot.send_message(call.message.chat.id, f"القيمة الحالية: {data['welcome_bonus_amount']}{CURRENCY}\nأرسل القيمة الجديدة (أو 0 للتعطيل):")
        bot.register_next_step_handler(m, adm_set_bonus)
    elif call.data == "adm_code" and uid in ADMIN_IDS:
        m = bot.send_message(call.message.chat.id, "أرسل: الكود القيمة العدد (مثال: CROCO50 50 20)")
        bot.register_next_step_handler(m, adm_create_code)
    elif call.data == "adm_ban" and uid in ADMIN_IDS:
        m = bot.send_message(call.message.chat.id, "أرسل آيدي المستخدم المراد حظره (مع السبب اختيارياً):")
        bot.register_next_step_handler(m, adm_ban_user)
    elif call.data == "adm_unban" and uid in ADMIN_IDS:
        m = bot.send_message(call.message.chat.id, "أرسل آيدي المستخدم لفك الحظر:")
        bot.register_next_step_handler(m, adm_unban_user)
    elif call.data == "adm_user_stats" and uid in ADMIN_IDS:
        m = bot.send_message(call.message.chat.id, "أرسل آيدي المستخدم لعرض إحصائياته:")
        bot.register_next_step_handler(m, adm_user_stats)
    elif call.data == "adm_stats" and uid in ADMIN_IDS:
        total_u = len(data["users"])
        banned_u = sum(1 for x in data["users"].values() if x.get("banned"))
        total_b = sum(x.get("balance", 0) for x in data["users"].values())
        bot.send_message(call.message.chat.id, f"📊 المستخدمون: {total_u} (محظور: {banned_u})\n💰 مجموع الأرصدة: {total_b}{CURRENCY}", reply_markup=admin_menu())

def process_redeem(msg):
    uid = str(msg.from_user.id)
    code = msg.text.strip().upper()
    with LOCK:
        data = load_data()
        c = data["codes"].get(code)
        u = data["users"].get(uid)
        if not c or c["used"] >= c["max_uses"] or code in u["used_codes"]:
            return bot.reply_to(msg, "❌ الكود غير صالح أو مستخدم مسبقاً.")
        c["used"] += 1
        u["balance"] += c["amount"]
        u["used_codes"].append(code)
        save_data(data)
    bot.reply_to(msg, f"🎉 تم تفعيل {code}! رصيدك الآن: {u['balance']}{CURRENCY}")

def process_fin_amount(msg, req_type):
    try:
        amount = float(msg.text.strip())
    except ValueError:
        return bot.reply_to(msg, "⚠️ أدخل رقماً صحيحاً.")
    m = bot.send_message(msg.chat.id, "أرسل وسيلة الدفع ورقم المرجع/المحفظة:")
    bot.register_next_step_handler(m, lambda m2: submit_fin_req(m2, req_type, amount))

def submit_fin_req(msg, req_type, amount):
    uid = str(msg.from_user.id)
    with LOCK:
        data = load_data()
        u = data["users"].get(uid)
        if req_type == "withdraw" and u["balance"] < amount:
            return bot.reply_to(msg, "❌ رصيدك غير كافٍ للسحب.")
        req_id = f"REQ-{1000 + len(data['requests']) + 1}"
        req = {"id": req_id, "type": req_type, "user_id": uid, "username": u["username"], "amount": amount, "ref": msg.text.strip(), "status": "pending"}
        data["requests"].append(req)
        save_data(data)
    if finance_bot and FINANCE_ADMIN_CHAT_ID:
        kb = types.InlineKeyboardMarkup()
        kb.add(
            types.InlineKeyboardButton("✅ موافقة", callback_data=f"fin_ok:{req_id}"),
            types.InlineKeyboardButton("❌ رفض", callback_data=f"fin_no:{req_id}"),
        )
        label = "💳 طلب شحن" if req_type == "deposit" else "💸 طلب سحب"
        finance_bot.send_message(FINANCE_ADMIN_CHAT_ID, f"{label} ({req_id})\n👤 {u['username']} ({uid})\n💵 {amount}{CURRENCY}\n🧾 {req['ref']}", reply_markup=kb)
    bot.reply_to(msg, f"✅ تم إرسال الطلب ({req_id}) للمراجعة.")

def adm_set_bonus(msg):
    try:
        val = float(msg.text.strip())
    except ValueError:
        return bot.reply_to(msg, "⚠️ قيمة غير صالحة.")
    with LOCK:
        data = load_data()
        data["welcome_bonus_amount"] = val
        data["welcome_bonus_enabled"] = val > 0
        save_data(data)
    bot.reply_to(msg, f"✅ تم ضبط البونص الترحيبي على {val}{CURRENCY}", reply_markup=admin_menu())

def adm_create_code(msg):
    parts = msg.text.strip().split()
    if len(parts) < 3:
        return bot.reply_to(msg, "⚠️ الصيغة: الكود القيمة العدد")
    code, amount, max_uses = parts[0].upper(), float(parts[1]), int(parts[2])
    with LOCK:
        data = load_data()
        data["codes"][code] = {"amount": amount, "max_uses": max_uses, "used": 0}
        save_data(data)
    bot.reply_to(msg, f"✅ تم إنشاء الكود {code} ({amount}{CURRENCY} × {max_uses})", reply_markup=admin_menu())

def adm_ban_user(msg):
    parts = msg.text.strip().split(maxsplit=1)
    tid = parts[0]
    reason = parts[1] if len(parts) > 1 else "مخالفة القوانين"
    with LOCK:
        data = load_data()
        if tid not in data["users"]:
            return bot.reply_to(msg, "❌ المستخدم غير موجود.")
        data["users"][tid]["banned"] = True
        data["users"][tid]["ban_reason"] = reason
        save_data(data)
    bot.reply_to(msg, f"🚫 تم حظر {tid}", reply_markup=admin_menu())

def adm_unban_user(msg):
    tid = msg.text.strip()
    with LOCK:
        data = load_data()
        if tid not in data["users"]:
            return bot.reply_to(msg, "❌ المستخدم غير موجود.")
        data["users"][tid]["banned"] = False
        save_data(data)
    bot.reply_to(msg, f"✅ تم فك الحظر عن {tid}", reply_markup=admin_menu())

def adm_manage_fsub(msg):
    val = msg.text.strip()
    with LOCK:
        data = load_data()
        if val.lower() == "off":
            data["fsub_enabled"] = False
            save_data(data)
            return bot.reply_to(msg, "🔴 تم إيقاف الاشتراك الإجباري.", reply_markup=admin_menu())
        data["fsub_enabled"] = True
        data.setdefault("channels", []).append({"id": val, "title": val, "link": f"https://t.me/{val.lstrip('@')}"})
        save_data(data)
    bot.reply_to(msg, f"✅ تم تفعيل الاشتراك الإجباري في {val}", reply_markup=admin_menu())

def adm_user_stats(msg):
    tid = msg.text.strip()
    data = load_data()
    u = data["users"].get(tid)
    if not u:
        return bot.reply_to(msg, "❌ المستخدم غير موجود.")
    bot.reply_to(msg, f"👤 {u['username']} ({tid})\n💰 الرصيد: {u['balance']}{CURRENCY}\n💳 الشحن: {u['deposited']}{CURRENCY}\n💸 السحب: {u['withdrawn']}{CURRENCY}\n🚫 محظور: {u['banned']}", reply_markup=admin_menu())

if finance_bot:
    @finance_bot.callback_query_handler(func=lambda c: c.data.startswith(("fin_ok:", "fin_no:")))
    def on_finance_action(call):
        act, req_id = call.data.split(":")
        with LOCK:
            data = load_data()
            req = next((r for r in data["requests"] if r["id"] == req_id), None)
            if not req or req["status"] != "pending":
                return finance_bot.answer_callback_query(call.id, "تمت المعالجة مسبقاً")
            u = data["users"].get(req["user_id"])
            if act == "fin_ok":
                if req["type"] == "deposit":
                    u["balance"] += req["amount"]
                    u["deposited"] += req["amount"]
                else:
                    if u["balance"] < req["amount"]:
                        return finance_bot.answer_callback_query(call.id, "رصيد المستخدم غير كافٍ", show_alert=True)
                    u["balance"] -= req["amount"]
                    u["withdrawn"] += req["amount"]
                req["status"] = "approved"
                bot.send_message(req["user_id"], f"✅ تمت الموافقة على طلبك {req_id} ({req['amount']}{CURRENCY})!")
            else:
                req["status"] = "rejected"
                bot.send_message(req["user_id"], f"❌ تم رفض طلبك {req_id}.")
            save_data(data)
        finance_bot.answer_callback_query(call.id, "تم التنفيذ")
        finance_bot.edit_message_text(f"{call.message.text}\n\n{'✅ تم القبول' if act == 'fin_ok' else '❌ تم الرفض'}", call.message.chat.id, call.message.message_id)

class KeepAliveHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"ok":true,"status":"alive"}')

    def log_message(self, format, *args):
        return

def start_keep_alive_server():
    port = int(os.environ.get("PORT", "8080"))
    HTTPServer(("0.0.0.0", port), KeepAliveHandler).serve_forever()

def run_bot_forever(name, target_bot):
    while True:
        try:
            target_bot.remove_webhook()
            target_bot.infinity_polling(timeout=30, long_polling_timeout=25, skip_pending=False)
        except Exception as err:
            print(f"[Watchdog] {name} reconnecting after error: {err}")
            time.sleep(5)

if __name__ == "__main__":
    threading.Thread(target=start_keep_alive_server, daemon=True).start()
    if finance_bot:
        threading.Thread(target=lambda: run_bot_forever("FinanceBot", finance_bot), daemon=True).start()
    print("AZAR CROCO (@Croro1246bot) 24/7 Watchdog active on Telegram...")
    run_bot_forever("MainBot", bot)
