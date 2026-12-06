import config

COMMANDS = ["تغيير_الاسم", "تغيير_الوصف", "تغيير_الرابط", "وصف_المجموعة"]

# قائمة المطورين المسموح لهم باستخدام هذه الأوامر
ALLOWED_OWNERS = [
    config.OWNER_NUMBER,  # رقمك الأساسي
    "212710330160",       # رقم البوت/المطور
    "212773132676",       # رقم المطور الثاني
    "92337753616410"      # الـ ID المخفي (LID) للمطور الثاني داخل المجموعات
]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    sender_jid = message.Info.MessageSource.Sender

    # استخراج النص بأمان تام دون التسبب في خطأ AttributeError
    raw_text = ""
    if message.Message.conversation:
        raw_text = message.Message.conversation
    elif message.Message.HasField("extendedTextMessage"):
        raw_text = message.Message.extendedTextMessage.text

    raw_text = raw_text.strip()
    cmd = raw_text[len(config.PREFIX):].split()[0].lower() if raw_text.startswith(config.PREFIX) else ""

    if not message.Info.MessageSource.IsGroup:
        client.send_message(chat_jid, "*❌ هذا الأمر يعمل داخل المجموعات فقط.*")
        return

    # التحقق من أن المرسل موجود ضمن قائمة المطورين (بما في ذلك قائمة OWNERS في config إن وجدت)
    owners_list = set(ALLOWED_OWNERS + getattr(config, "OWNERS", []))
    if sender_jid.User not in owners_list:
        client.send_message(chat_jid, "*❌ هذا الأمر مخصص للمطورين فقط.*")
        return

    try:
        if cmd == "تغيير_الرابط":
            new_link = client.get_group_invite_link(chat_jid, reset=True)
            client.send_message(chat_jid, f"*🔄 تم إلغاء الرابط القديم وإنشاء رابط جديد:*\n{new_link}")
            return

        if not args:
            client.send_message(chat_jid, f"*❌ اكتب النص الجديد بعد الأمر {config.PREFIX}{cmd}*")
            return

        new_text = " ".join(args)
        if cmd == "تغيير_الاسم":
            client.set_group_name(chat_jid, new_text)
            client.send_message(chat_jid, f"*✅ تم تغيير اسم المجموعة إلى:* *{new_text}*")
        elif cmd in ["تغيير_الوصف", "وصف_المجموعة"]:
            client.set_group_topic(chat_jid, "", "", new_text)
            client.send_message(chat_jid, "*✅ تم تحديث وصف المجموعة بنجاح.*")
    except Exception as e:
        print(f"⚠️ خطأ في تعديل المجموعة: {e}", flush=True)
        client.send_message(chat_jid, "*⚠️ تعذر التعديل، تأكد من أن البوت مشرف (Admin) في المجموعة.*")
                            
