const { downloadContentFromMessage } = require('@whiskeysockets/baileys');

module.exports = {
    name: 'dairy',
    aliases: ['دائري', 'دائره', 'ptv', 'تحويل'],
    async execute(sock, m, args, remoteJid) {
        try {
            // التحقق من وجود فيديو مرفق أو الرد على رسالة فيديو
            const quoted = m.message?.extendedTextMessage?.contextInfo?.quotedMessage;
            const videoMsg = m.message?.videoMessage || quoted?.videoMessage;

            if (!videoMsg) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '⚠️ *يرجى الرد (Reply) على مقطع فيديو ثم كتابة الأمر `.دائري`*' },
                    { quoted: m }
                );
            }

            await sock.sendMessage(
                remoteJid,
                { text: '⭕ *جاري تحويل الفيديو إلى فيديو دائري...*' },
                { quoted: m }
            );

            // تحميل الفيديو مباشرة من خوادم واتساب بدون روابط خارجية
            const stream = await downloadContentFromMessage(videoMsg, 'video');
            let buffer = Buffer.from([]);
            for await (const chunk of stream) {
                buffer = Buffer.concat([buffer, chunk]);
            }

            // إرسال الفيديو بصيغة فيديو دائري (ptv: true)
            await sock.sendMessage(
                remoteJid,
                {
                    video: buffer,
                    ptv: true
                },
                { quoted: m }
            );

        } catch (error) {
            console.error('خطأ في تحويل الفيديو الدائري:', error);
            await sock.sendMessage(
                remoteJid,
                { text: '❌ *حدث خطأ أثناء تحويل الفيديو، تأكد أن مدة الفيديو أقل من دقيقة.*' },
                { quoted: m }
            );
        }
    }
};
