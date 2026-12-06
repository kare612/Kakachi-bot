import os
import config

COMMANDS = ["دائري", "round", "ptv"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    
    # استخراج رسالة الفيديو سواء كانت رداً أو رسالة مباشرة
    video_msg = None
    if message.Message.HasField("extendedTextMessage"):
        ctx = message.Message.extendedTextMessage.contextInfo
        if ctx.HasField("quotedMessage") and ctx.quotedMessage.HasField("videoMessage"):
            video_msg = ctx.quotedMessage.videoMessage
    elif message.Message.HasField("videoMessage"):
        video_msg = message.Message.videoMessage

    if not video_msg:
        client.send_message(chat_jid, f"*⚠️ يرجى الرد على فيديو بأمر {config.PREFIX}دائري*")
        return

    client.send_message(chat_jid, "*⏳ جاري إرسال الفيديو كرسالة دائرية...*")
    temp_video = f"round_{message.Info.ID}.mp4"

    try:
        # تحميل محتوى الفيديو مباشرة من videoMessage
        video_bytes = client.download_any(video_msg)
        with open(temp_video, "wb") as f:
            f.write(video_bytes)

        # تجربة إرسال الفيديو الدائري بصيغة neonize الصحيحة (ptv=True)
        try:
            client.send_video(chat_jid, temp_video, ptv=True)
        except TypeError:
            # في حال كانت نسختك تستخدم المعامل القديم is_ptv
            client.send_video(chat_jid, temp_video, is_ptv=True)

    except Exception as e:
        print(f"❌ خطأ في أمر دائري: {e}", flush=True)
        # طباعة سبب الخطأ الحقيقي في الرسالة لنتأكد منه فوراً
        client.send_message(chat_jid, f"*⚠️ حدث خطأ:* `{e}`")
    finally:
        if os.path.exists(temp_video):
            os.remove(temp_video)
            
