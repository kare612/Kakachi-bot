import sys, types, filetype, os, json, importlib.util

dummy_magic = types.ModuleType("magic")
dummy_magic.from_buffer = lambda buf, mime=False: (filetype.guess(buf).mime if mime else filetype.guess(buf).extension) if filetype.guess(buf) else ("application/octet-stream" if mime else "data")
dummy_magic.from_file = lambda fn, mime=False: (filetype.guess(fn).mime if mime else filetype.guess(fn).extension) if filetype.guess(fn) else ("application/octet-stream" if mime else "data")
sys.modules["magic"] = dummy_magic

from neonize.client import NewClient
from neonize.events import MessageEv, ConnectedEv, PairStatusEv
import config

client = NewClient(config.SESSION_NAME)
commands = {}
loaded_modules = []

def load_plugins():
    commands.clear()
    loaded_modules.clear()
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
                loaded_modules.append(module)
                if hasattr(module, "COMMANDS") and hasattr(module, "execute"):
                    for cmd in module.COMMANDS:
                        commands[cmd.lower()] = module.execute
            except Exception as e:
                print(f"⚠️ خطأ في تحميل {filename}: {e}", flush=True)
    print(f"📊 تم تحميل {len(commands)} أمر بنجاح.", flush=True)

@client.event(ConnectedEv)
def on_connected(_: NewClient, __: ConnectedEv):
    print(f"\n✅ {config.BOT_NAME} متصل وشغال الآن!", flush=True)

@client.event(PairStatusEv)
def on_pair_status(_: NewClient, message: PairStatusEv):
    print(f"🔗 تم ربط الرقم {message.ID.User} بنجاح!", flush=True)

def get_clicked_button_id(msg):
    try:
        if msg.HasField("interactiveResponseMessage"):
            resp = msg.interactiveResponseMessage
            if resp.HasField("nativeFlowResponseMessage"):
                params_str = getattr(resp.nativeFlowResponseMessage, "paramsJson", "") or getattr(resp.nativeFlowResponseMessage, "params_json", "")
                if params_str:
                    return json.loads(params_str).get("id", "")
        if msg.HasField("templateButtonReplyMessage"):
            return getattr(msg.templateButtonReplyMessage, "selectedId", "") or getattr(msg.templateButtonReplyMessage, "selected_id", "")
        if msg.HasField("buttonsResponseMessage"):
            return getattr(msg.buttonsResponseMessage, "selectedButtonId", "") or getattr(msg.buttonsResponseMessage, "selected_button_id", "")
    except Exception:
        pass
    return ""

@client.event(MessageEv)
def on_message(client: NewClient, message: MessageEv):
    try:
        msg_obj = message.Message
        if msg_obj.HasField("deviceSentMessage"):
            msg_obj = msg_obj.deviceSentMessage.message

        raw_proto_str = str(msg_obj)
        clicked_id = get_clicked_button_id(msg_obj)

        is_btn_cmds = (clicked_id == "btn_all_cmds") or ("قائمة الأوامر" in raw_proto_str) or ("btn_all_cmds" in raw_proto_str)
        is_btn_chess = (clicked_id == "btn_chess") or ("لعب شطرنج" in raw_proto_str) or ("btn_chess" in raw_proto_str)

        if message.Info.MessageSource.IsFromMe and not clicked_id:
            if any(mark in raw_proto_str for mark in ["DOUHA BOT", "𝐃𝐎𝐔𝐇𝐀 𝐁𝐎𝐓", "نـداء جـمـاعـي", "POWERED BY DOUHA"]):
                return

        if is_btn_cmds:
            if "menu" in commands:
                commands["menu"](client, message, ["btn_all_cmds"])
            return

        elif is_btn_chess:
            if "شطرنج" in commands:
                commands["شطرنج"](client, message, [])
            return

        msg_text = ""
        if msg_obj.conversation:
            msg_text = msg_obj.conversation
        elif msg_obj.HasField("extendedTextMessage"):
            msg_text = msg_obj.extendedTextMessage.text
        elif msg_obj.HasField("imageMessage"):
            msg_text = msg_obj.imageMessage.caption
        elif msg_obj.HasField("videoMessage"):
            msg_text = msg_obj.videoMessage.caption

        msg_text = (msg_text or "").strip()
        if not msg_text:
            return

        print(f"📩 [{message.Info.MessageSource.Sender.User}]: {msg_text}", flush=True)

        if msg_text.startswith(config.PREFIX):
            args = msg_text[len(config.PREFIX):].split()
            command_name = args[0].lower() if args else ""
            if command_name in commands:
                commands[command_name](client, message, args[1:])
                return

        for mod in loaded_modules:
            if hasattr(mod, "check_answer"):
                if mod.check_answer(client, message, msg_text):
                    return

    except Exception as err:
        print(f"🚨 خطأ في الرسالة: {err}", flush=True)

load_plugins()
client.connect()
        
