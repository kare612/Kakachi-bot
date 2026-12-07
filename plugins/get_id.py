import config

COMMANDS = ["ايدي", "id", "jid", "معرف"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    sender_jid = message.Info.MessageSource.Sender

    chat_id_str = f"{chat_jid.User}@{chat_jid.Server}"
    sender_id_str = f"{sender_jid.User}@{sender_jid.Server}"

    if message.Info.MessageSource.IsGroup:
        try:
            group_info = client.get_group_info(chat_jid)
            group_name = group_info.GroupName.Name if group_info.HasField("GroupName") else "غير معروف"
            members_count = len(group_info.Participants)
        except Exception:
            group_name = "مجموعة واتساب"
            members_count = "غير معروف"

        reply = (
            f"*🆔 مـعـلـومـات الـمـعـرفـات:*\n\n"
            f"*• اسم المجموعة:* {group_name}\n"
            f"*• ايدي المجموعة (JID):* `{chat_id_str}`\n"
            f"*• عدد الأعضاء:* {members_count}\n"
            f"*• ايديك الشخصي:* `{sender_id_str}`"
        )
    else:
        reply = (
            f"*🆔 مـعـرفـك الـشـخـصـي:*\n\n"
            f"*• الايدي (JID):* `{sender_id_str}`"
        )

    client.send_message(chat_jid, reply)
    
