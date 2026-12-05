import json
import requests
from neonize.proto.waE2E_pb2 import Message, InteractiveMessage, Header, Body, Footer, ContextInfo
from neonize.types import MessageWithContextInfo
import config

COMMANDS = ["menu", "اوامر", "الاوامر", "btn_owner", "btn_menu"]

def send_interactive_buttons(client, chat_jid, image_url, caption_text, footer_text, buttons_list):
    # تحميل الصورة لوضعها في رأس البطاقة التفاعلية
    img_data = requests.get(image_url).content
    uploaded_img = client.upload(img_data)

    native_buttons = []
    for btn in buttons_list:
        native_buttons.append(
            InteractiveMessage.NativeFlowMessage.NativeFlowButton(
                name="quick_reply",
                buttonParamsJson=json.dumps({
                    "display_text": btn["text"],
                    "id": btn["id"]
                })
            )
        )

    msg = Message(
        viewOnceMessage=MessageWithContextInfo(
            message=Message(
                interactiveMessage=InteractiveMessage(
                    header=Header(
                        title=config.BOT_NAME,
                        hasMediaAttachment=True,
                        imageMessage=uploaded_img
                    ),
                    body=Body(text=caption_text),
                    footer=Footer(text=footer_text),
                    nativeFlowMessage=InteractiveMessage.NativeFlowMessage(
                        buttons=native_buttons
                    )
                )
            )
        )
    )
    client.send_message(chat_jid, msg)

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    action = args[0] if args else ""
    p = config.PREFIX

    # 1. عند الضغط على زر [ 👑 المطور ]
    if action == "btn_owner":
        vcard = (
            "BEGIN:VCARD\n"
            "VERSION:3.0\n"
            f"FN:{config.OWNER_NAME}\n"
            f"ORG:{config.BOT_NAME};\n"
            f"TEL;type=CELL;type=VOICE;waid={config.OWNER_NUMBER}:+{config.OWNER_NUMBER}\n"
            "END:VCARD"
        )
        client.send_contact(chat_jid, config.OWNER_NAME, vcard)
        return

    # 2. عند الضغط على زر [ 📜 قائمة الأوامر ]
    if action == "btn_menu":
        full_menu = f"""*╔══════════════════════════╗*
*║   ⚡ 𝐃𝐎𝐔𝐇𝐀 𝐁𝐎𝐓 ⚡   ║*
*╚══════════════════════════╝*

*┏━━━『 👑 قسم المطور 』━━━┓*
*┃ ◈ {p}مطور*
*┃ ◈ {p}بنج*
*┃ ◈ {p}السيرفر*
*┗━━━━━━━━━━━━━━━━━━━━━━━┛*

*┏━━━『 📥 قسم التحميلات 』━━━┓*
*┃ ◈ {p}فيديو [رابط]*
*┃ ◈ {p}تيكتوك [رابط]*
*┃ ◈ {p}يوتيوب [رابط]*
*┃ ◈ {p}انستا [رابط]*
*┃ ◈ {p}فيسبوك [رابط]*
*┃ ◈ {p}تويتر [رابط]*
*┃ ◈ {p}بنترست [رابط]*
*┃ ◈ {p}ستوري [رابط]*
*┃ ◈ {p}صوت [اسم الأغنية]*
*┃ ◈ {p}اغنية [اسم الأغنية]*
*┃ ◈ {p}بحث [كلمة]*
*┃ ◈ {p}معلومات [كلمة]*
*┃ ◈ {p}نطق [نص]*
*┗━━━━━━━━━━━━━━━━━━━━━━━┛*

*┏━━━『 🛡️ قسم المجموعات 』━━━┓*
*┃ ◈ {p}طرد [@منشن]*
*┃ ◈ {p}ترقية [@منشن]*
*┃ ◈ {p}تخفيض [@منشن]*
*┃ ◈ {p}رابط*
*┗━━━━━━━━━━━━━━━━━━━━━━━┛*

*┏━━━『 🎨 قسم الأدوات 』━━━┓*
*┃ ◈ {p}ترجمة [نص]*
*┃ ◈ {p}انجليزي [نص]*
*┃ ◈ {p}فرنسي [نص]*
*┃ ◈ {p}عربي [نص]*
*┃ ◈ {p}زخرفة [اسمك]*
*┃ ◈ {p}حساب [عملية]*
*┃ ◈ {p}عكس [نص]*
*┃ ◈ {p}طول [نص]*
*┗━━━━━━━━━━━━━━━━━━━━━━━┛*

*┏━━━『 🎮 قسم الألعاب 』━━━┓*
*┃ ◈ {p}كت*
*┃ ◈ {p}صراحة*
*┃ ◈ {p}تحدي*
*┃ ◈ {p}حظ*
*┃ ◈ {p}نسبة_الحب*
*┃ ◈ {p}سؤال*
*┃ ◈ {p}لغز*
*┃ ◈ {p}عواصم*
*┃ ◈ {p}علم*
*┃ ◈ {p}حكم*
*┗━━━━━━━━━━━━━━━━━━━━━━━┛*

*⚡ 𝐏𝐎𝐖𝐄𝐑𝐄𝐃 𝐁𝐘 𝐃𝐎𝐔𝐇𝐀 𝐁𝐎𝐓 ⚡*"""

        client.send_image(
            chat_jid,
            config.MENU_IMAGE,
            caption=full_menu
        )
        return

    # 3. الواجهة الأولى عند إرسال .اوامر (صورة + زران حقيقيان قابلان للضغط)
    buttons = [
        {"id": "btn_owner", "text": "👑 المطور"},
        {"id": "btn_menu", "text": "📜 قائمة الأوامر"}
    ]

    send_interactive_buttons(
        client=client,
        chat_jid=chat_jid,
        image_url=config.MENU_IMAGE,
        caption_text="*👋 مرحباً بك في بوت ضحى المطور!*\n*اضغط على أحد الأزرار بالأسفل للمتابعة:*",
        footer_text="Douha Bot © 2026",
        buttons_list=buttons
    )
