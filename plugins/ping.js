module.exports = {
    name: 'ping',
    aliases: ['بنج', 'سرعة', 'السرعة', 'speed'],
    async execute(sock, m, args, remoteJid) {
        try {
            const startTime = Date.now();
            const senderJid = m.key.participant || remoteJid;
            const senderNumber = senderJid.split('@')[0];

            // جلب صورة بروفايلك الشخصية
            let ppUrl;
            try {
                ppUrl = await sock.profilePictureUrl(senderJid, 'image');
            } catch {
                // صورة احتياطية في حال كانت صورة بروفايلك مخفية للخصوصية
                ppUrl = 'https://ibb.co';
            }

            // حساب مدة تشغيل البوت (Uptime)
            const uptimeSeconds = Math.floor(process.uptime());
            const hours = Math.floor(uptimeSeconds / 3600);
            const minutes = Math.floor((uptimeSeconds % 3600) / 60);
            const seconds = uptimeSeconds % 60;

            // حساب سرعة الاستجابة الفورية
            const pingSpeed = Date.now() - startTime;

            const pingText =
                '⚡ ───『 *مـقـيـاس سـرعـة الـبـوت* 』─── ⚡\n\n' +
                '👤 *المستخدم:* @' + senderNumber + '\n' +
                '🚀 *سرعة الاستجابة:* ' + pingSpeed + ' ms\n' +
                '⏱️ *مدة التشغيل:* ' + hours + 'س ' + minutes + 'د ' + seconds + 'ث\n' +
                '📡 *حالة الاتصال:* ممتازة ومستقرة ✅';

            await sock.sendMessage(
                remoteJid,
                {
                    image: { url: ppUrl },
                    caption: pingText,
                    mentions: [senderJid]
                },
                { quoted: m }
            );

        } catch (error) {
            console.error('خطأ ping:', error.message);
            await sock.sendMessage(
                remoteJid,
                { text: '❌ *حدث خطأ أثناء قياس السرعة.*' },
                { quoted: m }
            );
        }
    }
};
