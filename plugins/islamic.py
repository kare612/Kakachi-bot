import io, textwrap, random, requests
from PIL import Image, ImageDraw, ImageFont
import config

COMMANDS = ["قران", "سورة", "اية", "تفسير", "اذكار", "حديث", "دعاء", "مواقيت"]

SURAHS = {
    "الفاتحة": 1, "البقرة": 2, "ال عمران": 3, "النساء": 4, "المائدة": 5,
    "الانعام": 6, "الاعراف": 7, "الانفال": 8, "التوبة": 9, "يونس": 10,
    "هود": 11, "يوسف": 12, "الرعد": 13, "ابراهيم": 14, "الحجر": 15,
    "النحل": 16, "الاسراء": 17, "الكهف": 18, "مريم": 19, "طه": 20,
    "الانبياء": 21, "الحج": 22, "المؤمنون": 23, "النور": 24, "الفرقان": 25,
    "الشعراء": 26, "النمل": 27, "القصص": 28, "العنكبوت": 29, "الروم": 30,
    "لقمان": 31, "السجدة": 32, "الاحزاب": 33, "سبأ": 34, "فاطر": 35,
    "يس": 36, "الصافات": 37, "ص": 38, "الزمر": 39, "غافر": 40,
    "فصلت": 41, "الشورى": 42, "الزخرف": 43, "الدخان": 44, "الجاثية": 45,
    "الاحقاف": 46, "محمد": 47, "الفتح": 48, "الحجرات": 49, "ق": 50,
    "الذاريات": 51, "الطور": 52, "النجم": 53, "القمر": 54, "الرحمن": 55,
    "الواقعة": 56, "الحديد": 57, "المجادلة": 58, "الحشر": 59, "الممتحنة": 60,
    "الصف": 61, "الجمعة": 62, "المنافقون": 63, "التغابن": 64, "الطلاق": 65,
    "التحريم": 66, "الملك": 67, "القلم": 68, "الحاقة": 69, "المعارج": 70,
    "نوح": 71, "الجن": 72, "المزمل": 73, "المدثر": 74, "القيامة": 75,
    "الانسان": 76, "المرسلات": 77, "النبأ": 78, "النازعات": 79, "عبس": 80,
    "التكوير": 81, "الانفطار": 82, "المطففين": 83, "الانشقاق": 84, "البروج": 85,
    "الطارق": 86, "الاعلى": 87, "الغاشية": 88, "الفجر": 89, "البلد": 90,
    "الشمس": 91, "الليل": 92, "الضحى": 93, "الشرح": 94, "التين": 95,
    "العلق": 96, "القدر": 97, "البينة": 98, "الزلزلة": 99, "العاديات": 100,
    "القارعة": 101, "التكاثر": 102, "العصر": 103, "الهمزة": 104, "الفيل": 105,
    "قريش": 106, "الماعون": 107, "الكوثر": 108, "الكافرون": 109, "النصر": 110,
    "المسد": 111, "الاخلاص": 112, "الفلق": 113, "الناس": 114
}

ADHKAR = [
    "سُبْحَانَ اللَّهِ وَبِحَمْدِهِ ، سُبْحَانَ اللَّهِ الْعَظِيمِ.",
    "لَا إِلَهَ إِلَّا أَنْتَ سُبْحَانَكَ إِنِّي كُنْتُ مِنَ الظَّالِمِينَ.",
    "اللَّهُمَّ صَلِّ وَسَلِّمْ وَبَارِكْ عَلَى نَبِيِّنَا مُحَمَّدٍ.",
    "أَسْتَغْفِرُ اللَّهَ الْعَظِيمَ الَّذِي لَا إِلَهَ إِلَّا هُوَ الْحَيُّ الْقَيُّومُ وَأَتُوبُ إِلَيْهِ."
]

HADITHS = [
    "قال رسول الله ﷺ: خيركم من تعلم القرآن وعلمه. رواه البخاري.",
    "قال رسول الله ﷺ: الكلمة الطيبة صدقة. متفق عليه.",
    "قال رسول الله ﷺ: من سلك طريقا يلتمس فيه علما سهل الله له به طريقا إلى الجنة. رواه مسلم."
]

DUAS = [
    "اللَّهُمَّ إِنِّي أَسْأَلُكَ الْعَفْوَ وَالْعَافِيَةَ فِي الدُّنْيَا وَالْآخِرَةِ.",
    "رَبَّنَا آتِنَا فِي الدُّنْيَا حَسَنَةً وَفِي الْآخِرَةِ حَسَنَةً وَقِنَا عَذَابَ النَّارِ.",
    "اللَّهُمَّ يَا مُقَلِّبَ الْقُلُوبِ ثَبِّتْ قَلْبِي عَلَى دِينِكَ."
]

