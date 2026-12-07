import sys, types, filetype, os, re, json, importlib.util

dummy_magic = types.ModuleType("magic")
dummy_magic.from_buffer = lambda buf, mime=False: (filetype.guess(buf).mime if mime else filetype.guess(buf).extension) if filetype.guess(buf) else ("application/octet-stream" if mime else "data")
dummy_magic.from_file = lambda fn, mime=False: (filetype.guess(fn).mime if mime else filetype.guess(fn).extension) if filetype.guess(fn) else ("application/octet-stream" if mime else "data")
sys.modules["magic"] = dummy_magic

from neonize.client import NewClient
from neonize.events import MessageEv, ConnectedEv, PairStatusEv, GroupInfoEv
from neonize.utils.enum import ParticipantChange
import config

client = NewClient(config.SESSION_NAME)
commands = {}
loaded_modules = []
FAKE_PREFIXES = ("1", "44", "48", "371", "994", "7", "380", "62", "84", "91", "234")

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

def get_group_settings(group_id):
    if os.path.exists("group_settings.json"):
        try:
            with open("group_settings.json", "r", encoding="utf-8") as f:
                return json.load(f).get(str(group_id), {})
        except Exception:
            return {}
    return {}

@client.event(ConnectedEv)
def on_connected(_: NewClient, __: ConnectedEv):
    print(f"\n✅ {config.BOT_NAME} متصل وشغال الآن!", flush=True)

@client.event(PairStatusEv)
def on_pair_status(_: NewClient, message: PairStatusEv):
    print(f"🔗 تم ربط الرقم {message.ID.User} بنجاح!", flush=True)

@client.event(GroupInfoEv)
def on_group_update(client: NewClient, event: GroupInfoEv):
    if event.Join:
        group_id = str(event.JID.User)
        settings = get_group_settings(group_id)
        if settings.get("منع_وهمي", False):
            for user in event.Join:
                if user.Server == "s.whatsapp.net" and user.User.startswith(FAKE_PREFIXES):
                    try:
                        client.update_group_participants(event.JID, [user], ParticipantChange.REMOVE)
                        client.send_message(event.JID, f"*🛡️ تم طرد الرقم الوهمي (+{user.User}) تلقائياً!*")
                    except Exception:
                        pass
            return
        if settings.get("الترحيب", True):
            for user in event.Join:
                welcome_msg = f"*👋 أهلاً وسهلاً بك يا @{user.User} في المجموعة!*\n*⚡ {config.BOT_NAME}*"
                try:
                    client.send_image(event.JID, config.MENU_IMAGE, caption=welcome_msg)
                except Exception:
                    client.send_message(event.JID, welcome_msg)

def get_clicked_button_id(msg):
    try:
        if msg.HasField("interactiveResponseMessage"):
            resp = msg.interactiveResponseMessage
            if resp.HasField("nativeFlowResponseMessage"):
                params_str = getattr(resp.nativeFlowResponseMessage, "paramsJson", "") or getattr(resp.nativeFlowResponseMessage, "params_json", "")
                if params_str:
                    return json.loads(params_str).get("id", "")
        if msg.HasField("listResponseMessage"):
            return msg.listResponseMessage.singleSelectReply.selectedRowId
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

        if message.Info.MessageSource.IsFromMe and not clicked_id:
            if any(mark in raw_proto_str for mark in ["DOUHA BOT", "𝐃𝐎𝐔𝐇𝐀 𝐁𝐎𝐓", "نـداء جـمـاعـي", "POWERED BY DOUHA", "لوحة تحكم الشطرنج"]):
                return

        if clicked_id:
            if clicked_id == "btn_all_cmds":
                if "menu" in commands:
                    commands["menu"](client, message, ["btn_all_cmds"])
                return
            elif clicked_id == "btn_chess":
                if "شطرنج" in commands:
                    commands["شطرنج"](client, message, [])
                return
            elif clicked_id.startswith(config.PREFIX):
                args = clicked_id[len(config.PREFIX):].split()
                cmd_name = args[0].lower() if args else ""
                if cmd_name in commands:
                    commands[cmd_name](client, message, args[1:])
                return

        if "قائمة الأوامر" in raw_proto_str or "btn_all_cmds" in raw_proto_str:
            if "menu" in commands:
                commands["menu"](client, message, ["btn_all_cmds"])
            return

        chat_jid = message.Info.MessageSource.Chat
        sender_jid = message.Info.MessageSource.Sender
        msg_id = message.Info.ID

        if message.Info.MessageSource.IsGroup:
            group_id = str(chat_jid.User)
            sender_id = sender_jid.User
            settings = get_group_settings(group_id)
            owners_list = set(getattr(config, "OWNERS", []) + [config.OWNER_NUMBER, "212710330160", "212773132676", "92337753616410"])
            is_owner = (sender_id in owners_list) or message.Info.MessageSource.IsFromMe

            if not is_owner and settings.get("منع_جهات", False):
                if msg_obj.HasField("contactMessage") or msg_obj.HasField("contactsArrayMessage"):
                    try:
                        client.revoke_message(chat_jid, sender_jid, msg_id)
                        client.send_message(chat_jid, f"*⚠️ ممنوع إرسال جهات الاتصال في المجموعة يا @{sender_id}!*")
                    except Exception:
                        pass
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

        if message.Info.MessageSource.IsGroup:
            group_id = str(chat_jid.User)
            sender_id = sender_jid.User
            settings = get_group_settings(group_id)
            owners_list = set(getattr(config, "OWNERS", []) + [config.OWNER_NUMBER, "212710330160", "212773132676", "92337753616410"])
            is_owner = (sender_id in owners_list) or message.Info.MessageSource.IsFromMe

            if not settings.get("البوت", True):
                if not (is_owner and msg_text.startswith(f"{config.PREFIX}تفعيل")):
                    return

            if not is_owner:
                if settings.get("منع_وهمي", False):
                    found_numbers = re.findall(r'(?:\+|00)(\d{7,15})', msg_text.replace(" ", ""))
                    if any(num.startswith(FAKE_PREFIXES) for num in found_numbers):
                        try:
                            client.revoke_message(chat_jid, sender_jid, msg_id)
                            client.send_message(chat_jid, f"*⚠️ ممنوع إرسال أرقام وهمية أو أجنبية يا @{sender_id}!*")
                        except Exception:
                            pass
                        return

                if settings.get("مضاد_الروابط", False):
                    bad_patterns = ["http://", "https://", "www.", "https://whatsapp.com", "wa.me/", "t.me/", "bit.ly/", "tinyurl.com"]
                    if any(pattern in msg_text.lower() for pattern in bad_patterns):
                        try:
                            client.revoke_message(chat_jid, sender_jid, msg_id)
                            client.send_message(chat_jid, f"*⚠️ ممنوع إرسال الروابط في هذه المجموعة يا @{sender_id}!*")
                        except Exception:
                            pass
                        return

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
