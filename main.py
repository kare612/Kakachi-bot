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
import json
import time
import threading
import importlib.util
from neonize.client import NewClient
from neonize.events import MessageEv, ConnectedEv, PairStatusEv, GroupInfoEv
import config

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
                print(f"⚠️ خطأ في تحميل {filename}: {e}")

    print(f"📊 تم تحميل {len(commands)} أمر بنجاح.")

def get_group_settings(group_id):
    if os.path.exists("group_settings.json"):
        with open("group_settings.json", "r", encoding="utf-8") as f:
            return json.load(f).get(str(group_id), {})
    return {}

@client.event(ConnectedEv)
def on_connected(_: NewClient, __: ConnectedEv):
    print(f"\n✅ {config.BOT_NAME} متصل وشغال الآن على الاستضافة!")

@client.event(PairStatusEv)
def on_pair_status(_: NewClient, message: PairStatusEv):
    print(f"🔗 تم ربط الرقم {message.ID.User} بنجاح!")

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

    # 1. استخراج ضغطة الزر التفاعلي (NativeFlow Interactive Button)
    btn_id = ""
    try:
        native_res = message.Message.interactiveResponseMessage.nativeFlowResponseMessage
        if native_res and native_res.paramsJson:
            data = json.loads(native_res.paramsJson)
            btn_id = data.get("id", "")
    except Exception:
        pass

    # استخراج النص العادي في حال لم يكن زر
    msg_text = (
        btn_id or
        message.Message.conversation or
        message.Message.extendedTextMessage.text or
        message.Message.buttonsResponseMessage.selectedButtonId or
        message.Message.imageMessage.caption or ""
    ).strip()

    # فحص إعدادات المجموعة (التشغيل/التعطيل ومضاد الروابط)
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

    # توجيه ضغطات الأزرار مباشرة إلى ملف menu
    if msg_text in ["btn_owner", "btn_menu"]:
        if "menu" in commands:
            commands["menu"](client, message, [msg_text])
        return

    if not msg_text.startswith(config.PREFIX):
        return

    args = msg_text[len(config.PREFIX):].split()
    command_name = args[0].lower() if args else ""

    if command_name in commands:
        try:
            commands[command_name](client, message, args[1:])
        except Exception as e:
            print(f"❌ خطأ في الأمر {command_name}: {e}")

def request_pairing_code():
    # انتظار 3 ثوانٍ حتى يكتمل تهيئة الاتصال بخوادم واتساب
    time.sleep(3)
    bot_phone = "212710330160"
    print(f"\n📱 جاري طلب كود الربط للرقم: {bot_phone} ...")
    try:
        code = client.PairPhone(bot_phone, show_push_notification=True)
        print(f"\n🔑 كود الربط الخاص بك هو: {code}\n")
    except Exception as e:
        print(f"❌ فشل طلب كود الربط: {e}")

if __name__ == "__main__":
    load_plugins()
    if not os.path.exists(config.SESSION_NAME):
        # تشغيل طلب الكود في الخلفية بالتوازي مع بدء الاتصال
        threading.Thread(target=request_pairing_code, daemon=True).start()
    client.connect()
        
