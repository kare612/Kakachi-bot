import os, re, time, requests, yt_dlp, config
from bs4 import BeautifulSoup

COMMANDS = ["صورة", "صوره", "صور", "بينتريست", "بنترست", "تويتر", "ميديا_فاير", "ميديافاير", "تطبيق"]
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

def search_10_images(query, is_pin=False):
    urls = []
    q_clean = requests.utils.quote(f"{query} pinterest" if is_pin else query)
    
    # 1. البحث في Reddit (مع فصل الرابط لمنع الاختصار)
    try:
        u1 = "https://" + "https://reddit.com" + "/search.json?q=" + q_clean + "&limit=30&include_over_18=off"
        r = requests.get(u1, headers={"User-Agent": "DouhaBot/2.0"}, timeout=15)
        for p in r.json().get("data", {}).get("children", []):
            u = p.get("data", {}).get("url", "")
            if u.endswith((".jpg", ".jpeg", ".png", ".webp")):
                urls.append(u)
    except Exception:
        pass

    # 2. البحث في Wikimedia كدعم إضافي لضمان اكتمال الـ 10 صور
    if len(urls) < 15:
        try:
            u2 = "https://" + "commons.wikimedia.org" + "/w/api.php?action=query&generator=search&gsrsearch=" + requests.utils.quote(query) + "&gsrnamespace=6&gsrlimit=20&prop=imageinfo&iiprop=url&format=json"
            w = requests.get(u2, headers=HEADERS, timeout=15)
            for pg in w.json().get("query", {}).get("pages", {}).values():
                u = pg.get("imageinfo", [{}])[0].get("url")
                if u and u.lower().endswith((".jpg", ".jpeg", ".png")) and u not in urls:
                    urls.append(u)
        except Exception:
            pass
    return urls

def search_apk(app_name):
    try:
        # فصل مسار Aptoide API لمنع اختصاره
        u_apk = "https://" + "https://aptoide.com" + "/api/7/apps/search/query=" + requests.utils.quote(app_name) + "/limit=1"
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
    except Exception:
        return None

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    prefix = getattr(config, "PREFIX", ".")
    msg_obj = message.Message.deviceSentMessage.message if message.Message.HasField("deviceSentMessage") else message.Message
    raw = msg_obj.conversation or (msg_obj.extendedTextMessage.text if msg_obj.HasField("extendedTextMessage") else "")
    cmd = raw.strip()[len(prefix):].split()[0].lower()

    if cmd in ["صورة", "صوره", "صور", "بينتريست", "بنترست"]:
        if not args:
            client.send_message(chat_jid, f"*⚠️ مثال:* `{prefix}{cmd} naruto`")
            return
        q = " ".join(args)
        client.send_message(chat_jid, f"*🖼️ جاري جلب 10 صور لـ ({q})...*")
        urls = search_10_images(q, cmd in ["بينتريست", "بنترست"])
        if not urls:
            client.send_message(chat_jid, "*❌ لم أجد صوراً، جرب كتابة الاسم بالإنجليزية.*")
            return
        sent = 0
        for i, u in enumerate(urls):
            if sent >= 10:
                break
            fn = f"img_{int(time.time())}_{i}.jpg"
            try:
                r = requests.get(u, headers=HEADERS, timeout=15)
                if r.status_code == 200 and len(r.content) > 5000:
                    with open(fn, "wb") as f:
                        f.write(r.content)
                    client.send_image(chat_jid, fn, caption=f"🖼️ *{q} ({sent + 1}/10)*")
                    sent += 1
                    time.sleep(0.4)
            except Exception:
                pass
            finally:
                if os.path.exists(fn):
                    os.remove(fn)
        return

    if cmd == "تطبيق":
        if not args:
            client.send_message(chat_jid, f"*⚠️ مثال:* `{prefix}تطبيق تحويل نجمة`")
            return
        app = search_apk(" ".join(args))
        if not app or not app["link"]:
            client.send_message(chat_jid, "*❌ لم أجد التطبيق.*")
            return
        if app["size"] > 90:
            client.send_message(chat_jid, f"*⚠️ كبير ({app['size']} MB):*\n{app['link']}")
            return
        fn = f"{re.sub(r'[\\/*?:\"<>|]', '', app['title'])}_v{app['ver']}.apk"
        client.send_message(chat_jid, f"*⏳ جاري إرسال ملف ({app['title']})...*")
        try:
            with requests.get(app["link"], headers=HEADERS, stream=True, timeout=90) as r:
                with open(fn, "wb") as f:
                    for c in r.iter_content(16384):
                        f.write(c)
            client.send_document(chat_jid, fn, filename=fn, caption=f"📱 *{app['title']}* ({app['size']} MB)")
        except Exception:
            client.send_message(chat_jid, f"*❌ تعذر الإرسال، الرابط:*\n{app['link']}")
        finally:
            if os.path.exists(fn):
                os.remove(fn)
        return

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
    
