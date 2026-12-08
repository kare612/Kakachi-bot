import os, re, time, requests, config
from pytubefix import YouTube

SEARCH_API_KEY = "2f82e5edc279bfef2ab215f6b7e08583e5217ca5"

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
        print(f"YT Search err: {e}", flush=True)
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
    
    client.send_message(chat_jid, f"*⚡ جاري البحث وتحميل {label} لـ ({query})...*")

    if query.startswith("http"):
        yt_url, title = query, "مقطع يوتيوب"
    else:
        yt_url, title = search_youtube_serper(query)

    if not yt_url:
        client.send_message(chat_jid, "*❌ لم أجد مقطعاً بهذا الاسم في يوتيوب.*")
        return

    temp_file = None
    try:
        # استخدام عميل ANDROID_VR أو IOS في pytubefix لتجاوز حظر IP السيرفر السحابي
        yt = YouTube(yt_url, client="ANDROID_VR")
        title = yt.title or title
        
        if yt.length and yt.length > 1800:
            client.send_message(chat_jid, "*⚠️ المقطع طويل جداً (أكثر من 30 دقيقة).*")
            return

        base_name = f"yt_{int(time.time())}"
        if is_audio:
            stream = yt.streams.get_audio_only()
            temp_file = stream.download(output_path=".", filename=f"{base_name}.m4a")
            if temp_file and os.path.exists(temp_file):
                client.send_audio(chat_jid, temp_file, ptt=(cmd == "صوت"))
        else:
            stream = yt.streams.filter(progressive=True, file_extension="mp4").order_by("resolution").desc().first()
            if not stream:
                stream = yt.streams.get_highest_resolution()
            temp_file = stream.download(output_path=".", filename=f"{base_name}.mp4")
            if temp_file and os.path.exists(temp_file):
                client.send_video(chat_jid, temp_file, caption=f"🎬 *{title[:40]}*")

    except Exception as e:
        print(f"Pytubefix err: {e}", flush=True)
        client.send_message(chat_jid, f"*❌ تعذر التحميل المباشر، رابط المقطع:*\n{yt_url}")
    finally:
        if temp_file and os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except Exception:
                pass

def check_answer(client, message, msg_text):
    return False
    
