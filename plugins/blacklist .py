import json
import os
import config

COMMANDS = ["حظر_ايدي", "فك_حظر", "قائمة_الحظر", "banid", "unbanid"]

ALLOWED_OWNERS = [
    config.OWNER_NUMBER,
    "212710330160",
    "212773132676",
    "92337753616410"
]

BLACKLIST_FILE = "banned_jids.json"

def load_blacklist():
    if not os.path.exists(BLACKLIST_FILE):
        return []
    try:
        with open(BLACKLIST_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def save_blacklist(data):
    with open(BLACKLIST_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    sender_jid = message.Info.MessageSource.Sender

    # التحقق من صلاحية المطور
    owners_list = set(ALLOWED_OWNERS + getattr(config, "OWNERS", []))
    if sender_jid.User not in owners_list:
        client.send_message(chat_jid, "*❌ هذا الأمر مخصص للمطورين فقط.*")
        return

    raw_text = ""
    if message.Message.conversation:
        raw_text = message.Message.conversation
    elif message.Message.HasField("extendedTextMessage"):
        raw_text = message.Message.extendedTextMessage.text

    cmd = raw_text.strip()[len(config.PREFIX):].split()[0].lower()
    banned_list = load_blacklist()

    # عرض قائمة المحظورين
    if cmd == "قائمة_الحظر":
        if not banned_list:
            client.send_message(chat_jid, "*ℹ️ قائمة الحظر فارغة حالياً.*")
            return
        text = "*🚫 قائمة المعرفات المحظورة من البوت:*\n\n" + "\n".join([f"• `{jid}`" for jid in banned_list])
        client.send_message(chat_jid, text)
        return

    # استخراج المعرف المستهدف (إما مكتوب مع الأمر أو بالمنشن أو الجروب الحالي)
    target_jid = ""
    if args:
        target_jid = args[0].strip()
        # إضافة اللاحقة تلقائياً إذا كتب المطور الرقم فقط
        if "@" not in target_jid:
            if len(target_jid) > 15:
                target_jid += "@g.us"  # معرف مجموعة
            else:
                target_jid += "@s.whatsapp.net"  # معرف شخص
    elif message.Message.HasField("extendedTextMessage"):
        ctx = message.Message.extendedTextMessage.contextInfo
        if ctx.mentionedJID:
            target_jid = ctx.mentionedJID[0]
        elif ctx.participant:
            target_jid = ctx.participant

    # إذا لم يحدد شيئاً وكان داخل مجموعة، يفترض حظر المجموعة الحالية
    if not target_jid and message.Info.MessageSource.IsGroup:
        target_jid = f"{chat_jid.User}@{chat_jid.Server}"

    if not target_jid:
        client.send_message(chat_jid, f"*⚠️ يرجى كتابة المعرف (JID) أو عمل منشن مع الأمر {config.PREFIX}{cmd}*")
        return

    # منع حظر المطورين
    if target_jid.split("@")[0] in owners_list:
        client.send_message(chat_jid, "*🛡️ لا يمكن حظر أحد مطوري البوت!*")
        return

    if cmd in ["حظر_ايدي", "banid"]:
        if target_jid in banned_list:
            client.send_message(chat_jid, f"*⚠️ المعرف `{target_jid}` محظور بالفعل.*")
            return
        banned_list.append(target_jid)
        save_blacklist(banned_list)
        client.send_message(chat_jid, f"*🚫 تم حظر المعرف `{target_jid}` من استخدام البوت بنجاح.*")

    elif cmd in ["فك_حظر", "unbanid"]:
        if target_jid not in banned_list:
            client.send_message(chat_jid, f"*⚠️ المعرف `{target_jid}` غير موجود في قائمة الحظر.*")
            return
        banned_list.remove(target_jid)
        save_blacklist(banned_list)
        client.send_message(chat_jid, f"*✅ تم فك الحظر عن المعرف `{target_jid}` بنجاح.*")
