from neonize.utils import build_jid
import config

COMMANDS = ["بروفايل", "افتار", "صورة_الحساب", "ايدي"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    sender_jid = message.Info.MessageSource.Sender
    quoted_participant = message.Message.extendedTextMessage.contextInfo.participant
    mentioned = message.Message.extendedTextMessage.contextInfo.mentionedJID

    # تحديد الشخص المستهدف (منشن أو رد أو المرسل نفسه)
    if mentioned:
        target_jid = build_jid(mentioned[0].split("@")[0])
    elif quoted_participant:
        target_jid = build_jid(quoted_participant.split("@")[0])
    else:
        target_jid = sender_jid

    try:
        pic_info = client.get_profile_picture(target_jid)
        if pic_info and pic_info.URL:
            client.send_image(
                chat_jid,
                pic_info.URL,
                caption=f"*👤 الحساب:* `+{target_jid.User}`\n*⚡ {config.BOT_NAME}*"
            )
        else:
            client.send_message(chat_jid, f"*👤 الرقم:* `+{target_jid.User}`\n*⚠️ صورة البروفايل مخفية أو غير موجودة.*")
    except Exception:
        client.send_message(chat_jid, f"*👤 الرقم:* `+{target_jid.User}`\n*⚠️ تعذر جلب صورة الحساب بسبب إعدادات الخصوصية.*")
