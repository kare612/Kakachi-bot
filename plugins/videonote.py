import os
import subprocess
import imageio_ffmpeg
import config

COMMANDS = ["دائري", "round", "ptv"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    
    # التحقق من وجود رد على فيديو
    quoted = None
    if message.Message.HasField("extendedTextMessage"):
        ctx = message.Message.extendedTextMessage.contextInfo
        if ctx.HasField("quotedMessage") and ctx.quotedMessage.HasField("videoMessage"):
            quoted = ctx.quotedMessage

    if not quoted and not message.Message.HasField("videoMessage"):
        client.send_message(chat_jid, f"*⚠️ يرجى الرد على فيديو بأمر {config.PREFIX}دائري*")
        return

    client.send_message(chat_jid, "*⏳ جاري تحويل الفيديو إلى دائري...*")

    input_path = f"in_{message.Info.ID}.mp4"
    output_path = f"out_{message.Info.ID}.mp4"

    try:
        target_msg = quoted if quoted else message.Message
        video_bytes = client.download_any(target_msg)
        with open(input_path, "wb") as f:
            f.write(video_bytes)

        # استخدام مسار مكتبة imageio_ffmpeg التي ثبتّها للتو
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

        cmd = [
            ffmpeg_exe, "-y", "-i", input_path,
            "-vf", "crop='min(iw,ih)':'min(iw,ih)',scale=360:360",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28",
            "-c:a", "aac", "-b:a", "64k",
            "-t", "59", output_path
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

        client.send_video(chat_jid, output_path, is_ptv=True)

    except Exception as e:
        print(f"❌ خطأ في أمر دائري: {e}", flush=True)
        client.send_message(chat_jid, f"*⚠️ فشل التحويل:* `{e}`")
    finally:
        for path in [input_path, output_path]:
            if os.path.exists(path):
                os.remove(path)
                
