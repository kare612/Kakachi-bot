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

def get_yt_from_apify(yt_url, is_audio=False):
    # استخدام أداة Apify لتحميل الفيديو/الصوت من يوتيوب بدون حظر IP الاستضافة
    d_apify = "api" + "." + "apify" + "." + "com"
    p_apify = "/v2/acts/streamers~youtube-scraper/run-sync-get-dataset-items"
    url = f"https://{d_apify}{p_apify}?token={APIFY_TOKEN}"
    
    payload = {
        "startUrls": [{"url": yt_url}],
        "maxResults": 1,
        "downloadSubtitles": False,
        "hasCC": False,
        "hasLocation": False,
        "hasSubtitles": False,
        "is360": False,
        "is3D": False,
        "is4K": False,
        "isHD": False,
        "isHDR": False,
        "isLive": False,
        "isVR180": False,
        "saveSubsToKVS": False
    }
    try:
        r = requests.post(url, json=payload, timeout=90)
        data = r.json()
        if data and isinstance(data, list):
            item = data[0]
            # جلب رابط التحميل المباشر إن توفر
            return item.get("url") or item.get("downloadUrl")
    except Exception as e:
        print(f"Apify YT err: {e}", flush=True)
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

    # استخدام Y2Mate / SaveFrom API مفتوح وخفيف للتحميل السريع
    try:
        d_api = "api" + "." + "vevioz" + "." + "com"
        vid_id_match = re.search(r"(?:v=|youtu\.be/)([a-zA-Z0-9_-]{11})", yt_url)
        vid_id = vid_id_match.group(1) if vid_id_match else ""
        
        if vid_id:
            fmt = "mp3" if is_audio else "mp4"
            check_url = f"https://{d_api}/api/button/{fmt}/{vid_id}"
            html = requests.get(check_url, headers=HEADERS, timeout=20).text
            links = re.findall(r'href="(https?://[^"]+)"', html)
            dl_url = next((l for l in links if "download" in l or ".mp" in l or "cdn" in l), None)
            
            if dl_url:
                ext = "mp3" if is_audio else "mp4"
                temp_file = f"yt_{int(time.time())}.{ext}"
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
                    os.remove(temp_file)
                    return
    except Exception as e:
        print(f"Vevioz err: {e}", flush=True)

    client.send_message(chat_jid, f"*🎬 تم العثور على المقطع في يوتيوب:*\n📌 *{title}*\n🔗 {yt_url}")

def check_answer(client, message, msg_text):
    return False
    
