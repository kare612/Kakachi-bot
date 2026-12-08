import os, re, time, requests, yt_dlp, config

# مفتاح البحث الخاص بك (يُفضل نقله لملف config وتغييره للأمان)
SEARCH_API_KEY = getattr(config, "SERPER_API_KEY", "2f82e5edc279bfef2ab215f6b7e08583e5217ca5")

COMMANDS = ["فيديو", "يوتيوب", "صوت", "اغنية", "أغنية"]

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
        print(f"Search err: {e}", flush=True)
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
    
    client.send_message(chat_jid, f"*⚡ جاري جلب وإرسال {label} من يوتيوب لـ ({query})...*")

    if query.startswith("http"):
        yt_url, title = query, "مقطع يوتيوب"
    else:
        yt_url, title = search_youtube_serper(query)

    if not yt_url:
        client.send_message(chat_jid, "*❌ لم أجد مقطعاً بهذا الاسم في يوتيوب.*")
        return

    base_name = f"yt_dl_{int(time.time())}"
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "outtmpl": f"{base_name}.%(ext)s",
        "format": "bestaudio[ext=m4a]/bestaudio/best" if is_audio else "best[ext=mp4][height<=720]/best[ext=mp4]/best",
        "extractor_args": {
            "youtube": {
                "player_client": ["ios", "web_creator", "android"]
            }
        }
    }

    # تفعيل الكوكيز تلقائياً في حال وجود ملف cookies.txt في مسار البوت
    if os.path.exists("cookies.txt"):
        ydl_opts["cookiefile"] = "cookies.txt"

    downloaded_file = None
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(yt_url, download=True)
            downloaded_file = ydl.prepare_filename(info)
            title = info.get("title", title)

        if downloaded_file and os.path.exists(downloaded_file) and os.path.getsize(downloaded_file) > 5000:
            if is_audio:
                client.send_audio(chat_jid, downloaded_file, ptt=(cmd == "صوت"))
            else:
                client.send_video(chat_jid, downloaded_file, caption=f"🎬 *{title[:40]}*")
        else:
            client.send_message(chat_jid, "*❌ تعذر تحميل الملف من يوتيوب، جرب مقطعاً آخر.*")
    except Exception as e:
        print(f"YT DL err: {e}", flush=True)
        client.send_message(chat_jid, "*❌ يوتيوب حظر التحميل المباشر لهذا المقطع على السيرفر.*")
    finally:
        for f in os.listdir("."):
            if f.startswith(base_name):
                try:
                    os.remove(f)
                except Exception:
                    pass

def check_answer(client, message, msg_text):
    return False
        
