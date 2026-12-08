import importlib.util
import json
import os
import re
import sys
import types
import filetype

dummy_magic = types.ModuleType("magic")
dummy_magic.from_buffer = lambda buf, mime=False: (
    (filetype.guess(buf).mime if mime else filetype.guess(buf).extension)
    if filetype.guess(buf)
    else ("application/octet-stream" if mime else "data")
)
dummy_magic.from_file = lambda fn, mime=False: (
    (filetype.guess(fn).mime if mime else filetype.guess(fn).extension)
    if filetype.guess(fn)
    else ("application/octet-stream" if mime else "data")
)
sys.modules["magic"] = dummy_magic

from neonize.client import NewClient
from neonize.events import MessageEv, ConnectedEv, PairStatusEv
import config

client = NewClient(config.SESSION_NAME)
commands = {}
loaded_modules = []
FAKE_PREFIXES = (
    "1",
    "44",
    "48",
    "371",
    "994",
    "7",
    "380",
    "62",
    "84",
    "91",
    "234",
)


def load_plugins():
    commands.clear()
    loaded_modules.clear()
    if not os.path.exists("plugins"):
        os.makedirs("plugins")
    for fn in os.listdir("plugins"):
        if fn.endswith(".py") and not fn.startswith("__") and fn != "config.py":
            try:
                spec = importlib.util.spec_from_file_location(
                    fn[:-3], os.path.join("plugins", fn)
                )
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                loaded_modules.append(mod)
                if hasattr(mod, "COMMANDS") and hasattr(mod, "execute"):
                    for c in mod.COMMANDS:
                        commands[c.lower()] = mod.execute
            except Exception as e:
                print(f"⚠️ خطأ في تحميل {fn}: {e}", flush=True)
    print(f"📊 تم تحميل {len(commands)} أمر بنجاح.", flush=True)


def get_group_settings(gid):
    if os.path.exists("group_settings.json"):
        try:
            with open("group_settings.json", "r", encoding="utf-8") as f:
                return json.load(f).get(str(gid), {})
        except Exception:
            return {}
    return {}


@client.event(ConnectedEv)
def on_connected(_: NewClient, __: ConnectedEv):
    print(f"\n✅ {config.BOT_NAME} متصل وشغال الآن!", flush=True)


@client.event(PairStatusEv)
def on_pair_status(_: NewClient, m: PairStatusEv):
    print(f"🔗 تم ربط الرقم {m.ID.User} بنجاح!", flush=True)


