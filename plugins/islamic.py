import random
import requests
import config

COMMANDS = ["قران", "آية", "اذكار", "دعاء", "تسبيح", "حديث"]

ADHKAR = [
    "سُبْحَانَ اللَّهِ وَبِحَمْدِهِ ، سُبْحَانَ اللَّهِ الْعَظِيمِ 🌿",
    "اللَّهُمَّ صَلِّ وَسَلِّمْ وَبَارِكْ عَلَى نَبِيِّنَا مُحَمَّدٍ ﷺ",
    "أَسْتَغْفِرُ اللَّهَ الْعَظِيمَ الَّذِي لَا إِلَهَ إِلَّا هُوَ الْحَيُّ الْقَيُّومُ وَأَتُوبُ إِلَيْهِ 🤲",
    "لَا إِلَهَ إِلَّا أَنْتَ سُبْحَانَكَ إِنِّي كُنْتُ مِنَ الظَّالِمِينَ ✨",
    "حَسْبِيَ اللَّهُ لَا إِلَهَ إِلَّا هُوَ عَلَيْهِ تَوَكَّلْتُ وَهُوَ رَبُّ الْعَرْشِ الْعَظِيمِ 🤍"
]

ADEYA = [
    "رَبَّنَا آتِنَا فِي الدُّنْيَا حَسَنَةً وَفِي الْآخِرَةِ حَسَنَةً وَقِنَا عَذَابَ النَّارِ 🤲",
    "اللَّهُمَّ إِنِّي أَسْأَلُكَ الْهُدَى وَالتُّقَى وَالْعَفَافَ وَالْغِنَى 🌿",
    "رَبِّ اشْرَحْ لِي صَدْرِي وَيَسِّرْ لِي أَمْرِي ✨"
]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    raw_text = (message.Message.conversation or message.Message.extendedTextMessage.text or "").strip()
    cmd = raw_text[len(config.PREFIX):].split()[0].lower()

    if cmd in ["قران", "آية"]:
        try:
            ayah_num = random.randint(1, 6236)
            res = requests.get(f"https://alquran.cloud{ayah_num}/ar.asad", timeout=10).json()
            data = res["data"]
            text = (
                f"*📖 سورة {data['surah']['name']} - آية ({data['numberInSurah']})*\n\n"
                f"*﴿ {data['text']} ﴾*"
            )
            client.send_message(chat_jid, text)
        except Exception:
            client.send_message(chat_jid, "*﴿ فَاذْكُرُونِي أَذْكُرْكُمْ وَاشْكُرُوا لِي وَلَا تَكْفُرُونِ ﴾*")
    elif cmd == "دعاء":
        client.send_message(chat_jid, f"*🤲 دعاء:*\n\n*{random.choice(ADEYA)}*")
    else:
        client.send_message(chat_jid, f"*📿 ذكر:*\n\n*{random.choice(ADHKAR)}*")
