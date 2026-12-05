import config

COMMANDS = ["تغيير_الاسم", "تغيير_الوصف", "تغيير_الرابط", "وصف_المجموعة"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    sender_jid = message.Info.MessageSource.Sender
    raw_text = (message.Message.conversation or message.Message.extendedTextMessage.text or "").strip()
    cmd = raw_text[len(config.PREFIX):].split()[0].lower()

    if not message.Info.MessageSource.IsGroup:
        client.send_message(chat_jid, "*❌ هذا الأمر يعمل داخل المجموعات فقط.*")
        return

    if sender_jid.User != config.OWNER_NUMBER:
        client.send_message(chat_jid, "*❌ هذا الأمر مخصص للمطور فقط.*")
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
    except Exception:
        client.send_message(chat_jid, "*⚠️ تعذر التعديل، تأكد من أن البوت مشرف (Admin) في المجموعة.*")
