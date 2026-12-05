import os
import json
import importlib.util
from neonize.client import NewClient
from neonize.events import MessageEv, ConnectedEv, PairStatusEv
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
            spec = importlib.util.spec_from_file_location(filename[:-3], filepath)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            if hasattr(module, "COMMANDS") and hasattr(module, "execute"):
                for cmd in module.COMMANDS:
                    commands[cmd.lower()] = module.execute

    print(f"📊 تم تحميل {len(commands)} أمر بنجاح.")

@client.event(ConnectedEv)
def on_connected(_: NewClient, __: ConnectedEv):
    print(f"\n✅ {config.BOT_NAME} متصل وشغال الآن.")

@client.event(PairStatusEv)
def on_pair_status(_: NewClient, message: PairStatusEv):
    print(f"🔗 تم ربط الرقم {message.ID.User} بنجاح!")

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

if __name__ == "__main__":
    load_plugins()
    if not os.path.exists(config.SESSION_NAME):
        phone = input("\n📱 أدخل رقم الهاتف للربط مع رمز الدولة (مثال: 212600000000): ").strip()
        clean_phone = "".join(filter(str.isdigit, phone))
        client.PairPhone(clean_phone, show_push_notification=True)
    else:
        client.connect()
        
