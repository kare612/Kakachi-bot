import os, re, time, requests, config

SEARCH_API_KEY = "2f82e5edc279bfef2ab215f6b7e08583e5217ca5"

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

def get_yt_media_api(yt_url, is_audio=False):
    # استخدام API خفيف للتحميل المباشر بدون تثبيت أي مكتبات على السيرفر
    fmt = "mp3" if is_audio else "720"
    dom = "p" + "." + "oceansaver" + "." + "in"
    api_url = f"https://{dom}/ajax/download.php?format={fmt}&url={requests.utils.quote(yt_url)}&api=dfcb6d76f2f6a9894gjkege8a4ab232222"
    try:
        r = requests.get(api_url, headers=HEADERS, timeout=20).json()
        task_id = r.get("id")
        if not task_id:
            return None
        
        prog_url = f"https://{dom}/ajax/progress.php?id={task_id}"
        for _ in range(15):
            time.sleep(2)
            pr = requests.get(prog_url, headers=HEADERS, timeout=15).json()
            if pr.get("success") == 1 and pr.get("download_url"):
                return pr.get("download_url")
    except Exception as e:
        print(f"YT API err: {e}", flush=True)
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

    dl_url = get_yt_media_api(yt_url, is_audio=is_audio)
    if not dl_url:
        client.send_message(chat_jid, f"*❌ تعذر التحميل المباشر، رابط المقطع:*\n{yt_url}")
        return

    ext = "mp3" if is_audio else "mp4"
    temp_file = f"yt_{int(time.time())}.{ext}"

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
            client.send_message(chat_jid, "*❌ الملف المحمل فارغ.*")
    except Exception as e:
        print(f"Send err: {e}", flush=True)
        client.send_message(chat_jid, "*❌ حدث خطأ أثناء الإرسال.*")
    finally:
        if os.path.exists(temp_file):
            os.remove(temp_file)

def check_answer(client, message, msg_text):
    return False
    
