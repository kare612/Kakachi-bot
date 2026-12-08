import json
import time
import requests
from neonize.proto.waE2E.WAWebProtobufsE2E_pb2 import (
    DeviceListMetadata,
    FutureProofMessage,
    InteractiveMessage,
    Message,
    MessageContextInfo,
)

# ضع مفتاح Apify الخاص بك هنا (يفضل إنشاء مفتاح جديد للأمان)
APIFY_TOKEN = "apify_api_hRjoxTnwR3hvRi4LnHrKq5iuau7n7D1GzNPR"

SESSIONS = {}


# 1. دالة جلب الفيديوهات من إنستغرام
def search_instagram_edits(query):
    url = f"https://apify.com{APIFY_TOKEN}"
    hashtag = query.strip().replace("#", "").replace(" ", "_")

    payload = {
        "directUrls": [f"https://instagram.com{hashtag}/"],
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
        print(f"Error fetching Instagram edits: {e}")
        return []


# 2. دالة عرض القائمة التفاعلية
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


# 3. دالة جلب الفيديو المختار لإرساله للمستخدم
def get_selected_video(sid, index):
    items = SESSIONS.get(sid)
    if not items or index >= len(items):
        return None
    return items[index]
