import os
import requests
import yt_dlp
from neonize.client import NewClient
from neonize.events import MessageEv, ConnectedEv, PairStatusEv
from neonize.utils import log

# --- إعدادات البوت (عدلها هنا بسهولة) ---
BOT_NAME = "Douha Bot"
OWNER_NUMBER = "212600000000"  # ضع رقم المطور هنا بدون +
OWNER_NAME = "Douha Developer"
PREFIX = "."

# إنشاء عميل البوت وحفظ الجلسة في قاعدة بيانات sqlite
client = NewClient("douha_session.sqlite3")

@client.event(ConnectedEv)
def on_connected(_: NewClient, __: ConnectedEv):
    print(f"\n✅ بنجاح! {BOT_NAME} متصل وشغال الآن على الاستضافة.")

@client.event(PairStatusEv)
def on_pair_status(_: NewClient, message: PairStatusEv):
    print(f"🔗 حالة الربط: تم ربط الرقم {message.ID.User} بنجاح!")

# دالة تحميل الفيديوهات عبر yt-dlp
def download_video(url: str) -> str:
    output_path = "downloaded_video.mp4"
    if os.path.exists(output_path):
        os.remove(output_path)

    ydl_opts = {
        'format': 'best[ext=mp4]/best',
        'outtmpl': output_path,
        'quiet': True,
        'no_warnings': True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])
    return output_path

@client.event(MessageEv)
def on_message(client: NewClient, message: MessageEv):
    # استخراج نص الرسالة
    msg_text = (
        message.Message.conversation or
        message.Message.extendedTextMessage.text or
        message.Message.imageMessage.caption or
        message.Message.videoMessage.caption or ""
    ).strip()

    if not msg_text.startswith(PREFIX):
        return

    chat_jid = message.Info.MessageSource.Chat
    args = msg_text[len(PREFIX):].split()
    command = args[0].lower() if args else ""

    # 1. أمر القائمة الرئيسية (الأوامر)
    if command in ["menu", "اوامر", "الاوامر"]:
        menu_text = (
            f"👋 مرحباً بك في *{BOT_NAME}*\n\n"
            f"📌 *قائمة الأوامر المتاحة:*\n"
            f"🔹 *{PREFIX}مطور* : عرض بطاقة جهة اتصال المطور\n"
            f"🔹 *{PREFIX}فيديو* [الرابط] : تحميل فيديو (تيك توك، يوتيوب، فيسبوك...)\n"
            f"🔹 *{PREFIX}بنج* : فحص سرعة استجابة البوت\n\n"
            f"💡 _أرسل الأمر متبوعاً بالطلب مباشرة._"
        )
        client.send_message(chat_jid, menu_text)

    # 2. أمر المطور (إرسال جهة اتصال vCard)
    elif command in ["owner", "مطور", "المطور"]:
        vcard = (
            "BEGIN:VCARD\n"
            "VERSION:3.0\n"
            f"FN:{OWNER_NAME}\n"
            f"ORG:{BOT_NAME};\n"
            f"TEL;type=CELL;type=VOICE;waid={OWNER_NUMBER}:+{OWNER_NUMBER}\n"
            "END:VCARD"
        )
        client.send_contact(chat_jid, OWNER_NAME, vcard)

    # 3. أمر تحميل الفيديوهات
    elif command in ["video", "فيديو", "تحميل"]:
        if len(args) < 2:
            client.send_message(chat_jid, f"❌ يرجى وضع رابط الفيديو بعد الأمر.\nمثال: `{PREFIX}فيديو https://tiktok.com...`")
            return

        video_url = args[1]
        client.send_message(chat_jid, "⏳ جاري تحميل الفيديو، يرجى الانتظار...")

        try:
            file_path = download_video(video_url)
            client.send_video(
                chat_jid,
                file_path,
                caption=f"✅ تم التحميل بنجاح بواسطة *{BOT_NAME}*"
            )
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception as e:
            print(f"خطأ في التحميل: {e}")
            client.send_message(chat_jid, "⚠️ تعذر تحميل الفيديو. تأكد من أن الرابط صحيح وعام.")

    # 4. أمر فحص السرعة
    elif command in ["ping", "بنج"]:
        client.send_message(chat_jid, f"🚀 *{BOT_NAME}* شغال بسرعة فائقة!")

if __name__ == "__main__":
    # التحقق مما إذا كان هناك جلسة محفوظة أم يحتاج لربط رقم جديد
    if not os.path.exists("douha_session.sqlite3"):
        phone = input("\n📱 أدخل رقم الهاتف للربط مع رمز الدولة (مثال: 212600000000): ").strip()
        clean_phone = "".join(filter(str.isdigit, phone))
        print("⏳ جاري توليد كود الربط...")
        client.PairPhone(clean_phone, show_push_notification=True)
    else:
        client.connect()

