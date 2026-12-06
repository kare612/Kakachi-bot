import os
import json
import config

SETTINGS_FILE = "group_settings.json"

ALLOWED_OWNERS = [
    config.OWNER_NUMBER,
    "212710330160",
    "212773132676",
    "92337753616410"
]

COMMANDS = [
    "حماية_شاملة", "منع_جهات", "منع_وهمي", "منع_روابط", "حالة_الحماية"
]

def load_settings():
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_settings(data):
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    sender_jid = message.Info.MessageSource.Sender
    p = getattr(config, "PREFIX", ".")

    if not message.Info.MessageSource.IsGroup:
        client.send_message(chat_jid, "*❌ أوامر الحماية تعمل داخل المجموعات فقط.*")
        return

    owners_list = set(ALLOWED_OWNERS + getattr(config, "OWNERS", []))
    if sender_jid.User not in owners_list:
        client.send_message(chat_jid, "*❌ هذا الأمر مخصص للمطورين فقط.*")
        return

    raw_text = ""
    if message.Message.conversation:
        raw_text = message.Message.conversation
    elif message.Message.HasField("extendedTextMessage"):
        raw_text = message.Message.extendedTextMessage.text

    cmd = raw_text.strip()[len(p):].split()[0].lower()
    group_id = str(chat_jid.User)
    data = load_settings()

    if group_id not in data:
        data[group_id] = {}

    if cmd == "حالة_الحماية":
        st_contacts = "✅ مفعل" if data[group_id].get("منع_جهات", False) else "❌ معطل"
        st_fake = "✅ مفعل" if data[group_id].get("منع_وهمي", False) else "❌ معطل"
        st_links = "✅ مفعل" if data[group_id].get("مضاد_الروابط", False) else "❌ معطل"
        msg = (
            f"*🛡️ لوحة حالة الحماية في المجموعة:*\n\n"
            f"*• منع جهات الاتصال:* {st_contacts}\n"
            f"*• منع الأرقام الوهمية:* {st_fake}\n"
            f"*• منع الروابط الضارة:* {st_links}\n\n"
            f"*💡 لتفعيل الكل دفعة واحدة أرسل:* `{p}حماية_شاملة`"
        )
        client.send_message(chat_jid, msg)
        return

    if cmd == "حماية_شاملة":
        new_state = not data[group_id].get("منع_جهات", False)
        data[group_id]["منع_جهات"] = new_state
        data[group_id]["منع_وهمي"] = new_state
        data[group_id]["مضاد_الروابط"] = new_state
        save_settings(data)
        word = "تفعيل الحماية الشاملة ✅" if new_state else "إيقاف الحماية الشاملة ❌"
        client.send_message(chat_jid, f"*🛡️ تم {word} (جهات الاتصال + الأرقام الوهمية + الروابط)!*")
        return

    # تبديل حالة كل ميزة عند كتابة أمرها
    key_map = {
        "منع_جهات": ("منع_جهات", "منع إرسال جهات الاتصال"),
        "منع_وهمي": ("منع_وهمي", "منع الأرقام الوهمية"),
        "منع_روابط": ("مضاد_الروابط", "منع الروابط غير الجيدة")
    }

    if cmd in key_map:
        db_key, label = key_map[cmd]
        new_val = not data[group_id].get(db_key, False)
        data[group_id][db_key] = new_val
        save_settings(data)
        state_txt = "تفعيل ✅" if new_val else "تعطيل ❌"
        client.send_message(chat_jid, f"*🛡️ تم {state_txt} ميزة ({label}) بنجاح!*")
