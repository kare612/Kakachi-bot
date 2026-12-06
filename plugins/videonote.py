import os
import config

COMMANDS = ["دائري", "round", "ptv"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    
    # التحقق من وجود رد على فيديو
    quoted = None
    if message.Message.HasField("extendedTextMessage"):
        ctx = message.Message.extendedTextMessage.contextInfo
        if ctx.HasField("quotedMessage") and ctx.quotedMessage.HasField("videoMessage"):
            quoted = ctx.quotedMessage

    if not quoted and not message.Message.HasField("videoMessage"):
        client.send_message(chat_jid, f"*⚠️ يرجى الرد على فيديو بأمر {config.PREFIX}دائري*")
        return

    client.send_message(chat_jid, "*⏳ جاري إرسال الفيديو كرسالة دائرية...*")
    temp_video = f"round_{message.Info.ID}.mp4"

    try:
        target_msg = quoted if quoted else message.Message
        video_bytes = client.download_any(target_msg)
        with open(temp_video, "wb") as f:
            f.write(video_bytes)

        # إرسال الفيديو مباشرة بصيغة فيديو دائري بدون استهلاك مساحة أو ffmpeg
        client.send_video(chat_jid, temp_video, is_ptv=True)

    except Exception as e:
        print(f"❌ خطأ في أمر دائري: {e}", flush=True)
        client.send_message(chat_jid, "*⚠️ تأكد أن الفيديو قصير (أقل من دقيقة) وحاول مجدداً.*")
    finally:
        if os.path.exists(temp_video):
            os.remove(temp_video)
            
