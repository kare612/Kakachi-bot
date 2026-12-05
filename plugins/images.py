import random
import config

COMMANDS = ["صورة", "صور", "خلفية", "خلفيات"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    if not args:
        client.send_message(chat_jid, f"*❌ اكتب ما تريد البحث عنه بعد الأمر {config.PREFIX}صورة*")
        return

    query = "+".join(args)
    seed = random.randint(1, 9999)
    image_url = f"https://pollinations.ai{query}?seed={seed}&width=1024&height=1024&nologo=true"

    client.send_message(chat_jid, "*⏳ جاري جلب الصورة...*")
    try:
        client.send_image(
            chat_jid,
            image_url,
            caption=f"*🖼️ النتيجة المطلوبة:* *{' '.join(args)}*\n*⚡ {config.BOT_NAME}*"
        )
    except Exception:
        client.send_message(chat_jid, "*⚠️ تعذر إرسال الصورة حالياً.*")
