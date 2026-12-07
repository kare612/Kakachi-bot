import io
import textwrap
import random
from PIL import Image, ImageDraw, ImageFont
import config

COMMANDS = ["سيرة", "السيرة", "سيرة_نبوية", "غزوة", "قصة_نبي", "صحابي"]

SEERAH_EVENTS = [
    {
        "title": "1. المولد النبوي الشريف (عام الفيل)",
        "text": "وُلد سيدنا محمد ﷺ في مكة المكرمة يوم الاثنين 12 ربيع الأول في عام الفيل، يتيماً فقد توفي أبوه عبد الله قبل ولادته، وتولت أمه آمنة بنت وهب وجده عبد المطلب رعايته."
    },
    {
        "title": "2. الرضاعة في بني سعد وشق الصدر",
        "text": "أُرسل النبي ﷺ إلى بادية بني سعد لترضعه حليمة السعدية، فحلت البركة في ديارها، وهناك وقعت حادثة شق الصدر وتطهير قلبه الشريف وهو في الرابعة من عمره."
    },
    {
        "title": "3. الصادق الأمين وحلف الفضول",
        "text": "اشتهر النبي ﷺ في شبابه بصدقه وأمانته حتى لقبته قريش بالصادق الأمين، وشارك في حلف الفضول لنصرة المظلوم في مكة، وعمل في رعي الغنم ثم التجارة للسيدة خديجة رضي الله عنها."
    },
    {
        "title": "4. نزول الوحي في غار حراء",
        "text": "في شهر رمضان وعند بلوغه الأربعين، نزل عليه جبريل عليه السلام في غار حراء بأول آيات القرآن: ﴿ اقْرَأْ بِاسْمِ رَبِّكَ الَّذِي خَلَقَ ﴾، فكانت السيدة خديجة أول من آمن به وصدّقه."
    },
    {
        "title": "5. الدعوة السرية ثم الجهرية",
        "text": "استمرت الدعوة سراً ثلاث سنوات في دار الأرقم بن أبي الأرقم، ثم أمره الله بالجهر بالدعوة: ﴿ فَاصْدَعْ بِمَا تُؤْمَرُ ﴾، فواجه النبي ﷺ وأصحابه أذى قريش بصبر وثبات."
    },
    {
        "title": "6. عام الحزن والإسراء والمعراج",
        "text": "بعد وفاة عمه أبي طالب وزوجته خديجة رضي الله عنها، أكرم الله نبيه برحلة الإسراء من المسجد الحرام إلى المسجد الأقصى ثم المعراج إلى السماوات العلا حيث فُرضت الصلوات الخمس."
    },
    {
        "title": "7. الهجرة النبوية وبناء الدولة",
        "text": "هاجر النبي ﷺ مع صاحبه أبي بكر الصديق إلى المدينة المنورة، فاستقبله الأنصار بالترحاب، وبنى المسجد النبوي، وآخى بين المهاجرين والأنصار، ووضع وثيقة المدينة."
    },
    {
        "title": "8. غزوة بدر الكبرى (يوم الفرقان)",
        "text": "في 17 رمضان من السنة الثانية للهجرة، نصر الله النبي ﷺ و313 من أصحابه نصراً مؤزراً على جيش قريش رغم قلة عددهم وعدتهم، فكانت فرقاناً بين الحق والباطل."
    },
    {
        "title": "9. صلح الحديبية وفتح مكة",
        "text": "في السنة السادسة للهجرة عُقد صلح الحديبية الذي سماه الله فتحاً مبيناً، وفي رمضان من السنة الثامنة دخل النبي ﷺ مكة فاتحاً متواضعاً وعفا عن أهلها قائلاً: «اذهبوا فأنتم الطلقاء»."
    },
    {
        "title": "10. حجة الوداع ووفاته ﷺ",
        "text": "في السنة العاشرة للهجرة حج النبي ﷺ حجة الوداع وألقى خطبته الجامعة في عرفة، ثم توفي ﷺ في 12 ربيع الأول سنة 11 هـ بعد أن أتمّ الرسالة وأدى الأمانة."
    }
]

PROPHETS_STORIES = [
    {
        "title": "سيدنا نوح عليه السلام",
        "text": "دعا قومه 950 عاماً إلى عبادة الله وحده، فلما أصروا على الكفر أمره الله بصنع السفينة، فأنجاه الله ومن آمن معه من الطوفان العظيم."
    },
    {
        "title": "سيدنا إبراهيم عليه السلام",
        "text": "خليل الرحمن وأبو الأنبياء، حطّم الأصنام وألقاه قومه في النار فجعلها الله برداً وسلاماً عليه، وبنى الكعبة المشرفة مع ابنه إسماعيل عليه السلام."
    },
    {
        "title": "سيدنا يوسف عليه السلام",
        "text": "ألقاه إخوته في البئر حسداً، فبيع في مصر وسُجن ظلماً، ثم مكّنه الله وجعله على خزائن الأرض، فعفا عن إخوته قائلاً: «لا تثريب عليكم اليوم يغفر الله لكم»."
    },
    {
        "title": "سيدنا موسى عليه السلام",
        "text": "كليم الله، أرسله الله إلى فرعون لينقذ بني إسرائيل، فأيده الله بالعصا واليد البيضاء، وفلق له البحر فانجى المؤمنين وأغرق فرعون وجنوده."
    },
    {
        "title": "سيدنا يونس عليه السلام",
        "text": "خرج مغاضباً قبل أن يأذن له ربه فالتقمه الحوت في ظلمات البحر، فنادى ربه: ﴿ لَّا إِلَٰهَ إِلَّا أَنتَ سُبْحَانَكَ إِنِّي كُنتُ مِنَ الظَّالِمِينَ ﴾ فنجّاه الله وآمن قومه."
    }
]

