module.exports = {
    name: 'pin',
    aliases: ['pinterest', 'بينتريست', 'صور'],
    async execute(sock, m, args, remoteJid) {
        try {
            const text = args.join(' ').trim();

            if (!text) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '⚠️ *يرجى كتابة كلمة البحث بعد الأمر.*\nمثال: `.pin انمي`' },
                    { quoted: m }
                );
            }

            await sock.sendMessage(
                remoteJid,
                { text: `🔍 *جاري جلب 10 صور لـ "${text}"...*` },
                { quoted: m }
            );

            // جلب الصور عبر API مجاني بدون مكتبات خارجية
            const res = await fetch(`https://siputzx.my.id{encodeURIComponent(text)}`);
            const json = await res.json();
            const results = json.data || [];

            if (!results || results.length === 0) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *لم أجد صوراً مطابقة لبحثك، جرب كلمة أخرى.*' },
                    { quoted: m }
                );
            }

            const topTen = results.slice(0, 10);

            for (let i = 0; i < topTen.length; i++) {
                const imgUrl = topTen[i].images_url || topTen[i].image || topTen[i];

                if (typeof imgUrl === 'string' && imgUrl.startsWith('http')) {
                    await sock.sendMessage(
                        remoteJid,
                        {
                            image: { url: imgUrl },
                            caption: `🖼️ *(${i + 1}/${topTen.length})* - ${text}`
                        },
                        { quoted: m }
                    );

                    // فاصل زمني ثانيتين لحماية الرقم من الحظر
                    await new Promise(resolve => setTimeout(resolve, 2000));
                }
            }

        } catch (error) {
            console.error('خطأ pin:', error.message);
            await sock.sendMessage(
                remoteJid,
                { text: '❌ *حدث خطأ أثناء جلب الصور من Pinterest.*' },
                { quoted: m }
            );
        }
    }
};
