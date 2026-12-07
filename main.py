def get_clicked_button_id(msg, raw_str):
    try:
        if msg.HasField("interactiveResponseMessage"):
            resp = msg.interactiveResponseMessage
            if resp.HasField("nativeFlowResponseMessage"):
                ps = getattr(resp.nativeFlowResponseMessage, "paramsJson", "") or getattr(resp.nativeFlowResponseMessage, "params_json", "")
                if ps:
                    return json.loads(ps).get("id", "")
        if msg.HasField("listResponseMessage"):
            return msg.listResponseMessage.singleSelectReply.selectedRowId
        if msg.HasField("templateButtonReplyMessage"):
            return getattr(msg.templateButtonReplyMessage, "selectedId", "") or getattr(msg.templateButtonReplyMessage, "selected_id", "")
        if msg.HasField("buttonsResponseMessage"):
            return getattr(msg.buttonsResponseMessage, "selectedButtonId", "") or getattr(msg.buttonsResponseMessage, "selected_button_id", "")
    except Exception:
        pass
    if "🤖 حركة البوت" in raw_str or "حركة_البوت" in raw_str:
        return f"{config.PREFIX}حركة_البوت"
    if "🏳️ انسحاب" in raw_str or "انسحاب_شطرنج" in raw_str:
        return f"{config.PREFIX}انسحاب_شطرنج"
    m1 = re.search(r'نقل\s+([a-h][1-8][a-h][1-8][q]?)', raw_str)
    if m1:
        return f"{config.PREFIX}نقل {m1.group(1)}"
    m2 = re.search(r'تحريك:\s*([A-H][1-8])\s*➔\s*([A-H][1-8])', raw_str)
    if m2:
        return f"{config.PREFIX}نقل {(m2.group(1) + m2.group(2)).lower()}"
    return ""

@client.event(MessageEv)
def on_message(client: NewClient, message: MessageEv):
    try:
        msg_obj = message.Message.deviceSentMessage.message if message.Message.HasField("deviceSentMessage") else message.Message
        raw_str = str(msg_obj)
        clicked_id = get_clicked_button_id(msg_obj, raw_str)

        if message.Info.MessageSource.IsFromMe and not clicked_id:
            if any(k in raw_str for k in ["DOUHA BOT", "𝐃𝐎𝐔𝐇𝐀 𝐁𝐎𝐓", "نـداء جـمـاعـي", "POWERED BY DOUHA", "لوحة تحكم الشطرنج"]):
                return

        if clicked_id:
            if clicked_id == "btn_all_cmds" and "menu" in commands:
                commands["menu"](client, message, ["btn_all_cmds"])
                return
            elif clicked_id == "btn_chess" and "شطرنج" in commands:
                commands["شطرنج"](client, message, [])
                return
            elif clicked_id.startswith(config.PREFIX):
                args = clicked_id[len(config.PREFIX):].split()
                cmd = args[0].lower() if args else ""
                if cmd in commands:
                    commands[cmd](client, message, args[1:])
                return

        if "قائمة الأوامر" in raw_str or "btn_all_cmds" in raw_str:
            if "menu" in commands:
                commands["menu"](client, message, ["btn_all_cmds"])
            return

        chat_jid = message.Info.MessageSource.Chat
        sender_jid = message.Info.MessageSource.Sender
        msg_id = message.Info.ID

        if message.Info.MessageSource.IsGroup:
            gid, sid = str(chat_jid.User), sender_jid.User
            settings = get_group_settings(gid)
            owners = set(getattr(config, "OWNERS", []) + [config.OWNER_NUMBER, "212710330160", "212773132676", "92337753616410"])
            is_owner = (sid in owners) or message.Info.MessageSource.IsFromMe

            if not is_owner and settings.get("منع_جهات", False):
                if msg_obj.HasField("contactMessage") or msg_obj.HasField("contactsArrayMessage"):
                    try:
                        client.revoke_message(chat_jid, sender_jid, msg_id)
                        client.send_message(chat_jid, f"*⚠️ ممنوع إرسال جهات الاتصال في المجموعة يا @{sid}!*")
                    except Exception:
                        pass
                    return

        msg_text = msg_obj.conversation or (msg_obj.extendedTextMessage.text if msg_obj.HasField("extendedTextMessage") else "")
        if not msg_text:
            if msg_obj.HasField("imageMessage"):
                msg_text = msg_obj.imageMessage.caption
            elif msg_obj.HasField("videoMessage"):
                msg_text = msg_obj.videoMessage.caption

        msg_text = (msg_text or "").strip()
        if not msg_text:
            return

        if message.Info.MessageSource.IsGroup:
            gid, sid = str(chat_jid.User), sender_jid.User
            settings = get_group_settings(gid)
            owners = set(getattr(config, "OWNERS", []) + [config.OWNER_NUMBER, "212710330160", "212773132676", "92337753616410"])
            is_owner = (sid in owners) or message.Info.MessageSource.IsFromMe

            if not settings.get("البوت", True):
                if not (is_owner and msg_text.startswith(f"{config.PREFIX}تفعيل")):
                    return

            if not is_owner:
                if settings.get("منع_وهمي", False):
                    nums = re.findall(r'(?:\+|00)(\d{7,15})', msg_text.replace(" ", ""))
                    if any(n.startswith(FAKE_PREFIXES) for n in nums):
                        try:
                            client.revoke_message(chat_jid, sender_jid, msg_id)
                            client.send_message(chat_jid, f"*⚠️ ممنوع إرسال أرقام وهمية أو أجنبية يا @{sid}!*")
                        except Exception:
                            pass
                        return
                if settings.get("مضاد_الروابط", False):
                    bad = ["http://", "https://", "www.", "https://whatsapp.com", "wa.me/", "t.me/", "bit.ly/", "tinyurl.com"]
                    if any(b in msg_text.lower() for b in bad):
                        try:
                            client.revoke_message(chat_jid, sender_jid, msg_id)
                            client.send_message(chat_jid, f"*⚠️ ممنوع إرسال الروابط في هذه المجموعة يا @{sid}!*")
                        except Exception:
                            pass
                        return

        if msg_text.startswith(config.PREFIX):
            args = msg_text[len(config.PREFIX):].split()
            cmd = args[0].lower() if args else ""
            if cmd in commands:
                commands[cmd](client, message, args[1:])
                return

        for mod in loaded_modules:
            if hasattr(mod, "check_answer"):
                if mod.check_answer(client, message, msg_text):
                    return

    except Exception as err:
        print(f"🚨 خطأ في الرسالة: {err}", flush=True)

load_plugins()
client.connect()
            
