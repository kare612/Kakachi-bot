import urllib.parse
import requests
import config

COMMANDS = ["ذكاء", "اسأل", "ai", "gpt", "سؤال_ذكي"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    if not args:
        client.send_message(chat_jid, f"*❌ اكتب سؤالك بعد الأمر {config.PREFIX}ذكاء*")
        return

    prompt = " ".join(args)
    client.send_message(chat_jid, "*🤖 جاري التفكير...*")

    try:
        encoded = urllib.parse.quote(prompt)
        url = f"https://pollinations.ai{encoded}"
        res = requests.get(url, timeout=20)
        if res.status_code == 200 and res.text.strip():
            client.send_message(chat_jid, f"*🧠 {config.BOT_NAME} AI:*\n\n{res.text.strip()}")
        else:
            client.send_message(chat_jid, "*⚠️ تعذر الحصول على رد حالياً، حاول مجدداً.*")
    except Exception:
        client.send_message(chat_jid, "*⚠️ حدث خطأ في الاتصال بخادم الذكاء الاصطناعي.*")
