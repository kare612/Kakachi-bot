import os, time, subprocess, shutil, requests, config

FASTSAVER_KEY = getattr(config, "FASTSAVER_KEY", "fs_sk_7u8n0c1s7a3s2b7c8s4b5c0f0x4h")
SEARCH_API_KEY = getattr(config, "SERPER_API_KEY", "2f82e5edc279bfef2ab215f6b7e08583e5217ca5")
COMMANDS = ["فيديو", "يوتيوب", "صوت", "اغنية", "أغنية"]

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

def stream_and_compress(dl_url, out_path, mode):
    """
    يقوم بقراءة الرابط مباشرة وضغطه أثناء التنزيل عبر ffmpeg
    حتى لا يمتلئ قرص السيرفر بالمقاطع الضخمة
    """
    if not shutil.which("ffmpeg"):
        return False

    headers_str = f"X-Api-Key: {FASTSAVER_KEY}\r\nUser-Agent: Mozilla/5.0\r\n"
    if mode == "ptt":
        # صوت مضغوط بصيغة واتساب الرسمية OGG Opus (حجم صغير جداً حتى لو ساعة كاملة)
        cmd = [
            "ffmpeg", "-y", "-headers", headers_str, "-i", dl_url,
            "-vn", "-c:a", "libopus", "-b:a", "32k", "-vbr", "on", out_path
        ]
    elif mode == "mp3":
        # ملف صوتي MP3 مضغوط بجودة واضحة وحجم خفيف
        cmd = [
            "ffmpeg", "-y", "-headers", headers_str, "-i", dl_url,
            "-vn", "-c:a", "libmp3lame", "-b:a", "64k", out_path
        ]
    else:
        # فيديو MP4 مضغوط ليمر في واتساب حتى لو كان طويلاً
        cmd = [
            "ffmpeg", "-y", "-headers", headers_str, "-i", dl_url,
            "-c:v", "libx264", "-crf", "28", "-preset", "ultrafast",
            "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", out_path
        ]

    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300, check=True)
        return os.path.exists(out_path) and os.path.getsize(out_path) > 2000
    except Exception as e:
        print(f"FFmpeg stream err: {e}", flush=True)
        return False

def download_direct(dl_url, out_path):
    # خطة بديلة في حال عدم وجود ffmpeg على السيرفر (بدون أي حد للحجم)
    with requests.get(dl_url, headers=get_headers(), stream=True, timeout=(15, 300)) as r:
        r.raise_for_status()
        with open(out_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=65536):
                if chunk:
                    f.write(chunk)
    return os.path.exists(out_path) and os.path.getsize(out_path) > 2000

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
    
    client.send_message(chat_jid, f"*⚡ جاري جلب وإرسال {label} لـ ({query})...*\n*(المقاطع الطويلة قد تستغرق بضع ثوانٍ إضافية)*")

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
    if cmd == "صوت":
        mode, final_path = "ptt", f"yt_ptt_{ts}.ogg"
    elif is_audio:
        mode, final_path = "mp3", f"yt_media_{ts}.mp3"
    else:
        mode, final_path = "mp4", f"yt_media_{ts}.mp4"

    try:
        # 1. المحاولة بالضغط المباشر أثناء التنزيل لاستيعاب أي طول
        success = stream_and_compress(dl_url, final_path, mode)
        
        # 2. إذا لم يتوفر ffmpeg، يحمل الملف مباشرة بدون حد أقصى للحجم
        if not success:
            cleanup_temp_files()
            fallback_ext = "mp3" if is_audio else "mp4"
            final_path = f"yt_media_{ts}.{fallback_ext}"
            success = download_direct(dl_url, final_path)

        if success:
            if cmd == "صوت" and final_path.endswith(".ogg"):
                client.send_audio(chat_jid, final_path, ptt=True)
            elif is_audio:
                client.send_audio(chat_jid, final_path, ptt=False)
            else:
                client.send_video(chat_jid, final_path, caption=f"🎬 *{title[:45]}*")
        else:
            client.send_message(chat_jid, "*❌ تعذر تحميل الملف من الخادم.*")
    except Exception as e:
        print(f"Download/Send err: {e}", flush=True)
        client.send_message(chat_jid, "*❌ حدث خطأ أثناء تحميل أو إرسال المقطع.*")
    finally:
        cleanup_temp_files()

def check_answer(client, message, msg_text):
    return False
                                      
