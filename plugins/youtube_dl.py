import os, time, subprocess, shutil, requests, config

FASTSAVER_KEY = getattr(config, "FASTSAVER_KEY", "fs_sk_7u8n0c1s7a3s2b7c8s4b5c0f0x4h")
SEARCH_API_KEY = getattr(config, "SERPER_API_KEY", "2f82e5edc279bfef2ab215f6b7e08583e5217ca5")
COMMANDS = ["فيديو", "يوتيوب", "صوت", "اغنية", "أغنية"]

def get_ffmpeg_bin():
    if shutil.which("ffmpeg"):
        return "ffmpeg"
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None

def get_headers(is_json=False):
    h = {
        "X-Api-Key": FASTSAVER_KEY,
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "*/*"
    }
    if is_json:
        h["Content-Type"] = "application/json"
    return h

def get_api_base():
    return "https://" + "".join(["api.", "fast", "saver.", "io", "/v1"])

def cleanup_temp_files():
    for f in os.listdir("."):
        if f.startswith(("yt_media_", "yt_ptt_", "yt_tv_", "yt_dl_")) or f.endswith((".mp4", ".mp3", ".m4a", ".ogg", ".webm")):
            try:
                os.remove(f)
            except Exception:
                pass

def search_youtube(query):
    url = f"{get_api_base()}/youtube/search"
    try:
        r = requests.get(url, headers=get_headers(), params={"q": query}, timeout=15)
        if r.status_code == 200 and r.text.strip().startswith("{"):
            data = r.json()
            items = data.get("items") or data.get("results") or data.get("videos") or data.get("data") or []
            if isinstance(items, dict):
                items = items.get("videos") or items.get("items") or []
            if items and isinstance(items, list):
                first = items[0]
                yt_url = first.get("url") or first.get("link")
                vid_id = first.get("id") or first.get("videoId")
                if not yt_url and vid_id:
                    yt_url = f"https://youtube.com{vid_id}"
                if yt_url:
                    return yt_url, first.get("title", query)
    except Exception as e:
        print(f"FS Search err: {e}", flush=True)

    try:
        s_url = "https://" + "".join(["goo", "gle.", "ser", "per.", "dev", "/vid", "eos"])
        s_headers = {"X-API-KEY": SEARCH_API_KEY, "Content-Type": "application/json"}
        yt_dom = "".join(["you", "tube.", "com"])
        r2 = requests.post(s_url, headers=s_headers, json={"q": f"{query} {yt_dom}", "num": 5}, timeout=15)
        for v in r2.json().get("videos", []):
            link = v.get("link", "")
            if yt_dom in link or "youtu.be/" in link:
                return link, v.get("title", query)
    except Exception as e:
        print(f"Serper err: {e}", flush=True)

    return None, None

def get_download_url(yt_url, is_audio):
    url = f"{get_api_base()}/youtube/download"
    payload = {
        "url": yt_url,
        "format": "audio" if is_audio else "360p"
    }
    try:
        r = requests.post(url, headers=get_headers(is_json=True), json=payload, timeout=45)
        if r.status_code == 200 and r.text.strip().startswith("{"):
            data = r.json()
            dl_url = data.get("download_url") or data.get("url")
            if not dl_url and isinstance(data.get("data"), dict):
                dl_url = data["data"].get("download_url") or data["data"].get("url")
            return dl_url
    except Exception as e:
        print(f"Download API err: {e}", flush=True)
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

    cleanup_temp_files()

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

    dl_url = get_download_url(yt_url, is_audio)
    if not dl_url:
        client.send_message(chat_jid, "*❌ تعذر استخراج رابط التحميل من الخادم.*")
        return

    ts = int(time.time())
    ffmpeg_bin = get_ffmpeg_bin()
    raw_path = f"yt_media_{ts}.{'m4a' if is_audio else 'mp4'}"
    final_path = raw_path

    try:
        # تحميل الملف مباشرة بدون قيود على الطول
        with requests.get(dl_url, headers=get_headers(), stream=True, timeout=(15, 240)) as r:
            r.raise_for_status()
            with open(raw_path, "wb") as f:
                for chunk in r.iter_content(chunk_size=65536):
                    if chunk:
                        f.write(chunk)

        size = os.path.getsize(raw_path) if os.path.exists(raw_path) else 0
        print(f"Downloaded size: {size / (1024*1024):.2f} MB", flush=True)

        if size < 2000:
            client.send_message(chat_jid, "*❌ الملف المحمل فارغ.*")
            return

        if is_audio:
            # إذا طلب .صوت وكان الحجم صغيراً (أقل من 6MB) نحوله لفويس OGG سليم
            if cmd == "صوت" and size < 6 * 1024 * 1024 and ffmpeg_bin:
                ptt_path = f"yt_ptt_{ts}.ogg"
                subprocess.run([ffmpeg_bin, "-y", "-i", raw_path, "-c:a", "libopus", "-b:a", "32k", ptt_path],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
                if os.path.exists(ptt_path) and os.path.getsize(ptt_path) > 1000:
                    client.send_audio(chat_jid, ptt_path, ptt=True)
                    return

            # للمقاطع الصوتية الطويلة أو أمر .اغنية: يرسل كملف صوتي عادي حتى لا يرفضه واتساب
            client.send_audio(chat_jid, raw_path, ptt=False)
        else:
            # إذا كان الفيديو كبيراً (أكثر من 25MB) نضغطه قليلاً ليمر في واتساب
            if size > 25 * 1024 * 1024 and ffmpeg_bin:
                comp_path = f"yt_dl_{ts}.mp4"
                subprocess.run([ffmpeg_bin, "-y", "-i", raw_path, "-c:v", "libx264", "-crf", "30", "-preset", "ultrafast", "-c:a", "aac", "-b:a", "64k", comp_path],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
                if os.path.exists(comp_path) and os.path.getsize(comp_path) > 2000:
                    final_path = comp_path

            client.send_video(chat_jid, final_path, caption=f"🎬 *{title[:45]}*")

    except Exception as e:
        print(f"Error in YT: {e}", flush=True)
        client.send_message(chat_jid, f"*❌ تعذر إرسال المقطع (السبب: {str(e)[:40]}).*")
    finally:
        cleanup_temp_files()

def check_answer(client, message, msg_text):
    return False
            
