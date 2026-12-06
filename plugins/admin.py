import config
from neonize.utils import build_jid
from neonize.utils.enum import ParticipantChange

COMMANDS = ["طرد", "kick", "ترقية", "promote", "تخفيض", "demote"]

# قائمة المطورين المسموح لهم بالطرد والترقية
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

    # استخراج الشخص المستهدف (سواء بالرد على رسالته أو بالمنشن @)
    target_jid_str = ""
    if message.Message.HasField("extendedTextMessage"):
        ctx = message.Message.extendedTextMessage.contextInfo
        if ctx.mentionedJID:
            target_jid_str = ctx.mentionedJID[0]
        elif ctx.participant:
            target_jid_str = ctx.participant

    if not target_jid_str:
        client.send_message(chat_jid, f"*⚠️ يرجى عمل منشن (@) للشخص أو الرد على رسالته مع أمر {config.PREFIX}{cmd}*")
        return

    # منع طرد المطورين بالخطأ
    target_user = target_jid_str.split("@")[0]
    if target_user in owners_list:
        client.send_message(chat_jid, "*🛡️ لا يمكن طرد أو تخفيض أحد مطوري البوت!*")
        return

    target_server = target_jid_str.split("@")[1] if "@" in target_jid_str else "s.whatsapp.net"
    target_jid = build_jid(target_user, target_server)

    try:
        if cmd in ["طرد", "kick"]:
            client.update_group_participants(chat_jid, [target_jid], ParticipantChange.REMOVE)
            client.send_message(chat_jid, f"*✅ تم طرد العضو @{target_user} من المجموعة بنجاح!*")
        elif cmd in ["ترقية", "promote"]:
            client.update_group_participants(chat_jid, [target_jid], ParticipantChange.PROMOTE)
            client.send_message(chat_jid, f"*👑 تم ترقية @{target_user} إلى مشرف بنجاح!*")
        elif cmd in ["تخفيض", "demote"]:
            client.update_group_participants(chat_jid, [target_jid], ParticipantChange.DEMOTE)
            client.send_message(chat_jid, f"*📉 تم إزالة الإشراف من @{target_user}.*")
    except Exception as e:
        print(f"❌ خطأ في {cmd}: {e}", flush=True)
        client.send_message(chat_jid, "*⚠️ تعذر تنفيذ الأمر، تأكد أن البوت مشرف (Admin) في المجموعة.*")
