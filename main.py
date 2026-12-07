@client.event(MessageEv)
def on_message(client: NewClient, message: MessageEv):
    try:
        msg_obj = message.Message.deviceSentMessage.message if message.Message.HasField("deviceSentMessage") else message.Message
        raw_str = str(msg_obj)
        print("🔍 RAW:", raw_str[:300].replace("\n", " "), flush=True)

        # التقاط ضغطة زر حركة البوت أو حركة القائمة المنسدلة مباشرة
        if "🤖 حركة البوت" in raw_str or "حركة_البوت" in raw_str:
            if "حركة_البوت" in commands:
                commands["حركة_البوت"](client, message, [])
            return

        if "🏳️ انسحاب" in raw_str or "انسحاب_شطرنج" in raw_str:
            if "انسحاب_شطرنج" in commands:
                commands["انسحاب_شطرنج"](client, message, [])
            return

        # التقاط الحركة سواء جاءت بصيغة (نقل g1h3) أو بصيغة (G1 ➔ H3)
        m_uci = re.search(r'نقل\s+([a-h][1-8][a-h][1-8][q]?)', raw_str)
        if m_uci and "نقل" in commands:
            commands["نقل"](client, message, [m_uci.group(1)])
            return

        m_arrow = re.search(r'([A-H][1-8])\s*➔\s*([A-H][1-8])', raw_str)
        if m_arrow and "نقل" in commands:
            uci = (m_arrow.group(1) + m_arrow.group(2)).lower()
            commands["نقل"](client, message, [uci])
            return

        if message.Info.MessageSource.IsFromMe:
            if any(k in raw_str for k in ["DOUHA BOT", "𝐃𝐎𝐔𝐇𝐀 𝐁𝐎𝐓", "نـداء جـمـاعـي", "POWERED BY DOUHA", "لوحة تحكم الشطرنج"]):
                return

        if "قائمة الأوامر" in raw_str or "btn_all_cmds" in raw_str:
            if "menu" in commands:
                commands["menu"](client, message, ["btn_all_cmds"])
            return

        chat_jid, sender_jid, msg_id = message.Info.MessageSource.Chat, message.Info.MessageSource.Sender, message.Info.ID
        is_grp = message.Info.MessageSource.IsGroup
        owners = set(getattr(config, "OWNERS", []) + [config.OWNER_NUMBER, "212710330160", "212773132676", "92337753616410"])
        is_owner = (sender_jid.User in owners) or message.Info.MessageSource.IsFromMe
        settings = get_group_settings(str(chat_jid.User)) if is_grp else {}

        if is_grp and not is_owner and settings.get("منع_جهات", False):
            if msg_obj.HasField("contactMessage") or msg_obj.HasField("contactsArrayMessage"):
                try:
                    client.revoke_message(chat_jid, sender_jid, msg_id)
                    client.send_message(chat_jid, f"*⚠️ ممنوع إرسال جهات الاتصال يا @{sender_jid.User}!*")
                except Exception:
                    pass
                return

        msg_text = msg_obj.conversation or (msg_obj.extendedTextMessage.text if msg_obj.HasField("extendedTextMessage") else "")
        if not msg_text and msg_obj.HasField("imageMessage"):
            msg_text = msg_obj.imageMessage.caption
        if not msg_text and msg_obj.HasField("videoMessage"):
            msg_text = msg_obj.videoMessage.caption
        msg_text = (msg_text or "").strip()
        if not msg_text:
            return

        if is_grp:
            if not settings.get("البوت", True) and not (is_owner and msg_text.startswith(f"{config.PREFIX}تفعيل")):
                return
            if not is_owner:
                if settings.get("منع_وهمي", False) and any(n.startswith(FAKE_PREFIXES) for n in re.findall(r'(?:\+|00)(\d{7,15})', msg_text.replace(" ", ""))):
                    try:
                        client.revoke_message(chat_jid, sender_jid, msg_id)
                        client.send_message(chat_jid, f"*⚠️ ممنوع إرسال أرقام وهمية يا @{sender_jid.User}!*")
                    except Exception:
                        pass
                    return
                if settings.get("مضاد_الروابط", False) and any(b in msg_text.lower() for b in ["http://", "https://", "www.", "https://whatsapp.com", "wa.me/", "t.me/", "bit.ly/", "tinyurl.com"]):
                    try:
                        client.revoke_message(chat_jid, sender_jid, msg_id)
                        client.send_message(chat_jid, f"*⚠️ ممنوع إرسال الروابط يا @{sender_jid.User}!*")
                    except Exception:
                        pass
                    return

        if msg_text.startswith(config.PREFIX):
            args = msg_text[len(config.PREFIX):].split()
            if args and args[0].lower() in commands:
                commands[args[0].lower()](client, message, args[1:])
                return

        for mod in loaded_modules:
            if hasattr(mod, "check_answer") and mod.check_answer(client, message, msg_text):
                return
    except Exception as err:
        print(f"🚨 خطأ في الرسالة: {err}", flush=True)

load_plugins()
client.connect()
                    
