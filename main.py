import sys
import types
import filetype

# تجاوز نقص مكتبة libmagic في الاستضافة تلقائياً
dummy_magic = types.ModuleType("magic")
def from_buffer(buf, mime=False):
    kind = filetype.guess(buf)
    if kind:
        return kind.mime if mime else kind.extension
    return "application/octet-stream" if mime else "data"

def from_file(filename, mime=False):
    kind = filetype.guess(filename)
    if kind:
        return kind.mime if mime else kind.extension
    return "application/octet-stream" if mime else "data"

dummy_magic.from_buffer = from_buffer
dummy_magic.from_file = from_file
sys.modules["magic"] = dummy_magic

import os
import re
import json
import importlib.util
from neonize.client import NewClient
from neonize.events import MessageEv, ConnectedEv, PairStatusEv, GroupInfoEv
from neonize.utils.enum import ParticipantChange
import config

client = NewClient(config.SESSION_NAME)
commands = {}

# بادئات الأرقام الوهمية الشائعة (أمريكا، بريطانيا، بولندا، لاتفيا، أذربيجان، روسيا، إلخ)
FAKE_PREFIXES = ("1", "44", "48", "371", "994", "7", "380", "62", "84", "91", "234")

def load_plugins():
    commands.clear()
    plugins_dir = "plugins"
    if not os.path.exists(plugins_dir):
        os.makedirs(plugins_dir)

    for filename in os.listdir(plugins_dir):
        if filename.endswith(".py") and not filename.startswith("__") and filename != "config.py":
            filepath = os.path.join(plugins_dir, filename)
            try:
                spec = importlib.util.spec_from_file_location(filename[:-3], filepath)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)

                if hasattr(module, "COMMANDS") and hasattr(module, "execute"):
                    for cmd in module.COMMANDS:
                        commands[cmd.lower()] = module.execute
            except Exception as e:
                print(f"⚠️ خطأ في تحميل {filename}: {e}", flush=True)

    print(f"📊 تم تحميل {len(commands)} أمر بنجاح.", flush=True)

def get_group_settings(group_id):
    if os.path.exists("group_settings.json"):
        with open("group_settings.json", "r", encoding="utf-8") as f:
            return json.load(f).get(str(group_id), {})
    return {}

@client.event(ConnectedEv)
def on_connected(_: NewClient, __: ConnectedEv):
    print(f"\n✅ {config.BOT_NAME} متصل وشغال الآن على الاستضافة!", flush=True)

@client.event(PairStatusEv)
def on_pair_status(_: NewClient, message: PairStatusEv):
    print(f"🔗 تم ربط الرقم {message.ID.User} بنجاح!", flush=True)

@client.event(GroupInfoEv)
def on_group_update(client: NewClient, event: GroupInfoEv):
    if event.Join:
        group_id = str(event.JID.User)
        settings = get_group_settings(group_id)

        # 1. طرد الأرقام الوهمية فور دخولها المجموعة إذا كانت الحماية مفعلة
        if settings.get("منع_وهمي", False):
            for user in event.Join:
                if user.Server == "s.whatsapp.net" and user.User.startswith(FAKE_PREFIXES):
                    try:
                        client.update_group_participants(event.JID, [user], ParticipantChange.REMOVE)
                        client.send_message(event.JID, f"*🛡️ تم طرد الرقم الوهمي (+{user.User}) تلقائياً!*")
                    except Exception:
                        pass
                    return

        # 2. الترحيب التلقائي بالأعضاء المسموح بهم
        if settings.get("الترحيب", True):
            for user in event.Join:
                welcome_msg = (
                    f"*╔══════════════════════╗*\n"
                    f"*║   👋 أهلاً وسهلاً بك!   ║*\n"
                    f"*╚══════════════════════╝*\n\n"
                    f"*🌟 نورت المجموعة يا @{user.User}*\n"
                    f"*📜 التزم بالقوانين واستمتع معنا*\n"
                    f"*⚡ {config.BOT_NAME}*"
                )
                try:
                    pp_info = client.get_profile_picture(user)
                    pp_url = pp_info.URL if (pp_info and getattr(pp_info, "URL", "")) else config.MENU_IMAGE
                    client.send_image(event.JID, pp_url, caption=welcome_msg)
                except Exception:
                    try:
                        client.send_image(event.JID, config.MENU_IMAGE, caption=welcome_msg)
                    except Exception:
                        client.send_message(event.JID, welcome_msg)

