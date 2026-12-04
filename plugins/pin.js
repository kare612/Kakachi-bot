const { pinterest } = require('btch-downloader');

async function handlePinCommand(sock, chatId, query) {
    if (!query) {
        await sock.sendMessage(chatId, { 
            text: '⚠️ اكتب اسم الشيء الذي تريد صوراً له بعد الأمر.\nمثال: `.pin خلفيات طبيعة`' 
        });
        return;
    }

    try {
        await sock.sendMessage(chatId, { text: `🔍 جاري جلب 10 صور لـ "${query}" من Pinterest...` });

        const results = await pinterest(query);
        const images = Array.isArray(results) ? results : (results?.result || []);

        if (!images || images.length === 0) {
            await sock.sendMessage(chatId, { text: '❌ لم أجد صوراً مطابقة لبحثك، جرب كلمة أخرى.' });
            return;
        }

        const topTen = images.slice(0, 10);

        for (let i = 0; i < topTen.length; i++) {
            const imageUrl = typeof topTen[i] === 'string' ? topTen[i] : (topTen[i].url || topTen[i].image);
            
            if (imageUrl) {
                await sock.sendMessage(chatId, {
                    image: { url: imageUrl },
                    caption: `🖼️ صورة (${i + 1}/${topTen.length}) - ${query}`
                });

                // فاصل ثانيتين بين كل صورة لحماية الرقم من الحظر
                await new Promise(resolve => setTimeout(resolve, 2000));
            }
        }

    } catch (error) {
        console.error('Pinterest Error:', error);
        await sock.sendMessage(chatId, { text: '⚠️ حدث خطأ أثناء جلب الصور من Pinterest.' });
    }
}

module.exports = { handlePinCommand };
