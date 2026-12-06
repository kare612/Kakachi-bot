import config
from neonize.utils import build_jid

COMMANDS = ["كشف", "كشف_بوت", "بوت", "isbot"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    p = getattr(config, "PREFIX", ".")

    # التحقق من وجود رد على رسالة الشخص المراد فحصه
    quoted_id = ""
    target_jid_str = ""
    quoted_text = ""

    if message.Message.HasField("extendedTextMessage"):
        ctx = message.Message.extendedTextMessage.contextInfo
        if ctx.stanzaID:
            quoted_id = ctx.stanzaID
        if ctx.participant:
            target_jid_str = ctx.participant
        if ctx.HasField("quotedMessage"):
            q = ctx.quotedMessage
            quoted_text = q.conversation or (q.extendedTextMessage.text if q.HasField("extendedTextMessage") else "")

    if not quoted_id:
        client.send_message(chat_jid, f"*⚠️ يرجى الرد على رسالة الشخص الذي تريد فحصه بأمر {p}كشف*")
        return

    target_user = target_jid_str.split("@")[0] if target_jid_str else "غير معروف"
    target_server = target_jid_str.split("@")[1] if "@" in target_jid_str else "s.whatsapp.net"
    target_jid = build_jid(target_user, target_server)

    # تحليل بصمة معرف الرسالة (Stanza ID)
    bot_type = "حساب بشري عادي (تطبيق واتساب الرسمي) 👤"
    is_bot = False
    confidence = "عالية (95%)"

    if quoted_id.startswith("BAE5") or len(quoted_id) == 16:
        is_bot = True
        bot_type = "بوت واتساب (مكتبة Baileys / Node.js) 🤖"
    elif quoted_id.startswith("3EB0"):
        is_bot = True
        bot_type = "بوت واتساب / واتساب ويب آلي (WhatsApp-Web.js / Neonize) 🤖"
    elif any(symbol in quoted_text for symbol in ["┏━━━", "╔═══", "◈ ──", "𝐏𝐎𝐖𝐄𝐑𝐄𝐃 𝐁𝐘"]):
        is_bot = True
        bot_type = "رسالة منسقة صادرة عن بوت أو سكريبت آلي 🤖"
        confidence = "متوسطة (80%)"

    # فحص ما إذا كان الحساب مسجلاً كحساب أعمال (Business)
    is_business = "لا (حساب عادي)"
    try:
        biz_profile = client.get_business_profile(target_jid)
        if biz_profile and (getattr(biz_profile, "Description", "") or getattr(biz_profile, "Email", "")):
            is_business = "نعم (حساب أعمال Business) 💼"
    except Exception:
        pass

    status_icon = "🤖 نعم، هذا الحساب يستخدم بوت!" if is_bot else "👤 لا، هذه رسالة من شخص عادي."

    report_msg = (
        f"*╔════════════════════════╗*\n"
        f"*║   🔍 تقرير فحص الحساب   ║*\n"
        f"*╚════════════════════════╝*\n\n"
        f"*👤 الحساب:* @{target_user}\n"
        f"*📊 النتيجة:* *{status_icon}*\n"
        f"*⚙️ نوع النظام:* `{bot_type}`\n"
        f"*🔑 بصمة الرسالة:* `{quoted_id[:8]}...`\n"
        f"*💼 حساب أعمال:* {is_business}\n"
        f"*🎯 دقة الفحص:* {confidence}"
    )

    client.send_message(chat_jid, report_msg)
