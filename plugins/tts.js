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

        const isArabic = /[\u0600-\u06FF]/.test(text);
        const voice = isArabic ? 'ar-SA-HamedNeural' : 'en-US-ChristopherNeural';

        const safeText = text.replace(/["'\\$`]/g, '');
        const timestamp = Date.now();
        const rawMp3 = path.join(__dirname, `tts_${timestamp}.mp3`);
        const finalOgg = path.join(__dirname, `tts_${timestamp}.ogg`);

        // إنشاء الصوت ثم تحويله عبر ffmpeg إلى صيغة ogg/opus الخاصة ببصمات واتساب
        const command = `edge-tts --voice "${voice}" --text "${safeText}" --write-media "${rawMp3}" && ffmpeg -y -i "${rawMp3}" -c:a libopus -b:a 32k -ar 48000 -ac 1 "${finalOgg}"`;

        exec(command, async (error) => {
            if (error || !fs.existsSync(finalOgg)) {
                console.error('خطأ TTS/FFmpeg:', error);
                if (fs.existsSync(rawMp3)) fs.unlinkSync(rawMp3);
                if (fs.existsSync(finalOgg)) fs.unlinkSync(finalOgg);
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *تعذر معالجة الصوت، تأكد من تثبيت ffmpeg و edge-tts.*' },
                    { quoted: m }
                );
            }

            try {
                await sock.sendMessage(
                    remoteJid,
                    {
                        audio: fs.readFileSync(finalOgg),
                        mimetype: 'audio/ogg; codecs=opus',
                        ptt: true
                    },
                    { quoted: m }
                );
            } catch (sendErr) {
                console.error('خطأ إرسال الصوت:', sendErr);
            } finally {
                // تنظيف الملفات المؤقتة
                if (fs.existsSync(rawMp3)) fs.unlinkSync(rawMp3);
                if (fs.existsSync(finalOgg)) fs.unlinkSync(finalOgg);
            }
        });
    }
};