def create_islamic_card(title, body_text, footer_text="DOUHA BOT"):
    w, h = 800, 480
    img = Image.new("RGB", (w, h), (14, 42, 34))
    draw = ImageDraw.Draw(img)
    draw.rectangle([15, 15, w - 15, h - 15], outline=(212, 175, 55), width=4)
    draw.rectangle([26, 26, w - 26, h - 26], outline=(160, 130, 45), width=2)
    draw.rectangle([120, 42, w - 120, 92], fill=(24, 65, 52), outline=(212, 175, 55), width=2)

    try:
        t_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
        b_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 25)
        f_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
    except Exception:
        t_font = b_font = f_font = ImageFont.load_default()

    draw.text((w // 2, 67), title, fill=(255, 223, 100), font=t_font, anchor="mm")
    lines = textwrap.wrap(body_text, width=42)[:7]
    sy = h // 2 - (len(lines) * 38) // 2 + 10
    for i, line in enumerate(lines):
        draw.text((w // 2, sy + i * 40), line, fill=(245, 245, 240), font=b_font, anchor="mm")
    draw.text((w // 2, h - 48), footer_text, fill=(212, 175, 55), font=f_font, anchor="mm")

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return buf.getvalue()

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    p = getattr(config, "PREFIX", ".")
    msg_obj = message.Message.deviceSentMessage.message if message.Message.HasField("deviceSentMessage") else message.Message
    raw = msg_obj.conversation or (msg_obj.extendedTextMessage.text if msg_obj.HasField("extendedTextMessage") else "")
    cmd = raw.strip()[len(p):].split()[0].lower()

    if cmd in ["اية", "قران"]:
        try:
            num = random.randint(1, 6236)
            data = requests.get(f"https://alquran.cloud{num}/ar.alafasy", timeout=12).json()["data"]
            text, surah, a_num, audio = data["text"], data["surah"]["name"], data["numberInSurah"], data["audio"]
            card = create_islamic_card(f"{surah} - آية ({a_num})", text, "بصوت القارئ مشاري راشد العفاسي")
            client.send_image(chat_jid, card, caption=f"*🕌 {surah} — آية ({a_num}):*\n\n*{text}*")
            client.send_audio(chat_jid, audio)
        except Exception:
            client.send_message(chat_jid, "*🕌 أَلَا بِذِكْرِ اللَّهِ تَطْمَئِنُّ الْقُلُوبُ [الرعد: 28]*")
        return

    if cmd == "سورة":
        if not args:
            client.send_message(chat_jid, f"*⚠️ اكتب اسم السورة أو رقمها، مثال:* `{p}سورة الكهف`")
            return
        q = " ".join(args).replace("سورة", "").replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").strip()
        s_num = int(q) if q.isdigit() else SURAHS.get(q)
        if not s_num or not (1 <= s_num <= 114):
            client.send_message(chat_jid, "*❌ لم يتم العثور على السورة!*")
            return
        try:
            meta = requests.get(f"https://alquran.cloud{s_num}", timeout=10).json()["data"]
            s_name, count = meta["name"], meta["numberOfAyahs"]
            rev = "مكية" if meta["revelationType"] == "Meccan" else "مدنية"
            audio = f"https://mp3quran.net{str(s_num).zfill(3)}.mp3"
            card = create_islamic_card(s_name, f"سورة {rev} - عدد آياتها: {count} آية\nبصوت القارئ مشاري راشد العفاسي")
            client.send_image(chat_jid, card, caption=f"*📖 {s_name}* ({rev} - {count} آية)")
            client.send_audio(chat_jid, audio)
        except Exception:
            client.send_message(chat_jid, "*⚠️ تعذر إرسال السورة حالياً، جرب سورة أقصر.*")
        return

    if cmd == "تفسير":
        try:
            num = random.randint(1, 6236)
            ay = requests.get(f"https://alquran.cloud{num}/quran-simple", timeout=10).json()["data"]
            tf = requests.get(f"https://alquran.cloud{num}/ar.muyassar", timeout=10).json()["data"]
            s_name, a_num = ay["surah"]["name"], ay["numberInSurah"]
            card = create_islamic_card(f"التفسير الميسر - {s_name} ({a_num})", tf["text"])
            client.send_image(chat_jid, card, caption=f"*📖 {s_name} ({a_num}):*\n*{ay['text']}*\n\n*💡 التفسير:*\n{tf['text']}")
        except Exception:
            client.send_message(chat_jid, "*⚠️ تعذر جلب التفسير حالياً.*")
        return

    if cmd == "اذكار":
        t = random.choice(ADHKAR)
        client.send_image(chat_jid, create_islamic_card("أذكار المسلم", t), caption=f"*📿 ذِكْـر:*\n\n*{t}*")
    elif cmd == "حديث":
        t = random.choice(HADITHS)
        client.send_image(chat_jid, create_islamic_card("حديث نبوي شريف", t), caption=f"*📖 حـديـث:*\n\n*{t}*")
    elif cmd == "دعاء":
        t = random.choice(DUAS)
        client.send_image(chat_jid, create_islamic_card("دعاء مستجاب", t), caption=f"*🤲 دُعـاء:*\n\n*{t}*")
    elif cmd == "مواقيت":
        city = " ".join(args) if args else "Nador"
        try:
            res = requests.get(f"https://aladhan.com{city}&country=Morocco&method=21", timeout=10).json()["data"]
            t, hijri = res["timings"], res["date"]["hijri"]["date"]
            body = f"الفجر: {t['Fajr']} | الظهر: {t['Dhuhr']}\nالعصر: {t['Asr']} | المغرب: {t['Maghrib']} | العشاء: {t['Isha']}"
            card = create_islamic_card(f"مواقيت الصلاة - {city}", body, f"التاريخ الهجري: {hijri}")
            cap = f"*🕌 مواقيت الصلاة ({city}):*\n• الفجر: `{t['Fajr']}`\n• الظهر: `{t['Dhuhr']}`\n• العصر: `{t['Asr']}`\n• المغرب: `{t['Maghrib']}`\n• العشاء: `{t['Isha']}`"
            client.send_image(chat_jid, card, caption=cap)
        except Exception:
            client.send_message(chat_jid, "*⚠️ تعذر جلب مواقيت الصلاة.*")
