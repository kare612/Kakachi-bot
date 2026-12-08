import json
import os
import re
import time
from neonize.proto.waE2E.WAWebProtobufsE2E_pb2 import (
    DeviceListMetadata,
    FutureProofMessage,
    InteractiveMessage,
    Message,
    MessageContextInfo,
)
import requests
import config

# مفتاح Apify الخاص بك
APIFY_TOKEN = "apify_api_hRjoxTnwR3hvRi4LnHrKq5iuau7n7D1GzNPR"

COMMANDS = ["ايديت", "edit", "ايديت-اختيار"]
SESSIONS = {}


def search_instagram_edits(query):
    # بناء الروابط بشكل آمن تماماً لمنع أي خطأ في الدمج
    domain_apify = "https://apify.com"
    path_apify = "/v2/acts/apify~instagram-scraper/run-sync-get-dataset-items"
    url = f"https://{domain_apify}{path_apify}?token={APIFY_TOKEN}"

    hashtag = query.strip().replace("#", "").replace(" ", "_")
    domain_insta = "https://instagram.com"
    insta_url = f"https://{domain_insta}/explore/tags/{hashtag}/"

    payload = {
        "directUrls": [insta_url],
        "resultsType": "posts",
        "resultsLimit": 10,
    }

    try:
        response = requests.post(url, json=payload, timeout=60)
        response.raise_for_status()
        data = response.json()
        results = []
        for item in data:
            video_url = item.get("videoUrl")
            if video_url:
                caption = item.get("caption", "")
                results.append({
                    "title": caption[:24] if caption else f"إيديت {query}",
                    "url": video_url,
                })
        return results
    except Exception as e:
        print(f"⚠️ خطأ في جلب فيديوهات إنستغرام: {e}", flush=True)
        return []


def send_edit_list(client, chat_jid, query, results, prefix, bot_name):
    sid = str(int(time.time()))
    SESSIONS[sid] = results

    rows = [
        {
            "title": r.get("title", "")[:24],
            "description": "اضغط للتحميل 🎬",
            "id": f"{prefix}ايديت-اختيار {sid} {i}",
        }
        for i, r in enumerate(results)
    ]

    btn = InteractiveMessage.NativeFlowMessage.NativeFlowButton(
        name="single_select",
        buttonParamsJSON=json.dumps({
            "title": "اختر الفيديو 🎬",
            "sections": [{"title": "نتائج الإيديت", "rows": rows}],
        }),
    )

    msg = Message(
        viewOnceMessage=FutureProofMessage(
            message=Message(
                messageContextInfo=MessageContextInfo(
                    deviceListMetadata=DeviceListMetadata(),
                    deviceListMetadataVersion=2,
                ),
                interactiveMessage=InteractiveMessage(
                    body=InteractiveMessage.Body(
                        text=f"*🎬 نتائج الإيديت لـ ({query}):*"
                    ),
                    footer=InteractiveMessage.Footer(text=f"⚡ {bot_name}"),
                    nativeFlowMessage=InteractiveMessage.NativeFlowMessage(
                        buttons=[btn]
                    ),
                ),
            )
        )
    )

    client.send_message(chat_jid, msg)


def download_and_send(client, chat_jid, sid, idx):
    items = SESSIONS.get(sid)
    if not items or idx < 0 or idx >= len(items):
        client.send_message(
            chat_jid, "*⚠️ انتهت صلاحية القائمة، ابحث مرة أخرى.*"
        )
        return

    video_data = items[idx]
    client.send_message(chat_jid, "*⏳ جاري تحميل الفيديو من إنستغرام...*")

    try:
        res = requests.get(video_data["url"], timeout=30)
        res.raise_for_status()
        temp_file = f"temp_edit_{sid}_{idx}.mp4"
        with open(temp_file, "wb") as f:
            f.write(res.content)

        client.send_video(
            chat_jid, temp_file, caption=f"🎬 *{video_data['title']}*"
        )
        if os.path.exists(temp_file):
            os.remove(temp_file)
    except Exception as e:
        print(f"⚠️ خطأ في تحميل الفيديو: {e}", flush=True)
        client.send_message(chat_jid, "*❌ فشل تحميل الفيديو، جرب فيديو آخر.*")


def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    prefix = getattr(config, "PREFIX", ".")
    bot_name = getattr(config, "BOT_NAME", "DOUHA BOT")

    if len(args) >= 2 and args[0].isdigit() and args[1].isdigit():
        download_and_send(client, chat_jid, args[0], int(args[1]))
        return

    if not args:
        client.send_message(
            chat_jid,
            f"*⚠️ اكتب اسم الإيديت بعد الأمر، مثال:*\n`{prefix}ايديت رونالدو`",
        )
        return

    query = " ".join(args)
    client.send_message(
        chat_jid, f"*🔍 جاري البحث عن إيديت ({query}) في إنستغرام...*"
    )

    results = search_instagram_edits(query)
    if not results:
        client.send_message(
            chat_jid, "*❌ لم أجد فيديوهات إيديت بهذا الاسم، جرب كلمة أخرى.*"
        )
        return

    send_edit_list(client, chat_jid, query, results, prefix, bot_name)


def check_answer(client, message, msg_text):
    msg_obj = (
        message.Message.deviceSentMessage.message
        if message.Message.HasField("deviceSentMessage")
        else message.Message
    )
    raw_str = str(msg_obj)

    match = re.search(r"ايديت-اختيار\s+(\d+)\s+(\d+)", raw_str)
    if match:
        chat_jid = message.Info.MessageSource.Chat
        download_and_send(
            client, chat_jid, match.group(1), int(match.group(2))
        )
        return True
    return False
