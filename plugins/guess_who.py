import os
import json
import random
import urllib.request
import urllib.parse
import config

COMMANDS = ["من_هو", "شخصية", "وجه", "صوت_من", "تخطي_شخصية"]

ACTIVE_WHO = {}
SCORES_FILE = "scores.json"

def load_scores():
    if os.path.exists(SCORES_FILE):
        try:
            with open(SCORES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_scores(scores):
    with open(SCORES_FILE, "w", encoding="utf-8") as f:
        json.dump(scores, f, ensure_ascii=False, indent=2)

# قائمة الشخصيات (يجلب البوت صورهم الحقيقية تلقائياً من Wikipedia API)
FACES_DATA = [
    {"wiki": "Cristiano_Ronaldo", "hint": "لاعب كرة قدم برتغالي أسطوري ⚽", "answers": ["كريستيانو", "رونالدو", "كريستيانو رونالدو"]},
    {"wiki": "Lionel_Messi", "hint": "لاعب كرة قدم أرجنتيني بطل العالم ⚽", "answers": ["ميسي", "ليونيل ميسي"]},
    {"wiki": "Achraf_Hakimi", "hint": "نجم المنتخب المغربي وباريس سان جيرمان 🇲🇦", "answers": ["حكيمي", "اشرف حكيمي"]},
    {"wiki": "Albert_Einstein", "hint": "عالم فيزياء صاحب نظرية النسبية 🧠", "answers": ["اينشتاين", "البرت اينشتاين"]},
    {"wiki": "Elon_Musk", "hint": "مؤسس شركة تسلا ومنصة إكس 🚀", "answers": ["ايلون ماسك", "ماسك"]},
    {"wiki": "Bill_Gates", "hint": "مؤسس شركة مايكروسوفت 💻", "answers": ["بيل غيتس", "بيل جيتس"]},
    {"wiki": "Kylian_Mbappé", "hint": "مهاجم فرنسي سريع ونجم ريال مدريد ⚽", "answers": ["مبابي", "كيليان مبابي"]},
    {"wiki": "Neymar", "hint": "نجم كرة قدم برازيلي مهاري 🇧🇷", "answers": ["نيمار"]},
    {"wiki": "Mohamed_Salah", "hint": "نجم المنتخب المصري وليفربول 🇪🇬", "answers": ["محمد صلاح", "صلاح"]},
    {"wiki": "Nikola_Tesla", "hint": "مخترع التيار المتردد والكهرباء اللاسلكية ⚡", "answers": ["نيكولا تسلا", "تسلا"]}
]

# أصوات للتحويل الصوتي الفوري (بدون روابط خارجية قد تتعطل)
VOICES_DATA = [
    {"phrase": "أنا ملك الغابة وأزأر بصوت عالٍ فمن أكون؟", "hint": "حيوان مفترس 🦁", "answers": ["اسد", "الاسد"]},
    {"phrase": "أنا أسرع كائن بري على وجه الأرض فمن أكون؟", "hint": "حيوان سريع 🐆", "answers": ["فهد", "الفهد"]},
    {"phrase": "أنا أطير في الليل وأرى بالصدى فمن أكون؟", "hint": "كائن ليلي 🦇", "answers": ["خفاش", "الخفاش", "وطواط"]},
    {"phrase": "أنا سفينة الصحراء وأتحمل العطش لأيام فمن أكون؟", "hint": "حيوان صحراوي 🐪", "answers": ["جمل", "الجمل", "ناقة"]}
]

def get_wiki_image(page_title):
    # جلب رابط الصورة المباشر عالي الجودة من Wikipedia API الرسمي
    api_url = f"https://wikipedia.org{urllib.parse.quote(page_title)}"
    req = urllib.request.Request(api_url, headers={"User-Agent": "DouhaWhatsAppBot/1.0 (contact@douhabot.com)"})
    res = urllib.request.urlopen(req, timeout=10).read().decode("utf-8")
    data = json.loads(res)
    img_url = data.get("thumbnail", {}).get("source") or data.get("originalimage", {}).get("source")
    
    # تحميل الصورة نفسها بالهيدر المعتمد لدى ويكيبيديا
    img_req = urllib.request.Request(img_url, headers={"User-Agent": "DouhaWhatsAppBot/1.0 (contact@douhabot.com)"})
    return urllib.request.urlopen(img_req, timeout=10).read()

def normalize_arabic(text):
    p = getattr(config, "PREFIX", ".")
    text = text.strip().lstrip(p).strip().lower()
    text = text.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
    text = text.replace("ة", "ه").replace("ى", "ي")
    if text.startswith("ال"):
        text = text[2:]
    return text

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    chat_id = str(chat_jid.User)
    p = getattr(config, "PREFIX", ".")

    raw_text = ""
    if message.Message.conversation:
        raw_text = message.Message.conversation
    elif message.Message.HasField("extendedTextMessage"):
        raw_text = message.Message.extendedTextMessage.text

    cmd = raw_text.strip()[len(p):].split()[0].lower()

    if cmd == "تخطي_شخصية":
        if chat_id in ACTIVE_WHO:
            ans = ACTIVE_WHO.pop(chat_id)["answers"][0]
            client.send_message(chat_jid, f"*⏭️ تم التخطي! الإجابة الصحيحة كانت:* *{ans}*")
        else:
            client.send_message(chat_jid, "*⚠️ لا يوجد تحدي نشط حالياً.*")
        return

    # 1. تحدي الصوت (.صوت_من) - يولّد مقطعاً صوتياً فورياً من Google TTS
    if cmd == "صوت_من":
        item = random.choice(VOICES_DATA)
        ACTIVE_WHO[chat_id] = item
        try:
            tts_url = f"https://google.com{urllib.parse.quote(item['phrase'])}&tl=ar&client=tw-ob"
            req = urllib.request.Request(tts_url, headers={"User-Agent": "Mozilla/5.0"})
            audio_bytes = urllib.request.urlopen(req, timeout=10).read()
            client.send_audio(chat_jid, audio_bytes, ptt=True)
            client.send_message(chat_jid, f"*🎧 استمع للبصمة الصوتية واكتب الإجابة!*\n*💡 تلميح:* {item['hint']}")
        except Exception as e:
            print(f"❌ خطأ في الصوت: {e}", flush=True)
            client.send_message(chat_jid, f"*⚠️ تعذر توليد الصوت، حاول مجدداً بأمر {p}صوت_من*")
        return

    # 2. تحدي صورة الوجه (.من_هو)
    item = random.choice(FACES_DATA)
    ACTIVE_WHO[chat_id] = item

    caption = (
        f"*╔══════════════════════╗*\n"
        f"*║   🕵️ من صاحب الصورة؟  ║*\n"
        f"*╚══════════════════════╝*\n\n"
        f"*💡 تلميح:* {item['hint']}\n"
        f"*❓ اكتب اسم الشخصية مباشرة في الدردشة!*\n"
        f"*⏭️ للتخطي اكتب:* `{p}تخطي_شخصية`"
    )

    try:
        img_bytes = get_wiki_image(item["wiki"])
        client.send_image(chat_jid, img_bytes, caption=caption)
    except Exception as e:
        print(f"❌ خطأ في صورة الشخصية ({item['wiki']}): {e}", flush=True)
        client.send_message(chat_jid, f"*⚠️ تعذر تحميل الصورة:* `{e}`")

def check_answer(client, message, msg_text):
    chat_jid = message.Info.MessageSource.Chat
    chat_id = str(chat_jid.User)
    sender_id = message.Info.MessageSource.Sender.User

    if chat_id not in ACTIVE_WHO:
        return False

    user_ans = normalize_arabic(msg_text)
    valid_answers = [normalize_arabic(a) for a in ACTIVE_WHO[chat_id]["answers"]]

    if user_ans in valid_answers:
        main_name = ACTIVE_WHO.pop(chat_id)["answers"][0]
        scores = load_scores()
        scores[sender_id] = scores.get(sender_id, 0) + 1
        save_scores(scores)
        points = scores[sender_id]

        win_msg = (
            f"*🎉 أحسنت! إجابة صحيحة! 🎉*\n\n"
            f"*🏆 الفائز:* @{sender_id}\n"
            f"*✅ الإجابة:* *{main_name}*\n"
            f"*⭐ رصيد نقاطك:* `{points} نقطة`\n\n"
            f"*🔥 للعب مجدداً اكتب:* `{getattr(config, 'PREFIX', '.')}من_هو` أو `{getattr(config, 'PREFIX', '.')}صوت_من`"
        )
        client.send_message(chat_jid, win_msg)
        return True
    return False
            
