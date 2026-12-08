import os, time, requests, config

SEARCH_API_KEY = getattr(config, "SERPER_API_KEY", "2f82e5edc279bfef2ab215f6b7e08583e5217ca5")
COMMANDS = ["فيديو", "يوتيوب", "صوت", "اغنية", "أغنية"]

def search_youtube_serper(query):
    # تم تصحيح الرابط الكامل هنا
    url = "https://serper.dev"
    headers = {"X-API-KEY": SEARCH_API_KEY, "Content-Type": "application/json"}
    payload = {"q": f"{query} youtube.com", "num": 5}
    try:
        r = requests.post(url, headers=headers, json=payload, timeout=15)
        videos = r.json().get("videos", [])
        for v in videos:
            link = v.get("link", "")
            if "youtube.com" in link or "youtu.be/" in link:
                return link, v.get("title", query)
    except Exception as e:
        print(f"Search err: {e}", flush=True)
    return None, None

def get_direct_download_url(yt_url, is_audio):
    # روابط API الصحيحة لخوادم Cobalt العامة
    instances = [
        "https://cobalt.tools",
        "https://kwiatekmiki.com",
        "https://timelessnesses.me"
    ]
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0"
    }
    payload = {
        "url": yt_url,
        "downloadMode": "audio" if is_audio else "auto",
        "videoQuality": "720",
        "audioFormat": "mp3"
    }
    for api_url in instances:
        try:
            r = requests.post(api_url, headers=headers, json=payload, timeout=20)
            if r.status_code == 200:
                data = r.json()
                if data.get("url"):
                    return data["url"]
        except Exception as e:
            print(f"API err ({api_url}): {e}", flush=True)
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
    
    client.send_message(chat_jid, f"*⚡ جاري جلب وإرسال {label} لـ ({query})...*")

    if query.startswith("http"):
        yt_url, title = query, "مقطع يوتيوب"
    else:
        yt_url, title = search_youtube_serper(query)

    if not yt_url:
        client.send_message(chat_jid, "*❌ لم أجد مقطعاً بهذا الاسم.*")
        return

    dl_url = get_direct_download_url(yt_url, is_audio)
    if not dl_url:
        client.send_message(chat_jid, "*❌ تعذر التحميل حالياً من الخوادم الوسيطة، حاول لاحقاً.*")
        return

    ext = "mp3" if is_audio else "mp4"
    file_path = f"yt_media_{int(time.time())}.{ext}"

    try:
        with requests.get(dl_url, stream=True, timeout=60) as r:
            r.raise_for_status()
            with open(file_path, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)

        if os.path.exists(file_path) and os.path.getsize(file_path) > 5000:
            if is_audio:
                client.send_audio(chat_jid, file_path, ptt=(cmd == "صوت"))
            else:
                client.send_video(chat_jid, file_path, caption=f"🎬 *{title[:40]}*")
        else:
            client.send_message(chat_jid, "*❌ الملف المحمل فارغ أو تالف.*")
    except Exception as e:
        print(f"Download err: {e}", flush=True)
        client.send_message(chat_jid, "*❌ حدث خطأ أثناء تنزيل الملف وإرساله.*")
    finally:
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass

def check_answer(client, message, msg_text):
    return False
    
