import requests
import config

COMMANDS = ["عملة", "صرف", "تحويل_عملة", "دولار", "يورو"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    if len(args) < 3:
        help_msg = (
            f"*💱 طريقة استخدام محول العملات:*\n\n"
            f"*{config.PREFIX}صرف [المبلغ] [من] [إلى]*\n"
            f"*مثال:* `{config.PREFIX}صرف 100 USD MAD`"
        )
        client.send_message(chat_jid, help_msg)
        return

    try:
        amount = float(args[0])
        from_curr = args[1].upper()
        to_curr = args[2].upper()

        res = requests.get(f"https://er-api.com{from_curr}", timeout=10).json()
        if res.get("result") == "success" and to_curr in res["rates"]:
            rate = res["rates"][to_curr]
            converted = round(amount * rate, 2)
            client.send_message(
                chat_jid,
                f"*💰 نتيجة التحويل:*\n\n*{amount} {from_curr} = {converted} {to_curr}*"
            )
        else:
            client.send_message(chat_jid, "*❌ رمز العملة غير صحيح (استخدم مثل: USD, EUR, MAD, SAR).*")
    except Exception:
        client.send_message(chat_jid, "*⚠️ تأكد من إدخال رقم صحيح للتحويل.*")
