import os
import time
import yt_dlp
import config

COMMANDS = [
    "فيديو", "صوت", "اغنية", "يوتيوب",
    "تيك_توك", "انستغرام", "فيسبوك", "تويتر"
]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    msg_obj = message.Message
    if msg_obj.HasField("deviceSentMessage"):
        msg_obj = msg_obj.deviceSentMessage.message

    raw_text = msg_obj.conversation or (msg_obj.extendedTextMessage.text if msg_obj.HasField("extendedTextMessage") else "")
    cmd = raw_text.strip()[len(config.PREFIX):].split()[0].lower()

    if not args:
        client.send_message(chat_jid, f"*⚠️ يرجى وضع الرابط أو اسم البحث بعد الأمر {config.PREFIX}{cmd}*")
        return

    query = " ".join(args)
    if not query.startswith("http"):
        query = f"ytsearch1:{query}"

    client.send_message(chat_jid, "*⏳ جاري المعالجة والتحميل، يرجى الانتظار...*")

    is_audio = cmd in ["صوت", "اغنية"]
    timestamp = int(time.time())
    out_template = f"temp_{timestamp}.%(ext)s"

    ydl_opts = {
        "outtmpl": out_template,
        "quiet": True,
        "no_warnings": True,
        "max_filesize": 45 * 1024 * 1024,
        "format": "bestaudio/best" if is_audio else "best[ext=mp4][filesize<45M]/best[ext=mp4]/best"
    }

    downloaded_file = None
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(query, download=True)
            if "entries" in info:
                info = info["entries"][0]
            downloaded_file = ydl.prepare_filename(info)
            title = info.get("title", "تم التحميل بنجاح")

        if downloaded_file and os.path.exists(downloaded_file):
            if is_audio:
                client.send_audio(chat_jid, downloaded_file)
            else:
                client.send_video(chat_jid, downloaded_file, caption=f"*✅ {title}*\n*⚡ {config.BOT_NAME}*")
        else:
            client.send_message(chat_jid, "*❌ تعذر تحميل الملف أو حجمه يتجاوز 45 ميجابايت.*")

    except Exception as e:
        print(f"⚠️ خطأ في التحميل: {e}", flush=True)
        client.send_message(chat_jid, "*❌ فشل التحميل! تأكد من أن الرابط عام وصحيح.*")
    finally:
        if downloaded_file and os.path.exists(downloaded_file):
            try:
                os.remove(downloaded_file)
            except Exception:
                pass
