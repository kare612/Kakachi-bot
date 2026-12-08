import os, re, time, requests, config

# مفتاح البحث الخاص بك (يعمل بدون أي اشتراك إضافي)
SEARCH_API_KEY = "2f82e5edc279bfef2ab215f6b7e08583e5217ca5"

COMMANDS = ["فيديو", "يوتيوب", "صوت", "اغنية", "أغنية"]
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
}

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
            m = re.search(r"(?:v=|youtu\.be/)([a-zA-Z0-9_-]{11})", link)
            if m:
                return link, m.group(1), v.get("title", query)
    except Exception as e:
        print(f"Search err: {e}", flush=True)
    return None, None, None

def get_free_direct_stream(yt_url, vid_id, is_audio=False):
    # المحاولة 1: خادم Y2Mate API المفتوح
    try:
        d1 = "www" + "." + "y2mate" + "." + "com"
        r1 = requests.post(
            f"https://{d1}/mates/analyzeV2/ajax",
            data={"k_query": yt_url, "k_page": "home", "hl": "en", "q_auto": 1},
            headers=HEADERS,
            timeout=15
        ).json()
        links_dict = r1.get("links", {}).get("mp3" if is_audio else "mp4", {})
        if links_dict:
            first_key = list(links_dict.keys())[0]
            k_val = links_dict[first_key].get("k")
            if k_val:
                r2 = requests.post(
                    f"https://{d1}/mates/convertV2/index",
                    data={"vid": vid_id, "k": k_val},
                    headers=HEADERS,
                    timeout=20
                ).json()
                if r2.get("dlink"):
                    return r2.get("dlink")
    except Exception:
        pass

    # المحاولة 2: خادم Invidious API المفتوح (يجلب رابط الميديا المباشر من جوجل)
    inv_hosts = [
        "inv" + "." + "nadeko" + "." + "net",
        "invidious" + "." + "nerdvpn" + "." + "de",
        "invidious" + "." + "privacyredirect" + "." + "com"
    ]
    for host in inv_hosts:
        try:
            r = requests.get(f"https://{host}/api/v1/videos/{vid_id}", headers=HEADERS, timeout=12)
            if r.status_code == 200:
                data = r.json()
                if is_audio:
                    af = data.get("adaptiveFormats", [])
                    for f in af:
                        if "audio/mp4" in f.get("type", "") and f.get("url"):
                            return f.get("url")
                else:
                    fs = data.get("formatStreams", [])
                    if fs and fs[0].get("url"):
                        return fs[0].get("url")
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
    
    client.send_message(chat_jid, f"*⚡ جاري جلب وإرسال {label} لـ ({query})...*")

    m_url = re.search(r"(?:v=|youtu\.be/)([a-zA-Z0-9_-]{11})", query)
    if m_url:
        yt_url, vid_id, title = query, m_url.group(1), "مقطع يوتيوب"
    else:
        yt_url, vid_id, title = search_youtube_serper(query)

    if not vid_id:
        client.send_message(chat_jid, "*❌ لم أجد مقطعاً بهذا الاسم.*")
        return

    dl_url = get_free_direct_stream(yt_url, vid_id, is_audio=is_audio)
    if not dl_url:
        client.send_message(chat_jid, "*❌ الخادم مشغول حالياً، أعد المحاولة بعد قليل.*")
        return

    ext = "m4a" if is_audio else "mp4"
    temp_file = f"yt_direct_{int(time.time())}.{ext}"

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
            client.send_message(chat_jid, "*❌ تعذر تحميل الملف، جرب اسماً آخر.*")
    except Exception as e:
        print(f"Send err: {e}", flush=True)
        client.send_message(chat_jid, "*❌ حدث خطأ أثناء إرسال الملف.*")
    finally:
        if os.path.exists(temp_file):
            os.remove(temp_file)

def check_answer(client, message, msg_text):
    return False
            
