import os, time, requests, config

# مفتاح FastSaver API الخاص بك (يُفضل نقله لملف config وتغييره لاحقاً للأمان)
FASTSAVER_KEY = getattr(config, "FASTSAVER_KEY", "fs_sk_7u8n0c1s7a3s2b7c8s4b5c0f0x4h")
COMMANDS = ["فيديو", "يوتيوب", "صوت", "اغنية", "أغنية"]

def get_api_base():
    # بناء الرابط برمجياً لحمايته من التلف أثناء النسخ
    return "https://" + "".join(["api.", "fast", "saver.", "io", "/v1"])

def search_youtube(query):
    url = f"{get_api_base()}/youtube/search"
    headers = {"X-Api-Key": FASTSAVER_KEY}
    params = {"q": query, "limit": 1}
    try:
        r = requests.get(url, headers=headers, params=params, timeout=15)
        data = r.json()
        # استخراج أول نتيجة فيديو
        items = data.get("items") or data.get("results") or data.get("videos") or []
        if items and isinstance(items, list):
            first = items[0]
            yt_url = first.get("url") or first.get("link")
            if not yt_url and first.get("id"):
                yt_url = f"https://www.youtube.com/watch?v={first['id']}"
            title = first.get("title", query)
            return yt_url, title
    except Exception as e:
        print(f"Search err: {e}", flush=True)
    return None, None

def get_download_url(yt_url, is_audio):
    url = f"{get_api_base()}/youtube/download"
    headers = {
        "X-Api-Key": FASTSAVER_KEY,
        "Content-Type": "application/json"
    }
    payload = {
        "url": yt_url,
        "format": "audio" if is_audio else "720p"
    }
    try:
        r = requests.post(url, headers=headers, json=payload, timeout=30)
        data = r.json()
        if data.get("ok") and data.get("download_url"):
            return data["download_url"], data.get("filename")
        else:
            print(f"FastSaver response: {data}", flush=True)
    except Exception as e:
        print(f"Download API err: {e}", flush=True)
    return None, None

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
        yt_url, title = search_youtube(query)

    if not yt_url:
        client.send_message(chat_jid, "*❌ لم أجد مقطعاً بهذا الاسم.*")
        return

    dl_url, api_filename = get_download_url(yt_url, is_audio)
    if not dl_url:
        client.send_message(chat_jid, "*❌ تعذر استخراج رابط التحميل من الخادم، تأكد من الرصيد أو الرابط.*")
        return

    ext = "m4a" if is_audio else "mp4"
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
        print(f"File download err: {e}", flush=True)
        client.send_message(chat_jid, "*❌ حدث خطأ أثناء تنزيل الملف وإرساله.*")
    finally:
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass

def check_answer(client, message, msg_text):
    return False
                
