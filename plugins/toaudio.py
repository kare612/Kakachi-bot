import os
import time
import subprocess
import config

COMMANDS = ["لصوت", "mp3", "بصمة", "استخراج_صوت"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    raw_text = (message.Message.conversation or message.Message.extendedTextMessage.text or "").strip()
    cmd = raw_text[len(config.PREFIX):].split()[0].lower()
    quoted = message.Message.extendedTextMessage.contextInfo.quotedMessage

    has_video = message.Message.HasField("videoMessage") or (quoted and quoted.HasField("videoMessage"))
    if not has_video:
        client.send_message(chat_jid, f"*❌ يرجى الرد على فيديو بكتابة {config.PREFIX}{cmd}*")
        return

    client.send_message(chat_jid, "*⏳ جاري استخراج الصوت من الفيديو...*")
    ts = int(time.time())
    vid_in = f"vid_{ts}.mp4"
    aud_out = f"aud_{ts}.mp3"

    try:
        target_msg = quoted if (quoted and quoted.HasField("videoMessage")) else message.Message
        video_bytes = client.download_any(target_msg)
        with open(vid_in, "wb") as f:
            f.write(video_bytes)

        subprocess.run(
            ["ffmpeg", "-y", "-i", vid_in, "-vn", "-acodec", "libmp3lame", "-q:a", "4", aud_out],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True
        )

        is_ptt = (cmd == "بصمة")
        client.send_audio(chat_jid, aud_out, ptt=is_ptt)
    except Exception:
        client.send_message(chat_jid, "*⚠️ تعذر استخراج الصوت، تأكد من تثبيت ffmpeg.*")
    finally:
        if os.path.exists(vid_in): os.remove(vid_in)
        if os.path.exists(aud_out): os.remove(aud_out)