@client.event(MessageEv)
def on_message(client: NewClient, message: MessageEv):
    try:
        msg_obj = (
            message.Message.deviceSentMessage.message
            if message.Message.HasField("deviceSentMessage")
            else message.Message
        )
        raw_str = str(msg_obj)

        if "🤖 حركة البوت" in raw_str or "حركة_البوت" in raw_str:
            if "حركة_البوت" in commands:
                commands["حركة_البوت"](client, message, [])
                return
        if "🏳️ انسحاب" in raw_str or "انسحاب_شطرنج" in raw_str:
            if "انسحاب_شطرنج" in commands:
                commands["انسحاب_شطرنج"](client, message, [])
                return

        m_uci = re.search(r"نقل\s+([a-h][1-8][a-h][1-8][q]?)", raw_str)
        if m_uci and "نقل" in commands:
            commands["نقل"](client, message, [m_uci.group(1)])
            return

        if "تحريك:" in raw_str or "اضغط لنقل القطعة" in raw_str:
            sqs = re.findall(r"\b([A-H][1-8])\b", raw_str)
            if len(sqs) >= 2 and "نقل" in commands:
                commands["نقل"](client, message, [(sqs[0] + sqs[1]).lower()])
                return

        if message.Info.MessageSource.IsFromMe:
            if any(
                k in raw_str
                for k in [
                    "DOUHA BOT",
                    "نـداء جـمـاعـي",
                    "POWERED BY DOUHA",
                    "لوحة تحكم الشطرنج",
                ]
            ):
                return

        if "قائمة الأوامر" in raw_str or "btn_all_cmds" in raw_str:
            if "menu" in commands:
                commands["menu"](client, message, ["btn_all_cmds"])
                return

        m_edit = re.search(r"ايديت-اختيار\s+(\d+)\s+(\d+)", raw_str)
        if m_edit and "ايديت-اختيار" in commands:
            commands["ايديت-اختيار"](
                client, message, [m_edit.group(1), m_edit.group(2)]
            )
            return

        chat_jid, sender_jid, msg_id = (
            message.Info.MessageSource.Chat,
            message.Info.MessageSource.Sender,
            message.Info.ID,
        )
        is_grp = message.Info.MessageSource.IsGroup
        owners = set(
            getattr(config, "OWNERS", [])
            + [
                config.OWNER_NUMBER,
                "212710330160",
                "212773132676",
                "92337753616410",
            ]
        )
        is_owner = (
            str(sender_jid.User) in owners
        ) or message.Info.MessageSource.IsFromMe
        settings = get_group_settings(str(chat_jid.User)) if is_grp else {}

        if is_grp and not is_owner and settings.get("منع_جهات", False):
            if msg_obj.HasField("contactMessage") or msg_obj.HasField(
                "contactsArrayMessage"
            ):
                try:
                    client.revoke_message(chat_jid, sender_jid, msg_id)
                    client.send_message(
                        chat_jid,
                        f"*⚠️ ممنوع إرسال جهات الاتصال يا @{sender_jid.User}!*",
                    )
                except Exception:
                    pass
                return

        msg_text = msg_obj.conversation or (
            msg_obj.extendedTextMessage.text
            if msg_obj.HasField("extendedTextMessage")
            else ""
        )
        if not msg_text and msg_obj.HasField("imageMessage"):
            msg_text = msg_obj.imageMessage.caption
        if not msg_text and msg_obj.HasField("videoMessage"):
            msg_text = msg_obj.videoMessage.caption
        msg_text = (msg_text or "").strip()

        if not msg_text:
            for mod in loaded_modules:
                if hasattr(mod, "check_answer") and mod.check_answer(
                    client, message, ""
                ):
                    return
            return

        if is_grp:
            if not settings.get("البوت", True) and not (
                is_owner and msg_text.startswith(f"{config.PREFIX}تفعيل")
            ):
                return
            if not is_owner:
                if settings.get("منع_وهمي", False) and any(
                    n.startswith(FAKE_PREFIXES)
                    for n in re.findall(
                        r"(?:\+|00)(\d{7,15})", msg_text.replace(" ", "")
                    )
                ):
                    try:
                        client.revoke_message(chat_jid, sender_jid, msg_id)
                        client.send_message(
                            chat_jid,
                            f"*⚠️ ممنوع إرسال أرقام وهمية يا @{sender_jid.User}!*",
                        )
                    except Exception:
                        pass
                    return
                if (
                    settings.get("منع_روابط", False)
                    or settings.get("مضاد_الروابط", False)
                ) and any(
                    b in msg_text.lower()
                    for b in [
                        "http://",
                        "https://",
                        "www.",
                        "whatsapp.com",
                        "wa.me/",
                        "t.me/",
                        "bit.ly/",
                        "tinyurl.com",
                    ]
                ):
                    try:
                        client.revoke_message(chat_jid, sender_jid, msg_id)
                        client.send_message(
                            chat_jid,
                            f"*⚠️ ممنوع إرسال الروابط يا @{sender_jid.User}!*",
                        )
                    except Exception:
                        pass
                    return

        if msg_text.startswith(config.PREFIX):
            args = msg_text[len(config.PREFIX) :].split()
            if args and args[0].lower() in commands:
                commands[args[0].lower()](client, message, args[1:])
                return

        for mod in loaded_modules:
            if hasattr(mod, "check_answer") and mod.check_answer(
                client, message, msg_text
            ):
                return
    except Exception as err:
        print(f"🚨 خطأ في الرسالة: {err}", flush=True)


load_plugins()
client.connect()
