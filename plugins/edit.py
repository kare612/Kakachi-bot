import os
import time
import requests
import config

COMMANDS = ["ايديت", "edit"]


def search_fast_edits(query):
    domain = "www." + "tikwm" + ".com"
    url = f"https://{domain}/api/feed/search"

    payload = {
        "keywords": f"{query} edit",
        "count": 10,
        "cursor": 0,
        "HD": 1,
    }

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
    }

    try:
        response = requests.post(url, data=payload, headers=headers, timeout=15)
        data = response.json()
        videos = data.get("data", {}).get("videos", [])

        results = []
        for v in videos:
            play_url = v.get("play")
            if play_url:
                if not play_url.startswith("http"):
                    play_url = f"https://{domain}{play_url}"
                title = v.get("title", "").strip()
                results.append({
                    "title": title[:30] if title else f"إيديت {query}",
                    "url": play_url,
                })
        return results
    except Exception as e:
        print(f"⚠️ خطأ في البحث: {e}", flush=True)
        return []


def send_direct_videos(client, chat_jid, query, results):
    sent_count = 0
    for i, video_data in enumerate(results):
        if sent_count >= 3:
            break
        try:
            res = requests.get(video_data["url"], timeout=20)
            if res.status_code == 200 and len(res.content) > 10000:
                temp_file = f"fast_edit_{int(time.time())}_{sent_count}.mp4"
                with open(temp_file, "wb") as f:
                    f.write(res.content)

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
            print(f"⚠️ خطأ في إرسال الفيديو {i + 1}: {e}", flush=True)


def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    prefix = getattr(config, "PREFIX", ".")

    if not args:
        client.send_message(
            chat_jid,
            f"*⚠️ اكتب اسم الإيديت بعد الأمر، مثال:*\n`{prefix}ايديت غبيمارو`",
        )
        return

    query = " ".join(args)
    client.send_message(
        chat_jid, f"*⚡ جاري جلب 3 فيديوهات إيديت لـ ({query})...*"
    )

    results = search_fast_edits(query)
    if not results:
        client.send_message(
            chat_jid, "*❌ لم أجد فيديوهات بهذا الاسم، جرب كلمة أخرى.*"
        )
        return

    send_direct_videos(client, chat_jid, query, results)


def check_answer(client, message, msg_text):
    return False
