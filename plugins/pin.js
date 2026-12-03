const axios = require('axios');
const cheerio = require('cheerio');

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
            const searchUrl = ['https:', '', '://bing.com', 'images', 'search'].join('/');
            const response = await axios.get(searchUrl, {
                params: {
                    q: query + ' pinterest',
                    form: 'HDRSC2',
                    first: 1
                },
                headers: {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                }
            });

            const $ = cheerio.load(response.data);
            const images = [];

            // قراءة روابط الصور النظيفة مباشرة من خصائص عناصر Bing
            $('a.iusc').each((i, el) => {
                const mAttr = $(el).attr('m');
                if (mAttr) {
                    try {
                        const data = JSON.parse(mAttr);
                        if (data && data.murl) {
                            images.push(data.murl);
                        }
                    } catch (e) {}
                }
            });

            // تفضيل روابط بنترست الأصلية أولاً، وإن لم توجد يأخذ أي صورة عالية الدقة للبحث
            const pinImages = images.filter(url => url.includes('pinimg.com'));
            const finalPool = pinImages.length > 0 ? pinImages : images;

            if (finalPool.length === 0) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *لم يتم العثور على صور لهذا البحث، جرب كلمات أخرى.*' },
                    { quoted: m }
                );
            }

            const topImages = finalPool.slice(0, 10);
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
                { text: '❌ *حدث خطأ أثناء جلب الصورة، حاول مرة أخرى.*' },
                { quoted: m }
            );
        }
    }
};
