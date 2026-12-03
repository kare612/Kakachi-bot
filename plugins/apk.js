const axios = require('axios');
const cheerio = require('cheerio');

module.exports = {
    name: 'apk',
    aliases: ['تطبيق', 'app', 'تحميل_تطبيق'],
    async execute(sock, m, args, remoteJid) {
        const query = args.join(' ').trim();
        if (!query) {
            return await sock.sendMessage(
                remoteJid,
                { text: '⚠️ *يرجى كتابة اسم التطبيق بعد الأمر.*\nمثال: `.apk WhatsApp` أو `.apk Free Fire`' },
                { quoted: m }
            );
        }

        await sock.sendMessage(
            remoteJid,
            { text: '🔍 *جاري البحث عن التطبيق وتجهيزه للتحميل...*' },
            { quoted: m }
        );

        try {
            // المحاولة الأولى: البحث عبر محاكاة تطبيق Aptoide الرسمي
            const res = await axios.get('https://aptoide.com', {
                params: {
                    query: query,
                    limit: 5
                },
                headers: {
                    'User-Agent': 'Aptoide/9.20.6.1 (Linux; Android 13; SM-G991B Build/TP1A.220624.014)',
                    'Accept': 'application/json'
                },
                timeout: 10000
            });

            const apps = res.data?.datalist?.list;
            const app = apps?.find(a => a.file && a.file.path);

            if (app) {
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
                            caption: '📦 *التطبيق:* ' + appName + '\n📌 *الإصدار:* ' + version + '\n⚖️ *الحجم:* ' + sizeMB + ' MB\n\n⚠️ *حجم التطبيق كبير للإرسال عبر واتساب، حمله مباشرة من الرابط:*\n' + downloadUrl
                        },
                        { quoted: m }
                    );
                }

                await sock.sendMessage(
                    remoteJid,
                    {
                        image: { url: iconUrl },
                        caption: '📦 *التطبيق:* ' + appName + '\n🆔 *الحزمة:* ' + packageName + '\n📌 *الإصدار:* ' + version + '\n⚖️ *الحجم:* ' + sizeMB + ' MB\n\n⏳ *جاري إرسال ملف APK...*'
                    },
                    { quoted: m }
                );

                return await sock.sendMessage(
                    remoteJid,
                    {
                        document: { url: downloadUrl },
                        mimetype: 'application/vnd.android.package-archive',
                        fileName: appName + '.apk'
                    },
                    { quoted: m }
                );
            }

            // المحاولة الثانية (البديلة): البحث في APKPure إذا لم يتوفر في المصدر الأول
            const searchRes = await axios.get('https://apkpure.net', {
                params: { q: query },
                headers: {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                }
            });

            const $ = cheerio.load(searchRes.data);
            const firstApp = $('.search-res li').first();
            const title = firstApp.find('.p1').text().trim();
            const href = firstApp.find('a').attr('href');

            if (!title || !href) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *لم يتم العثور على هذا التطبيق في أي مصدر، تأكد من كتابة اسمه بشكل صحيح.*' },
                    { quoted: m }
                );
            }

            const packageId = href.split('/').pop();
            const directLink = 'https://apkpure.net' + packageId + '?version=latest';

            await sock.sendMessage(
                remoteJid,
                { text: '📦 *تم العثور على:* ' + title + '\n⏳ *جاري إرسال ملف APK من الخادم البديل...*' },
                { quoted: m }
            );

            await sock.sendMessage(
                remoteJid,
                {
                    document: { url: directLink },
                    mimetype: 'application/vnd.android.package-archive',
                    fileName: title + '.apk'
                },
                { quoted: m }
            );

        } catch (error) {
            console.error('خطأ جلب التطبيق:', error.message);
            await sock.sendMessage(
                remoteJid,
                { text: '❌ *حدث خطأ أثناء جلب التطبيق (قد يكون حجمه كبيراً جداً أو الخادم مشغول).* ' },
                { quoted: m }
            );
        }
    }
};
                
