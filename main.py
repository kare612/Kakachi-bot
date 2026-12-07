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
    if not os.path.exists("plugins"): os.makedirs("plugins")
    for fn in os.listdir("plugins"):
        if fn.endswith(".py") and not fn.startswith("__") and fn != "config.py":
            try:
                spec = importlib.util.spec_from_file_location(fn[:-3], os.path.join("plugins", fn))
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                loaded_modules.append(mod)
                if hasattr(mod, "COMMANDS") and hasattr(mod, "execute"):
                    for c in mod.COMMANDS: commands[c.lower()] = mod.execute
            except Exception as e:
                print(f"⚠️ خطأ في تحميل {fn}: {e}", flush=True)
    print(f"📊 تم تحميل {len(commands)} أمر بنجاح.", flush=True)

def get_group_settings(gid):
    if os.path.exists("group_settings.json"):
        try:
            with open("group_settings.json", "r", encoding="utf-8") as f: return json.load(f).get(str(gid), {})
        except Exception: return {}
    return {}

@client.event(ConnectedEv)
def on_connected(_: NewClient, __: ConnectedEv):
    print(f"\n✅ {config.BOT_NAME} متصل وشغال الآن!", flush=True)

@client.event(PairStatusEv)
def on_pair_status(_: NewClient, m: PairStatusEv):
    print(f"🔗 تم ربط الرقم {m.ID.User} بنجاح!", flush=True)

@client.event(GroupInfoEv)
def on_group_update(client: NewClient, event: GroupInfoEv):
    if event.Join:
        settings = get_group_settings(str(event.JID.User))
        if settings.get("منع_وهمي", False):
            for u in event.Join:
                if u.Server == "s.whatsapp.net" and u.User.startswith(FAKE_PREFIXES):
                    try:
                        client.update_group_participants(event.JID, [u], ParticipantChange.REMOVE)
                        client.send_message(event.JID, f"*🛡️ تم طرد الرقم الوهمي (+{u.User}) تلقائياً!*")
                    except Exception: pass
            return
        if settings.get("الترحيب", True):
            for u in event.Join:
                try: client.send_image(event.JID, config.MENU_IMAGE, caption=f"*👋 أهلاً بك يا @{u.User}!*\n*⚡ {config.BOT_NAME}*")
                except Exception: client.send_message(event.JID, f"*👋 أهلاً بك يا @{u.User}!*")

def get_clicked_button_id(msg, raw_str):
    try:
        if msg.HasField("interactiveResponseMessage") and msg.interactiveResponseMessage.HasField("nativeFlowResponseMessage"):
            ps = getattr(msg.interactiveResponseMessage.nativeFlowResponseMessage, "paramsJson", "") or getattr(msg.interactiveResponseMessage.nativeFlowResponseMessage, "params_json", "")
            if ps: return json.loads(ps).get("id", "")
        if msg.HasField("listResponseMessage"): return msg.listResponseMessage.singleSelectReply.selectedRowId
        if msg.HasField("templateButtonReplyMessage"): return getattr(msg.templateButtonReplyMessage, "selectedId", "") or getattr(msg.templateButtonReplyMessage, "selected_id", "")
        if msg.HasField("buttonsResponseMessage"): return getattr(msg.buttonsResponseMessage, "selectedButtonId", "") or getattr(msg.buttonsResponseMessage, "selected_button_id", "")
    except Exception: pass
    if "🤖 حركة البوت" in raw_str or "حركة_البوت" in raw_str: return f"{config.PREFIX}حركة_البوت"
    if "🏳️ انسحاب" in raw_str or "انسحاب_شطرنج" in raw_str: return f"{config.PREFIX}انسحاب_شطرنج"
    m1 = re.search(r'نقل\s+([a-h][1-8][a-h][1-8][q]?)', raw_str)
    if m1: return f"{config.PREFIX}نقل {m1.group(1)}"
    m2 = re.search(r'تحريك:\s*([A-H][1-8])\s*➔\s*([A-H][1-8])', raw_str)
    if m2: return f"{config.PREFIX}نقل {(m2.group(1) + m2.group(2)).lower()}"
    return ""

