import sys
import types
import filetype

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
loaded_modules = []

FAKE_PREFIXES = ("1", "44", "48", "371", "994", "7", "380", "62", "84", "91", "234")

def get_banned_jids():
    if os.path.exists("banned_jids.json"):
        try:
            with open("banned_jids.json", "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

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
    print(f"\n✅ {config.BOT_NAME} متصل وشغال الآن على الاستضافة!", flush=True)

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
                welcome_msg = (
                    f"*╔══════════════════════╗*\n"
                    f"*║ 👋 أهلاً وسهلاً بك! ║*\n"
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

def get_clicked_button_id(msg):
    try:
        if msg.HasField("interactiveResponseMessage"):
            resp = msg.interactiveResponseMessage
            if resp.HasField("nativeFlowResponseMessage"):
                data = json.loads(resp.nativeFlowResponseMessage.paramsJson)
                return data.get("id", "")
        if msg.HasField("templateButtonReplyMessage"):
            return msg.templateButtonReplyMessage.selectedId
        if msg.HasField("buttonsResponseMessage"):
            return msg.buttonsResponseMessage.selectedButtonId
    except Exception:
        pass
    return ""

@client.event(MessageEv)
def on_message(client: NewClient, message: MessageEv):
    raw_proto_str = str(message.Message)
    clicked_id = get_clicked_button_id(message.Message)

    is_btn_cmds = (clicked_id == "btn_all_cmds") or ("قائمة الأوامر" in raw_proto_str) or ("btn_all_cmds" in raw_proto_str)
    is_btn_chess = (clicked_id == "btn_chess") or ("لعب شطرنج" in raw_proto_str) or ("btn_chess" in raw_proto_str)

    if message.Info.MessageSource.IsFromMe and not clicked_id:
        if any(mark in raw_proto_str for mark in ["DOUHA BOT", "نـداء جـمـاعـي", "POWERED BY DOUHA"]):
            return

    chat_jid = message.Info.MessageSource.Chat
    sender_jid = message.Info.MessageSource.Sender
    msg_id = message.Info.ID

    if not message.Info.MessageSource.IsFromMe:
        sender_str = f"{sender_jid.User}@{sender_jid.Server}"
        chat_str = f"{chat_jid.User}@{chat_jid.Server}"
        banned_jids = get_banned_jids()
        if sender_str in banned_jids or chat_str in banned_jids:
            return

    if is_btn_cmds:
        if "menu" in commands:
            try:
                commands["menu"](client, message, ["btn_all_cmds"])
            except Exception as e:
                print(f"❌ خطأ في زر القائمة: {e}", flush=True)
        return

    elif is_btn_chess:
        if "شطرنج" in commands:
            try:
                commands["شطرنج"](client, message, [])
            except Exception as e:
                print(f"❌ خطأ في زر الشطرنج: {e}", flush=True)
        return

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
            if settings.get("منع_جهات", False):
                if message.Message.HasField("contactMessage") or message.Message.HasField("contactsArrayMessage"):
                    try:
                        client.revoke_message(chat_jid, sender_jid, msg_id)
                        client.send_message(chat_jid, f"*⚠️ ممنوع إرسال جهات الاتصال في المجموعة يا @{sender_id}!*")
                    except Exception:
                        pass
                    return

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
                bad_patterns = ["http://", "https://", "www.", "whatsapp.com", "wa.me/", "t.me/", "bit.ly/", "tinyurl.com"]
                if any(pattern in msg_text.lower() for pattern in bad_patterns):
                    try:
                        client.revoke_message(chat_jid, sender_jid, msg_id)
                        client.send_message(chat_jid, f"*⚠️ ممنوع إرسال الروابط في المجموعة يا @{sender_id}!*")
                    except Exception:
                        pass
                    return

    prefix = getattr(config, "PREFIX", ".")
    if msg_text.startswith(prefix):
        parts = msg_text[len(prefix):].strip().split()
        if not parts:
            return
        cmd_name = parts[0].lower()
        args = parts[1:]

        if cmd_name in commands:
            try:
                commands[cmd_name](client, message, args)
            except Exception as e:
                print(f"❌ خطأ في تنفيذ الأمر {cmd_name}: {e}", flush=True)

load_plugins()
PHONE_NUMBER = "212710330160"

if not client.is_logged_in:
    print(f"⏳ جاري طلب كود الربط للرقم {PHONE_NUMBER}...", flush=True)
    client.PairPhone(PHONE_NUMBER, show_push_notification=True)
else:
    client.connect()
    
