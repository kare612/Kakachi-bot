const axios = require('axios');

module.exports = {
    name: 'img',
    aliases: ['image', 'صورة'],
    async execute(sock, m, args, remoteJid) {
        try {
            const text = args.join(' ').trim();
            if (!text) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '⚠️ *اكتب اسم الصورة بعد الأمر.*\nمثال: `.img Naruto`' },
                    { quoted: m }
                );
            }

            await sock.sendMessage(
                remoteJid,
                { text: '🔍 *جاري البحث عن صورة: ' + text + '...*' },
                { quoted: m }
            );

            const response = await axios.get('https://reddit.com', {
                params: {
                    q: text,
                    limit: 20,
                    include_over_18: 'off'
                },
                headers: {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                }
            });

            const posts = response.data?.data?.children || [];
            const imageUrls = posts
                .map(p => p.data?.url_overridden_by_dest || p.data?.url)
                .filter(url => url && /\.(jpg|jpeg|png)$/i.test(url));

            if (imageUrls.length === 0) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *لم أجد صورة مطابقة لبحثك.*' },
                    { quoted: m }
                );
            }

            await sock.sendMessage(
                remoteJid,
                {
                    image: { url: imageUrls[0] },
                    caption: '🖼️ *نتيجة البحث عن:* ' + text
                },
                { quoted: m }
            );

        } catch (error) {
            await sock.sendMessage(
                remoteJid,
                { text: '❌ *تعذر جلب الصورة حالياً (' + error.message + ').*' },
                { quoted: m }
            );
        }
    }
};
        
