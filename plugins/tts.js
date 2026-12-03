const { exec } = require('child_process');
const fs = require('fs');
const path = require('path');

module.exports = {
    name: 'tts',
    aliases: ['صوت', 'انطق', 'نطق'],
    async execute(sock, m, args, remoteJid) {
        const text = args.join(' ').trim();
        if (!text) {
            return await sock.sendMessage(
                remoteJid,
                { text: '⚠️ *يرجى كتابة النص المراد تحويله لصوت.*\nمثال: `.صوت مرحبا بك`' },
                { quoted: m }
            );
        }

        // اختيار صوت عربي (حامد) أو إنجليزي (كريستوفر) تلقائياً
        const isArabic = /[\u0600-\u06FF]/.test(text);
        const voice = isArabic ? 'ar-SA-HamedNeural' : 'en-US-ChristopherNeural';

        // تنظيف النص من علامات التنصيص لمنع أخطاء الطرفية
        const safeText = text.replace(/["'\\$`]/g, '');
        const tempAudio = path.join(__dirname, `tts_${Date.now()}.mp3`);

        const command = `edge-tts --voice "${voice}" --text "${safeText}" --write-media "${tempAudio}"`;

        exec(command, async (error) => {
            if (error || !fs.existsSync(tempAudio)) {
                console.error('خطأ Edge-TTS:', error);
                if (fs.existsSync(tempAudio)) fs.unlinkSync(tempAudio);
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *تعذر تحويل النص لصوت، تأكد من تثبيت edge-tts في Termux.*' },
                    { quoted: m }
                );
            }

            try {
                await sock.sendMessage(
                    remoteJid,
                    {
                        audio: fs.readFileSync(tempAudio),
                        mimetype: 'audio/mpeg',
                        ptt: true
                    },
                    { quoted: m }
                );
            } catch (sendErr) {
                console.error('خطأ إرسال الصوت:', sendErr);
            } finally {
                if (fs.existsSync(tempAudio)) fs.unlinkSync(tempAudio);
            }
        });
    }
};
            
