import os, re, time, yt_dlp, config

COMMANDS = ["فيديو", "يوتيوب", "صوت", "اغنية", "أغنية"]

def get_ydl_opts(is_audio=False, out_name="media"):
    opts = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "outtmpl": f"{out_name}.%(ext)s",
        # تجاوز حظر يوتيوب على الاستضافات السحابية عبر محاكاة تطبيقات الهواتف
        "extractor_args": {
            "youtube": {
                "player_client": ["android", "ios", "web"]
            }
        }
    }
    if is_audio:
        opts["format"] = "bestaudio[ext=m4a]/bestaudio/best"
    else:
        opts["format"] = "best[ext=mp4][height<=720]/best[ext=mp4]/best"
    return opts

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    prefix = getattr(config, "PREFIX", ".")
    
    msg_obj = message.Message.deviceSentMessage.message if message.Message.HasField("deviceSentMessage") else message.Message
    raw = msg_obj.conversation or (msg_obj.extendedTextMessage.text if msg_obj.HasField("extendedTextMessage") else "")
    cmd = raw.strip()[len(prefix):].split()[0].lower()

    if not args:
        client.send_message(chat_jid, f"*⚠️ اكتب اسم أو رابط المقطع بعد الأمر، مثال:*\n`{prefix}{cmd} سورة الكهف`")
        return

    query = " ".join(args)
    is_url = query.startswith("http")
    search_target = query if is_url else f"ytsearch1:{query}"
    
    is_audio = cmd in ["صوت", "اغنية", "أغنية"]
    media_type_ar = "الصوت 🎵" if is_audio else "الفيديو 🎬"
    
    client.send_message(chat_jid, f"*⏳ جاري البحث وتحميل {media_type_ar} من يوتيوب...*")
    
    base_name = f"yt_{int(time.time())}"
    opts = get_ydl_opts(is_audio=is_audio, out_name=base_name)
    downloaded_file = None

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(search_target, download=True)
            if "entries" in info:
                if not info["entries"]:
                    client.send_message(chat_jid, "*❌ لم أجد نتائج في يوتيوب بهذا الاسم.*")
                    return
                info = info["entries"][0]
            
            downloaded_file = ydl.prepare_filename(info)
            title = info.get("title", query)[:45]
            duration = info.get("duration", 0)
            
            if duration and duration > 1800:
                client.send_message(chat_jid, "*⚠️ المقطع طويل جداً (أكثر من 30 دقيقة)، يرجى اختيار مقطع أقصر.*")
                return

        if downloaded_file and os.path.exists(downloaded_file):
            if is_audio:
                # إرسال كملف صوتي / أغنية
                client.send_audio(chat_jid, downloaded_file, ptt=(cmd == "صوت"))
            else:
                # إرسال كفيديو
                client.send_video(chat_jid, downloaded_file, caption=f"🎬 *{title}*")
        else:
            client.send_message(chat_jid, "*❌ تعذر العثور على الملف بعد التحميل.*")

    except Exception as e:
        print(f"⚠️ خطأ في يوتيوب ({cmd}): {e}", flush=True)
        client.send_message(chat_jid, "*❌ فشل التحميل من يوتيوب، قد يكون المقطع محمياً أو طويلاً جداً.*")
    finally:
        # تنظيف الملفات المؤقتة لحماية مساحة الاستضافة
        for f in os.listdir("."):
            if f.startswith(base_name):
                try:
                    os.remove(f)
                except Exception:
                    pass

def check_answer(client, message, msg_text):
    return False
  
