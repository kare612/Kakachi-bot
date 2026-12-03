const axios = require('axios');

module.exports = {
    name: 'pin',
    aliases: ['بنترست', 'pinterest', 'بنتريست'],
    async execute(sock, m, args, remoteJid) {
        const query = args.join(' ').trim();
        if (!query) {
            return await sock.sendMessage(
                remoteJid,
                { text: '⚠️ *يرجى كتابة اسم الصورة للبحث في بنترست.*\nمثال: `.pin gabimaru`' },
                { quoted: m }
            );
        }

        await sock.sendMessage(
            remoteJid,
            { text: '🔍 *جاري جلب الصورة من بنترست...*' },
            { quoted: m }
        );

        try {
            // البحث المباشر في الصور المرفوعة على خوادم بنترست (://pinimg.com) بدون كوكيز
            const searchQuery = query + ' site:pinterest.com';
            const response = await axios.get('https://bing.com', {
                params: {
                    q: searchQuery,
                    first: 1,
                    count: 20,
                    adlt: 'off'
                },
                headers: {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                }
            });

            const html = response.data || '';
            // استخراج روابط صور بنترست الأصلية عالية الدقة فقط
            const regex = /https:\/\/i\.pinimg\.com\/[^"'\s\\]+?\.(?:jpg|jpeg|png|webp)/gi;
            const matches = html.match(regex) || [];

            // إزالة الروابط المكررة وتفضيل الدقة العالية
            const uniqueImages = [...new Set(matches)].filter(url => !url.includes('75x75') && !url.includes('140x'));

            if (uniqueImages.length === 0) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *لم يتم العثور على صور لهذا البحث، جرب كلمات أخرى.*' },
                    { quoted: m }
                );
            }

            // اختيار صورة عشوائية من أفضل 10 صور
            const topImages = uniqueImages.slice(0, 10);
            const randomImage = topImages[Math.floor(Math.random() * topImages.length)];

            await sock.sendMessage(
                remoteJid,
                {
                    image: { url: randomImage },
                    caption: '📌 *نتيجة بنترست:* ' + query
                },
                { quoted: m }
            );

        } catch (error) {
            console.error('خطأ Pinterest:', error.message);
            await sock.sendMessage(
                remoteJid,
                { text: '❌ *حدث خطأ أثناء جلب الصورة من بنترست، حاول مرة أخرى.*' },
                { quoted: m }
            );
        }
    }
};
