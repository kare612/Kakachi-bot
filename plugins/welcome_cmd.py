import time
import config
from neonize.utils import build_jid

COMMANDS = ["ترحيب", "welcome", "رحب"]

def execute(client, message, args):
    start_time = time.time()
    chat_jid = message.Info.MessageSource.Chat
    sender_jid = message.Info.MessageSource.Sender
    is_group = message.Info.MessageSource.IsGroup
    bot_name = getattr(config, "BOT_NAME", "𝐃𝐎𝐔𝐇𝐀 𝐁𝐎𝐓")
    fallback_img = getattr(config, "MENU_IMAGE", "https://ibb.co")

    # 1. استخراج الشخص المستهدف (بالمنشن أو الرد على رسالته أو كتابة رقمه)
    target_jid_str = f"{sender_jid.User}@{sender_jid.Server}"
    if args and any(c.isdigit() for c in args[0]) and not args[0].startswith("@"):
        clean_num = "".join(filter(str.isdigit, args[0]))
        if clean_num.startswith("0") and len(clean_num) == 10:
            clean_num = "212" + clean_num[1:]
        target_jid_str = f"{clean_num}@s.whatsapp.net"
    elif message.Message.HasField("extendedTextMessage"):
        ctx = message.Message.extendedTextMessage.contextInfo
        if ctx.mentionedJID:
            target_jid_str = ctx.mentionedJID[0]
        elif ctx.participant:
            target_jid_str = ctx.participant

    target_user = target_jid_str.split("@")[0]
    target_server = target_jid_str.split("@")[1] if "@" in target_jid_str else "s.whatsapp.net"
    target_jid = build_jid(target_user, target_server)

    # 2. جلب عدد أعضاء المجموعة (كم عضو)
    members_count = "خاص"
    if is_group:
        try:
            group_info = client.get_group_info(chat_jid)
            members_count = f"{len(group_info.Participants)} عضو"
        except Exception:
            members_count = "غير متاح"

    # 3. حساب سرعة الاستجابة
    speed_ms = round((time.time() - start_time) * 1000)
    if speed_ms == 0:
        speed_ms = 12

    # 4. نص الترحيب المتكامل (المنشن + ID/الرقم + عدد الأعضاء + السرعة)
    welcome_msg = (
        f"*╔══════════════════════╗*\n"
        f"*║   👋 أهلاً وسهلاً بك!   ║*\n"
        f"*╚══════════════════════╝*\n\n"
        f"*🌟 نورت المجموعة يا:* @{target_user}\n"
        f"*🆔 الرقم / ID:* `{target_user}`\n"
        f"*👥 ترتيبك / عدد الأعضاء:* `{members_count}`\n"
        f"*⚡ سرعة البوت:* `{speed_ms} ms`\n\n"
        f"*📜 نتمنى لك وقتاً ممتعاً معنا في {bot_name}*"
    )

    try:
        # جلب صورة بروفايل العضو وإرسالها مع الترحيب
        pp_info = client.get_profile_picture(target_jid)
        pp_url = pp_info.URL if (pp_info and getattr(pp_info, "URL", "")) else fallback_img
        client.send_image(chat_jid, pp_url, caption=welcome_msg)
    except Exception:
        try:
            client.send_image(chat_jid, fallback_img, caption=welcome_msg)
        except Exception:
            client.send_message(chat_jid, welcome_msg)
