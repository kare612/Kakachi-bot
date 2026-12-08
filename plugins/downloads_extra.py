import os
import re
import time
from bs4 import BeautifulSoup
import requests
import yt_dlp
import config

COMMANDS = [
    "صورة",
    "صور",
    "بينتريست",
    "بنترست",
    "تويتر",
    "ميديا_فاير",
    "ميديافاير",
    "تطبيق",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        " (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
}


def search_images_ddg(query, is_pinterest=False):
    search_q = f"{query} pinterest" if is_pinterest else query
    try:
        # الحصول على رمز البحث من DuckDuckGo
        res = requests.post(
            "https://duckduckgo.com",
            data={"q": search_q},
            headers=HEADERS,
            timeout=15,
        )
        vqd_match = re.search(r'vqd=[\'"]([^\'"]+)[\'"]', res.text)
        if not vqd_match:
            return []

        vqd = vqd_match.group(1)
        params = {
            "l": "wt-wt",
            "o": "json",
            "q": search_q,
            "vqd": vqd,
            "f": ",,,",
            "p": "1",
        }
        img_res = requests.get(
            "https://duckduckgo.com",
            params=params,
            headers=HEADERS,
            timeout=15,
        )
        data = img_res.json()
        return [item["image"] for item in data.get("results", [])[:3]]
    except Exception as e:
        print(f"⚠️ خطأ في جلب الصور: {e}", flush=True)
        return []


def download_twitter(url):
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "format": "best[ext=mp4]/best",
        "outtmpl": f"tw_{int(time.time())}.%(ext)s",
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            return filename, info.get("title", "فيديو تويتر")
    except Exception as e:
        print(f"⚠️ خطأ في تحميل تويتر: {e}", flush=True)
        return None, None


def get_mediafire_info(url):
    try:
        res = requests.get(url, headers=HEADERS, timeout=20)
        soup = BeautifulSoup(res.text, "html.parser")
        dl_btn = soup.find("a", {"id": "downloadButton"})
        if not dl_btn:
            return None, None
        direct_url = dl_btn.get("href")
        filename = (
            direct_url.split("/")[-1]
            if direct_url
            else f"file_{int(time.time())}"
        )
        return direct_url, filename
    except Exception as e:
        print(f"⚠️ خطأ في ميديا فاير: {e}", flush=True)
        return None, None


