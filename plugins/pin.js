const axios = require('axios');

module.exports = {
    name: 'pin',
    aliases: ['بنترست', 'pinterest', 'بنتريست'],
    async execute(sock, m, args, remoteJid) {
        const query = args.join(' ').trim();
        if (!query) {
            return await sock.sendMessage(
                remoteJid,
                { text: '⚠️ *يرجى كتابة اسم الصورة للبحث في بنترست.*\nمثال: `.pin Kakashi dark` أو `.بنترست انمي`' },
                { quoted: m }
            );
        }

        await sock.sendMessage(
            remoteJid,
            { text: '🔍 *جاري جلب الصورة من بنترست...*' },
            { quoted: m }
        );

        try {
            // البحث في بنترست عبر واجهة البحث الداخلية واستخراج روابط الصور الأصلية
            const response = await axios.get('https://pinterest.com', {
                params: {
                    source_url: '/search/pins/?q=' + encodeURIComponent(query),
                    data: JSON.stringify({
                        options: {
                            query: query,
                            scope: 'pins',
                            auto_correction_disabled: false
                        },
                        context: {}
                    })
                },
                headers: {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'X-Requested-With': 'XMLHttpRequest'
                }
            });

            const results = response.data?.resource_response?.data?.results || [];
            // جمع روابط الصور الأصلية عالية الدقة
            const images = results
                .map(item => item.images?.orig?.url || item.images?.['736x']?.url)
                .filter(Boolean);

            if (images.length === 0) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *لم يتم العثور على صور لهذا البحث، جرب كلمات أخرى.*' },
                    { quoted: m }
                );
            }

            // اختيار صورة عشوائية من أفضل 10 نتائج للتنويع في كل مرة
            const topImages = images.slice(0, 10);
            const randomImage = topImages[Math.floor(Math.random() * topImages.length)];

            await sock.sendMessage(
                remoteJid,
                {
                    image: { url: randomImage },
                    caption: '📌 *نتيجة البحث في بنترست:* ' + query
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
