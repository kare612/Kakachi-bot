module.exports = {
    name: 'shutdown',
    aliases: ['ايقاف', 'إيقاف', 'اطفاء', 'إطفاء', 'توقف', 'off', 'تشغيل', 'on'],
    async execute(sock, m, args, remoteJid) {
        try {
            const OWNER_IDS = ['212715469251', '68531186057376'];
            const sender = m.key.participant || remoteJid;
            const senderNumber = sender.split('@')[0];
            const isOwner = OWNER_IDS.includes(senderNumber) || m.key.fromMe;

            // التحقق من أن المستخدم هو المطور فقط
            if (!isOwner) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *هذا الأمر مخصص للمطور فقط!*' },
                    { quoted: m }
                );
            }

            const prefix = global.botPrefix || '.';
            const body = m.message?.conversation || m.message?.extendedTextMessage?.text || '';
            const cmd = body.slice(prefix.length).trim().split(/ +/)[0].toLowerCase();

            // إذا أرسل المطور أمر التشغيل
            if (cmd === 'تشغيل' || cmd === 'on' || args[0]?.toLowerCase() === 'on') {
                global.botMode = 'public';
                return await sock.sendMessage(
                    remoteJid,
                    { text: '🔥 *تم إعادة تشغيل البوت للجميع بنجاح!*' },
                    { quoted: m }
                );
            }

            // وضع الإيقاف المؤقت (يقفل البوت عن الجميع ولا يستجيب إلا للمطور)
            global.botMode = 'private';

            await sock.sendMessage(
                remoteJid,
                { text: '💤 *تم إيقاف البوت مؤقتاً عن الجميع.*\n🕯️ *لإعادة تشغيله أرسل:* `.تشغيل` أو `.احياء`' },
                { quoted: m }
            );

        } catch (error) {
            console.error('خطأ أثناء إيقاف البوت:', error.message);
        }
    }
};