def search_apk_apkpure(app_name):
    try:
        search_url = (
            f"https://apkpure.com{requests.utils.quote(app_name)}"
        )
        res = requests.get(search_url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(res.text, "html.parser")
        first_app = soup.select_one("a.first-info") or soup.select_one(
            "div.search-dl a"
        )
        if not first_app:
            return None
        title = first_app.get("title") or app_name
        link = "https://apkpure.com" + first_app.get("href")
        return {"title": title, "link": link}
    except Exception as e:
        print(f"⚠️ خطأ في البحث عن التطبيق: {e}", flush=True)
        return None


def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    prefix = getattr(config, "PREFIX", ".")

    msg_obj = (
        message.Message.deviceSentMessage.message
        if message.Message.HasField("deviceSentMessage")
        else message.Message
    )
    raw_text = msg_obj.conversation or (
        msg_obj.extendedTextMessage.text
        if msg_obj.HasField("extendedTextMessage")
        else ""
    )
    cmd = raw_text.strip()[len(prefix) :].split()[0].lower()

    # ==========================================
    # 1. أمر صورة & بينتريست (.صورة / .بينتريست)
    # ==========================================
    if cmd in ["صورة", "صور", "بينتريست", "بنترست"]:
        if not args:
            client.send_message(
                chat_jid,
                f"*⚠️ اكتب اسم الصورة بعد الأمر، مثال:*\n`{prefix}{cmd} خلفيات انمي`",
            )
            return

        query = " ".join(args)
        is_pin = cmd in ["بينتريست", "بنترست"]
        source_name = "بينتريست" if is_pin else "الويب"
        client.send_message(
            chat_jid, f"*🖼️ جاري جلب 3 صور لـ ({query}) من {source_name}...*"
        )

        urls = search_images_ddg(query, is_pinterest=is_pin)
        if not urls:
            client.send_message(
                chat_jid, "*❌ لم أجد صوراً بهذا الاسم، جرب كلمة أخرى.*"
            )
            return

        sent = 0
        for i, img_url in enumerate(urls):
            temp_img = f"img_{int(time.time())}_{i}.jpg"
            try:
                r = requests.get(img_url, headers=HEADERS, timeout=15)
                if r.status_code == 200 and len(r.content) > 5000:
                    with open(temp_img, "wb") as f:
                        f.write(r.content)
                    client.send_image(
                        chat_jid,
                        temp_img,
                        caption=f"🖼️ *{query} ({sent + 1}/3)*",
                    )
                    sent += 1
            except Exception:
                pass
            finally:
                if os.path.exists(temp_img):
                    os.remove(temp_img)
        return

    # ==========================================
    # 2. أمر تويتر (.تويتر)
    # ==========================================
    if cmd == "تويتر":
        if not args or not args[0].startswith("http"):
            client.send_message(
                chat_jid,
                f"*⚠️ ضع رابط تغريدة الفيديو بعد الأمر، مثال:*\n`{prefix}تويتر https://x.com...`",
            )
            return

        client.send_message(
            chat_jid, "*⏳ جاري تحميل الفيديو من تويتر (X)...*"
        )
        file_path, title = download_twitter(args[0])
        if file_path and os.path.exists(file_path):
            try:
                client.send_video(
                    chat_jid, file_path, caption=f"🎬 *{title[:40]}*"
                )
            finally:
                if os.path.exists(file_path):
                    os.remove(file_path)
        else:
            client.send_message(
                chat_jid,
                "*❌ فشل تحميل الفيديو، تأكد من أن الحساب عام والرابط صحيح.*",
            )
        return

    # ==========================================
    # 3. أمر ميديا فاير (.ميديا_فاير)
    # ==========================================
    if cmd in ["ميديا_فاير", "ميديافاير"]:
        if not args or "mediafire.com" not in args[0]:
            client.send_message(
                chat_jid,
                f"*⚠️ ضع رابط ميديا فاير بعد الأمر، مثال:*\n`{prefix}ميديا_فاير https://mediafire.com...`",
            )
            return

        client.send_message(
            chat_jid, "*⏳ جاري فحص رابط ميديا فاير وتحميل الملف...*"
        )
        direct_url, filename = get_mediafire_info(args[0])
        if not direct_url:
            client.send_message(
                chat_jid, "*❌ تعذر استخراج الرابط المباشر من ميديا فاير.*"
            )
            return

        try:
            # فحص حجم الملف قبل التحميل لتجنب امتلاء رام السيرفر (الحد الأقصى 80 ميجا)
            head = requests.head(
                direct_url, headers=HEADERS, allow_redirects=True, timeout=15
            )
            size_mb = int(head.headers.get("Content-Length", 0)) / (1024 * 1024)
            if size_mb > 80:
                client.send_message(
                    chat_jid,
                    f"*⚠️ حجم الملف كبير جداً ({size_mb:.1f} MB) لإرساله عبر واتساب.*\n\n🔗 *الرابط المباشر للتحميل:*\n{direct_url}",
                )
                return

            with requests.get(
                direct_url, headers=HEADERS, stream=True, timeout=60
            ) as r:
                r.raise_for_status()
                with open(filename, "wb") as f:
                    for chunk in r.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)

            client.send_document(
                chat_jid,
                filename,
                filename=filename,
                caption=f"📁 *{filename}*",
            )
            if os.path.exists(filename):
                os.remove(filename)
        except Exception as e:
            print(f"⚠️ خطأ في إرسال ملف ميديا فاير: {e}", flush=True)
            client.send_message(
                chat_jid,
                f"*❌ حدث خطأ أثناء الإرسال، يمكنك التحميل مباشرة:*\n{direct_url}",
            )
            if os.path.exists(filename):
                os.remove(filename)
        return

    # ==========================================
    # 4. أمر تطبيق (.تطبيق)
    # ==========================================
    if cmd == "تطبيق":
        if not args:
            client.send_message(
                chat_jid,
                f"*⚠️ اكتب اسم التطبيق بعد الأمر، مثال:*\n`{prefix}تطبيق واتساب`",
            )
            return

        app_name = " ".join(args)
        client.send_message(
            chat_jid, f"*🔍 جاري البحث عن تطبيق ({app_name})...*"
        )
        app_info = search_apk_apkpure(app_name)
        if app_info:
            msg = (
                f"*📱 تم العثور على التطبيق:*\n\n"
                f"📌 *الاسم:* {app_info['title']}\n"
                f"🔗 *رابط التحميل المباشر (APK):*\n{app_info['link']}\n\n"
                f"⚡ *اضغط على الرابط لتثبيت التطبيق مباشرة.*"
            )
            client.send_message(chat_jid, msg)
        else:
            client.send_message(
                chat_jid,
                "*❌ لم أجد تطبيقاً بهذا الاسم، جرب كتابته بالإنجليزية.*",
            )
        return


def check_answer(client, message, msg_text):
    return False

