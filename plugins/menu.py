import json
import config
from neonize.proto.waE2E.WAWebProtobufsE2E_pb2 import (
    Message,
    InteractiveMessage,
    FutureProofMessage,
    ContextInfo
)

COMMANDS = ["menu", "اوامر", "الاوامر", "help"]
# الرابط المباشر الأصلي للصورة بأعلى جودة
MENU_IMAGE_URL = "https://i.ibb.co/1GYFXwFf/IMG-20261203-WA0016.jpg""

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    p = getattr(config, "PREFIX", ".")

    lines = [
        "*✦ ─── ❖ 𝐃𝐎𝐔𝐇𝐀 𝐁𝐎𝐓 ❖ ─── ✦*",
        "",
        "\"𝐿𝑒 𝑠𝑖𝑙𝑒𝑛𝑐𝑒 𝑒𝑠𝑡 𝑙'𝑎𝑟𝑚𝑒 𝑑𝑒𝑠 𝑓𝑜𝑟𝑡𝑠...\"",
        "*« لَـيْـسَ كُـلُّ سُـكُـوتٍ ضَـعْـفـاً، فَـفِـي الـصَّـمْـتِ هَـيْـبَـةُ الـمُـلُـوكِ »*",
        "",
        "*◈ ──『 👑 قـسـم الـمـطـور 』── ◈*",
        f"• `{p}مطور` | `{p}بنج` | `{p}السيرفر`",
        f"• `{p}حظر_ايدي` | `{p}فك_حظر` | `{p}قائمة_الحظر`",
        f"• `{p}ايدي_جروب` | `{p}معلومات_رابط`",
        "",
        "*◈ ──『 🛡️ الـحـمـايـة والإدارة 』── ◈*",
        f"• `{p}حماية_شاملة` | `{p}حالة_الحماية`",
        f"• `{p}تفعيل` | `{p}تعطيل` | `{p}ترحيب`",
        f"• `{p}منع_روابط` | `{p}منع_جهات` | `{p}منع_وهمي`",
        f"• `{p}طرد` | `{p}طرد_الكل` | `{p}ترقية` | `{p}تخفيض`",
        "",
        "*◈ ──『 🎮 قـسـم الألـعـاب 』── ◈*",
        f"• `{p}شطرنج` | `{p}تحدي` | `{p}من_هو`",
        f"• `{p}صوت_من` | `{p}نقاطي` | `{p}ترتيب`",
        "",
        "*◈ ──『 🎨 الـمـلـصـقـات والـوسـائـط 』── ◈*",
        f"• `{p}ملصق` | `{p}لصورة` | `{p}دائري` | `{p}ايدي`",
        "",
        "*◈ ──『 🧠 الـذكـاء والـتـحـمـيـل 』── ◈*",
        f"• `{p}ذكاء` | `{p}فيديو` | `{p}صوت` | `{p}قران`",
        "",
        "*✦ ─── ❖ 𝐏𝐎𝐖𝐄𝐑𝐄𝐃 𝐁𝐘 𝐃𝐎𝐔𝐇𝐀 ❖ ─── ✦*"
    ]
    full_menu = "\n".join(lines)

    if args:
        if args[0] == "btn_all_cmds":
            client.send_message(chat_jid, full_menu)
            return
        elif args[0] == "btn_chess":
            from plugins import chess_game
            chess_game.execute(client, message, [])
            return

    try:
        built_msg = client.build_image_message(MENU_IMAGE_URL)

        ButtonClass = InteractiveMessage.NativeFlowMessage.NativeFlowButton
        btn1 = ButtonClass(name="quick_reply")
        btn2 = ButtonClass(name="quick_reply")

        param_field = "buttonParamsJSON" if hasattr(btn1, "buttonParamsJSON") else "button_params_json"
        setattr(btn1, param_field, json.dumps({"display_text": "📜 قائمة الأوامر", "id": f"{p}menu btn_all_cmds"}))
        setattr(btn2, param_field, json.dumps({"display_text": "♟️ لعب شطرنج", "id": f"{p}شطرنج"}))

        body_text = "\"𝐿𝑒 𝑠𝑖𝑙𝑒𝑛𝑐𝑒 𝑒𝑠𝑡 𝑙'𝑎𝑟𝑚𝑒 𝑑𝑒𝑠 𝑓𝑜𝑟𝑡𝑠...\"\n*« لَـيْـسَ كُـلُّ سُـكُـوتٍ ضَـعْـفـاً، فَـفِـي الـصَّـمْـتِ هَـيْـبَـةُ الـمُـلُـوكِ »*"

        interactive_msg = InteractiveMessage(
            header=InteractiveMessage.Header(
                title="⚡ 𝐃𝐎𝐔𝐇𝐀 𝐁𝐎𝐓 ⚡",
                hasMediaAttachment=True,
                imageMessage=built_msg.imageMessage
            ),
            body=InteractiveMessage.Body(text=body_text),
            footer=InteractiveMessage.Footer(text="اختر من الأزرار بالأسفل 👇"),
            nativeFlowMessage=InteractiveMessage.NativeFlowMessage(
                buttons=[btn1, btn2],
                messageVersion=1
            ),
            contextInfo=ContextInfo(
                stanzaID=message.Info.ID,
                participant=message.Info.MessageSource.Sender.User + "@s.whatsapp.net"
            )
        )

        if hasattr(Message, "botInvokeMessage"):
            msg = Message(
                botInvokeMessage=FutureProofMessage(
                    message=Message(interactiveMessage=interactive_msg)
                )
            )
        else:
            msg = Message(interactiveMessage=interactive_msg)

        client.send_message(chat_jid, msg)

    except Exception as e:
        print(f"⚠️ تعذر إرسال الأزرار: {e}", flush=True)
        try:
            client.send_image(chat_jid, MENU_IMAGE_URL, caption=full_menu)
        except Exception:
            client.send_message(chat_jid, full_menu)
    