@client.event(MessageEv)
def on_message(client: NewClient, message: MessageEv):
    try:
        msg_obj = message.Message.deviceSentMessage.message if message.Message.HasField("deviceSentMessage") else message.Message
        raw_str = str(msg_obj)
        clicked_id = get_clicked_button_id(msg_obj, raw_str)

        if message.Info.MessageSource.IsFromMe and not clicked_id:
            if any(k in raw_str for k in ["DOUHA BOT", "𝐃𝐎𝐔𝐇𝐀 𝐁𝐎𝐓", "نـداء جـمـاعـي", "POWERED BY DOUHA", "لوحة تحكم الشطرنج"]): return

        if clicked_id:
            if clicked_id == "btn_all_cmds" and "menu" in commands: commands["menu"](client, message, ["btn_all_cmds"]); return
            elif clicked_id == "btn_chess" and "شطرنج" in commands: commands["شطرنج"](client, message, []); return
            elif clicked_id.startswith(config.PREFIX):
                args = clicked_id[len(config.PREFIX):].split()
                if args and args[0].lower() in commands: commands[args[0].lower()](client, message, args[1:]); return

        if "قائمة الأوامر" in raw_str or "btn_all_cmds" in raw_str:
            if "menu" in commands: commands["menu"](client, message, ["btn_all_cmds"]); return

        chat_jid, sender_jid, msg_id = message.Info.MessageSource.Chat, message.Info.MessageSource.Sender, message.Info.ID
        is_grp = message.Info.MessageSource.IsGroup
        owners = set(getattr(config, "OWNERS", []) + [config.OWNER_NUMBER, "212710330160", "212773132676", "92337753616410"])
        is_owner = (sender_jid.User in owners) or message.Info.MessageSource.IsFromMe
        settings = get_group_settings(str(chat_jid.User)) if is_grp else {}

        if is_grp and not is_owner and settings.get("منع_جهات", False):
            if msg_obj.HasField("contactMessage") or msg_obj.HasField("contactsArrayMessage"):
                try: client.revoke_message(chat_jid, sender_jid, msg_id); client.send_message(chat_jid, f"*⚠️ ممنوع إرسال جهات الاتصال يا @{sender_jid.User}!*")
                except Exception: pass
                return

        msg_text = msg_obj.conversation or (msg_obj.extendedTextMessage.text if msg_obj.HasField("extendedTextMessage") else "")
        if not msg_text and msg_obj.HasField("imageMessage"): msg_text = msg_obj.imageMessage.caption
        if not msg_text and msg_obj.HasField("videoMessage"): msg_text = msg_obj.videoMessage.caption
        msg_text = (msg_text or "").strip()
        if not msg_text: return

        if is_grp:
            if not settings.get("البوت", True) and not (is_owner and msg_text.startswith(f"{config.PREFIX}تفعيل")): return
            if not is_owner:
                if settings.get("منع_وهمي", False) and any(n.startswith(FAKE_PREFIXES) for n in re.findall(r'(?:\+|00)(\d{7,15})', msg_text.replace(" ", ""))):
                    try: client.revoke_message(chat_jid, sender_jid, msg_id); client.send_message(chat_jid, f"*⚠️ ممنوع إرسال أرقام وهمية يا @{sender_jid.User}!*")
                    except Exception: pass
                    return
                if settings.get("مضاد_الروابط", False) and any(b in msg_text.lower() for b in ["http://", "https://", "www.", "https://whatsapp.com", "wa.me/", "t.me/", "bit.ly/", "tinyurl.com"]):
                    try: client.revoke_message(chat_jid, sender_jid, msg_id); client.send_message(chat_jid, f"*⚠️ ممنوع إرسال الروابط يا @{sender_jid.User}!*")
                    except Exception: pass
                    return

        if msg_text.startswith(config.PREFIX):
            args = msg_text[len(config.PREFIX):].split()
            if args and args[0].lower() in commands: commands[args[0].lower()](client, message, args[1:]); return

        for mod in loaded_modules:
            if hasattr(mod, "check_answer") and mod.check_answer(client, message, msg_text): return
    except Exception as err:
        print(f"🚨 خطأ في الرسالة: {err}", flush=True)

load_plugins()
client.connect()
                
