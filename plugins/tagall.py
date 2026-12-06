from neonize.proto.waE2E.WAWebProtobufsE2E_pb2 import (
    Message,
    ExtendedTextMessage,
    ContextInfo
)
import config

COMMANDS = ["الكل", "منشن_الكل", "tagall", "نداء", "مخفي"]

ALLOWED_OWNERS = [
    config.OWNER_NUMBER,
    "212710330160",
    "212773132676",
    "92337753616410"
]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    sender_jid = message.Info.MessageSource.Sender

    if not message.Info.MessageSource.IsGroup:
        client.send_message(chat_jid, "*❌ هذا الأمر يعمل داخل المجموعات فقط.*")
        return

    # التحقق من صلاحية المطورين (جميعهم وليس رقم واحد فقط)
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

    try:
        group_info = client.get_group_info(chat_jid)
        # الحفاظ على السيرفر الأصلي لكل عضو (s.whatsapp.net أو lid)
        participants = [f"{p.JID.User}@{p.JID.Server}" for p in group_info.Participants]
        
        custom_msg = " ".join(args) if args else "📢 تنبيه هام للجميع!"

        # إذا كان الأمر "مخفي"، يرسل الرسالة مع منشن للكل بدون إظهار قائمة الأرقام
        if cmd == "مخفي":
            text_body = f"*{custom_msg}*"
        else:
            mentions_list = "\n".join([f"• @{p.JID.User}" for p in group_info.Participants])
            text_body = (
                f"*╔══════════════════════╗*\n"
                f"*║    📣 نـداء جـمـاعـي    ║*\n"
                f"*╚══════════════════════╝*\n\n"
                f"*📝 الرسالة:* {custom_msg}\n\n"
                f"{mentions_list}"
            )

        ctx = ContextInfo()
        # ضبط حقل mentionedJID أو mentioned_jid تلقائياً حسب إصدار neonize
        mention_field = "mentionedJID" if hasattr(ctx, "mentionedJID") else "mentioned_jid"
        getattr(ctx, mention_field).extend(participants)

        msg = Message(
            extendedTextMessage=ExtendedTextMessage(
                text=text_body,
                contextInfo=ctx
            )
        )
        client.send_message(chat_jid, msg)

    except Exception as e:
        print(f"❌ خطأ في المنشن: {e}", flush=True)
        client.send_message(chat_jid, "*⚠️ تعذر عمل منشن جماعي.*")
    
