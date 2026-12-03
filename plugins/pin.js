const axios = require('axios');
const cheerio = require('cheerio');

// ذاكرة لحفظ الصور المرسلة مسبقاً ومنع تكرارها نهائياً
global.sentPinUrls = global.sentPinUrls || new Set();

module.exports = {
    name: 'pin',
    aliases: ['بنترست', 'pinterest', 'بنتريست'],
    async execute(sock, m, args, remoteJid) {
        const query = args.join(' ').trim();
        if (!query) {
            return await sock.sendMessage(
                remoteJid,
                { text: '⚠️ *يرجى كتابة اسم الشخصية للبحث في بنترست.*\nمثال: `.pin gabimaru`' },
                { quoted: m }
            );
        }

        await sock.sendMessage(
            remoteJid,
            { text: '🔍 *جاري جلب 10 صور جديدة ومختلفة لـ:* ' + query },
            { quoted: m }
        );

        try {
            // اختيار نقطة بداية عشوائية في نتائج البحث لضمان صور جديدة في كل طلب
            const randomOffset = Math.floor(Math.random() * 50) + 1;

            const targetUrl = new URL('images/search', 'https://bing.com');
            targetUrl.searchParams.set('q', query + ' pinterest');
            targetUrl.searchParams.set('form', 'HDRSC2');
            targetUrl.searchParams.set('first', String(randomOffset));

            const response = await axios.get(targetUrl.href, {
                headers: {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                }
            });

            const $ = cheerio.load(response.data);
            const rawImages = [];

            $('a.iusc').each((i, el) => {
                const mAttr = $(el).attr('m');
                if (mAttr) {
                    try {
                        const data = JSON.parse(mAttr);
                        if (data && data.murl && data.murl.startsWith('http')) {
                            rawImages.push(data.murl);
                        }
                    } catch (e) {}
                }
            });

            // إزالة الروابط المكررة داخل نفس البحث + استبعاد الصور التي أُرسلت لك سابقاً
            const uniqueNewImages = [...new Set(rawImages)].filter(url => !global.sentPinUrls.has(url));

            // إذا نفدت كل الصور الجديدة في الذاكرة، نعيد تصفير الذاكرة لهذا البحث
            const poolToUse = uniqueNewImages.length >= 10 ? uniqueNewImages : [...new Set(rawImages)];

            const pinImages = poolToUse.filter(url => url.includes('pinimg.com'));
            const finalPool = pinImages.length >= 10 ? pinImages : poolToUse;

            if (finalPool.length === 0) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *لم يتم العثور على صور لهذا البحث، جرب كلمات أخرى.*' },
                    { quoted: m }
                );
            }

            // خلط النتائج عشوائياً لإرسال 10 صور مختلفة
            const shuffled = finalPool.sort(() => 0.5 - Math.random());
            let sentCount = 0;

            for (const imgUrl of shuffled) {
                if (sentCount >= 10) break;

                try {
                    const imgRes = await axios.get(imgUrl, {
                        responseType: 'arraybuffer',
                        timeout: 8000
                    });
                    const imgBuffer = Buffer.from(imgRes.data, 'binary');

                    // تسجيل الرابط في الذاكرة حتى لا يتكرر مستقبلاً
                    global.sentPinUrls.add(imgUrl);

                    sentCount++;
                    await sock.sendMessage(
                        remoteJid,
                        {
                            image: imgBuffer,
                            caption: '📌 *(' + sentCount + '/10)* ' + query
                        },
                        { quoted: sentCount === 1 ? m : undefined }
                    );

                    await new Promise(resolve => setTimeout(resolve, 500));
                } catch (imgErr) {
                    continue;
                }
            }

        } catch (error) {
            console.error('خطأ Pinterest:', error.message);
            await sock.sendMessage(
                remoteJid,
                { text: '❌ *حدث خطأ أثناء جلب الصور، حاول مرة أخرى.*' },
                { quoted: m }
            );
        }
    }
};
