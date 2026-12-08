import time
from neonize.proto.waE2E.WAWebProtobufsE2E_pb2 import Message
from neonize.utils.jid import Jid2String, build_jid
import config

COMMANDS = ["اذاعة", "إذاعة", "جروباتي", "بلوك", "فك_بلوك", "فك-بلوك"]


def check_is_owner(message):
    sender_jid = message.Info.MessageSource.Sender
    owners = set(
        getattr(config, "OWNERS", [])
        + [
            getattr(config, "OWNER_NUMBER", ""),
            "212710330160",
            "212773132676",
            "92337753616410",
        ]
    )
    return (
        str(sender_jid.User) in owners
    ) or message.Info.MessageSource.IsFromMe


def get_target_jid(message, args):
    msg_obj = (
        message.Message.deviceSentMessage.message
        if message.Message.HasField("deviceSentMessage")
        else message.Message
    )

    # 1. التحقق من وجود رد على رسالة (Reply)
    if msg_obj.HasField("extendedTextMessage") and msg_obj.extendedTextMessage.HasField("contextInfo"):
        ctx = msg_obj.extendedTextMessage.contextInfo
        if ctx.participant:
            user_num = ctx.participant.split("@")[0].split(":")[0]
            return build_jid(user_num)

    # 2. التحقق من وجود منشن (@) أو رقم مكتوب بعد الأمر
    if args:
        clean_num = "".join(filter(str.isdigit, args[0]))
        if len(clean_num) >= 7:
            return build_jid(clean_num)

    # 3. إذا كان الأمر في محادثة خاصة بدون رقم، يأخذ الشخص المقابل
    if not message.Info.MessageSource.IsGroup:
        return message.Info.MessageSource.Chat

    return None


def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    prefix = getattr(config, "PREFIX", ".")
    bot_name = getattr(config, "BOT_NAME", "DOUHA BOT")

    # حماية الأوامر للمالك فقط
    if not check_is_owner(message):
        client.send_message(
            chat_jid, "*⚠️ عذراً، هذا الأمر مخصص لمالك البوت فقط!*"
        )
        return

    # استخراج الأمر الفعلي الذي كتبه المستخدم
    msg_obj = (
        message.Message.deviceSentMessage.message
        if message.Message.HasField("deviceSentMessage")
        else message.Message
    )
    raw_text = msg_obj.conversation or (
        msg_obj.extendedTextMessage.text
        if msg_obj.HasField("extendedTextMessage")
        else ""
    )
    cmd = raw_text.strip()[len(prefix) :].split()[0].lower()

    # ==========================================
    # 1. أمر جروباتي (.جروباتي)
    # ==========================================
    if cmd == "جروباتي":
        client.send_message(chat_jid, "*⏳ جاري جلب قائمة المجموعات...*")
        try:
            groups = client.get_joined_groups()
            if not groups:
                client.send_message(
                    chat_jid, "*ℹ️ البوت غير منضم لأي مجموعة حالياً.*"
                )
                return

            text = f"*📋 قائمة مجموعات ({bot_name}):*\n"
            text += f"*📊 العدد الإجمالي:* `{len(groups)}`\n"
            text += "━━━━━━━━━━━━━━━━━━\n\n"

            for i, g in enumerate(groups, 1):
                g_name = getattr(g, "GroupName", None)
                name_str = g_name.Name if g_name and g_name.Name else "مجموعة بدون اسم"
                participants = getattr(g, "Participants", [])
                g_jid = Jid2String(g.JID) if hasattr(g, "JID") else ""
                text += f"*{i}. {name_str}*\n"
                text += f"   👥 الأعضاء: `{len(participants)}`\n"
                text += f"   🆔 المعرف: `{g_jid}`\n\n"

            client.send_message(chat_jid, text.strip())
        except Exception as e:
            print(f"⚠️ خطأ في أمر جروباتي: {e}", flush=True)
            client.send_message(
                chat_jid, "*❌ حدث خطأ أثناء جلب قائمة المجموعات.*"
            )
        return

    # ==========================================
    # 2. أمر اذاعة (.اذاعة)
    # ==========================================
    if cmd in ["اذاعة", "إذاعة"]:
        broadcast_text = " ".join(args).strip()
        if not broadcast_text:
            client.send_message(
                chat_jid,
                f"*⚠️ اكتب نص الإذاعة بعد الأمر، مثال:*\n`{prefix}اذاعة السلام عليكم تم تحديث البوت`",
            )
            return

        try:
            groups = client.get_joined_groups()
            if not groups:
                client.send_message(
                    chat_jid, "*❌ لا توجد مجموعات لإرسال الإذاعة إليها.*"
                )
                return

            client.send_message(
                chat_jid,
                f"*📢 جاري إرسال الإذاعة إلى ({len(groups)}) مجموعة...*",
            )

            full_msg = (
                f"*📢 إعلان من إدارة {bot_name}*\n"
                f"━━━━━━━━━━━━━━━━━━\n\n"
                f"{broadcast_text}\n\n"
                f"━━━━━━━━━━━━━━━━━━"
            )

            success = 0
            for g in groups:
                try:
                    client.send_message(g.JID, full_msg)
                    success += 1
                    time.sleep(1.2)  # فاصل زمني لحماية رقم البوت من الحظر
                except Exception:
                    pass

            client.send_message(
                chat_jid,
                f"*✅ تم إرسال الإذاعة بنجاح إلى ({success}/{len(groups)}) مجموعة!*",
            )
        except Exception as e:
            print(f"⚠️ خطأ في أمر اذاعة: {e}", flush=True)
            client.send_message(chat_jid, "*❌ فشل إرسال الإذاعة.*")
        return

    # ==========================================
    # 3. أمر بلوك (.بلوك)
    # ==========================================
    if cmd == "بلوك":
        target_jid = get_target_jid(message, args)
        if not target_jid:
            client.send_message(
                chat_jid,
                f"*⚠️ رد على رسالة الشخص أو اكتب رقمه/منشنه، مثال:*\n`{prefix}بلوك 212600000000`",
            )
            return

        try:
            client.update_blocklist(target_jid, "block")
            client.send_message(
                chat_jid,
                f"*🚫 تم حظر الرقم (`{target_jid.User}`) من البوت بنجاح!*",
            )
        except Exception as e:
            print(f"⚠️ خطأ في البلوك: {e}", flush=True)
            client.send_message(
                chat_jid, "*❌ فشل حظر الرقم، تأكد من صحة الرقم أو الصلاحيات.*"
            )
        return

    # ==========================================
    # 4. أمر فك_بلوك (.فك_بلوك)
    # ==========================================
    if cmd in ["فك_بلوك", "فك-بلوك"]:
        target_jid = get_target_jid(message, args)
        if not target_jid:
            client.send_message(
                chat_jid,
                f"*⚠️ رد على رسالة الشخص أو اكتب رقمه/منشنه، مثال:*\n`{prefix}فك_بلوك 212600000000`",
            )
            return

        try:
            client.update_blocklist(target_jid, "unblock")
            client.send_message(
                chat_jid,
                f"*✅ تم فك الحظر عن الرقم (`{target_jid.User}`) بنجاح!*",
            )
        except Exception as e:
            print(f"⚠️ خطأ في فك البلوك: {e}", flush=True)
            client.send_message(chat_jid, "*❌ فشل فك الحظر عن الرقم.*")
        return


def check_answer(client, message, msg_text):
    return False
