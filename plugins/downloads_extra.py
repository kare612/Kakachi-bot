import os, re, time, requests, yt_dlp, config
from bs4 import BeautifulSoup

# مفتاح البحث الخاص بك (Serper Google API)
SEARCH_API_KEY = "2f82e5edc279bfef2ab215f6b7e08583e5217ca5"

COMMANDS = ["صورة", "صوره", "صور", "بينتريست", "بنترست", "تويتر", "ميديا_فاير", "ميديافاير", "تطبيق"]
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

def search_10_images_api(query, is_pin=False):
    search_q = f"{query} pinterest" if is_pin else query
    dom = "google" + "." + "serper" + "." + "dev"
    url = f"https://{dom}/images"
    headers = {"X-API-KEY": SEARCH_API_KEY, "Content-Type": "application/json"}
    payload = {"q": search_q, "num": 15}
    try:
        r = requests.post(url, headers=headers, json=payload, timeout=15)
        images = r.json().get("images", [])
        return [img.get("imageUrl") for img in images if img.get("imageUrl")]
    except Exception as e:
        print(f"Image API err: {e}", flush=True)
        return []

def search_apk(app_name):
    try:
        dom_apk = "ws75" + "." + "aptoide" + "." + "com"
        u_apk = f"https://{dom_apk}/api/7/apps/search/query={requests.utils.quote(app_name)}/limit=1"
        r = requests.get(u_apk, headers=HEADERS, timeout=15)
        lst = r.json().get("datalist", {}).get("list", [])
        if not lst:
            return None
        app = lst[0]
        return {
            "title": app.get("name", app_name),
            "size": round(app.get("size", 0) / (1024 * 1024), 1),
            "ver": app.get("file", {}).get("vername", "1.0"),
            "link": app.get("file", {}).get("path", "")
        }
    except Exception as e:
        print(f"APK err: {e}", flush=True)
        return None

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    prefix = getattr(config, "PREFIX", ".")
    msg_obj = message.Message.deviceSentMessage.message if message.Message.HasField("deviceSentMessage") else message.Message
    raw = msg_obj.conversation or (msg_obj.extendedTextMessage.text if msg_obj.HasField("extendedTextMessage") else "")
    cmd = raw.strip()[len(prefix):].split()[0].lower()

    # 1. أمر صورة & بينتريست (10 صور حقيقية)
    if cmd in ["صورة", "صوره", "صور", "بينتريست", "بنترست"]:
        if not args:
            client.send_message(chat_jid, f"*⚠️ مثال:* `{prefix}{cmd} ناروتو`")
            return
        q = " ".join(args)
        client.send_message(chat_jid, f"*🖼️ جاري جلب 10 صور لـ ({q})...*")
        urls = search_10_images_api(q, cmd in ["بينتريست", "بنترست"])
        if not urls:
            client.send_message(chat_jid, "*❌ لم أجد صوراً بهذا الاسم.*")
            return
        sent = 0
        for i, u in enumerate(urls):
            if sent >= 10:
                break
            fn = f"img_{int(time.time())}_{i}.jpg"
            try:
                r = requests.get(u, headers=HEADERS, timeout=12)
                if r.status_code == 200 and len(r.content) > 4000:
                    with open(fn, "wb") as f:
                        f.write(r.content)
                    client.send_image(chat_jid, fn, caption=f"🖼️ *{q} ({sent + 1}/10)*")
                    sent += 1
                    time.sleep(0.3)
            except Exception:
                pass
            finally:
                if os.path.exists(fn):
                    os.remove(fn)
        return

    # 2. أمر تطبيق (يرسل كملف APK مباشرة)
    if cmd == "تطبيق":
        if not args:
            client.send_message(chat_jid, f"*⚠️ مثال:* `{prefix}تطبيق واتساب`")
            return
        app = search_apk(" ".join(args))
        if not app or not app["link"]:
            client.send_message(chat_jid, "*❌ لم أجد التطبيق، جرب كتابة اسمه بدقة.*")
            return
        if app["size"] > 90:
            client.send_message(chat_jid, f"*⚠️ حجم التطبيق كبير ({app['size']} MB):*\n{app['link']}")
            return
        fn = f"{re.sub(r'[\\/*?:\"<>|]', '', app['title'])}_v{app['ver']}.apk"
        client.send_message(chat_jid, f"*⏳ جاري تحميل وإرسال ملف ({app['title']})...*")
        try:
            with requests.get(app["link"], headers=HEADERS, stream=True, timeout=90) as r:
                with open(fn, "wb") as f:
                    for c in r.iter_content(16384):
                        f.write(c)
            client.send_document(chat_jid, fn, filename=fn, caption=f"📱 *{app['title']}* ({app['size']} MB)")
        except Exception:
            client.send_message(chat_jid, f"*❌ تعذر الإرسال، الرابط المباشر:*\n{app['link']}")
        finally:
            if os.path.exists(fn):
                os.remove(fn)
        return

    # 3. أمر تويتر
    if cmd == "تويتر":
        if not args or not args[0].startswith("http"):
            client.send_message(chat_jid, "*⚠️ ضع رابط تويتر.*")
            return
        client.send_message(chat_jid, "*⏳ جاري تحميل الفيديو...*")
        try:
            with yt_dlp.YoutubeDL({"quiet": True, "format": "best[ext=mp4]/best", "outtmpl": f"tw_{int(time.time())}.%(ext)s"}) as ydl:
                info = ydl.extract_info(args[0], download=True)
                fn = ydl.prepare_filename(info)
                client.send_video(chat_jid, fn, caption=f"🎬 *{info.get('title', '')[:30]}*")
                if os.path.exists(fn):
                    os.remove(fn)
        except Exception:
            client.send_message(chat_jid, "*❌ فشل التحميل.*")
        return

    # 4. أمر ميديا فاير
    if cmd in ["ميديا_فاير", "ميديافاير"]:
        if not args or "mediafire" not in args[0].lower():
            client.send_message(chat_jid, "*⚠️ ضع رابط ميديا فاير.*")
            return
        client.send_message(chat_jid, "*⏳ جاري تحميل الملف...*")
        try:
            soup = BeautifulSoup(requests.get(args[0], headers=HEADERS, timeout=20).text, "html.parser")
            dl = soup.find("a", {"id": "downloadButton"}).get("href")
            fn = dl.split("/")[-1]
            with requests.get(dl, headers=HEADERS, stream=True, timeout=60) as r:
                with open(fn, "wb") as f:
                    for c in r.iter_content(8192):
                        f.write(c)
            client.send_document(chat_jid, fn, filename=fn, caption=f"📁 *{fn}*")
            if os.path.exists(fn):
                os.remove(fn)
        except Exception:
            client.send_message(chat_jid, "*❌ فشل تحميل الملف.*")

def check_answer(client, message, msg_text):
    return False
                                
