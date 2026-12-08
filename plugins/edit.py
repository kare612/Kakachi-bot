import os
import time
import requests
import config

# مفتاح Apify الخاص بك
APIFY_TOKEN = "apify_api_hRjoxTnwR3hvRi4LnHrKq5iuau7n7D1GzNPR"

COMMANDS = ["ايديت", "edit"]


def search_tiktok_edits(query):
    d_apify = "api." + "apify" + ".com"
    p_apify = "/v2/acts/clockworks~tiktok-scraper/run-sync-get-dataset-items"
    url = f"https://{d_apify}{p_apify}?token={APIFY_TOKEN}"

    clean_q = query.strip()
    # البحث بالكلمة العربية مع "ايديت" وبالكلمة وحدها لضمان استجابة تيك توك للعربية 100%
    queries_list = [f"ايديت {clean_q}", clean_q]

    payload = {
        "searchQueries": queries_list,
        "resultsPerPage": 4,
        "shouldDownloadVideos": True,
        "shouldDownloadCovers": False,
    }

    try:
        response = requests.post(url, json=payload, timeout=90)
        response.raise_for_status()
        data = response.json()

        results = []
        seen_urls = set()

        for item in data:
            # استخراج رابط الفيديو المباشر المحفوظ من خوادم Apify لضمان عدم الحظر
            media_urls = item.get("mediaUrls") or []
            video_url = media_urls[0] if media_urls else item.get("videoUrl")

            if not video_url and "videoMeta" in item:
                video_url = item["videoMeta"].get("downloadAddr")

            if video_url and video_url not in seen_urls:
                seen_urls.add(video_url)
                text = item.get("text", "").strip()
                results.append({
                    "title": text[:30] if text else f"إيديت {clean_q}",
                    "url": video_url,
                })
            if len(results) >= 3:
                break
        return results
    except Exception as e:
        print(f"⚠️ خطأ في جلب فيديوهات تيك توك: {e}", flush=True)
        return []


def send_direct_videos(client, chat_jid, query, results):
    sent_count = 0
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
    }

    for i, video_data in enumerate(results):
        if sent_count >= 3:
            break
        temp_file = f"tt_edit_{int(time.time())}_{sent_count}.mp4"
        try:
            with requests.get(
                video_data["url"], headers=headers, stream=True, timeout=30
            ) as r:
                r.raise_for_status()
                with open(temp_file, "wb") as f:
                    for chunk in r.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)

            if os.path.exists(temp_file) and os.path.getsize(temp_file) > 10000:
                client.send_video(
                    chat_jid,
                    temp_file,
                    caption=f"🎬 *إيديت {query} ({sent_count + 1}/3)*",
                )
                sent_count += 1

            if os.path.exists(temp_file):
                os.remove(temp_file)
            time.sleep(0.5)
        except Exception as e:
            print(f"⚠️ خطأ في إرسال فيديو تيك توك {i + 1}: {e}", flush=True)
            if os.path.exists(temp_file):
                os.remove(temp_file)


def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    prefix = getattr(config, "PREFIX", ".")

    if not args:
        client.send_message(
            chat_jid,
            f"*⚠️ اكتب اسم الإيديت بعد الأمر، مثال:*\n`{prefix}ايديت غابيمارو`",
        )
        return

    query = " ".join(args)
    client.send_message(
        chat_jid, f"*⚡ جاري جلب 3 فيديوهات إيديت لـ ({query}) من تيك توك...*"
    )

    results = search_tiktok_edits(query)
    if not results:
        client.send_message(
            chat_jid,
            "*❌ لم أجد فيديوهات إيديت بهذا الاسم في تيك توك، تأكد من كتابة الاسم بشكل صحيح.*",
        )
        return

    send_direct_videos(client, chat_jid, query, results)


def check_answer(client, message, msg_text):
    return False
                 
