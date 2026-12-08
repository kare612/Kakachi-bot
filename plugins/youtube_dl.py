import os, time, subprocess, requests, config

FASTSAVER_KEY = getattr(config, "FASTSAVER_KEY", "fs_sk_7u8n0c1s7a3s2b7c8s4b5c0f0x4h")
SEARCH_API_KEY = getattr(config, "SERPER_API_KEY", "2f82e5edc279bfef2ab215f6b7e08583e5217ca5")
COMMANDS = ["فيديو", "يوتيوب", "صوت", "اغنية", "أغنية"]

# رفع الحد الأقصى إلى 70 ميجابايت لاستيعاب المقاطع الطويلة
MAX_FILE_SIZE = 70 * 1024 * 1024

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
    # اختيار جودة 360p للفيديو لتكون خفيفة وتستوعب الفيديوهات الطويلة دون ملء التخزين
    payload = {
        "url": yt_url,
        "format": "audio" if is_audio else "360p"
    }
    try:
        r = requests.post(url, headers=get_headers(is_json=True), json=payload, timeout=40)
        if r.status_code == 200 and r.text.strip().startswith("{"):
            data = r.json()
            dl_url = data.get("download_url") or data.get("url")
            if not dl_url and isinstance(data.get("data"), dict):
                dl_url = data["data"].get("download_url") or data["data"].get("url")
            return dl_url
    except Exception as e:
        print(f"Download API err: {e}", flush=True)
    return None

def convert_to_whatsapp_ptt(input_path, output_path):
    # تحويل الصوت إلى OGG Opus ليشتغل كرسالة صوتية في واتساب بدون أي خلل
    try:
        cmd = [
            "ffmpeg", "-y", "-i", input_path,
            "-c:a", "libopus", "-b:a", "48k", "-vbr", "on",
            "-compression_level", "10", output_path
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=45, check=True)
        return os.path.exists(output_path) and os.path.getsize(output_path) > 1000
    except Exception as e:
        print(f"FFmpeg convert err: {e}", flush=True)
        return False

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
    ext = "mp3" if is_audio else "mp4"
    file_path = f"yt_media_{ts}.{ext}"
    ptt_path = f"yt_ptt_{ts}.ogg"

    try:
        with requests.get(dl_url, headers=get_headers(), stream=True, timeout=(15, 90)) as r:
            r.raise_for_status()
            downloaded = 0
            with open(file_path, "wb") as f:
                for chunk in r.iter_content(chunk_size=32768):
                    if chunk:
                        downloaded += len(chunk)
                        if downloaded > MAX_FILE_SIZE:
                            raise ValueError("FILE_TOO_LARGE")
                        f.write(chunk)

        if os.path.exists(file_path) and os.path.getsize(file_path) > 5000:
            if cmd == "صوت":
                # تحويل إلى OGG Opus ليشتغل كفويس بدون مشاكل
                if convert_to_whatsapp_ptt(file_path, ptt_path):
                    client.send_audio(chat_jid, ptt_path, ptt=True)
                else:
                    # إذا لم يتوفر ffmpeg في السيرفر يرسله كملف صوتي عادي حتى لا يفشل
                    client.send_audio(chat_jid, file_path, ptt=False)
            elif is_audio:
                # أمر .اغنية يرسل كملف MP3 عادي بجودة عالية
                client.send_audio(chat_jid, file_path, ptt=False)
            else:
                client.send_video(chat_jid, file_path, caption=f"🎬 *{title[:45]}*")
        else:
            client.send_message(chat_jid, "*❌ الملف المحمل فارغ أو تالف.*")
    except ValueError:
        client.send_message(chat_jid, "*⚠️ المقطع ضخم جداً (أكثر من 70MB)، جرب مقطعاً أقصر.*")
    except Exception as e:
        print(f"File download/send err: {e}", flush=True)
        client.send_message(chat_jid, "*❌ تعذر تنزيل الملف، حاول مرة أخرى.*")
    finally:
        cleanup_temp_files()

def check_answer(client, message, msg_text):
    return False
            
