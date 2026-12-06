import os
import json
import config

SETTINGS_FILE = "group_settings.json"

# قائمة المطورين المسموح لهم بالتحكم الكامل
ALLOWED_OWNERS = [
    config.OWNER_NUMBER,  # رقمك الأساسي
    "212710330160",       # رقم البوت/المطور
    "212773132676",       # رقم المطور الثاني
    "92337753616410"      # الـ ID المخفي (LID) للمطور الثاني داخل المجموعات
]

# تحميل الإعدادات المحفوظة
def load_settings():
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_settings(data):
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

COMMANDS = [
    "تفعيل", "تعطيل", "قفل", "فتح", "مضاد_الروابط", "الترحيب", "الحماية", "الحالة"
]

# الميزات القابلة للتشغيل والتعطيل
FEATURES = {
    "مضاد_الروابط": "حذف الروابط وطرد مرسلها تلقائياً",
    "الترحيب": "الترحيب بالأعضاء الجدد تلقائياً",
    "الحماية": "منع السبام والرسائل المزعجة",
    "البوت": "تشغيل أو إيقاف استجابة البوت في المجموعة"
}

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    sender_jid = message.Info.MessageSource.Sender

    # استخراج النص بأمان تام
    raw_text = ""
    if message.Message.conversation:
        raw_text = message.Message.conversation
    elif message.Message.HasField("extendedTextMessage"):
        raw_text = message.Message.extendedTextMessage.text

    raw_text = raw_text.strip()
    cmd = raw_text[len(config.PREFIX):].split()[0].lower() if raw_text.startswith(config.PREFIX) else ""

    if not message.Info.MessageSource.IsGroup:
        client.send_message(chat_jid, "*❌ أوامر التشغيل والتعطيل تعمل داخل المجموعات فقط.*")
        return

    # التحقق من أن المستخدم موجود ضمن قائمة المطورين
    owners_list = set(ALLOWED_OWNERS + getattr(config, "OWNERS", []))
    if sender_jid.User not in owners_list:
        client.send_message(chat_jid, "*❌ هذا الأمر مخصص للمطورين فقط.*")
        return

    group_id = str(chat_jid.User)
    data = load_settings()
    if group_id not in data:
        data[group_id] = {"مضاد_الروابط": False, "الترحيب": True, "الحماية": False, "البوت": True}

    # 1. قفل وفتح المجموعة فعلياً في واتساب
    if cmd == "قفل":
        try:
            client.set_group_announce(chat_jid, True)
            client.send_message(chat_jid, "*🔒 تم قفل المجموعة (للمشرفين فقط).*")
        except Exception:
            client.send_message(chat_jid, "*⚠️ يجب أن يكون البوت مشرفاً لقفل المجموعة.*")
        return

    if cmd == "فتح":
        try:
            client.set_group_announce(chat_jid, False)
            client.send_message(chat_jid, "*🔓 تم فتح المجموعة للجميع.*")
        except Exception:
            client.send_message(chat_jid, "*⚠️ يجب أن يكون البوت مشرفاً لفتح المجموعة.*")
        return

    # 2. عرض حالة جميع الميزات (شغالة أم متوقفة)
    if cmd == "الحالة":
        status_text = "*⚙️ حالة ميزات المجموعة الحالية:*\n\n"
        for feat, desc in FEATURES.items():
            state = "✅ شغال" if data[group_id].get(feat, False) else "❌ متوقف"
            status_text += f"*◈ {feat}:* {state}\n"
        client.send_message(chat_jid, status_text)
        return

    # 3. أوامر .تفعيل [اسم الميزة] أو .تعطيل [اسم الميزة]
    if cmd in ["تفعيل", "تعطيل"]:
        if not args:
            opts = "\n".join([f"*• {config.PREFIX}{cmd} {k}*" for k in FEATURES.keys()])
            client.send_message(chat_jid, f"*⚠️ حدد الميزة التي تريد {cmd}ها:*\n\n{opts}")
            return

        feature_name = args[0]
        if feature_name not in FEATURES:
            client.send_message(chat_jid, f"*❌ ميزة غير موجودة. الميزات المتاحة:* {', '.join(FEATURES.keys())}")
            return

        is_enable = (cmd == "تفعيل")
        data[group_id][feature_name] = is_enable
        save_settings(data)

        status_word = "تشغيل (تفعيل) ✅" if is_enable else "إيقاف (تعطيل) ❌"
        client.send_message(chat_jid, f"*⚙️ تم {status_word} ميزة ({feature_name}) بنجاح!*")
        return

    # 4. الاختصار المباشر (مثلاً كتابة .مضاد_الروابط مباشرة للتبديل)
    if cmd in FEATURES:
        current = data[group_id].get(cmd, False)
        data[group_id][cmd] = not current
        save_settings(data)
        status_word = "تشغيل ✅" if not current else "إيقاف ❌"
        client.send_message(chat_jid, f"*⚙️ تم {status_word} ({cmd}) بنجاح.*")
        
