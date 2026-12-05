import requests
import config

COMMANDS = ["طقس", "الطقس", "جو", "حرارة"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    city = " ".join(args) if args else "Nador"

    try:
        url = f"https://wttr.in{city}?format=%l:+%c+%t+%h+%w&lang=ar"
        res = requests.get(url, timeout=10)
        if res.status_code == 200 and res.text.strip():
            weather_info = (
                f"*🌤️ حالة الطقس المباشرة:*\n\n"
                f"*{res.text.strip()}*\n\n"
                f"*⚡ {config.BOT_NAME}*"
            )
            client.send_message(chat_jid, weather_info)
        else:
            client.send_message(chat_jid, "*⚠️ تعذر العثور على هذه المدينة.*")
    except Exception:
        client.send_message(chat_jid, "*⚠️ حدث خطأ في الاتصال بخدمة الطقس.*")
      
