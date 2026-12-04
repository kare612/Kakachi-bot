module.exports = {
    command: ['pin', 'pinterest'],
    category: 'download',
    description: 'جلب 10 صور من بينتريست',
    run: async (sock, m, { text }) => {
        if (!text) return m.reply('⚠️ اكتب اسم البحث بعد الأمر.\nمثال: .pin انمي');

        try {
            await m.reply(`🔍 جاري جلب 10 صور لـ "${text}"...`);

            // جلب الصور عبر API مجاني بدون مكتبات خارجية
            const res = await fetch(`https://siputzx.my.id{encodeURIComponent(text)}`);
            const json = await res.json();
            const results = json.data || [];

            if (!results.length) return m.reply('❌ لم أجد صوراً مطابقة.');

            const topTen = results.slice(0, 10);

            for (let i = 0; i < topTen.length; i++) {
                const imgUrl = topTen[i].images_url || topTen[i].image || topTen[i];
                if (typeof imgUrl === 'string' && imgUrl.startsWith('http')) {
                    await sock.sendMessage(m.chat, {
                        image: { url: imgUrl },
                        caption: `🖼️ (${i + 1}/${topTen.length}) - ${text}`
                    }, { quoted: m });

                    await new Promise(r => setTimeout(r, 2000));
                }
            }
        } catch (e) {
            m.reply('⚠️ حدث خطأ أثناء جلب الصور.');
        }
    }
};
