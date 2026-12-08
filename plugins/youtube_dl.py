import os, re, time, requests, config

SEARCH_API_KEY = "2f82e5edc279bfef2ab215f6b7e08583e5217ca5"

COMMANDS = ["فيديو", "يوتيوب", "صوت", "اغنية", "أغنية"]
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

def search_audio_audius(query):
    # محرك Audius API الرسمي والمفتوح لجلب الصوتيات والأغاني بصيغة MP3 مباشرة
    hosts = [
        "discoveryprovider" + "." + "audius" + "." + "co",
        "audius-discovery-1" + "." + "altego" + "." + "net",
        "discovery-us-01" + "." + "audius" + "." + "openplayer" + "." + "org"
    ]
    for host in hosts:
        try:
            u = f"https://{host}/v1/tracks/search?query={requests.utils.quote(query)}&app_name=DouhaBot"
            r = requests.get(u, headers=HEADERS, timeout=12)
            data = r.json().get("data", [])
            if data:
                track = data[0]
                track_id = track.get("id")
                title = track.get("title", query)
                stream_url = f"https://{host}/v1/tracks/{track_id}/stream?app_name=DouhaBot"
                return stream_url, title
        except Exception:
            continue
    return None, None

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
    except Exception:
        pass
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

    # 1. قسم الصوت والأغاني (.صوت / .اغنية) -> سريع ومباشر 100%
    if is_audio:
        client.send_message(chat_jid, f"*🎵 جاري جلب الصوت لـ ({query})...*")
        stream_url, title = search_audio_audius(query)
        if not stream_url:
            yt_url, yt_title = search_youtube_serper(query)
            if yt_url:
                client.send_message(chat_jid, f"*ℹ️ لم أجد نسخة صوتية منفصلة، هذا رابط المقطع على يوتيوب:*\n📌 *{yt_title}*\n🔗 {yt_url}")
            else:
                client.send_message(chat_jid, "*❌ لم أجد مقطعاً صوتياً بهذا الاسم.*")
            return

        temp_mp3 = f"audio_{int(time.time())}.mp3"
        try:
            with requests.get(stream_url, headers=HEADERS, stream=True, timeout=45) as r:
                r.raise_for_status()
                with open(temp_mp3, "wb") as f:
                    for chunk in r.iter_content(16384):
                        if chunk:
                            f.write(chunk)

            if os.path.exists(temp_mp3) and os.path.getsize(temp_mp3) > 5000:
                client.send_audio(chat_jid, temp_mp3, ptt=(cmd == "صوت"))
            else:
                client.send_message(chat_jid, "*❌ تعذر تحميل الملف الصوتي.*")
        except Exception as e:
            print(f"Audio send err: {e}", flush=True)
            client.send_message(chat_jid, "*❌ حدث خطأ أثناء إرسال الصوت.*")
        finally:
            if os.path.exists(temp_mp3):
                os.remove(temp_mp3)
        return

    # 2. قسم الفيديو (.فيديو / .يوتيوب)
    client.send_message(chat_jid, f"*🎬 جاري البحث عن فيديو ({query}) في يوتيوب...*")
    yt_url, title = search_youtube_serper(query)
    if yt_url:
        client.send_message(chat_jid, f"*🎬 نتيجة البحث من يوتيوب:*\n\n📌 *العنوان:* {title}\n🔗 *الرابط المباشر:*\n{yt_url}")
    else:
        client.send_message(chat_jid, "*❌ لم أجد فيديو بهذا الاسم في يوتيوب.*")

def check_answer(client, message, msg_text):
    return False
    
