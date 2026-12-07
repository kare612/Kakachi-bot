import os
import json
from neonize.proto.waE2E.WAWebProtobufsE2E_pb2 import Message, ExtendedTextMessage, ContextInfo
from neonize.utils.enum import ParticipantChange
import config

COMMANDS = [
    "تغيير_الاسم", "تغيير_الوصف", "وصف_المجموعة", "تغيير_الرابط", "رابط_الجروب",
    "قفل_الشات", "فتح_الشات", "قفل", "فتح",
    "ترقية", "تخفيض", "طرد", "اضافة",
    "انذار", "حذف_انذار", "انذاراتي",
    "المشرفين", "معلومات_الجروب"
]

ALLOWED_OWNERS = [
    config.OWNER_NUMBER,
    "212710330160",
    "212773132676",
    "92337753616410"
]

WARNS_FILE = "warnings.json"

def load_warns():
    if os.path.exists(WARNS_FILE):
        try:
            with open(WARNS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_warns(data):
    with open(WARNS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def get_target_user(msg_obj, args):
    if msg_obj.HasField("extendedTextMessage"):
        ctx = msg_obj.extendedTextMessage.contextInfo
        if ctx.participant:
            return ctx.participant.split("@")[0]
        mentioned = getattr(ctx, "mentionedJID", []) or getattr(ctx, "mentioned_jid", [])
        if mentioned:
            return mentioned[0].split("@")[0]
    if args:
        num = args[0].replace("@", "").replace("+", "").strip()
        if num.isdigit():
            return num
    return None

def send_mention(client, chat_jid, text, jids_list):
    ctx = ContextInfo()
    field = "mentionedJID" if hasattr(ctx, "mentionedJID") else "mentioned_jid"
    getattr(ctx, field).extend(jids_list)
    msg = Message(extendedTextMessage=ExtendedTextMessage(text=text, contextInfo=ctx))
    client.send_message(chat_jid, msg)

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    sender_jid = message.Info.MessageSource.Sender

    msg_obj = message.Message
    if msg_obj.HasField("deviceSentMessage"):
        msg_obj = msg_obj.deviceSentMessage.message

    raw_text = ""
    if msg_obj.conversation:
        raw_text = msg_obj.conversation
    elif msg_obj.HasField("extendedTextMessage"):
        raw_text = msg_obj.extendedTextMessage.text

    raw_text = raw_text.strip()
    cmd = raw_text[len(config.PREFIX):].split()[0].lower() if raw_text.startswith(config.PREFIX) else ""

    if not message.Info.MessageSource.IsGroup:
        client.send_message(chat_jid, "*❌ هذا الأمر يعمل داخل المجموعات فقط.*")
        return

    owners_list = set(ALLOWED_OWNERS + getattr(config, "OWNERS", []))
    is_owner = (sender_jid.User in owners_list) or message.Info.MessageSource.IsFromMe

    # أوامر عامة للأعضاء (المشرفين، معلومات الجروب، إنذاراتي)
    if cmd == "المشرفين":
        try:
            g_info = client.get_group_info(chat_jid)
            admins = [p for p in g_info.Participants if p.IsAdmin or p.IsSuperAdmin]
            mentions = [f"{a.JID.User}@{a.JID.Server}" for a in admins]
            admin_lines = "\n".join([f"• @{a.JID.User}" for a in admins])
            send_mention(client, chat_jid, f"*👑 مـشـرفـو الـمـجـمـوعـة ({len(admins)}):*\n\n{admin_lines}", mentions)
        except Exception:
            client.send_message(chat_jid, "*⚠️ تعذر جلب قائمة المشرفين.*")
        return

    if cmd == "معلومات_الجروب":
        try:
            g_info = client.get_group_info(chat_jid)
            g_name = g_info.GroupName.Name if g_info.HasField("GroupName") else "بدون اسم"
            g_desc = g_info.GroupTopic.Topic if g_info.HasField("GroupTopic") else "لا يوجد وصف"
            total = len(g_info.Participants)
            admins_c = len([p for p in g_info.Participants if p.IsAdmin or p.IsSuperAdmin])
            info = (
                f"*📊 مـعـلـومـات الـمـجـمـوعـة:*\n\n"
                f"*• الاسم:* {g_name}\n"
                f"*• الأعضاء:* {total} | *المشرفون:* {admins_c}\n"
                f"*• الايدي:* `{chat_jid.User}@{chat_jid.Server}`\n"
                f"*• الوصف:* {g_desc}"
            )
            client.send_message(chat_jid, info)
        except Exception:
            client.send_message(chat_jid, "*⚠️ تعذر جلب معلومات المجموعة.*")
        return

    if cmd == "انذاراتي":
        target = get_target_user(msg_obj, args) or sender_jid.User
        warns = load_warns()
        count = warns.get(str(chat_jid.User), {}).get(target, 0)
        send_mention(client, chat_jid, f"*⚠️ إنذارات @{target}:* `{count} / 3`", [f"{target}@s.whatsapp.net"])
        return

    # التحقق من صلاحية المطورين لبقية أوامر الإدارة
    if not is_owner:
        client.send_message(chat_jid, "*❌ هذا الأمر مخصص للمطورين فقط.*")
        return

    try:
        # 1. روابط المجموعة
        if cmd == "رابط_الجروب":
            link = client.get_group_invite_link(chat_jid)
            client.send_message(chat_jid, f"*🔗 رابط دعوة المجموعة:*\n{link}")

        elif cmd == "تغيير_الرابط":
            new_link = client.get_group_invite_link(chat_jid, reset=True)
            client.send_message(chat_jid, f"*🔄 تم إلغاء الرابط القديم وإنشاء رابط جديد:*\n{new_link}")

        # 2. قفل وفتح الشات
        elif cmd in ["قفل_الشات", "قفل"]:
            client.set_group_announce(chat_jid, True)
            client.send_message(chat_jid, "*🔒 تم قفل المجموعة (الإرسال للمشرفين فقط).*")

        elif cmd in ["فتح_الشات", "فتح"]:
            client.set_group_announce(chat_jid, False)
            client.send_message(chat_jid, "*🔓 تم فتح المجموعة للجميع.*")

        # 3. تعديل الاسم والوصف
        elif cmd == "تغيير_الاسم":
            if not args:
                client.send_message(chat_jid, f"*❌ اكتب الاسم الجديد بعد {config.PREFIX}تغيير_الاسم*")
                return
            new_name = " ".join(args)
            client.set_group_name(chat_jid, new_name)
            client.send_message(chat_jid, f"*✅ تم تغيير اسم المجموعة إلى:* *{new_name}*")

        elif cmd in ["تغيير_الوصف", "وصف_المجموعة"]:
            if not args:
                client.send_message(chat_jid, f"*❌ اكتب الوصف الجديد بعد {config.PREFIX}تغيير_الوصف*")
                return
            client.set_group_topic(chat_jid, "", "", " ".join(args))
            client.send_message(chat_jid, "*✅ تم تحديث وصف المجموعة بنجاح.*")

        # 4. إدارة الأعضاء (ترقية، تخفيض، طرد، إضافة)
        elif cmd in ["ترقية", "تخفيض", "طرد", "اضافة"]:
            target = get_target_user(msg_obj, args)
            if not target:
                client.send_message(chat_jid, f"*⚠️ يرجى الرد على العضو أو كتابة رقمه بعد {config.PREFIX}{cmd}*")
                return
            if cmd in ["طرد", "تخفيض"] and target in owners_list:
                client.send_message(chat_jid, "*🛡️ لا يمكن تنفيذ هذا الإجراء على مطور البوت!*")
                return

            target_jid = client.build_jid(target)
            target_str = f"{target}@s.whatsapp.net"

            if cmd == "ترقية":
                client.update_group_participants(chat_jid, [target_jid], ParticipantChange.PROMOTE)
                send_mention(client, chat_jid, f"*👑 تم ترقية @{target} إلى مشرف بنجاح!*", [target_str])
            elif cmd == "تخفيض":
                client.update_group_participants(chat_jid, [target_jid], ParticipantChange.DEMOTE)
                send_mention(client, chat_jid, f"*📉 تم تنزيل @{target} من الإشراف.*", [target_str])
            elif cmd == "طرد":
                client.update_group_participants(chat_jid, [target_jid], ParticipantChange.REMOVE)
                send_mention(client, chat_jid, f"*👢 تم طرد @{target} من المجموعة.*", [target_str])
            elif cmd == "اضافة":
                client.update_group_participants(chat_jid, [target_jid], ParticipantChange.ADD)
                send_mention(client, chat_jid, f"*➕ تمت إضافة @{target} إلى المجموعة.*", [target_str])

        # 5. نظام الإنذارات (انذار / حذف_انذار)
        elif cmd in ["انذار", "حذف_انذار"]:
            target = get_target_user(msg_obj, args)
            if not target:
                client.send_message(chat_jid, f"*⚠️ يرجى الرد على رسالة العضو أو عمل منشن له!*")
                return
            if cmd == "انذار" and target in owners_list:
                client.send_message(chat_jid, "*🛡️ لا يمكن إنذار مطور البوت!*")
                return

            gid = str(chat_jid.User)
            warns = load_warns()
            warns.setdefault(gid, {})
            current = warns[gid].get(target, 0)
            target_str = f"{target}@s.whatsapp.net"

            if cmd == "انذار":
                current += 1
                if current >= 3:
                    warns[gid][target] = 0
                    save_warns(warns)
                    client.update_group_participants(chat_jid, [client.build_jid(target)], ParticipantChange.REMOVE)
                    send_mention(client, chat_jid, f"*🚫 وصل @{target} إلى 3 إنذارات وتم طرده تلقائياً!*", [target_str])
                else:
                    warns[gid][target] = current
                    save_warns(warns)
                    send_mention(client, chat_jid, f"*⚠️ تم توجيه إنذار للعضو @{target}* (`{current} / 3`)", [target_str])
            else:
                if current <= 0:
                    send_mention(client, chat_jid, f"*✅ العضو @{target} ليس لديه أي إنذارات.*", [target_str])
                else:
                    warns[gid][target] = current - 1
                    save_warns(warns)
                    send_mention(client, chat_jid, f"*✅ تم حذف إنذار عن @{target}* (`{current - 1} / 3`)", [target_str])

    except Exception as e:
        print(f"⚠️ خطأ في أمر الإدارة ({cmd}): {e}", flush=True)
        client.send_message(chat_jid, "*⚠️ تعذر تنفيذ الأمر، تأكد من أن البوت مشرف (Admin) في المجموعة وأن الرقم صحيح.*")
