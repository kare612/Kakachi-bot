import os, re, time, requests, config

# مفتاح البحث الخاص بك (Serper Google API)
SEARCH_API_KEY = "2f82e5edc279bfef2ab215f6b7e08583e5217ca5"

COMMANDS = ["فيديو", "يوتيوب", "صوت", "اغنية", "أغنية"]
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

def search_youtube_serper(query):
    # البحث في يوتيوب عبر جوجل API لتجنب حظر السيرفر
    dom = "google" + "." + "serper" + "." + "dev"
    url = f"https://{dom}/videos"
    headers = {"X-API-KEY": SEARCH_API_KEY, "Content-Type": "application/json"}
    payload = {"q": f"{query} site:youtube.com", "num": 5}
    try:
        r = requests.post(url, headers=headers, json=payload, timeout=15)
        videos = r.json().get("videos", [])
        for v in videos:
            link = v.get("link", "")
            if "https://youtube.com" in link or "youtu.be/" in link:
                return link, v.get("title", query)
    except Exception as e:
        print(f"YT Search err: {e}", flush=True)
    return None, None

def get_download_link_cobalt(yt_url, is_audio=False):
    # استخدام خوادم التحميل السحابية المفتوحة لتجاوز حظر IP الاستضافة
    instances = [
        "api" + "." + "cobalt" + "." + "tools",
        "cobalt-api" + "." + "kwiatekmiki" + "." + "com"
    ]
    payload = {
        "url": yt_url,
        "downloadMode": "audio" if is_audio else "auto",
        "audioFormat": "mp3",
        "videoQuality": "720"
    }
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "User-Agent": "DouhaBot/1.0"
    }
    for inst in instances:
        try:
            r = requests.post(f"https://{inst}/", json=payload, headers=headers, timeout=25)
            data = r.json()
            dl_url = data.get("url")
            if dl_url:
                return dl_url
        except Exception as e:
            print(f"Cobalt ({inst}) err: {e}", flush=True)
    return None

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    prefix = getattr(config, "PREFIX", ".")
    
    msg_obj = message.Message.deviceSentMessage.message if message.Message.HasField("deviceSentMessage") else message.Message
    raw = msg_obj.conversation or (msg_obj.extendedTextMessage.text if msg_obj.HasField("extendedTextMessage") else "")
    cmd = raw.strip()[len(prefix):].split()[0].lower()

    if not args:
        client.send_message(chat_jid, f"*⚠️ اكتب اسم المقطع بعد الأمر، مثال:*\n`{prefix}{cmd} غابيمارو`")
        return

    query = " ".join(args)
    is_audio = cmd in ["صوت", "اغنية", "أغنية"]
    label = "الصوت 🎵" if is_audio else "الفيديو 🎬"
    
    client.send_message(chat_jid, f"*⚡ جاري البحث وتحميل {label} لـ ({query})...*")

    # 1. جلب رابط يوتيوب الحقيقي
    if query.startswith("http"):
        yt_url, title = query, "مقطع يوتيوب"
    else:
        yt_url, title = search_youtube_serper(query)

    if not yt_url:
        client.send_message(chat_jid, "*❌ لم أجد مقطعاً بهذا الاسم في يوتيوب.*")
        return

    # 2. جلب رابط التحميل المباشر بدون حظر
    dl_url = get_download_link_cobalt(yt_url, is_audio=is_audio)
    if not dl_url:
        client.send_message(chat_jid, f"*❌ تعذر التحميل المباشر من الخادم، هذا رابط المقطع:*\n{yt_url}")
        return

    ext = "mp3" if is_audio else "mp4"
    temp_file = f"yt_media_{int(time.time())}.{ext}"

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
        client.send_message(chat_jid, "*❌ حدث خطأ أثناء إرسال الملف في واتساب.*")
    finally:
        if os.path.exists(temp_file):
            os.remove(temp_file)

def check_answer(client, message, msg_text):
    return False
    
