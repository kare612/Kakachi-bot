try:
    from neonize.proto.waE2E.WAWebProtobufsE2E_pb2 import Message, ExtendedTextMessage, ContextInfo
except ImportError:
    from neonize.proto.Neonize_pb2 import Message, ExtendedTextMessage, ContextInfo
import config

COMMANDS = ["الكل", "منشن_الكل", "tagall", "نداء"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    sender_jid = message.Info.MessageSource.Sender

    if not message.Info.MessageSource.IsGroup:
        client.send_message(chat_jid, "*❌ هذا الأمر يعمل داخل المجموعات فقط.*")
        return

    if sender_jid.User != config.OWNER_NUMBER:
        client.send_message(chat_jid, "*❌ هذا الأمر مخصص للمطور فقط.*")
        return

    try:
        group_info = client.get_group_info(chat_jid)
        participants = [f"{p.JID.User}@s.whatsapp.net" for p in group_info.Participants]
        custom_msg = " ".join(args) if args else "📢 تنبيه هام للجميع!"

        text_body = f"*╔══════════════════════╗*\n*║   📣 نداء جماعي   ║*\n*╚══════════════════════╝*\n\n*{custom_msg}*"

        msg = Message(
            extendedTextMessage=ExtendedTextMessage(
                text=text_body,
                contextInfo=ContextInfo(mentionedJID=participants)
            )
        )
        client.send_message(chat_jid, msg)
    except Exception as e:
        print(f"خطأ في المنشن: {e}")
        client.send_message(chat_jid, "*⚠️ تعذر عمل منشن جماعي.*")
        
