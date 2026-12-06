import io
import os
import math
import wave
import json
import struct
import random
from PIL import Image, ImageDraw, ImageFont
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

# قاعدة بيانات ألغاز الشخصيات (تُصنع صورها برمجياً محلياً بدون أي روابط!)
CHARACTERS_DATA = [
    {
        "code": "CR7",
        "bg": (20, 30, 60),
        "accent": (255, 215, 0),
        "hint": "أسطورة كرة القدم البرتغالية، الهداف التاريخي لدوري الأبطال ورقمه الشهير 7 ⚽🇵🇹",
        "answers": ["كريستيانو", "رونالدو", "كريستيانو رونالدو"]
    },
    {
        "code": "LM10",
        "bg": (15, 50, 90),
        "accent": (100, 200, 255),
        "hint": "البرغوث الأرجنتيني، بطل كأس العالم 2022 وصاحب 8 كرات ذهبية ⚽🇦🇷",
        "answers": ["ميسي", "ليونيل ميسي"]
    },
    {
        "code": "HAKIMI 2",
        "bg": (130, 15, 25),
        "accent": (0, 160, 80),
        "hint": "نجم المنتخب المغربي وأسرع ظهير أيمن في العالم، لاعب باريس سان جيرمان 🇲🇦⚽",
        "answers": ["حكيمي", "اشرف حكيمي"]
    },
    {
        "code": "E = mc²",
        "bg": (35, 35, 45),
        "accent": (240, 240, 240),
        "hint": "عالم فيزياء ألماني عبقري، صاحب النظرية النسبية والشعر الأبيض المبعثر 🧠⚛️",
        "answers": ["اينشتاين", "البرت اينشتاين"]
    },
    {
        "code": "TESLA / X",
        "bg": (10, 10, 15),
        "accent": (230, 50, 50),
        "hint": "أغنى رجل في العالم، مؤسس شركات تسلا وسبيس إكس ومالك منصة إكس 🚀",
        "answers": ["ايلون ماسك", "ماسك"]
    },
    {
        "code": "ONE PIECE",
        "bg": (180, 40, 30),
        "accent": (255, 220, 50),
        "hint": "شخصية أنمي شهيرة يرتدي قبعة قش ويحلم بأن يصبح ملك القراصنة 👒🏴‍☠️",
        "answers": ["لوفي", "مونكي دي لوفي"]
    },
    {
        "code": "HOKAGE",
        "bg": (220, 100, 10),
        "accent": (255, 255, 255),
        "hint": "نينجا من قرية الورق المخفية، شعره أصفر ويحب الرامن وحلمه أن يصبح الهوكاغي 🍥🦊",
        "answers": ["ناروتو", "ناروتو اوزوماكي"]
    },
    {
        "code": "MO SALAH",
        "bg": (170, 10, 20),
        "accent": (255, 215, 0),
        "hint": "فخر العرب، جناح نادي ليفربول الإنجليزي وقائد منتخب مصر 🇪🇬⚽",
        "answers": ["محمد صلاح", "صلاح"]
    }
]

# قاعدة بيانات الألغاز الصوتية (تُولد موجاتها الصوتية برمجياً في بايثون بدون روابط!)
AUDIO_PUZZLES = [
    {"freq": 440, "pattern": "sos", "hint": "إشارة استغاثة عالمية شهيرة تتكون من 3 نبضات قصيرة، 3 طويلة، 3 قصيرة 🆘", "answers": ["sos", "استغاثه", "نجده"]},
    {"freq": 800, "pattern": "heart", "hint": "صوت ينبض داخل صدر كل إنسان طوال حياته بمعدل 70 مرة في الدقيقة ❤️", "answers": ["قلب", "القلب", "نبض", "دقات القلب"]},
    {"freq": 1000, "pattern": "alarm", "hint": "صوت حاد ومتكرر يوقظك من النوم في الصباح الباكر ⏰", "answers": ["منبه", "المنبه", "ساعه"]},
    {"freq": 300, "pattern": "bell", "hint": "صوت يُقرع عند باب المنزل أو في المدرسة لبدء الحصة 🔔", "answers": ["جرس", "الجرس"]}
]

