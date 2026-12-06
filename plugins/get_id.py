import config
from neonize.utils import build_jid

COMMANDS = ["ايدي", "id", "ايديي", "jid", "جلب_ايدي"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    sender_jid = message.Info.MessageSource.Sender
    is_group = message.Info.MessageSource.IsGroup

    target_user = ""
    target_jid_str = ""
    is_on_whatsapp = "غير محدد"

    # 1. الحالة الأولى: إذا كتب المستخدم رقماً بعد الأمر (مثال: .ايدي 212600000000)
    if args and any(char.isdigit() for char in args[0]):
        clean_num = "".join(filter(str.isdigit, "".join(args)))
        # تحويل الرقم المحلي المغربي إذا بدأ بـ 06 أو 07 إلى 212
        if clean_num.startswith("0") and len(clean_num) == 10:
            clean_num = "212" + clean_num[1:]
        
        target_user = clean_num
        target_jid_str = f"{clean_num}@s.whatsapp.net"
        
        # التحقق مما إذا كان الرقم مسجلاً في واتساب
        try:
            res = client.is_on_whatsapp(clean_num)
            if res and res[0].IsIn:
                is_on_whatsapp = "مسجل في واتساب ✅"
                target_jid_str = f"{res[0].JID.User}@{res[0].JID.Server}"
                target_user = res[0].JID.User
            else:
                is_on_whatsapp = "غير مسجل في واتساب ❌"
        except Exception:
            is_on_whatsapp = "تم توليد الـ ID تلقائياً ⚡"

    # 2. الحالة الثانية: إذا رد المستخدم على رسالة شخص أو عمل له منشن (@)
    elif message.Message.HasField("extendedTextMessage"):
        ctx = message.Message.extendedTextMessage.contextInfo
        if ctx.participant:
            target_jid_str = ctx.participant
            target_user = ctx.participant.split("@")[0]
            is_on_whatsapp = "مسجل في واتساب ✅"
        elif ctx.mentionedJID:
            target_jid_str = ctx.mentionedJID[0]
            target_user = target_jid_str.split("@")[0]
            is_on_whatsapp = "مسجل في واتساب ✅"

    # 3. الحالة الثالثة: إذا أرسل .ايدي فقط بدون رقم أو منشن (يجلب ID المرسل نفسه)
    if not target_user:
        target_user = sender_jid.User
        target_jid_str = f"{sender_jid.User}@{sender_jid.Server}"
        is_on_whatsapp = "مسجل في واتساب ✅"

    # تنسيق الرسالة النهائية
    reply_msg = (
        f"*╔════════════════════════╗*\n"
        f"*║   🆔 معلومات الـ JID/ID   ║*\n"
        f"*╚════════════════════════╝*\n\n"
        f"*👤 الرقم / ID:* `{target_user}`\n"
        f"*🔗 الجيد الكامل (JID):*\n`{target_jid_str}`\n"
        f"*📡 الحالة:* {is_on_whatsapp}\n"
    )

    # إضافة ID المجموعة إذا تم استخدام الأمر داخل مجموعة
    if is_group:
        group_jid = f"{chat_jid.User}@{chat_jid.Server}"
        reply_msg += f"\n*👥 ID المجموعة الحالية:*\n`{group_jid}`"

    client.send_message(chat_jid, reply_msg)
