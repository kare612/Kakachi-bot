import io
import os
from PIL import Image
import config

COMMANDS = ["ملصق", "sticker", "s", "لصورة", "toimg"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    bot_name = getattr(config, "BOT_NAME", "𝐃𝐎𝐔𝐇𝐀 𝐁𝐎𝐓")
    prefix = getattr(config, "PREFIX", ".")

    raw_text = ""
    if message.Message.conversation:
        raw_text = message.Message.conversation
    elif message.Message.HasField("extendedTextMessage"):
        raw_text = message.Message.extendedTextMessage.text

    raw_text = raw_text.strip().lower()

    quoted = None
    if message.Message.HasField("extendedTextMessage"):
        ctx = message.Message.extendedTextMessage.contextInfo
        if ctx.HasField("quotedMessage"):
            quoted = ctx.quotedMessage

    # تحويل ملصق إلى صورة (.لصورة)
    if "لصورة" in raw_text or "toimg" in raw_text:
        target = quoted if (quoted and quoted.HasField("stickerMessage")) else (message.Message if message.Message.HasField("stickerMessage") else None)
        if not target:
            client.send_message(chat_jid, f"*⚠️ يرجى الرد على ملصق بأمر {prefix}لصورة*")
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

    # تحويل صورة إلى ملصق (.ملصق)
    target_img = None
    if quoted and quoted.HasField("imageMessage"):
        target_img = quoted
    elif message.Message.HasField("imageMessage"):
        target_img = message.Message

    if not target_img:
        client.send_message(chat_jid, f"*⚠️ يرجى الرد على صورة بأمر {prefix}ملصق*")
        return

    client.send_message(chat_jid, "*⏳ جاري صنع الملصق...*")
    temp_webp = f"sticker_{message.Info.ID}.webp"

    try:
        img_bytes = client.download_any(target_img)
        img = Image.open(io.BytesIO(img_bytes)).convert("RGBA")
        img.thumbnail((512, 512), Image.Resampling.LANCZOS)

        canvas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
        offset = ((512 - img.width) // 2, (512 - img.height) // 2)
        canvas.paste(img, offset)
        canvas.save(temp_webp, "WEBP", quality=80)

        client.send_sticker(
            chat_jid,
            temp_webp,
            packname=bot_name,
            author=bot_name
        )

    except Exception as e:
        print(f"❌ خطأ في أمر ملصق: {e}", flush=True)
        client.send_message(chat_jid, f"*⚠️ تعذر صنع الملصق:* `{e}`")
    finally:
        if os.path.exists(temp_webp):
            os.remove(temp_webp)
    
