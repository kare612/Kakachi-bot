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
            // بناء الرابط باستخدام كائن URL الرسمي لتجنب تشويه المتصفح عند النسخ
            const targetUrl = new URL('images/search', 'https://bing.com');
            targetUrl.searchParams.set('q', query + ' pinterest');
            targetUrl.searchParams.set('form', 'HDRSC2');
            targetUrl.searchParams.set('first', '1');

            const response = await axios.get(targetUrl.href, {
                headers: {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                }
            });

            const $ = cheerio.load(response.data);
            const images = [];

            $('a.iusc').each((i, el) => {
                const mAttr = $(el).attr('m');
                if (mAttr) {
                    try {
                        const data = JSON.parse(mAttr);
                        if (data && data.murl && data.murl.startsWith('http')) {
                            images.push(data.murl);
                        }
                    } catch (e) {}
                }
            });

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

            // تحميل الصورة كـ Buffer لإرسالها لواتساب بسرعة وبدون أخطاء روابط
            const imgRes = await axios.get(randomImage, { responseType: 'arraybuffer' });
            const imgBuffer = Buffer.from(imgRes.data, 'binary');

            await sock.sendMessage(
                remoteJid,
                {
                    image: imgBuffer,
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
