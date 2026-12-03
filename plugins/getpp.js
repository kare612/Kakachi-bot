const { downloadContentFromMessage } = require('@whiskeysockets/baileys');
const Jimp = require('jimp');

module.exports = {
    name: 'setpp',
    aliases: ['تغيير_الصورة', 'صورة_المجموعة', 'setppgc'],
    async execute(sock, m, args, remoteJid) {
        try {
            if (!remoteJid.endsWith('@g.us')) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *هذا الأمر يعمل داخل المجموعات فقط.*' },
                    { quoted: m }
                );
            }

            const quoted = m.message?.extendedTextMessage?.contextInfo?.quotedMessage;
            const imageMsg = m.message?.imageMessage || quoted?.imageMessage;

            if (!imageMsg) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '⚠️ *يرجى الرد (Reply) على صورة ثم كتابة الأمر `.setpp`*' },
                    { quoted: m }
                );
            }

            // تحميل الصورة من واتساب
            const stream = await downloadContentFromMessage(imageMsg, 'image');
            let buffer = Buffer.from([]);
            for await (const chunk of stream) {
                buffer = Buffer.concat([buffer, chunk]);
            }

            // معالجة الصورة وضبط أبعادها عبر Jimp لكي يقبلها واتساب كصورة بروفايل
            const image = await Jimp.read(buffer);
            const minDim = Math.min(image.bitmap.width, image.bitmap.height);
            const cropped = image.crop(0, 0, minDim, minDim).resize(640, 640);
            const finalBuffer = await cropped.getBufferAsync(Jimp.MIME_JPEG);

            // تعيين الصورة للمجموعة
            await sock.updateProfilePicture(remoteJid, finalBuffer);

            await sock.sendMessage(
                remoteJid,
                { text: '✅ *تم تغيير صورة المجموعة بنجاح!*' },
                { quoted: m }
            );

        } catch (error) {
            console.error('خطأ setpp الحقيقي:', error);
            await sock.sendMessage(
                remoteJid,
                { text: '❌ *فشل تغيير الصورة:* ' + (error.message || 'تأكد من صلاحيات الإشراف وإعدادات المجموعة') },
                { quoted: m }
            );
        }
    }
};
