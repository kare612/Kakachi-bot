import os
import re
import time
import requests
import yt_dlp
import config

COMMANDS = [
    "فيديو", "صوت", "اغنية", "يوتيوب",
    "تيك_توك", "انستغرام", "فيسبوك", "تويتر"
]

API_BASE = "https://api.vexeldev.bond/code/8a0c02d32fb2d348"
HEADERS = {
    "accept": "application/json",
    "user-agent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Mobile Safari/537.36",
    "referer": "https://y2meta-uk.com"
}
MAX_SIZE = 50 * 1024 * 1024  # 50 ميجابايت حد أقصى للواتساب

def is_youtube_link(text):
    return bool(re.search(r'(youtu\.be|youtube\.com)', text, re.IGNORECASE))

def download_from_vexel(query, is_audio, out_path):
    # 1. إذا لم يكن رابطاً، نبحث عن الفيديو أولاً عبر API
    video_url = query
    if not is_youtube_link(query):
        search_res = requests.get(
            f"{API_BASE}/api/youtube/search",
            params={"q": query, "limit": 1},
            headers=HEADERS,
            timeout=30
        ).json()
        if not search_res.get("success") or not search_res.get("results"):
            return None, "لم يتم العثور على نتائج في يوتيوب."
        video_url = search_res["results"][0]["url"]

    # 2. طلب رابط التحميل المباشر (720p للفيديو أو mp3-128 للصوت)
    quality = "mp3-128" if is_audio else "720"
    dl_res = requests.get(
        f"{API_BASE}/api/download/yt",
        params={"url": video_url, "quality": quality},
        headers=HEADERS,
        timeout=60
    ).json()

    # إذا لم تتوفر جودة 720p، نجرب 360p كبديل تلقائي
    if (not dl_res.get("success") or not dl_res.get("download", {}).get("url")) and not is_audio:
        dl_res = requests.get(
            f"{API_BASE}/api/download/yt",
            params={"url": video_url, "quality": "360"},
            headers=HEADERS,
            timeout=60
        ).json()

    if not dl_res.get("success") or not dl_res.get("download", {}).get("url"):
        return None, dl_res.get("error", "تعذر استخراج رابط التحميل من السيرفر.")

    download_url = dl_res["download"]["url"]
    title = dl_res.get("video", {}).get("title", "تم التحميل بنجاح")

    # 3. تنزيل الملف وحفظه مؤقتاً
    with requests.get(download_url, headers=HEADERS, stream=True, timeout=120) as r:
        r.raise_for_status()
        size = int(r.headers.get("content-length", 0))
        if size > MAX_SIZE:
            return None, f"حجم الملف ({size / 1048576:.1f}MB) يتجاوز الحد المسموح للواتساب."
        
        downloaded_bytes = 0
        with open(out_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                if chunk:
                    downloaded_bytes += len(chunk)
                    if downloaded_bytes > MAX_SIZE:
                        return None, "حجم الملف يتجاوز 50 ميجابايت."
                    f.write(chunk)

    return title, None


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

    query = " ".join(args).strip()
    client.send_message(chat_jid, "*⏳ جاري المعالجة والتحميل، يرجى الانتظار...*")

    is_audio = cmd in ["صوت", "اغنية"]
    timestamp = int(time.time())
    downloaded_file = None

    # تحديد ما إذا كان الطلب يخص يوتيوب (أمر يوتيوب أو رابط يوتيوب)
    use_vexel = (cmd in ["يوتيوب", "فيديو", "صوت", "اغنية"] and not query.startswith("http")) or is_youtube_link(query)

    try:
        if use_vexel:
            ext = "mp3" if is_audio else "mp4"
            downloaded_file = f"temp_{timestamp}.{ext}"
            title, error_msg = download_from_vexel(query, is_audio, downloaded_file)

            if error_msg:
                client.send_message(chat_jid, f"*❌ {error_msg}*")
                return

            if os.path.exists(downloaded_file) and os.path.getsize(downloaded_file) > 0:
                if is_audio:
                    client.send_audio(chat_jid, downloaded_file)
                else:
                    client.send_video(chat_jid, downloaded_file, caption=f"*✅ {title}*\n*⚡ {config.BOT_NAME}*")
            else:
                client.send_message(chat_jid, "*❌ فشل حفظ الملف المحمل.*")

        else:
            # باقي المنصات (تيك توك، انستغرام، فيسبوك، تويتر) عبر yt-dlp
            out_template = f"temp_{timestamp}.%(ext)s"
            ydl_opts = {
                "outtmpl": out_template,
                "quiet": True,
                "no_warnings": True,
                "max_filesize": MAX_SIZE,
                "format": "bestaudio/best" if is_audio else "best[ext=mp4]/best",
                "http_headers": {
                    "User-Agent": HEADERS["user-agent"]
                }
            }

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
                client.send_message(chat_jid, "*❌ تعذر تحميل الملف أو حجمه كبير جداً.*")

    except Exception as e:
        print(f"⚠️ خطأ في التحميل ({cmd}): {e}", flush=True)
        client.send_message(chat_jid, "*❌ فشل التحميل! تأكد من أن الرابط عام وصحيح أو جرب مرة أخرى.*")
    finally:
        if downloaded_file and os.path.exists(downloaded_file):
            try:
                os.remove(downloaded_file)
            except Exception:
                pass
                                    
