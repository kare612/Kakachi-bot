import os
import time
import qrcode
import config

COMMANDS = ["باركود", "qr", "كود"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    if not args:
        client.send_message(chat_jid, f"*❌ يرجى كتابة الرابط أو النص بعد الأمر {config.PREFIX}باركود*")
        return

    text = " ".join(args)
    qr_file = f"qr_{int(time.time())}.png"

    try:
        img = qrcode.make(text)
        img.save(qr_file)
        client.send_image(
            chat_jid,
            qr_file,
            caption=f"*📱 تم إنشاء الباركود بنجاح!*\n*⚡ {config.BOT_NAME}*"
        )
    except Exception:
        client.send_message(chat_jid, "*⚠️ حدث خطأ أثناء إنشاء الباركود.*")
    finally:
        if os.path.exists(qr_file):
            os.remove(qr_file)
