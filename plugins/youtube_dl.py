import os, re, time, requests, config

SEARCH_API_KEY = "2f82e5edc279bfef2ab215f6b7e08583e5217ca5"
APIFY_TOKEN = "apify_api_hRjoxTnwR3hvRi4LnHrKq5iuau7n7D1GzNPR"

COMMANDS = ["فيديو", "يوتيوب", "صوت", "اغنية", "أغنية"]
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

def search_youtube_serper(query):
    dom = "google" + "." + "serper" + "." + "dev"
    url = f"https://{dom}/videos"
    headers = {"X-API-KEY": SEARCH_API_KEY, "Content-Type": "application/json"}
    yt_site = "youtube" + "." + "com"
    payload = {"q": f"{query} {yt_site}", "num": 5}
    try:
        r = requests.post(url, headers=headers, json=payload, timeout=15)
        videos = r.json().get("videos", [])
        for v in videos:
            link = v.get("link", "")
            if yt_site in link or "youtu.be/" in link:
                return link, v.get("title", query)
    except Exception as e:
        print(f"YT Search err: {e}", flush=True)
    return None, None

def get_direct_media_apify(yt_url, is_audio=False):
    # تشغيل أداة تحميل يوتيوب المباشر عبر Apify
    d_apify = "api" + "." + "apify" + "." + "com"
    p_apify = "/v2/acts/curious_coder~youtube-downloader/run-sync-get-dataset-items"
    url = f"https://{d_apify}{p_apify}?token={APIFY_TOKEN}"
    
    payload = {
        "urls": [yt_url],
        "quality": "lowest" if is_audio else "720p",
        "format": "mp3" if is_audio else "mp4"
    }
    try:
        r = requests.post(url, json=payload, timeout=90)
        data = r.json()
        if data and isinstance(data, list):
            item = data[0]
            return item.get("downloadUrl") or item.get("url")
    except Exception as e:
        print(f"Apify YT DL err: {e}", flush=True)
    return None

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    prefix = getattr(config, "PREFIX", ".")
    
    msg_obj = message.Message.deviceSentMessage.message if message.Message.HasField("deviceSentMessage") else message.Message
    raw = msg_obj.conversation or (msg_obj.extendedTextMessage.text if msg_obj.HasField("extendedTextMessage") else "")
    cmd = raw.strip()[len(prefix):].split()[0].lower()

    if not args:
        client.send_message(chat_jid, f"*⚠️ اكتب اسم المقطع بعد الأمر، مثال:*\n`{prefix}{cmd} غبيمارو`")
        return

    query = " ".join(args)
    is_audio = cmd in ["صوت", "اغنية", "أغنية"]
    label = "الصوت 🎵" if is_audio else "الفيديو 🎬"
    
    client.send_message(chat_jid, f"*⚡ جاري البحث وتحميل {label} لـ ({query})...*")

    if query.startswith("http"):
        yt_url, title = query, "مقطع يوتيوب"
    else:
        yt_url, title = search_youtube_serper(query)

    if not yt_url:
        client.send_message(chat_jid, "*❌ لم أجد مقطعاً بهذا الاسم في يوتيوب.*")
        return

    dl_url = get_direct_media_apify(yt_url, is_audio=is_audio)
    if not dl_url:
        client.send_message(chat_jid, f"*❌ تعذر سحب الملف من الخادم، الرابط المباشر:*\n{yt_url}")
        return

    ext = "mp3" if is_audio else "mp4"
    temp_file = f"yt_dl_{int(time.time())}.{ext}"

    try:
        with requests.get(dl_url, headers=HEADERS, stream=True, timeout=60) as r:
            r.raise_for_status()
            with open(temp_file, "wb") as f:
                for chunk in r.iter_content(16384):
                    if chunk:
                        f.write(chunk)

        if os.path.exists(temp_file) and os.path.getsize(temp_file) > 5000:
            if is_audio:
                client.send_audio(chat_jid, temp_file, ptt=(cmd == "صوت"))
            else:
                client.send_video(chat_jid, temp_file, caption=f"🎬 *{title[:40]}*")
        else:
            client.send_message(chat_jid, "*❌ الملف المحمل فارغ، جرب مقطعاً آخر.*")
    except Exception as e:
        print(f"Send err: {e}", flush=True)
        client.send_message(chat_jid, "*❌ حدث خطأ أثناء الإرسال.*")
    finally:
        if os.path.exists(temp_file):
            os.remove(temp_file)

def check_answer(client, message, msg_text):
    return False
        
