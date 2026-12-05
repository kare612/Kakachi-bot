import os
import time
import subprocess
import config

COMMANDS = ["دائري", "فيديو_دائري", "ptv", "round"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    quoted = message.Message.extendedTextMessage.contextInfo.quotedMessage

    has_video = message.Message.HasField("videoMessage") or (quoted and quoted.HasField("videoMessage"))

    if not has_video:
        client.send_message(chat_jid, f"*❌ يرجى إرسال فيديو مع كتابة {config.PREFIX}دائري أو الرد على فيديو بالأمر.*")
        return

    client.send_message(chat_jid, "*⏳ جاري تحويل الفيديو إلى دائري، يرجى الانتظار...*")
    ts = int(time.time())
    raw_vid = f"raw_{ts}.mp4"
    round_vid = f"round_{ts}.mp4"

    try:
        target_msg = quoted if (quoted and quoted.HasField("videoMessage")) else message.Message
        video_bytes = client.download_any(target_msg)

        with open(raw_vid, "wb") as f:
            f.write(video_bytes)

        # قص الفيديو لمربع 512x512 وتحديد المدة بحد أقصى 59 ثانية ليعمل كفيديو دائري في واتساب
        ffmpeg_cmd = [
            "ffmpeg", "-y", "-i", raw_vid,
            "-t", "59",
            "-vf", "crop='min(iw,ih)':'min(iw,ih)',scale=512:512",
            "-c:v", "libx264", "-preset", "fast", "-crf", "26",
            "-c:a", "aac", "-b:a", "128k",
            round_vid
        ]
        subprocess.run(ffmpeg_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

        # إرسال الفيديو كـ Video Note (دائري)
        client.send_video(
            chat_jid,
            round_vid,
            view_once=False,
            is_gif=False,
            ptv=True
        )

    except Exception as e:
        print(f"خطأ في تحويل الفيديو الدائري: {e}")
        client.send_message(chat_jid, "*⚠️ تعذر تحويل الفيديو. تأكد من أن أداة ffmpeg مثبتة في الاستضافة وأن الفيديو ليس طويلاً جداً.*")
    finally:
        if os.path.exists(raw_vid): os.remove(raw_vid)
        if os.path.exists(round_vid): os.remove(round_vid)
