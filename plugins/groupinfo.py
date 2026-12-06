import re
import config

COMMANDS = ["ايدي_جروب", "معلومات_رابط", "linkinfo", "gid"]

ALLOWED_OWNERS = [
    config.OWNER_NUMBER,
    "212710330160",
    "212773132676",
    "92337753616410"
]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    sender_jid = message.Info.MessageSource.Sender

    # التحقق من صلاحية المطور
    owners_list = set(ALLOWED_OWNERS + getattr(config, "OWNERS", []))
    if sender_jid.User not in owners_list:
        client.send_message(chat_jid, "*❌ هذا الأمر مخصص للمطورين فقط.*")
        return

    # استخراج النص الكامل للرسالة (أو الرسالة المردود عليها)
    raw_text = ""
    if message.Message.conversation:
        raw_text = message.Message.conversation
    elif message.Message.HasField("extendedTextMessage"):
        raw_text = message.Message.extendedTextMessage.text
        # إذا كان هناك رد على رسالة تحتوي على رابط
        ctx = message.Message.extendedTextMessage.contextInfo
        if ctx.HasField("quotedMessage"):
            q_msg = ctx.quotedMessage
            if q_msg.conversation:
                raw_text += " " + q_msg.conversation
            elif q_msg.HasField("extendedTextMessage"):
                raw_text += " " + q_msg.extendedTextMessage.text

    # البحث عن رابط دعوة واتساب في النص
    match = re.search(r"https?://chat\.whatsapp\.com/([A-Za-z0-9]{20,24})", raw_text)
    if not match:
        client.send_message(chat_jid, "*⚠️ يرجى وضع رابط دعوة مجموعة واتساب صحيح مع الأمر أو الرد على رسالة تحتوي على الرابط.*")
        return

    invite_link = match.group(0)

    try:
        # جلب معلومات المجموعة من الرابط دون الحاجة للانضمام إليها
        group_info = client.get_group_info_from_link(invite_link)
        
        # بناء معرف المجموعة (JID) بصيغة النص
        group_jid_str = f"{group_info.JID.User}@{group_info.JID.Server}"
        group_name = group_info.GroupName.Name if group_info.HasField("GroupName") else "غير معروف"
        participants_count = len(group_info.Participants)

        reply_text = (
            f"*📋 معلومات المجموعة من الرابط:*\n\n"
            f"*• الاسم:* {group_name}\n"
            f"*• المعرف (JID):* `{group_jid_str}`\n"
            f"*• عدد الأعضاء:* {participants_count}"
        )
        client.send_message(chat_jid, reply_text)

    except Exception as e:
        print(f"❌ خطأ في جلب معلومات الرابط: {e}", flush=True)
        client.send_message(chat_jid, "*⚠️ تعذر جلب البيانات؛ تأكد أن الرابط صالح ولم يتم إلغاؤه.*")
