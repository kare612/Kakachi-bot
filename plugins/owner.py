import time
import platform
import config
from neonize.proto.waE2E.WAWebProtobufsE2E_pb2 import Message, ContactMessage

COMMANDS = ["مطور", "بنج", "السيرفر", "owner", "ping"]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    raw_text = (
        message.Message.conversation or 
        (message.Message.extendedTextMessage.text if message.Message.HasField("extendedTextMessage") else "")
    ).strip().lower()

    if "بنج" in raw_text or "ping" in raw_text:
        start = time.time()
        client.send_message(chat_jid, "*⚡ جاري قياس سرعة الاستجابة...*")
        end = round((time.time() - start) * 1000)
        client.send_message(chat_jid, f"*🚀 سرعة البوت (Ping):* `{end} ms`")

    elif "السيرفر" in raw_text:
        sys_info = (
            f"*🖥️ معلومات استضافة {config.BOT_NAME}:*\n\n"
            f"*• النظام:* `{platform.system()} {platform.release()}`\n"
            f"*• المعالج:* `{platform.machine()}`\n"
            f"*• لغة البرمجة:* `Python {platform.python_version()}`\n"
            f"*• الحالة:* `متصل ويعمل بكفاءة ✅`"
        )
        client.send_message(chat_jid, sys_info)

    else:
        # رقم البوت نفسه بصيغة دولية
        bot_number = "212710330160"
        dev_name = f"👑 مطور {config.BOT_NAME}"

        # إنشاء بطاقة جهة اتصال (vCard) لكي تظهر كجهة اتصال حقيقية في واتساب
        vcard = (
            "BEGIN:VCARD\n"
            "VERSION:3.0\n"
            f"FN:{dev_name}\n"
            f"ORG:{config.BOT_NAME};\n"
            f"TEL;type=CELL;type=VOICE;waid={bot_number}:+{bot_number}\n"
            "END:VCARD"
        )

        contact_msg = Message(
            contactMessage=ContactMessage(
                displayName=dev_name,
                vcard=vcard
            )
        )
        client.send_message(chat_jid, contact_msg)
