import requests
import config

COMMANDS = ["استخراج_نص", "قراءة_صورة", "ocr", "نص_الصورة"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    quoted = message.Message.extendedTextMessage.contextInfo.quotedMessage

    has_image = message.Message.HasField("imageMessage") or (quoted and quoted.HasField("imageMessage"))
    if not has_image:
        client.send_message(chat_jid, f"*❌ يرجى الرد على صورة بكتابة {config.PREFIX}استخراج_نص*")
        return

    client.send_message(chat_jid, "*🔍 جاري قراءة النص من الصورة...*")
    try:
        target_msg = quoted if (quoted and quoted.HasField("imageMessage")) else message.Message
        img_bytes = client.download_any(target_msg)

        res = requests.post(
            "https://ocr.space",
            files={"filename": ("image.jpg", img_bytes)},
            data={"apikey": "helloworld", "language": "ara"},
            timeout=20
        ).json()

        parsed_text = res.get("ParsedResults", [{}])[0].get("ParsedText", "").strip()
        if parsed_text:
            client.send_message(chat_jid, f"*📄 النص المستخرج:*\n\n{parsed_text}")
        else:
            client.send_message(chat_jid, "*⚠️ لم يتم العثور على نص واضح في الصورة.*")
    except Exception:
        client.send_message(chat_jid, "*⚠️ تعذر قراءة الصورة حالياً.*")
