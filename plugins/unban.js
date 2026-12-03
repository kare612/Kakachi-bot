module.exports = {
    name: 'unban',
    aliases: ['رفع_الحظر', 'فك_النفي', 'انبان', 'سماح'],
    async execute(sock, m, args, remoteJid) {
        try {
            const OWNER_IDS = ['212715469251', '68531186057376'];
            const sender = m.key.participant || remoteJid;
            const senderNumber = sender.split('@')[0];

            // التحقق من أن المستخدم هو المطور فقط
            if (!OWNER_IDS.includes(senderNumber) && !m.key.fromMe) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *هذا الأمر مخصص للمطور فقط!*' },
                    { quoted: m }
                );
            }

            // استخراج رقم الشخص المستهدف (من الرد أو المنشن أو الكتابة)
            const contextInfo = m.message?.extendedTextMessage?.contextInfo;
            let targetJid = contextInfo?.participant || (contextInfo?.mentionedJid && contextInfo.mentionedJid[0]);

            if (!targetJid && args[0]) {
                const cleanNum = args[0].replace(/[^0-9]/g, '');
                if (cleanNum) targetJid = cleanNum + '@s.whatsapp.net';
            }

            if (!targetJid) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '⚠️ *يرجى الرد (Reply) على رسالة الشخص أو عمل منشن له.*\nمثال: `.unban @الشخص` أو `.unban 2126XXXXXXXX`' },
                    { quoted: m }
                );
            }

            const targetNumber = targetJid.split('@')[0];
            global.bannedUsers = global.bannedUsers || new Set();

            // التحقق إذا كان الشخص محظوراً أصلاً
            if (!global.bannedUsers.has(targetNumber)) {
                return await sock.sendMessage(
                    remoteJid,
                    {
                        text: 'ℹ️ *المستخدم @' + targetNumber + ' غير محظور أصلاً!*',
                        mentions: [targetJid]
                    },
                    { quoted: m }
                );
            }

            // إزالة الرقم من قائمة الحظر
            global.bannedUsers.delete(targetNumber);

            await sock.sendMessage(
                remoteJid,
                {
                    text: '🕊️ *تم رفع النفي عن المستخدم @' + targetNumber + ' بنجاح، يمكنه استخدام البوت الآن!*',
                    mentions: [targetJid]
                },
                { quoted: m }
            );

        } catch (error) {
            console.error('خطأ unban:', error.message);
            await sock.sendMessage(
                remoteJid,
                { text: '❌ *حدث خطأ أثناء تنفيذ أمر رفع الحظر.*' },
                { quoted: m }
            );
        }
    }
};
