const axios = require('axios');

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

        try {
            const isArabic = /[\u0600-\u06FF]/.test(text);
            const lang = isArabic ? 'ar' : 'en';

            // إرسال البيانات عبر params لتجنب مشاكل النسخ واللصق في الرابط
            const response = await axios.get('https://googleapis.com', {
                params: {
                    ie: 'UTF-8',
                    q: text,
                    tl: lang,
                    client: 'gtx'
                },
                responseType: 'arraybuffer',
                headers: {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                }
            });

            const audioBuffer = Buffer.from(response.data, 'binary');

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
            console.error('خطأ TTS:', error.message);
            await sock.sendMessage(
                remoteJid,
                { text: '❌ *تعذر تحويل النص لصوت حالياً، تأكد أن النص أقل من 200 حرف.*' },
                { quoted: m }
            );
        }
    }
};
