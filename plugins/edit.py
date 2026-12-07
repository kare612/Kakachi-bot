import json
import time
from neonize.proto.waE2E.WAWebProtobufsE2E_pb2 import (
    Message,
    InteractiveMessage,
    FutureProofMessage,
    MessageContextInfo,
    DeviceListMetadata,
)

SESSIONS = {}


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