def create_character_card(code_text, bg_color, accent_color):
    # رسم بطاقة صورة 600x400 برمجياً داخل بايثون بدون الحاجة للإنترنت
    img = Image.new("RGB", (600, 400), color=bg_color)
    draw = ImageDraw.Draw(img)

    # رسم إطار مزدوج
    draw.rectangle([15, 15, 585, 385], outline=accent_color, width=5)
    draw.rectangle([28, 28, 572, 372], outline=(255, 255, 255), width=2)

    # رسم دائرة ظل الوجه في المنتصف
    draw.ellipse([220, 60, 380, 220], fill=accent_color)
    draw.ellipse([265, 95, 335, 165], fill=bg_color)
    draw.pieslice([240, 175, 360, 250], 180, 360, fill=bg_color)

    # كتابة الرمز السري للشخصية في الأسفل
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
    except Exception:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), code_text, font=font)
    text_w = bbox[2] - bbox[0]
    draw.text(((600 - text_w) / 2, 275), code_text, fill=(255, 255, 255), font=font)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()

def create_local_audio(pattern_type):
    # توليد ملف صوتي WAV حقيقي في الذاكرة بدون أي روابط خارجية
    sample_rate = 16000
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)

        frames = bytearray()
        if pattern_type == "sos":
            durations = [0.15, 0.15, 0.15, 0.45, 0.45, 0.45, 0.15, 0.15, 0.15]
            freq = 750
        elif pattern_type == "heart":
            durations = [0.12, 0.08, 0.12, 0.08, 0.12, 0.08]
            freq = 140
        elif pattern_type == "alarm":
            durations = [0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1]
            freq = 1100
        else:
            durations = [0.6, 0.6]
            freq = 520

        for dur in durations:
            for i in range(int(sample_rate * dur)):
                val = int(16000 * math.sin(2 * math.pi * freq * (i / sample_rate)))
                frames.extend(struct.pack("<h", val))
            # صمت قصير بين النبضات
            for _ in range(int(sample_rate * 0.15)):
                frames.extend(struct.pack("<h", 0))

        wf.writeframes(frames)
    return buf.getvalue()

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

    # 1. تحدي الصوت المحلي (.صوت_من)
    if cmd == "صوت_من":
        item = random.choice(AUDIO_PUZZLES)
        ACTIVE_WHO[chat_id] = item
        try:
            audio_bytes = create_local_audio(item["pattern"])
            client.send_audio(chat_jid, audio_bytes)
            msg = (
                f"*🎧 تحدي الصوت واللغز 🎧*\n\n"
                f"*💡 التلميح:* {item['hint']}\n"
                f"*❓ ما هو الشيء المقصود؟ اكتب الإجابة مباشرة!*"
            )
            client.send_message(chat_jid, msg)
        except Exception as e:
            client.send_message(chat_jid, f"*⚠️ خطأ:* `{e}`")
        return

    # 2. تحدي الشخصية ببطاقة مرسومة محلياً (.من_هو)
    item = random.choice(CHARACTERS_DATA)
    ACTIVE_WHO[chat_id] = item

    caption = (
        f"*╔══════════════════════╗*\n"
        f"*║   🕵️ من هي الشخصية؟   ║*\n"
        f"*╚══════════════════════╝*\n\n"
        f"*💡 التلميح:* {item['hint']}\n"
        f"*❓ اكتب اسم الشخصية مباشرة في الدردشة!*\n"
        f"*⏭️ للتخطي اكتب:* `{p}تخطي_شخصية`"
    )

    try:
        img_bytes = create_character_card(item["code"], item["bg"], item["accent"])
        client.send_image(chat_jid, img_bytes, caption=caption)
    except Exception as e:
        client.send_message(chat_jid, f"*⚠️ خطأ:* `{e}`")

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
        
