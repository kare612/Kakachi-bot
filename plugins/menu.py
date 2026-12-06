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
    p = getattr(config, "PREFIX", ".")

    full_menu = f"""*✦ ─── ❖ 𝐃𝐎𝐔𝐇𝐀 𝐁𝐎𝐓 ❖ ─── ✦*

*"𝐿𝑒 𝑠𝑖𝑙𝑒𝑛𝑐𝑒 𝑒𝑠𝑡 𝑙'𝑎𝑟𝑚𝑒 𝑑𝑒𝑠 𝑓𝑜𝑟𝑡𝑠..."*
*« لَـيْـسَ كُـلُّ سُـكُـوتٍ ضَـعْـفـاً، فَـفِـي الـصَّـمْـتِ هَـيْـبَـةُ الـمُـلُـوكِ »*

*◈ ──『 👑 قـسـم الـمـطـور 』── ◈*
• `{p}مطور` | `{p}بنج` | `{p}السيرفر`

*◈ ──『 🎮 قـسـم الألـعـاب 』── ◈*
• `{p}شطرنج` | `{p}تحدي` | `{p}من_هو`
• `{p}صوت_من` | `{p}نقاطي` | `{p}ترتيب`

*◈ ──『 🛡️ الـحـمـايـة والإدارة 』── ◈*
• `{p}حماية_شاملة` | `{p}حالة_الحماية`
• `{p}منع_جهات` | `{p}منع_وهمي` | `{p}منع_روابط`
• `{p}تفعيل` | `{p}تعطيل` | `{p}طرد` | `{p}ترحيب`

*◈ ──『 🎨 الـمـلـصـقـات والـوسـائـط 』── ◈*
• `{p}ملصق` | `{p}لصورة` | `{p}دائري` | `{p}ايدي`

*◈ ──『 🧠 الـذكـاء والـتـحـمـيـل 』── ◈*
• `{p}ذكاء` | `{p}فيديو` | `{p}صوت` | `{p}قران`

*✦ ─── ❖ 𝐏𝐎𝐖𝐄𝐑𝐄𝐃 𝐁𝐘 𝐃𝐎𝐔𝐇𝐀 ❖ ─── ✦*"""

    # عند الضغط على زر الأوامر أو المطور
    if args:
        if args[0] == "btn_all_cmds":
            client.send_message(chat_jid, full_menu)
            return
        elif args[0] == "btn_chess":
            # تشغيل لعبة الشطرنج مباشرة عند الضغط على زر الشطرنج
            from plugins import chess_game
            chess_game.execute(client, message, [])
            return

    try:
        req = urllib.request.Request(MENU_IMAGE_URL, headers={"User-Agent": "Mozilla/5.0"})
        img_bytes = urllib.request.urlopen(req, timeout=10).read()
        uploaded_img = client.upload(img_bytes)

        # أزرار تفاعلية حقيقية (عرض الأوامر + بدء شطرنج + رابط المطور)
        buttons = [
            InteractiveMessage.NativeFlowMessage.NativeFlowButton(
                name="quick_reply",
                buttonParamsJson=json.dumps({
                    "display_text": "📜 قائمة الأوامر",
                    "id": "btn_all_cmds"
                })
            ),
            InteractiveMessage.NativeFlowMessage.NativeFlowButton(
                name="quick_reply",
                buttonParamsJson=json.dumps({
                    "display_text": "♟️ لعب شطرنج",
                    "id": "btn_chess"
                })
            ),
            InteractiveMessage.NativeFlowMessage.NativeFlowButton(
                name="cta_url",
                buttonParamsJson=json.dumps({
                    "display_text": "👑 المطور",
                    "url": "https://wa.me",
                    "merchant_url": "https://wa.me"
                })
            )
        ]

        interactive_msg = InteractiveMessage(
            header=InteractiveMessage.Header(
                title="⚡ 𝐃𝐎𝐔𝐇𝐀 𝐁𝐎𝐓 ⚡",
                hasMediaAttachment=True,
                imageMessage=uploaded_img
            ),
            body=InteractiveMessage.Body(
                text='*"𝐿𝑒 𝑠𝑖𝑙𝑒𝑛𝑐𝑒 𝑒𝑠𝑡 𝑙\'𝑎𝑟𝑚𝑒 𝑑𝑒𝑠 𝑓𝑜𝑟𝑡𝑠..."*\n*« لَـيْـسَ كُـلُّ سُـكُـوتٍ ضَـعْـفـاً، فَـفِـي الـصَّـمْـتِ هَـيْـبَـةُ الـمُـلُـوكِ »*'
            ),
            footer=InteractiveMessage.Footer(text="اختر من الأزرار بالأسفل 👇"),
            nativeFlowMessage=InteractiveMessage.NativeFlowMessage(
                buttons=buttons,
                messageVersion=1
            )
        )

        msg = Message(
            viewOnceMessage=FutureProofMessage(
                message=Message(interactiveMessage=interactive_msg)
            )
        )
        client.send_message(chat_jid, msg)

    except Exception as e:
        print(f"⚠️ تعذر إرسال الأزرار: {e}", flush=True)
        try:
            client.send_image(chat_jid, MENU_IMAGE_URL, caption=full_menu)
        except Exception:
            client.send_message(chat_jid, full_menu)
        
