const axios = require('axios');

module.exports = {
    name: 'pin',
    aliases: ['pinterest', 'بينتريست', 'صور'],
    async execute(sock, m, args, remoteJid) {
        try {
            const text = args.join(' ').trim();
            if (!text) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '⚠️ *اكتب كلمة البحث بعد الأمر.*\nمثال: `.pin gabimaru`' },
                    { quoted: m }
                );
            }

            await sock.sendMessage(
                remoteJid,
                { text: `🔍 *جاري جلب 10 صور لـ "${text}"...*` },
                { quoted: m }
            );

            // البحث عبر واجهة JSON مفتوحة لا تحظر الاستضافات
            const response = await axios.get(`https://reddit.com{encodeURIComponent(text)}&limit=25`, {
                headers: { 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)' }
            });

            const posts = response.data?.data?.children || [];
            const imageUrls = posts
                .map(p => p.data?.url_overridden_by_dest || p.data?.url)
                .filter(url => url && /\.(jpg|jpeg|png)$/i.test(url));

            if (imageUrls.length === 0) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *لم أجد صوراً مطابقة لبحثك، جرب كلمة بالإنجليزية.*' },
                    { quoted: m }
                );
            }

            const topTen = imageUrls.slice(0, 10);

            for (let i = 0; i < topTen.length; i++) {
                try {
                    await sock.sendMessage(
                        remoteJid,
                        {
                            image: { url: topTen[i] },
                            caption: `🖼️ *(${i + 1}/${topTen.length})* - ${text}`
                        },
                        { quoted: m }
                    );
                    await new Promise(resolve => setTimeout(resolve, 1500));
                } catch {
                    continue;
                }
            }

        } catch (error) {
            console.error('خطأ pin:', error.message);
            await sock.sendMessage(
                remoteJid,
                { text: `❌ *تعذر جلب الصور حالياً (${error.message}).*` },
                { quoted: m }
            );
        }
    }
};
                            
