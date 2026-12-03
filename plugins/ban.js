module.exports = {
    name: 'ban',
    aliases: ['نفي', 'حظر_بوت', 'بان'],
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
                    { text: '⚠️ *يرجى الرد (Reply) على رسالة الشخص أو عمل منشن له.*\nمثال: `.ban @الشخص`' },
                    { quoted: m }
                );
            }

            const targetNumber = targetJid.split('@')[0];

            // منع المطور من حظر نفسه بالخطأ
            if (OWNER_IDS.includes(targetNumber)) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '⚠️ *لا يمكن حظر المطور!*' },
                    { quoted: m }
                );
            }

            // إضافة الرقم إلى قائمة الحظر العامة في index.js
            global.bannedUsers = global.bannedUsers || new Set();
            global.bannedUsers.add(targetNumber);

            await sock.sendMessage(
                remoteJid,
                {
                    text: '☠️ *تم نفي المستخدم @' + targetNumber + ' من استخدام البوت بنجاح!*',
                    mentions: [targetJid]
                },
                { quoted: m }
            );

        } catch (error) {
            console.error('خطأ ban:', error.message);
            await sock.sendMessage(
                remoteJid,
                { text: '❌ *حدث خطأ أثناء تنفيذ أمر الحظر.*' },
                { quoted: m }
            );
        }
    }
};
