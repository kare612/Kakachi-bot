const { downloadContentFromMessage } = require('@whiskeysockets/baileys');

module.exports = {
    name: 'setpp',
    aliases: ['تغيير_الصورة', 'صورة_المجموعة', 'setppgc'],
    async execute(sock, m, args, remoteJid) {
        try {
            const isGroup = remoteJid.endsWith('@g.us');
            if (!isGroup) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *هذا الأمر يعمل داخل المجموعات فقط.*' },
                    { quoted: m }
                );
            }

            // التحقق من وجود صورة مرفقة أو الرد على صورة
            const quoted = m.message?.extendedTextMessage?.contextInfo?.quotedMessage;
            const imageMsg = m.message?.imageMessage || quoted?.imageMessage;

            if (!imageMsg) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '⚠️ *يرجى الرد (Reply) على صورة ثم كتابة الأمر `.setpp`*' },
                    { quoted: m }
                );
            }

            // سحب بيانات الصورة مباشرة من واتساب
            const stream = await downloadContentFromMessage(imageMsg, 'image');
            let buffer = Buffer.from([]);
            for await (const chunk of stream) {
                buffer = Buffer.concat([buffer, chunk]);
            }

            // تحديث صورة المجموعة
            await sock.updateProfilePicture(remoteJid, buffer);

            await sock.sendMessage(
                remoteJid,
                { text: '✅ *تم تغيير صورة المجموعة بنجاح!*' },
                { quoted: m }
            );

        } catch (error) {
            console.error('خطأ setpp:', error.message);
            await sock.sendMessage(
                remoteJid,
                { text: '❌ *فشل تغيير الصورة، تأكد أن البوت مشرف (Admin) في المجموعة.*' },
                { quoted: m }
            );
        }
    }
};
