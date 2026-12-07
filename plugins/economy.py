import os
import json
import time
import random
from neonize.proto.waE2E.WAWebProtobufsE2E_pb2 import Message, ExtendedTextMessage, ContextInfo
import config

COMMANDS = [
    "بنك", "رصيدي", "راتب", "يومي",
    "تحويل", "ايداع", "سحب", "سرقة",
    "متجر", "شراء", "حقيبتي", "اغنى"
]

DB_FILE = "economy_db.json"

SHOP_ITEMS = {
    "1": {"name": "🛡️ درع حماية من السرقة", "price": 1500},
    "2": {"name": "👑 تاج الملوك VIP", "price": 5000},
    "3": {"name": "🚗 سيارة رياضية", "price": 12000},
    "4": {"name": "🏰 قصر فخم", "price": 30000}
}

def load_db():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_db(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def get_user(db, uid):
    if uid not in db:
        db[uid] = {"wallet": 500, "bank": 0, "last_daily": 0, "last_rob": 0, "items": []}
    return db[uid]

def get_target(msg_obj, args):
    if msg_obj.HasField("extendedTextMessage"):
        ctx = msg_obj.extendedTextMessage.contextInfo
        if ctx.participant:
            return ctx.participant.split("@")[0]
        mentioned = getattr(ctx, "mentionedJID", []) or getattr(ctx, "mentioned_jid", [])
        if mentioned:
            return mentioned[0].split("@")[0]
    for a in args:
        clean = a.replace("@", "").replace("+", "")
        if clean.isdigit() and len(clean) > 7:
            return clean
    return None

def send_mention(client, chat_jid, text, jids):
    ctx = ContextInfo()
    field = "mentionedJID" if hasattr(ctx, "mentionedJID") else "mentioned_jid"
    getattr(ctx, field).extend(jids)
    client.send_message(chat_jid, Message(extendedTextMessage=ExtendedTextMessage(text=text, contextInfo=ctx)))

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    sender_id = message.Info.MessageSource.Sender.User

    msg_obj = message.Message
    if msg_obj.HasField("deviceSentMessage"):
        msg_obj = msg_obj.deviceSentMessage.message

    raw_text = msg_obj.conversation or (msg_obj.extendedTextMessage.text if msg_obj.HasField("extendedTextMessage") else "")
    cmd = raw_text.strip()[len(config.PREFIX):].split()[0].lower()

    db = load_db()
    user = get_user(db, sender_id)
    now = int(time.time())

    if cmd in ["بنك", "رصيدي"]:
        total = user["wallet"] + user["bank"]
        msg = (
            f"*🏦 حـسـابـك الـبـنـكـي:*\n\n"
            f"*• المحفظة:* `{user['wallet']:,}` 💵\n"
            f"*• البنك:* `{user['bank']:,}` 💳\n"
            f"*• الإجمالي:* `{total:,}` 💰"
        )
        client.send_message(chat_jid, msg)

    elif cmd in ["راتب", "يومي"]:
        if now - user["last_daily"] < 86400:
            rem = 86400 - (now - user["last_daily"])
            hours = rem // 3600
            mins = (rem % 3600) // 60
            client.send_message(chat_jid, f"*⏳ لقد استلمت راتبك اليومي بالفعل! عد بعد {hours} ساعة و {mins} دقيقة.*")
            return
        reward = random.randint(500, 1200)
        user["wallet"] += reward
        user["last_daily"] = now
        save_db(db)
        client.send_message(chat_jid, f"*💵 تم إيداع راتبك اليومي في محفظتك:* `+{reward:,}` 💰")

    elif cmd == "ايداع":
        if not args or not args[0].isdigit():
            client.send_message(chat_jid, f"*⚠️ اكتب المبلغ للإيداع، مثال:* `{config.PREFIX}ايداع 500`")
            return
        amount = int(args[0])
        if amount <= 0 or amount > user["wallet"]:
            client.send_message(chat_jid, "*❌ رصيدك في المحفظة غير كافٍ!*")
            return
        user["wallet"] -= amount
        user["bank"] += amount
        save_db(db)
        client.send_message(chat_jid, f"*✅ تم إيداع `{amount:,}` 💰 في حسابك البنكي بأمان.*")

    elif cmd == "سحب":
        if not args or not args[0].isdigit():
            client.send_message(chat_jid, f"*⚠️ اكتب المبلغ للسحب، مثال:* `{config.PREFIX}سحب 500`")
            return
        amount = int(args[0])
        if amount <= 0 or amount > user["bank"]:
            client.send_message(chat_jid, "*❌ رصيدك في البنك غير كافٍ!*")
            return
        user["bank"] -= amount
        user["wallet"] += amount
        save_db(db)
        client.send_message(chat_jid, f"*✅ تم سحب `{amount:,}` 💰 إلى محفظتك.*")

    elif cmd == "تحويل":
        target = get_target(msg_obj, args)
        amounts = [int(a) for a in args if a.isdigit() and len(a) <= 7]
        if not target or not amounts:
            client.send_message(chat_jid, f"*⚠️ الصيغة:* `{config.PREFIX}تحويل @العضو المبلغ`")
            return
        amount = amounts[0]
        if target == sender_id or amount <= 0 or amount > user["wallet"]:
            client.send_message(chat_jid, "*❌ عملية التحويل غير صالحة أو رصيدك غير كافٍ.*")
            return
        target_user = get_user(db, target)
        user["wallet"] -= amount
        target_user["wallet"] += amount
        save_db(db)
        send_mention(client, chat_jid, f"*💸 تم تحويل `{amount:,}` 💰 من @{sender_id} إلى @{target}!*", [f"{sender_id}@s.whatsapp.net", f"{target}@s.whatsapp.net"])

    elif cmd == "سرقة":
        if now - user["last_rob"] < 3600:
            mins = (3600 - (now - user["last_rob"])) // 60
            client.send_message(chat_jid, f"*🚓 الشرطة تراقبك الآن! انتظر {mins} دقيقة قبل السرقة مجدداً.*")
            return
        target = get_target(msg_obj, args)
        if not target or target == sender_id:
            client.send_message(chat_jid, "*⚠️ رد على رسالة العضو أو اعمل له منشن لسرقة محفظته!*")
            return
        victim = get_user(db, target)
        if "🛡️ درع حماية من السرقة" in victim["items"]:
            client.send_message(chat_jid, "*🛡️ هذا العضو يمتلك درع حماية، فشلت السرقة!*")
            return
        if victim["wallet"] < 200:
            client.send_message(chat_jid, "*😅 محفظة هذا العضو فارغة تقريباً!*")
            return
        user["last_rob"] = now
        if random.choice([True, False]):
            stolen = random.randint(100, min(800, victim["wallet"]))
            victim["wallet"] -= stolen
            user["wallet"] += stolen
            save_db(db)
            send_mention(client, chat_jid, f"*🥷 نجحت السرقة! سرق @{sender_id} مبلغ `{stolen:,}` 💰 من محفظة @{target}!*", [f"{sender_id}@s.whatsapp.net", f"{target}@s.whatsapp.net"])
        else:
            fine = min(300, user["wallet"])
            user["wallet"] -= fine
            save_db(db)
            client.send_message(chat_jid, f"*🚨 أمسكت بك الشرطة! تم تغريمك `{fine:,}` 💰.*")

    elif cmd == "متجر":
        lines = ["*🛒 مـتـجـر 𝐃𝐎𝐔𝐇𝐀 𝐁𝐎𝐓:*\n"]
        for k, v in SHOP_ITEMS.items():
            lines.append(f"*{k}.* {v['name']} — `{v['price']:,}` 💰")
        lines.append(f"\n*للشراء اكتب:* `{config.PREFIX}شراء رقم_السلعة`")
        client.send_message(chat_jid, "\n".join(lines))

    elif cmd == "شراء":
        if not args or args[0] not in SHOP_ITEMS:
            client.send_message(chat_jid, f"*⚠️ اكتب رقم السلعة من المتجر، مثال:* `{config.PREFIX}شراء 1`")
            return
        item = SHOP_ITEMS[args[0]]
        if user["wallet"] < item["price"]:
            client.send_message(chat_jid, "*❌ رصيدك في المحفظة لا يكفي لشراء هذه السلعة!*")
            return
        user["wallet"] -= item["price"]
        user["items"].append(item["name"])
        save_db(db)
        client.send_message(chat_jid, f"*🎉 مبروك! اشتريت {item['name']} بنجاح.*")

    elif cmd == "حقيبتي":
        if not user["items"]:
            client.send_message(chat_jid, "*🎒 حقيبتك فارغة حالياً.*")
            return
        items_str = "\n".join([f"• {i}" for i in user["items"]])
        client.send_message(chat_jid, f"*🎒 مـمـتـلـكـاتـك:*\n\n{items_str}")

    elif cmd == "اغنى":
        top = sorted(db.items(), key=lambda x: x[1]["wallet"] + x[1]["bank"], reverse=True)[:10]
        lines = ["*🏆 قـائـمـة أغـنـى 10 أعـضـاء:*\n"]
        mentions = []
        for idx, (uid, info) in enumerate(top, 1):
            total = info["wallet"] + info["bank"]
            lines.append(f"*{idx}.* @{uid} — `{total:,}` 💰")
            mentions.append(f"{uid}@s.whatsapp.net")
        send_mention(client, chat_jid, "\n".join(lines), mentions)
