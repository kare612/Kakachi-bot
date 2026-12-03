const axios = require('axios');

module.exports = {
    name: 'apk',
    aliases: ['تطبيق', 'app', 'تحميل_تطبيق'],
    async execute(sock, m, args, remoteJid) {
        const query = args.join(' ').trim();
        if (!query) {
            return await sock.sendMessage(
                remoteJid,
                { text: '⚠️ *يرجى كتابة اسم التطبيق بعد الأمر.*\nمثال: `.apk Facebook Lite`' },
                { quoted: m }
            );
        }

        await sock.sendMessage(
            remoteJid,
            { text: '🔍 *جاري البحث عن التطبيق وتجهيزه للتحميل...*' },
            { quoted: m }
        );

        try {
            const res = await axios.get('https://aptoide.com', {
                params: {
                    query: query,
                    limit: 5
                },
                headers: {
                    'User-Agent': 'Mozilla/5.0 (Linux; Android 13; SM-G991B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36'
                }
            });

            const apps = res.data?.datalist?.list;
            // البحث عن أول تطبيق يحتوي على رابط تحميل مباشر فعّال
            const app = apps?.find(a => a.file && a.file.path);

            if (!app) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *لم يتم العثور على رابط مباشر لهذا التطبيق، جرب اسماً آخر (مثل: CapCut أو WhatsApp).* ' },
                    { quoted: m }
                );
            }

            const appName = app.name;
            const packageName = app.package;
            const version = app.file?.vername || 'غير معروف';
            const sizeBytes = app.file?.filesize || 0;
            const sizeMB = (sizeBytes / (1024 * 1024)).toFixed(2);
            const downloadUrl = app.file.path;
            const iconUrl = app.icon;

            if (sizeBytes > 100 * 1024 * 1024) {
                return await sock.sendMessage(
                    remoteJid,
                    {
                        image: { url: iconUrl },
                        caption: '📦 *اسم التطبيق:* ' + appName + '\n📌 *الإصدار:* ' + version + '\n⚖️ *الحجم:* ' + sizeMB + ' MB\n\n⚠️ *الحجم كبير للإرسال المباشر، حمله من هنا:*\n' + downloadUrl
                    },
                    { quoted: m }
                );
            }

            await sock.sendMessage(
                remoteJid,
                {
                    image: { url: iconUrl },
                    caption: '📦 *اسم التطبيق:* ' + appName + '\n🆔 *الحزمة:* ' + packageName + '\n📌 *الإصدار:* ' + version + '\n⚖️ *الحجم:* ' + sizeMB + ' MB\n\n⏳ *جاري إرسال ملف APK، انتظر قليلاً...*'
                },
                { quoted: m }
            );

            await sock.sendMessage(
                remoteJid,
                {
                    document: { url: downloadUrl },
                    mimetype: 'application/vnd.android.package-archive',
                    fileName: appName + '.apk'
                },
                { quoted: m }
            );

        } catch (error) {
            console.error('خطأ جلب التطبيق:', error.message);
            await sock.sendMessage(
                remoteJid,
                { text: '❌ *حدث خطأ في الاتصال بالخادم، حاول مرة أخرى.*' },
                { quoted: m }
            );
        }
    }
};
