import os, re, time, requests, yt_dlp, config

COMMANDS = ["فيديو", "صوت", "اغنية", "يوتيوب", "تيك_توك", "تيك", "انستغرام", "انستا", "فيسبوك", "فيس", "تويتر"]
API_BASE = "https://api.vexeldev.bond/code/8a0c02d32fb2d348"
HEADERS = {"accept": "application/json", "user-agent": "Mozilla/5.0...", "referer": "https://y2meta-uk.com"}
MAX_SIZE = 50 * 1024 * 1024

# دالات التحقق والمساعدة
def is_url(text): return bool(re.match(r'^https?://', text.strip(), re.IGNORECASE))
def is_youtube(text): return bool(re.search(r'(youtu\.be|youtube\.com)', text, re.IGNORECASE))
def safe_json(res): 
    try: return res.json()
    except Exception: return None

# التحميل عبر API الخارجي ليوتيوب
def download_vexel_yt(query, is_audio, out_path):
    video_url = query if is_youtube(query) else None
    if not video_url:
        r = requests.get(f"{API_BASE}/api/youtube/search", params={"q": query, "limit": 1}, headers=HEADERS, timeout=25)
        data = safe_json(r)
        if not data or not data.get("success") or not data.get("results"): return None
        video_url = data["results"][0]["url"]

    qualities = ["mp3-128"] if is_audio else ["720", "360"]
    dl_url, title = None, "تم التحميل بنجاح"
    for q in qualities:
        r = requests.get(f"{API_BASE}/api/download/yt", params={"url": video_url, "quality": q}, headers=HEADERS, timeout=45)
        data = safe_json(r)
        if data and data.get("success") and data.get("download", {}).get("url"):
            dl_url = data["download"]["url"]
            title = data.get("video", {}).get("title", title)
            break
    if not dl_url: return None

    with requests.get(dl_url, headers=HEADERS, stream=True, timeout=90) as r:
        if r.status_code != 200: return None
        if int(r.headers.get("content-length", 0)) > MAX_SIZE: return "TOO_BIG"
        downloaded, f = 0, open(out_path, "wb")
        with f:
            for chunk in r.iter_content(8192):
                if chunk:
                    downloaded += len(chunk)
                    if downloaded > MAX_SIZE: return "TOO_BIG"
                    f.write(chunk)
    return title

# التحميل الاحتياطي عبر yt-dlp
def download_ytdlp(target, is_audio, out_template):
    ydl_opts = {
        "outtmpl": out_template, "quiet": True, "no_warnings": True,
        "max_filesize": MAX_SIZE, "format": "bestaudio/best" if is_audio else "best[ext=mp4]/best",
        "http_headers": {"User-Agent": HEADERS["user-agent"]}
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(target, download=True)
        if "entries" in info: info = info["entries"][0]
        return ydl.prepare_filename(info), info.get("title", "تم التحميل بنجاح")

# تنفيذ الأوامر ومعالجة الرسائل
def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    msg_obj = message.Message
    if msg_obj.HasField("deviceSentMessage"): msg_obj = msg_obj.deviceSentMessage.message
    raw_text = msg_obj.conversation or (msg_obj.extendedTextMessage.text if msg_obj.HasField("extendedTextMessage") else "")
    cmd = raw_text.strip()[len(config.PREFIX):].split()[0].lower()

    if not args:
        return client.send_message(chat_jid, f"*⚠️ يرجى وضع الرابط أو اسم البحث بعد الأمر {config.PREFIX}{cmd}*")

    query = " ".join(args).strip()
    is_audio = cmd in ["صوت", "اغنية"]
    yt_cmds = ["يوتيوب", "فيديو", "صوت", "اغنية"]

    if cmd not in yt_cmds and not is_url(query):
        return client.send_message(chat_jid, f"*⚠️ هذا الأمر يتطلب رابطاً مباشراً!*\nمثال: `{config.PREFIX}{cmd} https://...`")

    client.send_message(chat_jid, "*⏳ جاري المعالجة والتحميل، يرجى الانتظار...*")
    ts, downloaded_file = int(time.time()), None

    try:
        if cmd in yt_cmds or is_youtube(query):
            ext = "mp3" if is_audio else "mp4"
            temp_path = f"temp_{ts}.{ext}"
            res = None
            try: res = download_vexel_yt(query, is_audio, temp_path)
            except Exception: pass

            if res == "TOO_BIG": return client.send_message(chat_jid, "*❌ حجم الملف يتجاوز 50 ميجابايت.*")
            elif res and os.path.exists(temp_path) and os.path.getsize(temp_path) > 0:
                downloaded_file, title = temp_path, res
            else:
                downloaded_file, title = download_ytdlp(query if is_url(query) else f"ytsearch1:{query}", is_audio, f"temp_{ts}.%(ext)s")
        else:
            downloaded_file, title = download_ytdlp(query, is_audio, f"temp_{ts}.%(ext)s")

        if downloaded_file and os.path.exists(downloaded_file):
            if is_audio: client.send_audio(chat_jid, downloaded_file)
            else: client.send_video(chat_jid, downloaded_file, caption=f"*✅ {title}*\n*⚡ {config.BOT_NAME}*")
        else:
            client.send_message(chat_jid, "*❌ تعذر تحميل الملف أو حجمه يتجاوز الحد المسموح.*")
    except Exception as e:
        client.send_message(chat_jid, "*❌ فشل التحميل! تأكد من أن الرابط عام وصحيح.*")
    finally:
        if downloaded_file and os.path.exists(downloaded_file):
            try: os.remove(downloaded_file)
            except Exception: pass
        
