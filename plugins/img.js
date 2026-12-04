module.exports = {
    name: 'img',
    aliases: ['image', 'صورة'],
    async execute(sock, m, args, remoteJid) {
        try {
            const text = args.join(' ').trim();
            if (!text) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '⚠️ *يرجى كتابة اسم الصورة بعد الأمر.*\nمثال: `.img Naruto`' },
                    { quoted: m }
                );
            }

            await sock.sendMessage(
                remoteJid,
                { text: `🔍 *جاري البحث عن صورة: ${text}...*` },
                { quoted: m }
            );

            const url = `https://bing.com{encodeURIComponent(text)}&first=0&count=10&adlt=off`;
            const res = await fetch(url, {
                headers: {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                }
            });

            if (!res.ok) throw new Error('فشل الاتصال');

            const html = await res.text();
            const matches = [...html.matchAll(/murl&quot;:&quot;(https?:\/\/[^&]+\.(?:jpg|jpeg|png|webp))&quot;/gi)];
            const uniqueUrls = [...new Set(matches.map(match => match[1]))];

            if (!uniqueUrls.length) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *لم أجد صورة مطابقة لبحثك.*' },
                    { quoted: m }
                );
            }

            await sock.sendMessage(
                remoteJid,
                {
                    image: { url: uniqueUrls[0] },
                    caption: `🖼️ *نتيجة البحث عن:* ${text}`
                },
                { quoted: m }
            );

        } catch (error) {
            await sock.sendMessage(
                remoteJid,
                { text: `❌ *تعذر جلب الصورة حالياً (${error.message}).*` },
                { quoted: m }
            );
        }
    }
};
                    
