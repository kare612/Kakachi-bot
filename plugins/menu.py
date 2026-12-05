import json
import config
from neonize.proto.waE2E.WAWebProtobufsE2E_pb2 import (
    Message,
    InteractiveMessage,
    ContextInfo
)

COMMANDS = ["menu", "اوامر", "الاوامر", "help"]
MENU_IMAGE_URL = "https://i.ibb.co/1GYFXwFf/IMG-20261203-WA0016.jpg"

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    p = config.PREFIX

    full_menu = f"""*╔══════════════════════════╗*
*║   ⚡ 𝐃𝐎𝐔𝐇𝐀 𝐁𝐎𝐓 ⚡   ║*
*╚══════════════════════════╝*

*┏━━━『 👑 قسم المطور 』━━━┓*
*┃ ◈ {p}مطور | {p}بنج | {p}السيرفر*
*┗━━━━━━━━━━━━━━━━━━━━━━━┛*

*┏━━━『 🧠 الذكاء والبحث 』━━━┓*
*┃ ◈ {p}ذكاء [سؤالك]*
*┃ ◈ {p}بحث [كلمة]*
*┃ ◈ {p}استخراج_نص (بالرد على صورة)*
*┃ ◈ {p}نطق [نص]*
*┗━━━━━━━━━━━━━━━━━━━━━━━┛*

*┏━━━『 📥 التحميلات والصور 』━━━┓*
*┃ ◈ {p}فيديو | {p}تيكتوك | {p}يوتيوب*
*┃ ◈ {p}انستا | {p}فيسبوك | {p}صوت | {p}صورة*
*┗━━━━━━━━━━━━━━━━━━━━━━━┛*

*┏━━━『 🎨 الملصقات والوسائط 』━━━┓*
*┃ ◈ {p}ملصق | {p}لصورة | {p}دائري*
*┃ ◈ {p}لصوت | {p}بصمة*
*┗━━━━━━━━━━━━━━━━━━━━━━━┛*

*┏━━━『 🛠️ الأدوات والخدمات 』━━━┓*
*┃ ◈ {p}ترجمة | {p}زخرفة | {p}باركود*
*┃ ◈ {p}اختصار | {p}طقس | {p}صرف*
*┃ ◈ {p}بروفايل | {p}حساب*
*┗━━━━━━━━━━━━━━━━━━━━━━━┛*

*┏━━━『 🕌 الإسلاميات 』━━━┓*
*┃ ◈ {p}قران | {p}اذكارا | {p}دعاء*
*┗━━━━━━━━━━━━━━━━━━━━━━━┛*

*┏━━━『 🛡️ إدارة المجموعات 』━━━┓*
*┃ ◈ {p}تفعيل | {p}تعطيل | {p}الحالة*
*┃ ◈ {p}قفل | {p}فتح | {p}طرد*
*┃ ◈ {p}ترقية | {p}تخفيض | {p}الكل*
*┃ ◈ {p}رابط | {p}تغيير_الرابط*
*┗━━━━━━━━━━━━━━━━━━━━━━━┛*

*┏━━━『 🎮 الألعاب والترفيه 』━━━┓*
*┃ ◈ {p}كت | {p}صراحة | {p}تحدي*
*┃ ◈ {p}سؤال | {p}لغز | {p}حظ | {p}نسبة_الحب*
*┗━━━━━━━━━━━━━━━━━━━━━━━┛*"""

    # عند الضغط على زر المطور
    if args and args[0] == "btn_owner":
        client.send_message(chat_jid, f"*👑 مطور البوت:* @{config.OWNER_NUMBER}\n*⚡ اسم البوت:* {config.BOT_NAME}")
        return

    # عند الضغط على زر الأوامر الكاملة
    if args and args[0] == "btn_all_cmds":
        try:
            client.send_image(chat_jid, MENU_IMAGE_URL, caption=full_menu)
        except Exception:
            client.send_message(chat_jid, full_menu)
        return

    # الرسالة الترحيبية الأولى بالأزرار التفاعلية
    welcome_caption = (
        f"*👋 أهلاً بك في {config.BOT_NAME}*\n\n"
        f"*اختر من الأزرار بالأسفل لعرض قائمة الأوامر أو معلومات المطور:* 👇"
    )

    try:
        # تجهيز الأزرار التفاعلية (NativeFlow)
        buttons = [
            {
                "name": "quick_reply",
                "buttonParamsJson": json.dumps({
                    "display_text": "📜 قائمة الأوامر",
                    "id": "btn_all_cmds"
                })
            },
            {
                "name": "quick_reply",
                "buttonParamsJson": json.dumps({
                    "display_text": "👑 المطور",
                    "id": "btn_owner"
                })
            }
        ]

        interactive_msg = InteractiveMessage(
            body=InteractiveMessage.Body(text=welcome_caption),
            footer=InteractiveMessage.Footer(text="⚡ 𝐃𝐎𝐔𝐇𝐀 𝐁𝐎𝐓 ⚡"),
            nativeFlowMessage=InteractiveMessage.NativeFlowMessage(
                buttons=buttons
            )
        )
        client.send_message(chat_jid, Message(interactiveMessage=interactive_msg))
    except Exception:
        # في حال حظر واتساب للأزرار على الحساب، يرسل الصورة والقائمة مباشرة
        try:
            client.send_image(chat_jid, MENU_IMAGE_URL, caption=full_menu)
        except Exception:
            client.send_message(chat_jid, full_menu)
            
