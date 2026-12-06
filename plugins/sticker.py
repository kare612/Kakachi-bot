import io
import os
from PIL import Image
import config

COMMANDS = ["ملصق", "sticker", "s", "لصورة", "toimg"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    raw_text = (
        message.Message.conversation or 
        (message.Message.extendedTextMessage.text if message.Message.HasField("extendedTextMessage") else "")
    ).strip().lower()

    # استخراج الرسالة المردود عليها أو الرسالة الحالية
    quoted = None
    if message.Message.HasField("extendedTextMessage"):
        ctx = message.Message.extendedTextMessage.contextInfo
        if ctx.HasField("quotedMessage"):
            quoted = ctx.quotedMessage

    # 1. تحويل ملصق إلى صورة (.لصورة)
    if "لصورة" in raw_text or "toimg" in raw_text:
        target = quoted if (quoted and quoted.HasField("stickerMessage")) else (message.Message if message.Message.HasField("stickerMessage") else None)
        if not target:
            client.send_message(chat_jid, f"*⚠️ يرجى الرد على ملصق بأمر {config.PREFIX}لصورة*")
            return

        temp_img = f"toimg_{message.Info.ID}.png"
        try:
            sticker_bytes = client.download_any(target)
            img = Image.open(io.BytesIO(sticker_bytes)).convert("RGBA")
            img.save(temp_img, "PNG")
            client.send_image(chat_jid, temp_img, caption="*✅ تم تحويل الملصق إلى صورة*")
        except Exception as e:
            client.send_message(chat_jid, f"*⚠️ خطأ أثناء التحويل:* `{e}`")
        finally:
            if os.path.exists(temp_img):
                os.remove(temp_img)
        return

    # 2. تحويل صورة إلى ملصق (.ملصق)
    target_img = None
    if quoted and quoted.HasField("imageMessage"):
        target_img = quoted
    elif message.Message.HasField("imageMessage"):
        target_img = message.Message

    if not target_img:
        client.send_message(chat_jid, f"*⚠️ يرجى الرد على صورة بأمر {config.PREFIX}ملصق*")
        return

    client.send_message(chat_jid, "*⏳ جاري صنع الملصق...*")
    temp_webp = f"sticker_{message.Info.ID}.webp"

    try:
        # تحميل الصورة وتحويلها إلى WebP بأبعاد واتساب القياسية (512x512)
        img_bytes = client.download_any(target_img)
        img = Image.open(io.BytesIO(img_bytes)).convert("RGBA")
        img.thumbnail((512, 512), Image.Resampling.LANCZOS)

        # وضع الصورة في إطار مربع شفاف 512x512 لكي لا تتمطط
        canvas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
        offset = ((512 - img.width) // 2, (512 - img.height) // 2)
        canvas.paste(img, offset)
        canvas.save(temp_webp, "WEBP", quality=80)

        # إرسال الملصق عبر neonize
        client.send_sticker(
            chat_jid,
            temp_webp,
            packname=config.BOT_NAME,
            author="𝐃𝐎𝐔𝐇𝐀 𝐁𝐎𝐓"
        )

    except Exception as e:
        print(f"❌ خطأ في أمر ملصق: {e}", flush=True)
        client.send_message(chat_jid, f"*⚠️ تعذر صنع الملصق:* `{e}`")
    finally:
        if os.path.exists(temp_webp):
            os.remove(temp_webp)
            
