import os
import re
import json
import time
import config

SETTINGS_FILE = "group_settings.json"

ALLOWED_OWNERS = [
    config.OWNER_NUMBER,
    "212710330160",
    "212773132676",
    "92337753616410"
]

COMMANDS = [
    "حماية_شاملة", "منع_جهات", "منع_وهمي", "منع_روابط", "منع_شتائم", "منع_سبام", "حالة_الحماية"
]

# قائمة الكلمات الممنوعة
BAD_WORDS = ["كلب", "حمار", "غبي", "حيوان", "تافه", "زبالة", "كس", "زب", "عرص", "شرموط", "قحبة", "منيك", "ابن الكلب"]

# إعدادات السبام (5 رسائل خلال 6 ثوانٍ)
spam_tracker = {}
SPAM_LIMIT = 5
SPAM_WINDOW = 6

def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_settings(data):
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def is_owner_check(sender_jid, is_from_me=False):
    if is_from_me:
        return True
    owners_list = set(ALLOWED_OWNERS + getattr(config, "OWNERS", []))
    return str(sender_jid.User) in owners_list

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    sender_jid = message.Info.MessageSource.Sender
    is_from_me = message.Info.MessageSource.IsFromMe
    p = getattr(config, "PREFIX", ".")

    if not message.Info.MessageSource.IsGroup:
        client.send_message(chat_jid, "*❌ أوامر الحماية تعمل داخل المجموعات فقط.*")
        return

    if not is_owner_check(sender_jid, is_from_me):
        client.send_message(chat_jid, "*❌ هذا الأمر مخصص للمطورين فقط.*")
        return

    msg_obj = message.Message.deviceSentMessage.message if message.Message.HasField("deviceSentMessage") else message.Message
    raw_text = ""
    if msg_obj.conversation:
        raw_text = msg_obj.conversation
    elif msg_obj.HasField("extendedTextMessage"):
        raw_text = msg_obj.extendedTextMessage.text

    cmd = raw_text.strip()[len(p):].split()[0].lower()
    group_id = str(chat_jid.User)
    data = load_settings()

    if group_id not in data:
        data[group_id] = {}

    if cmd == "حالة_الحماية":
        st_contacts = "✅ مفعل" if data[group_id].get("منع_جهات", False) else "❌ معطل"
        st_fake = "✅ مفعل" if data[group_id].get("منع_وهمي", False) else "❌ معطل"
        st_links = "✅ مفعل" if data[group_id].get("مضاد_الروابط", False) else "❌ معطل"
        st_bad = "✅ مفعل" if data[group_id].get("منع_شتائم", False) else "❌ معطل"
        st_spam = "✅ مفعل" if data[group_id].get("منع_سبام", False) else "❌ معطل"

        msg = (
            f"*🛡️ لوحة حالة الحماية في المجموعة:*\n\n"
            f"*• منع جهات الاتصال:* {st_contacts}\n"
            f"*• منع الأرقام الوهمية:* {st_fake}\n"
            f"*• منع الروابط الضارة:* {st_links}\n"
            f"*• منع الشتائم:* {st_bad}\n"
            f"*• منع السبام والتكرار:* {st_spam}\n\n"
            f"*💡 لتفعيل أو إيقاف الكل دفعة واحدة أرسل:* `{p}حماية_شاملة`"
        )
        client.send_message(chat_jid, msg)
        return

    if cmd == "حماية_شاملة":
        new_state = not data[group_id].get("منع_جهات", False)
        data[group_id]["منع_جهات"] = new_state
        data[group_id]["منع_وهمي"] = new_state
        data[group_id]["مضاد_الروابط"] = new_state
        data[group_id]["منع_شتائم"] = new_state
        data[group_id]["منع_سبام"] = new_state
        save_settings(data)
        word = "تفعيل الحماية الشاملة ✅" if new_state else "إيقاف الحماية الشاملة ❌"
        client.send_message(chat_jid, f"*🛡️ تم {word} (جهات الاتصال + الوهمي + الروابط + الشتائم + السبام)!*")
        return

    # تبديل حالة كل ميزة عند كتابة أمرها
    key_map = {
        "منع_جهات": ("منع_جهات", "منع إرسال جهات الاتصال"),
        "منع_وهمي": ("منع_وهمي", "منع الأرقام الوهمية"),
        "منع_روابط": ("مضاد_الروابط", "منع الروابط غير الجيدة"),
        "منع_شتائم": ("منع_شتائم", "منع الشتائم والألفاظ البذيئة"),
        "منع_سبام": ("منع_سبام", "منع السبام والتكرار السريع")
    }

    if cmd in key_map:
        db_key, label = key_map[cmd]
        new_val = not data[group_id].get(db_key, False)
        data[group_id][db_key] = new_val
        save_settings(data)
        state_txt = "تفعيل ✅" if new_val else "تعطيل ❌"
        client.send_message(chat_jid, f"*🛡️ تم {state_txt} ميزة ({label}) بنجاح!*")

# دالة الفحص التلقائي للشتائم والسبام (تستدعيها الحلقة الرئيسية تلقائياً)
def check_answer(client, message, msg_text):
    if not message.Info.MessageSource.IsGroup:
        return False

    chat_jid = message.Info.MessageSource.Chat
    sender_jid = message.Info.MessageSource.Sender
    msg_id = message.Info.ID
    is_from_me = message.Info.MessageSource.IsFromMe

    # استثناء المطورين
    if is_owner_check(sender_jid, is_from_me):
        return False

    group_id = str(chat_jid.User)
    settings = load_settings().get(group_id, {})

    # 1. فحص السبام
    if settings.get("منع_سبام", False):
        now = time.time()
        key = (group_id, str(sender_jid.User))
        timestamps = [t for t in spam_tracker.get(key, []) if now - t < SPAM_WINDOW]
        timestamps.append(now)
        spam_tracker[key] = timestamps
        if len(timestamps) >= SPAM_LIMIT:
            try:
                client.revoke_message(chat_jid, sender_jid, msg_id)
                if len(timestamps) == SPAM_LIMIT:
                    client.send_message(chat_jid, f"*⚠️ ممنوع السبام والتكرار السريع يا @{sender_jid.User}!*")
            except Exception:
                pass
            return True

    # 2. فحص الشتائم
    if settings.get("منع_شتائم", False):
        clean_text = re.sub(r'[^\w\s]', '', msg_text.lower())
        if any(word in clean_text.split() or word in msg_text.lower() for word in BAD_WORDS):
            try:
                client.revoke_message(chat_jid, sender_jid, msg_id)
                client.send_message(chat_jid, f"*⚠️ ممنوع الشتم والألفاظ البذيئة يا @{sender_jid.User}!*")
            except Exception:
                pass
            return True

    return False
    
