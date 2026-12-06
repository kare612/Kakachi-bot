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
    # السماح للبوت بالرد على الأزرار حتى عند الضغط من نفس رقم البوت
    button_texts = ["📜 قائمة الأوامر", "♟️ لعب شطرنج"]
    is_button_click = message.Message.HasField("interactiveResponseMessage")
    is_button_reply = (
        message.Message.HasField("extendedTextMessage") and
        message.Message.extendedTextMessage.text.strip() in button_texts
    )

    if message.Info.MessageSource.IsFromMe and not (is_button_click or is_button_reply):
        return

    chat_jid = message.Info.MessageSource.Chat
    sender_jid = message.Info.MessageSource.Sender
    msg_id = message.Info.ID

    # تجاهل الرسائل القادمة من معرفات (JID) محظورة
    sender_str = f"{sender_jid.User}@{sender_jid.Server}"
    chat_str = f"{chat_jid.User}@{chat_jid.Server}"
    banned_jids = get_banned_jids()
    if sender_str in banned_jids or chat_str in banned_jids:
        return

    # استخراج النص من الرسائل العادية أو عند الضغط على الأزرار التفاعلية
    msg_text = ""
    if message.Message.conversation:
        msg_text = message.Message.conversation
    elif message.Message.HasField("extendedTextMessage"):
        msg_text = message.Message.extendedTextMessage.text
    elif message.Message.HasField("imageMessage"):
        msg_text = message.Message.imageMessage.caption
    elif message.Message.HasField("videoMessage"):
        msg_text = message.Message.videoMessage.caption
    elif is_button_click:
        try:
            native_res = message.Message.interactiveResponseMessage.nativeFlowResponseMessage
            params_str = getattr(native_res, "paramsJson", "") or getattr(native_res, "params_json", "")
            if params_str:
                msg_text = json.loads(params_str).get("id", "")
        except Exception as e:
            print(f"⚠️ خطأ في قراءة الزر: {e}", flush=True)

    msg_text = (msg_text or "").strip()

    # تحويل نص الزر الظاهر إلى أمر برمجي مباشر
    button_map = {
        "📜 قائمة الأوامر": f"{config.PREFIX}menu btn_all_cmds",
        "♟️ لعب شطرنج": f"{config.PREFIX}شطرنج"
    }
    if msg_text in button_map:
        msg_text = button_map[msg_text]

    if not msg_text:
        return

    # فحص إعدادات المجموعة والحماية
    if message.Info.MessageSource.IsGroup:
        group_id = str(chat_jid.User)
        sender_id = sender_jid.User
        settings = get_group_settings(group_id)

        owners_list = set(getattr(config, "OWNERS", []) + [config.OWNER_NUMBER, "212710330160", "212773132676", "92337753616410"])
        is_owner = sender_id in owners_list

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
                bad_patterns = ["http://", "https://", "www.", "https://whatsapp.com", "https://whatsapp.com", "t.me/", "bit.ly/", "tinyurl.com"]
                if any(pattern in msg_text.lower() for pattern in bad_patterns):
                    try:
                        client.revoke_message(chat_jid, sender_jid, msg_id)
                        client.send_message(chat_jid, f"*⚠️ ممنوع إرسال الروابط في هذه المجموعة يا @{sender_id}!*")
                    except Exception:
                        pass
                    return

    # 1. تمرير الرسالة أولاً لأي إضافة تحتوي على check_answer
    for mod in loaded_modules:
        if hasattr(mod, "check_answer"):
            try:
                if mod.check_answer(client, message, msg_text):
                    return
            except Exception as e:
                print(f"⚠️ خطأ في فحص الإجابة: {e}", flush=True)

    # 2. تنفيذ الأوامر التي تبدأ بالبادئة (.)
    if not msg_text.startswith(config.PREFIX):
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
                                          
