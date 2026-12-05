import requests
import config

COMMANDS = ["اختصار", "قصر", "short", "رابط_قصير"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    if not args:
        client.send_message(chat_jid, f"*❌ ضع الرابط بعد الأمر {config.PREFIX}اختصار*")
        return

    long_url = args[0]
    try:
        res = requests.get(f"https://tinyurl.com{long_url}", timeout=10)
        if res.status_code == 200 and res.text.startswith("http"):
            client.send_message(chat_jid, f"*🔗 الرابط المختصر:*\n\n{res.text.strip()}")
        else:
            client.send_message(chat_jid, "*❌ تأكد من إدخال رابط صحيح يبدأ بـ http أو https.*")
    except Exception:
        client.send_message(chat_jid, "*⚠️ تعذر اختصار الرابط حالياً.*")