SAHABA_INFO = [
    {
        "title": "أبو بكر الصديق رضي الله عنه",
        "text": "أول من آمن من الرجال، ورفيق النبي ﷺ في الهجرة والغار، وأول الخلفاء الراشدين، أنفق ماله كله في سبيل الله وجمع القرآن الكريم."
    },
    {
        "title": "عمر بن الخطاب رضي الله عنه",
        "text": "الفاروق الذي فرّق الله به بين الحق والباطل، أعزّ الله بإسلامه المسلمين، وفي خلافته اتسعت الفتوحات الإسلامية واشتهر بعدله وحكمته."
    },
    {
        "title": "عثمان بن عفان رضي الله عنه",
        "text": "ذو النورين، جهّز جيش العسرة واشترى بئر رومة للمسلمين، وفي عهده جمع الناس على مصحف واحد (المصحف العثماني)."
    },
    {
        "title": "علي بن أبي طالب رضي الله عنه",
        "text": "ابن عم النبي ﷺ وزوج ابنته فاطمة، وأول من آمن من الصبيان، اشتهر بشجاعته الفائقة وبلاغته وعلمه الغزير."
    }
]

def create_seerah_card(title, body_text, footer_text="موسوعة السيرة النبوية • DOUHA BOT"):
    width, height = 820, 480
    img = Image.new("RGB", (width, height), (28, 22, 16))
    draw = ImageDraw.Draw(img)

    # إطار ذهبي مزدوج
    draw.rectangle([15, 15, width - 15, height - 15], outline=(212, 175, 55), width=4)
    draw.rectangle([26, 26, width - 26, height - 26], outline=(160, 125, 45), width=2)

    # شريط العنوان
    draw.rectangle([80, 40, width - 80, 92], fill=(52, 40, 28), outline=(212, 175, 55), width=2)

    try:
        title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 23)
        body_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
        footer_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
    except Exception:
        title_font = ImageFont.load_default()
        body_font = ImageFont.load_default()
        footer_font = ImageFont.load_default()

    draw.text((width // 2, 66), title, fill=(255, 223, 100), font=title_font, anchor="mm")

    wrapped_lines = textwrap.wrap(body_text, width=46)
    if len(wrapped_lines) > 7:
        wrapped_lines = wrapped_lines[:6] + [wrapped_lines[6] + "..."]

    start_y = height // 2 - (len(wrapped_lines) * 36) // 2 + 12
    for idx, line in enumerate(wrapped_lines):
        draw.text((width // 2, start_y + idx * 38), line, fill=(248, 244, 235), font=body_font, anchor="mm")

    draw.text((width // 2, height - 46), footer_text, fill=(212, 175, 55), font=footer_font, anchor="mm")

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return buf.getvalue()

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    p = getattr(config, "PREFIX", ".")

    msg_obj = message.Message
    if msg_obj.HasField("deviceSentMessage"):
        msg_obj = msg_obj.deviceSentMessage.message

    raw_text = msg_obj.conversation or (msg_obj.extendedTextMessage.text if msg_obj.HasField("extendedTextMessage") else "")
    cmd = raw_text.strip()[len(p):].split()[0].lower()

    # 1. قسم السيرة النبوية (يدعم الاختيار بالرقم من 1 إلى 10 أو عشوائي)
    if cmd in ["سيرة", "السيرة", "سيرة_نبوية", "غزوة"]:
        if args and args[0].isdigit():
            idx = int(args[0]) - 1
            if 0 <= idx < len(SEERAH_EVENTS):
                item = SEERAH_EVENTS[idx]
            else:
                client.send_message(chat_jid, f"*⚠️ اختر رقماً من 1 إلى {len(SEERAH_EVENTS)}، مثال:* `{p}سيرة 1`")
                return
        else:
            item = random.choice(SEERAH_EVENTS)

        card = create_seerah_card(item["title"], item["text"], "السيرة النبوية العطرة ﷺ")
        caption = (
            f"*🕌 {item['title']}*\n\n"
            f"{item['text']}\n\n"
            f"*💡 لقراءة محطة محددة اكتب:* `{p}سيرة 1` إلى `{len(SEERAH_EVENTS)}`"
        )
        client.send_image(chat_jid, card, caption=caption)

    # 2. قصص الأنبياء عليهم السلام
    elif cmd == "قصة_نبي":
        item = random.choice(PROPHETS_STORIES)
        card = create_seerah_card(item["title"], item["text"], "قصص الأنبياء عليهم السلام")
        caption = f"*📖 {item['title']}*\n\n{item['text']}"
        client.send_image(chat_jid, card, caption=caption)

    # 3. سيرة الصحابة رضي الله عنهم
    elif cmd == "صحابي":
        item = random.choice(SAHABA_INFO)
        card = create_seerah_card(item["title"], item["text"], "سير الصحابة الكرام رضي الله عنهم")
        caption = f"*⭐ {item['title']}*\n\n{item['text']}"
        client.send_image(chat_jid, card, caption=caption)
