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
                { text: '🔍 *جاري جلب 10 صور لـ "' + text + '"...*' },
                { quoted: m }
            );

            // تم تصحيح الرابط ليشير إلى واجهة البحث JSON الخاصة بـ Reddit
            const response = await axios.get('https://reddit.com', {
                params: {
                    q: text,
                    limit: 50, // زيادة الحد لزيادة فرصة العثور على 10 صور صالحة
                    include_over_18: 'off',
                    type: 'link',
                    sort: 'relevance'
                },
                headers: {
                    'User-Agent': 'NodeJS:WhatsAppBot:v1.0.0 (by /u/whatsapp_bot_dev)'
                }
            });

            const posts = response.data?.data?.children || [];
            const imageUrls = [];

            for (const post of posts) {
                const data = post.data;
                if (!data) continue;

                // 1. جلب الصور المباشرة (jpg, jpeg, png)
                const directUrl = data.url_overridden_by_dest || data.url;
                if (directUrl && /\.(jpg|jpeg|png)$/i.test(directUrl)) {
                    imageUrls.push(directUrl);
                } 
                // 2. جلب الصور من ألبومات ريديت (Reddit Galleries)
                else if (data.is_gallery && data.media_metadata) {
                    const mediaIds = Object.keys(data.media_metadata);
                    for (const id of mediaIds) {
                        const media = data.media_metadata[id];
                        if (media?.status === 'valid' && media?.s?.u) {
                            // تنظيف الرابط من رموز HTML
                            const cleanUrl = media.s.u.replace(/&amp;/g, '&');
                            imageUrls.push(cleanUrl);
                        }
                    }
                }
            }

            // إزالة الروابط المكررة وأخذ أول 10 صور
            const uniqueImages = [...new Set(imageUrls)].slice(0, 10);

            if (uniqueImages.length === 0) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *لم أجد صوراً مطابقة لبحثك، جرب كلمة أخرى بالإنجليزية.*' },
                    { quoted: m }
                );
            }

            for (let i = 0; i < uniqueImages.length; i++) {
                try {
                    await sock.sendMessage(
                        remoteJid,
                        {
                            image: { url: uniqueImages[i] },
                            caption: '🖼️ *(' + (i + 1) + '/' + uniqueImages.length + ')* - ' + text
                        },
                        { quoted: m }
                    );
                    // مهلة زمنية لتجنب حظر رقم البوت في واتساب
                    await new Promise(resolve => setTimeout(resolve, 1500));
                } catch {
                    continue;
                }
            }

        } catch (error) {
            await sock.sendMessage(
                remoteJid,
                { text: '❌ *تعذر جلب الصور حالياً (' + error.message + ').*' },
                { quoted: m }
            );
        }
    }
};
                        
