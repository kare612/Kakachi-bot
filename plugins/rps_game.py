import io
import random
from PIL import Image, ImageDraw, ImageFont
import config

COMMANDS = ["حجر_ورقة", "rps"]

CHOICES_INFO = {
    "حجر": {"icon": "✊", "color": (217, 83, 79), "en": "ROCK"},
    "ورقة": {"icon": "✋", "color": (66, 139, 202), "en": "PAPER"},
    "مقص": {"icon": "✌️", "color": (92, 184, 92), "en": "SCISSORS"}
}

def draw_rps_card(user_choice=None, bot_choice=None, result_text="اختر حركتك للبدء!"):
    width, height = 700, 380
    img = Image.new("RGB", (width, height), (24, 28, 38))
    draw = ImageDraw.Draw(img)

    # إطار خارجي
    draw.rectangle([10, 10, width - 10, height - 10], outline=(212, 175, 55), width=4)

    try:
        title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
        icon_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 72)
        sub_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    except Exception:
        title_font = ImageFont.load_default()
        icon_font = ImageFont.load_default()
        sub_font = ImageFont.load_default()

    draw.text((195, 25), "ROCK  -  PAPER  -  SCISSORS", fill=(255, 215, 0), font=title_font)

    if not user_choice:
        # رسم بطاقة الاختيارات الثلاثة
        items = [("حجر", 120), ("ورقة", 350), ("مقص", 580)]
        for name, cx in items:
            info = CHOICES_INFO[name]
            draw.ellipse([cx - 65, 110, cx + 65, 240], fill=info["color"], outline=(255, 255, 255), width=3)
            draw.text((cx - 34, 135), info["icon"], fill=(255, 255, 255), font=icon_font)
            draw.text((cx - 42, 255), info["en"], fill=(230, 230, 230), font=sub_font)
    else:
        # رسم بطاقة المواجهة: اللاعب ضد البوت
        u_info = CHOICES_INFO[user_choice]
        b_info = CHOICES_INFO[bot_choice]

        # دائرة اللاعب
        draw.ellipse([110, 100, 250, 240], fill=u_info["color"], outline=(255, 255, 255), width=4)
        draw.text((145, 130), u_info["icon"], fill=(255, 255, 255), font=icon_font)
        draw.text((145, 252), "YOU", fill=(100, 220, 255), font=sub_font)

        # علامة VS في المنتصف
        draw.text((322, 150), "VS", fill=(255, 80, 80), font=title_font)

        # دائرة البوت
        draw.ellipse([450, 100, 590, 240], fill=b_info["color"], outline=(255, 255, 255), width=4)
        draw.text((485, 130), b_info["icon"], fill=(255, 255, 255), font=icon_font)
        draw.text((488, 252), "BOT", fill=(255, 180, 100), font=sub_font)

    # شريط النتيجة السفلي
    draw.rectangle([40, 305, width - 40, 355], fill=(40, 46, 62), outline=(120, 130, 150), width=2)
    draw.text((230, 318), result_text, fill=(255, 255, 255), font=sub_font)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return buf.getvalue()

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    p = getattr(config, "PREFIX", ".")

    if not args or args[0] not in CHOICES_INFO:
        img_bytes = draw_rps_card()
        caption = (
            "*✊ ✋ ✌️ لـعـبـة حـجـر ورقة مـقـص!*\n\n"
            "*اختر حركتك الآن عبر كتابة:*\n"
            f"• `{p}حجر_ورقة حجر`\n"
            f"• `{p}حجر_ورقة ورقة`\n"
            f"• `{p}حجر_ورقة مقص`"
        )
        client.send_image(chat_jid, img_bytes, caption=caption)
        return

    user_c = args[0]
    bot_c = random.choice(list(CHOICES_INFO.keys()))

    if user_c == bot_c:
        res_en = "DRAW! (TEADUL)"
        res_ar = "🤝 تعادل!"
    elif (user_c == "حجر" and bot_c == "مقص") or (user_c == "ورقة" and bot_c == "حجر") or (user_c == "مقص" and bot_c == "ورقة"):
        res_en = "YOU WIN! 🎉"
        res_ar = "🎉 مبروك! أنت الفائز!"
    else:
        res_en = "BOT WINS! 🤖"
        res_ar = "🤖 البوت فاز هذه المرة!"

    img_bytes = draw_rps_card(user_c, bot_c, res_en)
    caption = (
        f"*• اختيارك:* {CHOICES_INFO[user_c]['icon']} {user_c}\n"
        f"*• اختيار البوت:* {CHOICES_INFO[bot_c]['icon']} {bot_c}\n\n"
        f"*{res_ar}*"
    )
    client.send_image(chat_jid, img_bytes, caption=caption)
