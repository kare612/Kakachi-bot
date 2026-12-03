const googleTTS = require('google-tts-api');

module.exports = {
    name: 'tts',
    aliases: ['صوت', 'انطق', 'نطق'],
    async execute(sock, m, args, remoteJid) {
        const text = args.join(' ').trim();
        if (!text) {
            return await sock.sendMessage(
                remoteJid,
                { text: '⚠️ *يرجى كتابة النص المراد تحويله لصوت.*\nمثال: `.tts مرحبا بك`' },
                { quoted: m }
            );
        }

        try {
            const isArabic = /[\u0600-\u06FF]/.test(text);
            const lang = isArabic ? 'ar' : 'en';

            // جلب الصوت كبيانات Base64 مباشرة لتجنب حظر الروابط الخارجية في واتساب
            const base64Audio = await googleTTS.getAudioBase64(text, {
                lang: lang,
                slow: false,
                host: 'https://google.com',
                timeout: 10000,
            });

            const audioBuffer = Buffer.from(base64Audio, 'base64');

            await sock.sendMessage(
                remoteJid,
                {
                    audio: audioBuffer,
                    mimetype: 'audio/mpeg',
                    ptt: true
                },
                { quoted: m }
            );
        } catch (error) {
            console.error('خطأ TTS التفصيلي:', error);
            await sock.sendMessage(
                remoteJid,
                { text: `❌ *حدث خطأ:* ${error.message}` },
                { quoted: m }
            );
        }
    }
};
