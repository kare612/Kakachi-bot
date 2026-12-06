import time
import config
from neonize.utils import build_jid
from neonize.utils.enum import ParticipantChange

COMMANDS = ["طرد_الكل", "kickall"]

# قائمة المطورين المسموح لهم بتنفيذ الأمر
ALLOWED_OWNERS = [
    config.OWNER_NUMBER,
    "212710330160",
    "212773132676",
    "92337753616410"
]

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    sender_jid = message.Info.MessageSource.Sender

    # التأكد أن الأمر داخل مجموعة
    if not message.Info.MessageSource.IsGroup:
        client.send_message(chat_jid, "*❌ هذا الأمر يعمل داخل المجموعات فقط.*")
        return

    # التحقق من صلاحية المطور
    owners_list = set(ALLOWED_OWNERS + getattr(config, "OWNERS", []))
    if sender_jid.User not in owners_list:
        client.send_message(chat_jid, "*❌ هذا الأمر مخصص للمطورين فقط.*")
        return

    try:
        # جلب معلومات المجموعة وقائمة المشاركين
        group_info = client.get_group_info(chat_jid)
        participants = group_info.Participants
        
        # الحصول على رقم البوت لتجنب طرد نفسه
        bot_user = client.get_me().JID.User

        members_to_kick = []

        for p in participants:
            p_user = p.JID.User
            
            # 1. استثناء المشرفين ومالك المجموعة
            if p.IsAdmin or p.IsSuperAdmin:
                continue
            
            # 2. استثناء البوت نفسه والمطورين
            if p_user == bot_user or p_user in owners_list:
                continue
            
            members_to_kick.append(p.JID)

        if not members_to_kick:
            client.send_message(chat_jid, "*ℹ️ لا يوجد أعضاء عاديون لطردهم (الجميع مشرفون).*")
            return

        client.send_message(chat_jid, f"*⏳ جاري بدء طرد {len(members_to_kick)} عضو عادي...*")

        # تنفيذ الطرد على دفعات صغيرة مع تأخير زمني لتجنب حظر رقم البوت من واتساب
        kicked_count = 0
        for member_jid in members_to_kick:
            try:
                client.update_group_participants(chat_jid, [member_jid], ParticipantChange.REMOVE)
                kicked_count += 1
                time.sleep(1.5)  # تأخير 1.5 ثانية بين كل طرد لحماية الحساب من الحظر
            except Exception as inner_e:
                print(f"⚠️ فشل طرد {member_jid.User}: {inner_e}", flush=True)

        client.send_message(chat_jid, f"*✅ تمت العملية بنجاح! تم طرد {kicked_count} عضو وبقي المشرفون فقط.*")

    except Exception as e:
        print(f"❌ خطأ في أمر طرد_الكل: {e}", flush=True)
        client.send_message(chat_jid, "*⚠️ تعذر جلب بيانات المجموعة أو طرد الأعضاء، تأكد أن البوت مشرف (Admin).*")
