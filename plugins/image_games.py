import random
import urllib.request
import config

COMMANDS = ["تحدي", "لغز_صورة", "اعلام", "فواكه", "شخصية", "تخطي"]

ACTIVE_CHALLENGES = {}
SCORES = {}

# روابط صور مباشرة وصحيحة 100%
CHALLENGES_DATA = [
    # أعلام الدول
    {"type": "علم دولة 🌍", "url": "https://flagcdn.com", "answer": "المغرب"},
    {"type": "علم دولة 🌍", "url": "https://flagcdn.com", "answer": "السعودية"},
    {"type": "علم دولة 🌍", "url": "https://flagcdn.com", "answer": "الجزائر"},
    {"type": "علم دولة 🌍", "url": "https://flagcdn.com", "answer": "مصر"},
    {"type": "علم دولة 🌍", "url": "https://flagcdn.com", "answer": "فلسطين"},
    {"type": "علم دولة 🌍", "url": "https://flagcdn.com", "answer": "اليابان"},
    {"type": "علم دولة 🌍", "url": "https://flagcdn.com", "answer": "البرازيل"},
    {"type": "علم دولة 🌍", "url": "https://flagcdn.com", "answer": "فرنسا"},
    {"type": "علم دولة 🌍", "url": "https://flagcdn.com", "answer": "اسبانيا"},
    {"type": "علم دولة 🌍", "url": "https://flagcdn.com", "answer": "تركيا"},
    {"type": "علم دولة 🌍", "url": "https://flagcdn.com", "answer": "تونس"},
    {"type": "علم دولة 🌍", "url": "https://flagcdn.com", "answer": "العراق"},

    # فواكه وحيوانات
    {"type": "فاكهة 🍎", "url": "https://unsplash.com", "answer": "تفاح"},
    {"type": "فاكهة 🍌", "url": "https://unsplash.com", "answer": "موز"},
    {"type": "فاكهة 🍉", "url": "https://unsplash.com", "answer": "بطيخ"},
    {"type": "فاكهة 🍓", "url": "https://unsplash.com", "answer": "فراولة"},
    {"type": "حيوان 🦁", "url": "https://unsplash.com", "answer": "اسد"},
    {"type": "حيوان 🐘", "url": "https://unsplash.com", "answer": "فيل"},
    {"type": "حيوان 🦊", "url": "https://unsplash.com", "answer": "ثعلب"}
]

def normalize_arabic(text):
    text = text.strip().lower()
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

    if cmd == "تخطي":
        if chat_id in ACTIVE_CHALLENGES:
            ans = ACTIVE_CHALLENGES.pop(chat_id)["answer"]
            client.send_message(chat_jid, f"*⏭️ تم تخطي التحدي! الإجابة الصحيحة كانت:* *{ans}*")
        else:
            client.send_message(chat_jid, f"*⚠️ لا يوجد تحدي شغال حالياً. اكتب {p}تحدي للبدء!*")
        return

    challenge = random.choice(CHALLENGES_DATA)
    ACTIVE_CHALLENGES[chat_id] = challenge

    caption = (
        f"*╔══════════════════════╗*\n"
        f"*║   🎮 تحدي الصور 🎮   ║*\n"
        f"*╚══════════════════════╝*\n\n"
        f"*📌 النوع:* {challenge['type']}\n"
        f"*❓ ما اسم الشيء الموجود في الصورة؟*\n\n"
        f"*⚡ أسرع شخص يكتب الإجابة يفوز!*\n"
        f"*💡 للتخطي اكتب:* `{p}تخطي`"
    )

    try:
        # تحميل الصورة مع User-Agent لتفادي حظر الخوادم
        req = urllib.request.Request(challenge["url"], headers={'User-Agent': 'Mozilla/5.0'})
        img_bytes = urllib.request.urlopen(req, timeout=10).read()
        client.send_image(chat_jid, img_bytes, caption=caption)
    except Exception as e:
        print(f"❌ خطأ في صورة التحدي: {e}", flush=True)
        client.send_message(chat_jid, f"*⚠️ تعذر تحميل الصورة، حاول مرة أخرى بأمر {p}تحدي*")

def check_answer(client, message, msg_text):
    chat_jid = message.Info.MessageSource.Chat
    chat_id = str(chat_jid.User)
    sender_id = message.Info.MessageSource.Sender.User

    if chat_id not in ACTIVE_CHALLENGES:
        return False

    correct_ans = normalize_arabic(ACTIVE_CHALLENGES[chat_id]["answer"])
    user_ans = normalize_arabic(msg_text)

    if user_ans == correct_ans:
        original_ans = ACTIVE_CHALLENGES.pop(chat_id)["answer"]
        SCORES[sender_id] = SCORES.get(sender_id, 0) + 1
        points = SCORES[sender_id]

        win_msg = (
            f"*🎉 إجابة صحيحة وممتازة! 🎉*\n\n"
            f"*🏆 الفائز:* @{sender_id}\n"
            f"*✅ الإجابة:* *{original_ans}*\n"
            f"*⭐ رصيد نقاطك:* `{points} نقطة`\n\n"
            f"*🔥 لبدء تحدي جديد اكتب:* `{getattr(config, 'PREFIX', '.')}تحدي`"
        )
        client.send_message(chat_jid, win_msg)
        return True
    return False
        
