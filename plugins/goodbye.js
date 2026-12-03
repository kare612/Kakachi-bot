module.exports = {
    name: 'goodbye',
    aliases: ['وداع', 'الوداع', 'تفعيل_الوداع'],
    async execute(sock, m, args, remoteJid) {
        // ربط حدث الوداع التلقائي مرة واحدة فقط عند استخدام الأمر أو تحميله
        if (!global.goodbyeListenerAttached) {
            global.goodbyeListenerAttached = true;

            sock.ev.on('group-participants.update', async (anu) => {
                try {
                    const { id, participants, action } = anu;
                    if (action !== 'remove') return;

                    if (global.goodbyeDisabled && global.goodbyeDisabled[id]) return;

                    const metadata = await sock.groupMetadata(id);
                    const groupName = metadata.subject;

                    for (const userJid of participants) {
                        const userNumber = userJid.split('@')[0];

                        // جلب صورة البروفايل الشخصية للعضو المغادر
                        let ppUrl;
                        try {
                            ppUrl = await sock.profilePictureUrl(userJid, 'image');
                        } catch {
                            ppUrl = 'https://ibb.co';
                        }

                        const goodbyeText =
                            '🌑 ───『 *وداعـاً يـا صـاحـب الـظـلال* 』─── 🌑\n\n' +
                            '👤 *العضو المغادر:* @' + userNumber + '\n' +
                            '🏰 *المجموعة:* ' + groupName + '\n\n' +
                            '🕯️ *لقد غادر هذا المكان... نتمنى له التوفيق أينما حلّ!* 🕯️';

                        await sock.sendMessage(id, {
                            image: { url: ppUrl },
                            caption: goodbyeText,
                            mentions: [userJid]
                        });
                    }
                } catch (err) {
                    console.error('خطأ في رسالة الوداع:', err.message);
                }
            });
        }

        // التحكم بالتفعيل والتعطيل في المجموعة
        if (!remoteJid.endsWith('@g.us')) {
            return await sock.sendMessage(
                remoteJid,
                { text: '❌ *هذا الأمر يعمل داخل المجموعات فقط.*' },
                { quoted: m }
            );
        }

        global.goodbyeDisabled = global.goodbyeDisabled || {};
        const option = args[0]?.toLowerCase();

        if (option === 'off' || option === 'تعطيل' || option === 'ايقاف') {
            global.goodbyeDisabled[remoteJid] = true;
            return await sock.sendMessage(
                remoteJid,
                { text: '🔕 *تم تعطيل رسائل الوداع في هذه المجموعة.*' },
                { quoted: m }
            );
        } else {
            global.goodbyeDisabled[remoteJid] = false;
            return await sock.sendMessage(
                remoteJid,
                { text: '🔔 *تم تفعيل الوداع التلقائي بصورة البروفايل في هذه المجموعة!*' },
                { quoted: m }
            );
        }
    }
};
