import os
import json
import random
import urllib.request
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

# قاعدة بيانات صور وجوه المشاهير واللاعبين (روابط مباشرة سريعة من Wikimedia)
FACES_DATA = [
    {
        "hint": "لاعب كرة قدم برتغالي أسطوري ⚽",
        "url": "https://wikimedia.org",
        "answers": ["كريستيانو", "رونالدو", "كريستيانو رونالدو", "cristiano", "ronaldo"]
    },
    {
        "hint": "لاعب كرة قدم أرجنتيني بطل العالم ⚽",
        "url": "https://wikimedia.org",
        "answers": ["ميسي", "ليونيل ميسي", "messi"]
    },
    {
        "hint": "نجم المنتخب المغربي وباريس سان جيرمان 🇲🇦",
        "url": "https://wikimedia.org",
        "answers": ["حكيمي", "اشرف حكيمي", "hakimi"]
    },
    {
        "hint": "عالم فيزياء صاحب نظرية النسبية 🧠",
        "url": "https://wikimedia.org",
        "answers": ["اينشتاين", "البرت اينشتاين", "einstein"]
    },
    {
        "hint": "مؤسس شركة مايكروسوفت 💻",
        "url": "https://wikimedia.org",
        "answers": ["بيل غيتس", "بيل جيتس", "bill gates"]
    },
    {
        "hint": "مؤسس شركة تسلا ومنصة إكس 🚀",
        "url": "https://wikimedia.org",
        "answers": ["ايلون ماسك", "ماسك", "elon musk"]
    }
]

# قاعدة بيانات الأصوات (تخمين صاحب الصوت)
SOUNDS_DATA = [
    {
        "hint": "صوت ملك الغابة 🦁",
        "url": "https://wikimedia.org",
        "answers": ["اسد", "الاسد", "lion"]
    },
    {
        "hint": "صوت حيوان مفترس يعوي في الليل 🐺",
        "url": "https://wikimedia.org",
        "answers": ["ذئب", "الذئب", "wolf"]
    },
    {
        "hint": "صوت أليف يموء في المنازل 🐱",
        "url": "https://wikimedia.org",
        "answers": ["قط", "قطة", "القط", "القطة", "cat"]
    }
]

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
            client.send_message(chat_jid, f"*⚠️ لا يوجد تحدي نشط حالياً.*")
        return

    # 1. لعبة معرفة الصوت (.صوت_من)
    if cmd == "صوت_من":
        item = random.choice(SOUNDS_DATA)
        ACTIVE_WHO[chat_id] = item
        try:
            req = urllib.request.Request(item["url"], headers={'User-Agent': 'Mozilla/5.0'})
            audio_bytes = urllib.request.urlopen(req, timeout=10).read()
            client.send_audio(chat_jid, audio_bytes)
            msg = (
                f"*🎧 تحدي الصوت 🎧*\n\n"
                f"*💡 تلميح:* {item['hint']}\n"
                f"*❓ استمع للصوت واكتب اسم صاحبه مباشرة!*"
            )
            client.send_message(chat_jid, msg)
        except Exception as e:
            print(f"❌ خطأ في الصوت: {e}", flush=True)
            client.send_message(chat_jid, f"*⚠️ تعذر تحميل الصوت، حاول مجدداً بأمر {p}صوت_من*")
        return

    # 2. لعبة معرفة الوجه (.من_هو / .شخصية / .وجه)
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
        req = urllib.request.Request(item["url"], headers={'User-Agent': 'Mozilla/5.0'})
        img_bytes = urllib.request.urlopen(req, timeout=10).read()
        client.send_image(chat_jid, img_bytes, caption=caption)
    except Exception as e:
        print(f"❌ خطأ في صورة الشخصية: {e}", flush=True)
        client.send_message(chat_jid, f"*⚠️ تعذر تحميل الصورة، حاول مجدداً بأمر {p}من_هو*")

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
