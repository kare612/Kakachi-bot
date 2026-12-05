import os
import sys
import json
import types
import filetype
import importlib.util

# تجاوز نقص مكتبة libmagic في الاستضافة تلقائياً
dummy_magic = types.ModuleType("magic")
def from_buffer(buf, mime=False):
    kind = filetype.guess(buf)
    return (kind.mime if mime else kind.extension) if kind else ("application/octet-stream" if mime else "data")

def from_file(filename, mime=False):
    kind = filetype.guess(filename)
    return (kind.mime if mime else kind.extension) if kind else ("application/octet-stream" if mime else "data")

dummy_magic.from_buffer = from_buffer
dummy_magic.from_file = from_file
sys.modules["magic"] = dummy_magic

# إنشاء ملف config.py تلقائياً إذا لم يكن موجوداً
if not os.path.exists("config.py"):
    with open("config.py", "w", encoding="utf-8") as f:
        f.write('''BOT_NAME = "Douha Bot"
PREFIX = "."
OWNER_NUMBER = "212710330160"
OWNER_NAME = "Douha Developer"
SESSION_NAME = "douha_session.sqlite3"
MENU_IMAGE = "https://ibb.co"
''')

import config
from neonize.client import NewClient
from neonize.events import MessageEv, ConnectedEv, PairStatusEv, GroupInfoEv

client = NewClient(config.SESSION_NAME)
commands = {}

def load_plugins():
    commands.clear()
    plugins_dir = "plugins"
    if not os.path.exists(plugins_dir):
        os.makedirs(plugins_dir)

    for filename in os.listdir(plugins_dir):
        if filename.endswith(".py") and not filename.startswith("__"):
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
        if settings.get("الترحيب", True):
            for user in event.Join:
                welcome_msg = (
                    f"*╔══════════════════════╗*\n"
                    f"*║   👋 أهلاً وسهلاً بك!   ║*\n"
                    f"*╚══════════════════════╝*\n\n"
                    f"*🌟 نورت المجموعة يا @{user.User}*\n"
                    f"*⚡ نتمنى لك وقتاً ممتعاً معنا في {config.BOT_NAME}*"
                )
                client.send_message(event.JID, welcome_msg)

@client.event(MessageEv)
def on_message(client: NewClient, message: MessageEv):
    if message.Info.MessageSource.IsFromMe:
        return

    msg_text = (
        message.Message.conversation or
        message.Message.extendedTextMessage.text or
        message.Message.imageMessage.caption or
        message.Message.videoMessage.caption or ""
    ).strip()

    if message.Info.MessageSource.IsGroup:
        group_id = str(message.Info.MessageSource.Chat.User)
        sender_id = message.Info.MessageSource.Sender.User
        settings = get_group_settings(group_id)

        if not settings.get("البوت", True):
            if not (sender_id == config.OWNER_NUMBER and msg_text.startswith(f"{config.PREFIX}تفعيل")):
                return

        if settings.get("مضاد_الروابط", False) and sender_id != config.OWNER_NUMBER:
            if any(link in msg_text.lower() for link in ["http://", "https://", "https://whatsapp.com"]):
                try:
                    client.revoke_message(message.Info.MessageSource.Chat, message.Info.MessageSource.Sender, message.Info.ID)
                    client.send_message(message.Info.MessageSource.Chat, "*⚠️ ممنوع إرسال الروابط في هذه المجموعة!*")
                except Exception:
                    pass
                return

    if not msg_text.startswith(config.PREFIX):
        return

    args = msg_text[len(config.PREFIX):].split()
    command_name = args[0].lower() if args else ""

    if command_name in commands:
        try:
            commands[command_name](client, message, args[1:])
        except Exception as e:
            print(f"❌ خطأ أثناء تنفيذ {command_name}: {e}", flush=True)

if __name__ == "__main__":
    load_plugins()
    if not os.path.exists(config.SESSION_NAME):
        print("\n==============================================", flush=True)
        print("📱 أدخل رقم الهاتف مع رمز الدولة (مثال: 212715469251):", flush=True)
        print("==============================================", flush=True)

        phone = sys.stdin.readline().strip()
        clean_phone = "".join(filter(str.isdigit, phone))

        if clean_phone:
            print(f"⏳ جاري استخراج كود الربط للرقم {clean_phone}...", flush=True)
            client.PairPhone(clean_phone, show_push_notification=True)
        else:
            print("❌ لم يتم إدخال رقم صحيح! أعد تشغيل السيرفر.", flush=True)
    else:
        print("🔄 جاري الاتصال بالجلسة المحفوظة...", flush=True)
        client.connect()
