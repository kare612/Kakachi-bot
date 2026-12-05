import json
import urllib.request
import config
from neonize.proto.waE2E.WAWebProtobufsE2E_pb2 import (
    Message,
    InteractiveMessage,
    FutureProofMessage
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

    # 1. عند الضغط على زر (مطور 🌺)
    if args and args[0] == "btn_owner":
        owner_msg = (
            f"*╔══════════════════════╗*\n"
            f"*║   🌺 مطور البوت 🌺   ║*\n"
            f"*╚══════════════════════╝*\n\n"
            f"*👤 المطور:* @{config.OWNER_NUMBER}\n"
            f"*⚡ البوت:* {config.BOT_NAME}"
        )
        client.send_message(chat_jid, owner_msg)
        return

    # 2. عند الضغط على زر (اوامر💫)
    if args and args[0] == "btn_all_cmds":
        try:
            client.send_image(chat_jid, MENU_IMAGE_URL, caption=full_menu)
        except Exception:
            client.send_message(chat_jid, full_menu)
        return

    # 3. إرسال الصورة مع الأزرار التفاعلية (اوامر💫 / مطور 🌺)
    welcome_text = (
        f"*⚡ مرحباً بك في {config.BOT_NAME} ⚡*\n\n"
        f"*اضغط على أحد الأزرار بالأسفل للتنقل:* 👇"
    )

    try:
        # تحميل ورفع الصورة لوضعها في رأس رسالة الأزرار
        req = urllib.request.Request(MENU_IMAGE_URL, headers={'User-Agent': 'Mozilla/5.0'})
        img_bytes = urllib.request.urlopen(req).read()
        uploaded_img = client.upload(img_bytes)

        buttons = [
            InteractiveMessage.NativeFlowMessage.NativeFlowButton(
                name="quick_reply",
                buttonParamsJson=json.dumps({
                    "display_text": "اوامر💫",
                    "id": "btn_all_cmds"
                })
            ),
            InteractiveMessage.NativeFlowMessage.NativeFlowButton(
                name="quick_reply",
                buttonParamsJson=json.dumps({
                    "display_text": "مطور 🌺",
                    "id": "btn_owner"
                })
            )
        ]

        interactive_msg = InteractiveMessage(
            header=InteractiveMessage.Header(
                title=config.BOT_NAME,
                hasMediaAttachment=True,
                imageMessage=uploaded_img
            ),
            body=InteractiveMessage.Body(text=welcome_text),
            footer=InteractiveMessage.Footer(text="⚡ 𝐃𝐎𝐔𝐇𝐀 𝐁𝐎𝐓 ⚡"),
            nativeFlowMessage=InteractiveMessage.NativeFlowMessage(
                buttons=buttons
            )
        )

        # تغليف الرسالة داخل viewOnceMessage لتعمل الأزرار على الحسابات غير الموثقة
        msg_wrapper = Message(
            viewOnceMessage=FutureProofMessage(
                message=Message(interactiveMessage=interactive_msg)
            )
        )
        client.send_message(chat_jid, msg_wrapper)

    except Exception as e:
        print(f"⚠️ تعذر إرسال الأزرار: {e}")
        # خطة احتياطية في حال رفض سيرفر واتساب التغليف
        try:
            client.send_image(chat_jid, MENU_IMAGE_URL, caption=full_menu)
        except Exception:
            client.send_message(chat_jid, full_menu)
            
