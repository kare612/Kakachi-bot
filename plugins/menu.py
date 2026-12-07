import io
import json
import requests
from PIL import Image
import config
from neonize.proto.waE2E.WAWebProtobufsE2E_pb2 import (
    Message,
    InteractiveMessage,
    FutureProofMessage,
    ContextInfo
)

COMMANDS = ["menu", "اوامر", "الاوامر", "help"]
MENU_IMAGE_URL = (
    "https://i.ibb.co/4ZmRnWyF/"
    "IMG-20261206-WA0419.jpg"
)

def get_valid_image_bytes(url):
    headers = {"User-Agent": "Mozilla/5.0"}
    resp = requests.get(url, headers=headers, timeout=15)
    resp.raise_for_status()
    img = Image.open(io.BytesIO(resp.content)).convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return buf.getvalue()

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    p = getattr(config, "PREFIX", ".")

    lines = [
        "*✦ ─── ❖ 𝐃𝐎𝐔𝐇𝐀 𝐁𝐎𝐓 ❖ ─── ✦*",
        "",
        "\"𝐿𝑒 𝑠𝑖𝑙𝑒𝑛𝑐𝑒 𝑒𝑠𝑡 𝑙'𝑎𝑟𝑚𝑒 𝑑𝑒𝑠 𝑓𝑜𝑟𝑡𝑠...\"",
        "*« لَـيْـسَ كُـلُّ سُـكُـوتٍ ضَـعْـفـاً، فَـفِـي الـصَّـمْـتِ هَـيْـبَـةُ الـمُـلُـوكِ »*",
        "",
        "*◈ ──『 👑 قـسـم الـمـطـور والـنـظـام 』── ◈*",
        f"• `{p}مطور`",
        f"• `{p}بنج`",
        f"• `{p}السيرفر`",
        f"• `{p}اعادة_تشغيل`",
        f"• `{p}تحديث`",
        f"• `{p}حظر_ايدي`",
        f"• `{p}فك_حظر`",
        f"• `{p}قائمة_الحظر`",
        f"• `{p}ايدي_جروب`",
        f"• `{p}معلومات_رابط`",
        f"• `{p}اذاعة`",
        f"• `{p}جروباتي`",
        f"• `{p}بلوك`",
        f"• `{p}فك_بلوك`",
        "",
        "*◈ ──『 🛡️ الـحـمـايـة والإدارة 』── ◈*",
        f"• `{p}حماية_شاملة`",
        f"• `{p}حالة_الحماية`",
        f"• `{p}تفعيل`",
        f"• `{p}تعطيل`",
        f"• `{p}ترحيب`",
        f"• `{p}مغادرة`",
        f"• `{p}منع_روابط`",
        f"• `{p}منع_جهات`",
        f"• `{p}منع_وهمي`",
        f"• `{p}منع_سبام`",
        f"• `{p}منع_شتائم`",
        f"• `{p}قفل_الشات`",
        f"• `{p}فتح_الشات`",
        f"• `{p}طرد`",
        f"• `{p}طرد_الكل`",
        f"• `{p}اضافة`",
        f"• `{p}ترقية`",
        f"• `{p}تخفيض`",
        f"• `{p}منشن_الكل`",
        f"• `{p}مخفي`",
        f"• `{p}انذار`",
        f"• `{p}حذف_انذار`",
        f"• `{p}رابط_الجروب`",
        f"• `{p}المشرفين`",
        f"• `{p}معلومات_الجروب`",
        "",
        "*◈ ──『 📥 قـسـم الـتـنـزيـل والـتـحـمـيـل 』── ◈*",
        f"• `{p}فيديو`",
        f"• `{p}صوت`",
        f"• `{p}اغنية`",
        f"• `{p}يوتيوب`",
        f"• `{p}تيك_توك`",
        f"• `{p}انستغرام`",
        f"• `{p}فيسبوك`",
        f"• `{p}تويتر`",
        f"• `{p}بينتريست`",
        f"• `{p}تطبيق`",
        f"• `{p}ميديا_فاير`",
        f"• `{p}صورة`",
        "",
        "*◈ ──『 🎮 قـسـم الألـعـاب 』── ◈*",
        f"• `{p}شطرنج`",
        f"• `{p}تحدي`",
        f"• `{p}من_هو`",
        f"• `{p}صوت_من`",
        f"• `{p}نقاطي`",
        f"• `{p}ترتيب`",
        f"• `{p}اكس_او`",
        f"• `{p}حجر_ورقة`",
        f"• `{p}سؤال`",
        f"• `{p}فكك`",
        f"• `{p}ايموجي`",
        f"• `{p}عواصم`",
        f"• `{p}اعلام`",
        f"• `{p}رياضيات`",
        f"• `{p}لغز`",
        f"• `{p}اسرع`",
        f"• `{p}تخمين`",
        f"• `{p}روليت`",
        f"• `{p}كت`",
        f"• `{p}صراحة`",
        f"• `{p}لو_خيروك`",
        "",
        "*◈ ──『 💰 الـبـنـك والاقـتـصـاد 』── ◈*",
        f"• `{p}بنك`",
        f"• `{p}رصيدي`",
        f"• `{p}راتب`",
        f"• `{p}يومي`",
        f"• `{p}تحويل`",
        f"• `{p}ايداع`",
        f"• `{p}سحب`",
        f"• `{p}سرقة`",
        f"• `{p}متجر`",
        f"• `{p}شراء`",
        f"• `{p}بيع`",
        f"• `{p}حقيبتي`",
        f"• `{p}اغنى`",
        "",
        "*◈ ──『 🎨 الـمـلـصـقـات والـوسـائـط 』── ◈*",
        f"• `{p}ملصق`",
        f"• `{p}ملصق_حقوق`",
        f"• `{p}لصورة`",
        f"• `{p}لفيديو`",
        f"• `{p}دائري`",
        f"• `{p}سرقة_ملصق`",
        f"• `{p}تحسين`",
        f"• `{p}ازالة_خلفية`",
        f"• `{p}لصوت`",
        "",
        "*◈ ──『 🧠 الـذكـاء والـبـحـث 』── ◈*",
        f"• `{p}ذكاء`",
        f"• `{p}تخيل`",
        f"• `{p}ترجمة`",
        f"• `{p}تلخيص`",
        f"• `{p}جوجل`",
        f"• `{p}ويكيبيديا`",
        f"• `{p}طقس`",
        f"• `{p}باركود`",
        f"• `{p}زخرفة`",
        f"• `{p}ايدي`",
        f"• `{p}بروفايل`",
        "",
        "*◈ ──『 🕌 الـقـسـم الإسـلامـي 』── ◈*",
        f"• `{p}قران`",
        f"• `{p}سورة`",
        f"• `{p}اية`",
        f"• `{p}تفسير`",
        f"• `{p}اذكار`",
        f"• `{p}حديث`",
        f"• `{p}دعاء`",
        f"• `{p}مواقيت`",
        "",
        "*✦ ─── ❖ 𝐏𝐎𝐖𝐄𝐑𝐄𝐃 𝐁𝐘 𝐃𝐎𝐔𝐇𝐀 ❖ ─── ✦*"
    ]
    full_menu = "\n".join(lines)

    if args and args[0] == "btn_all_cmds":
        client.send_message(chat_jid, full_menu)
        return

    try:
        img_bytes = get_valid_image_bytes(MENU_IMAGE_URL)
        built_msg = client.build_image_message(img_bytes)

        ButtonClass = InteractiveMessage.NativeFlowMessage.NativeFlowButton
        btn1 = ButtonClass(name="quick_reply")
        btn2 = ButtonClass(name="quick_reply")

        param_field = "buttonParamsJSON" if hasattr(btn1, "buttonParamsJSON") else "button_params_json"
        setattr(btn1, param_field, json.dumps({"display_text": "📜 قائمة الأوامر", "id": "btn_all_cmds"}))
        setattr(btn2, param_field, json.dumps({"display_text": "♟️ لعب شطرنج", "id": "btn_chess"}))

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
        client.send_message(chat_jid, full_menu)
    
