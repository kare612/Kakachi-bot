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
                print(f"⚠️ خطأ ف