@client.event(MessageEv)
def on_message(client: NewClient, message: MessageEv):
    if message.Info.MessageSource.IsFromMe:
        return

    chat_jid = message.Info.MessageSource.Chat
    sender_jid = message.Info.MessageSource.Sender
    msg_id = message.Info.ID

    # استخراج النص العادي بأمان
    msg_text = ""
    if message.Message.conversation:
        msg_text = message.Message.conversation
    elif message.Message.HasField("extendedTextMessage"):
        msg_text = message.Message.extendedTextMessage.text
    elif message.Message.HasField("imageMessage"):
        msg_text = message.Message.imageMessage.caption
    elif message.Message.HasField("videoMessage"):
        msg_text = message.Message.videoMessage.caption

    msg_text = (msg_text or "").strip()

    # نظام الحماية الفوري في المجموعات
    if message.Info.MessageSource.IsGroup:
        group_id = str(chat_jid.User)
        sender_id = sender_jid.User
        settings = get_group_settings(group_id)

        owners_list = set(getattr(config, "OWNERS", []) + [config.OWNER_NUMBER, "212710330160", "212773132676", "92337753616410"])
        is_owner = sender_id in owners_list

        if not settings.get("البوت", True):
            if not (is_owner and msg_text.startswith(f"{config.PREFIX}تفعيل")):
                return

        # تطبيق الحماية على غير المطورين
        if not is_owner:
            # أ) منع إرسال جهات الاتصال (جهة اتصال واحدة أو عدة جهات)
            if settings.get("منع_جهات", False):
                if message.Message.HasField("contactMessage") or message.Message.HasField("contactsArrayMessage"):
                    try:
                        client.revoke_message(chat_jid, sender_jid, msg_id)
                        client.send_message(chat_jid, f"*⚠️ ممنوع إرسال جهات الاتصال في المجموعة يا @{sender_id}!*")
                    except Exception:
                        pass
                    return

            # ب) منع كتابة أو إرسال أرقام وهمية في الدردشة
            if settings.get("منع_وهمي", False) and msg_text:
                # البحث عن أرقام تبدأ بـ + أو 00 متبوعة ببادئات دولية وهمية
                found_numbers = re.findall(r'(?:\+|00)(\d{7,15})', msg_text.replace(" ", ""))
                if any(num.startswith(FAKE_PREFIXES) for num in found_numbers):
                    try:
                        client.revoke_message(chat_jid, sender_jid, msg_id)
                        client.send_message(chat_jid, f"*⚠️ ممنوع إرسال أرقام وهمية أو أجنبية يا @{sender_id}!*")
                    except Exception:
                        pass
                    return

            # ج) منع الروابط الضارة وروابط المجموعات والقنوات
            if settings.get("مضاد_الروابط", False) and msg_text:
                bad_patterns = [
                    "http://", "https://", "www.", "https://whatsapp.com",
                    "https://whatsapp.com", "t.me/", "bit.ly/", "https://tinyurl.com"
                ]
                if any(pattern in msg_text.lower() for pattern in bad_patterns):
                    try:
                        client.revoke_message(chat_jid, sender_jid, msg_id)
                        client.send_message(chat_jid, f"*⚠️ ممنوع إرسال الروابط في هذه المجموعة يا @{sender_id}!*")
                    except Exception:
                        pass
                    return

    if not msg_text or not msg_text.startswith(config.PREFIX):
        return

    args = msg_text[len(config.PREFIX):].split()
    command_name = args[0].lower() if args else ""

    if command_name in commands:
        try:
            client.send_reaction(chat_jid, sender_jid, msg_id, "⏳")
        except Exception:
            pass

        try:
            commands[command_name](client, message, args[1:])
            try:
                client.send_reaction(chat_jid, sender_jid, msg_id, "✅")
            except Exception:
                pass
        except Exception as e:
            print(f"❌ خطأ في الأمر {command_name}: {e}", flush=True)
            try:
                client.send_reaction(chat_jid, sender_jid, msg_id, "❌")
            except Exception:
                pass

if __name__ == "__main__":
    load_plugins()
    client.connect()
        
