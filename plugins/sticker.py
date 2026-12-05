import os
import time
from PIL import Image
import config

COMMANDS = ["ملصق", "sticker", "s", "لصورة", "toimg"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    raw_text = (message.Message.conversation or message.Message.extendedTextMessage.text or "").strip()
    cmd = raw_text[len(config.PREFIX):].split()[0].lower()

    # استخراج الرسالة المقتبسة (Reply) أو الرسالة الحالية
    quoted = message.Message.extendedTextMessage.contextInfo.quotedMessage

    # 1. تحويل صورة إلى ملصق (.ملصق)
    if cmd in ["ملصق", "sticker", "s"]:
        has_image = message.Message.HasField("imageMessage") or (quoted and quoted.HasField("imageMessage"))
        has_video = message.Message.HasField("videoMessage") or (quoted and quoted.HasField("videoMessage"))

        if not (has_image or has_video):
            client.send_message(chat_jid, f"*❌ يرجى إرسال صورة مع كتابة {config.PREFIX}ملصق أو الرد على صورة بالأمر.*")
            return

        client.send_message(chat_jid, "*⏳ جاري صنع الملصق...*")
        ts = int(time.time())
        temp_media = f"media_{ts}"
        webp_path = f"sticker_{ts}.webp"

        try:
            # تحميل الصورة أو الفيديو من الرسالة
            target_msg = quoted if (quoted and (quoted.HasField("imageMessage") or quoted.HasField("videoMessage"))) else message.Message
            media_bytes = client.download_any(target_msg)

            if has_image:
                img_file = f"{temp_media}.jpg"
                with open(img_file, "wb") as f:
                    f.write(media_bytes)

                # تحويل الصورة لمقاس ملصقات واتساب القياسي 512x512 بصيغة WebP
                im = Image.open(img_file).convert("RGBA")
                im.thumbnail((512, 512), Image.Resampling.LANCZOS)
                im.save(webp_path, "WEBP")

                client.send_sticker(
                    chat_jid,
                    webp_path,
                    packname=config.BOT_NAME,
                    author=config.OWNER_NAME
                )
                if os.path.exists(img_file): os.remove(img_file)

            elif has_video:
                vid_file = f"{temp_media}.mp4"
                with open(vid_file, "wb") as f:
                    f.write(media_bytes)

                # إرسال الفيديو كملصق متحرك مباشرة عبر neonize
                client.send_sticker(
                    chat_jid,
                    vid_file,
                    packname=config.BOT_NAME,
                    author=config.OWNER_NAME
                )
                if os.path.exists(vid_file): os.remove(vid_file)

        except Exception as e:
            print(f"خطأ في صنع الملصق: {e}")
            client.send_message(chat_jid, "*⚠️ تعذر تحويل الملف إلى ملصق، تأكد أن حجمه صغير.*")
        finally:
            if os.path.exists(webp_path): os.remove(webp_path)
        return

    # 2. تحويل ملصق إلى صورة عادية (.لصورة)
    if cmd in ["لصورة", "toimg"]:
        if not (quoted and quoted.HasField("stickerMessage")):
            client.send_message(chat_jid, f"*❌ يرجى الرد على ملصق بكتابة {config.PREFIX}لصورة*")
            return

        ts = int(time.time())
        webp_in = f"in_{ts}.webp"
        png_out = f"out_{ts}.png"

        try:
            sticker_bytes = client.download_any(quoted)
            with open(webp_in, "wb") as f:
                f.write(sticker_bytes)

            im = Image.open(webp_in).convert("RGBA")
            im.save(png_out, "PNG")

            client.send_image(
                chat_jid,
                png_out,
                caption=f"*✅ تم تحويل الملصق إلى صورة بواسطة {config.BOT_NAME}*"
            )
        except Exception:
            client.send_message(chat_jid, "*⚠️ تعذر تحويل هذا الملصق (قد يكون ملصقاً متحركاً).*")
        finally:
            if os.path.exists(webp_in): os.remove(webp_in)
            if os.path.exists(png_out): os.remove(png_out)
      
