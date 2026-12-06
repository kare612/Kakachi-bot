import os
import config
from neonize.proto.waE2E.WAWebProtobufsE2E_pb2 import Message

COMMANDS = ["دائري", "round", "ptv"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    
    target_msg = None
    if message.Message.HasField("extendedTextMessage"):
        ctx = message.Message.extendedTextMessage.contextInfo
        if ctx.HasField("quotedMessage") and ctx.quotedMessage.HasField("videoMessage"):
            target_msg = ctx.quotedMessage
    elif message.Message.HasField("videoMessage"):
        target_msg = message.Message

    if not target_msg:
        client.send_message(chat_jid, f"*⚠️ يرجى الرد على فيديو بأمر {config.PREFIX}دائري*")
        return

    client.send_message(chat_jid, "*⏳ جاري إرسال الفيديو كرسالة دائرية...*")
    temp_video = f"round_{message.Info.ID}.mp4"

    try:
        # 1. تحميل الفيديو
        video_bytes = client.download_any(target_msg)
        with open(temp_video, "wb") as f:
            f.write(video_bytes)

        # 2. رفع الفيديو ثم وضعه داخل ptvMessage ليرسل كفيديو دائري
        built_msg = client.build_video_message(temp_video)
        ptv_msg = Message(ptvMessage=built_msg.videoMessage)
        client.send_message(chat_jid, ptv_msg)

    except Exception as e:
        print(f"❌ خطأ في أمر دائري: {e}", flush=True)
        client.send_message(chat_jid, f"*⚠️ حدث خطأ:* `{e}`")
    finally:
        if os.path.exists(temp_video):
            os.remove(temp_video)
            
