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

def get_piped_stream(yt_url, is_audio=False):
    vid_match = re.search(r"(?:v=|youtu\.be/)([a-zA-Z0-9_-]{11})", yt_url)
    if not vid_match:
        return None
    vid_id = vid_match.group(1)

    # قائمة خوادم Piped المجانية والمفتوحة
    instances = [
        "pipedapi" + "." + "kavin" + "." + "rocks",
        "pipedapi" + "." + "adminforge" + "." + "de",
        "api" + "." + "piped" + "." + "yt"
    ]

    for inst in instances:
        try:
            r = requests.get(f"https://{inst}/streams/{vid_id}", headers=HEADERS, timeout=15)
            if r.status_code != 200:
                continue
            data = r.json()
            if is_audio:
                streams = data.get("audioStreams", [])
                if streams:
                    return streams[0].get("url")
            else:
                # اختيار فيديو مدمج بالصوت (videoOnly == False)
                streams = [s for s in data.get("videoStreams", []) if not s.get("videoOnly")]
                if streams:
                    return streams[0].get("url")
        except Exception:
            continue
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

    dl_url = get_piped_stream(yt_url, is_audio=is_audio)
    if not dl_url:
        client.send_message(chat_jid, f"*❌ تعذر سحب الملف من الخادم، الرابط المباشر:*\n{yt_url}")
        return

    ext = "m4a" if is_audio else "mp4"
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
            
