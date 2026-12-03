const googleTTS = require('google-tts-api');

module.exports = {
    name: 'tts',
    aliases: ['صوت', 'انطق', 'نطق'],
    async execute(sock, m, args, remoteJid) {
        const text = args.join(' ').trim();
        if (!text) {
            return await sock.sendMessage(
                remoteJid,
                { text: '⚠️ *يرجى كتابة النص المراد تحويله لصوت.*\nمثال: `.tts مرحبا بك في بوت كاكاشي`' },
                { quoted: m }
            );
        }

        try {
            // تحديد اللغة تلقائياً (عربي إذا احتوى على حروف عربية، وإلا إنجليزي)
            const isArabic = /[\u0600-\u06FF]/.test(text);
            const lang = isArabic ? 'ar' : 'en';

            const url = googleTTS.getAudioUrl(text, {
                lang: lang,
                slow: false,
                host: 'https://google.com',
            });

            await sock.sendMessage(
                remoteJid,
                {
                    audio: { url: url },
                    mimetype: 'audio/mp4',
                    ptt: true // إرساله كرسالة صوتية مسجلة في واتساب
                },
                { quoted: m }
            );
        } catch (error) {
            console.error('خطأ TTS:', error);
            await sock.sendMessage(
                remoteJid,
                { text: '❌ *تعذر تحويل النص إلى صوت، تأكد أن النص أقل من 200 حرف.*' },
                { quoted: m }
            );
        }
    }
};
