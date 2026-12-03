const axios = require('axios');
const fs = require('fs');
const path = require('path');
const gplayModule = require('google-play-scraper');
const gplay = gplayModule.default || gplayModule;

module.exports = {
    name: 'apk',
    aliases: ['تطبيق', 'app', 'تحميل_تطبيق'],
    async execute(sock, m, args, remoteJid) {
        const query = args.join(' ').trim();
        if (!query) {
            return await sock.sendMessage(
                remoteJid,
                { text: '⚠️ *اكتب اسم التطبيق بعد الأمر.*\nمثال: `.apk Facebook Lite`' },
                { quoted: m }
            );
        }

        await sock.sendMessage(
            remoteJid,
            { text: '⏳ *جاري البحث وتحميل التطبيق...*' },
            { quoted: m }
        );

        const tempApk = path.join(__dirname, 'app_' + Date.now() + '.apk');

        try {
            const results = await gplay.search({
                term: query,
                num: 1
            });

            if (!results || results.length === 0) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *لم يتم العثور على هذا التطبيق.*' },
                    { quoted: m }
                );
            }

            const app = results[0];
            const appId = app.appId;
            const appTitle = app.title;

            const baseUrl = ['https:', '', 'd.apkpure.net', 'b', 'APK', appId].join('/');
            const directApkUrl = baseUrl + '?version=latest';

            // تحميل الملف باستخدام axios مع تعريف المتصفح لتجاوز الحظر
            const response = await axios({
                method: 'GET',
                url: directApkUrl,
                responseType: 'stream',
                timeout: 30000,
                headers: {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                }
            });

            // التحقق من الحجم (تجنب تعليق الهاتف بالملفات الضخمة فوق 80 ميغا)
            const contentLength = parseInt(response.headers['content-length'] || '0', 10);
            if (contentLength > 80 * 1024 * 1024) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '⚠️ *حجم التطبيق كبير جداً (' + Math.round(contentLength / (1024 * 1024)) + ' MB) ولا يمكن إرساله عبر واتساب.*' },
                    { quoted: m }
                );
            }

            const writer = fs.createWriteStream(tempApk);
            response.data.pipe(writer);

            await new Promise((resolve, reject) => {
                writer.on('finish', resolve);
                writer.on('error', reject);
            });

            // إرسال التطبيق بعد اكتمال تحميله
            await sock.sendMessage(
                remoteJid,
                {
                    document: fs.readFileSync(tempApk),
                    mimetype: 'application/vnd.android.package-archive',
                    fileName: appTitle + '.apk'
                },
                { quoted: m }
            );

        } catch (error) {
            console.error('خطأ إرسال APK:', error.message);
            await sock.sendMessage(
                remoteJid,
                { text: '❌ *تعذر تحميل التطبيق (قد يكون بصيغة XAPK أو محمياً).* ' },
                { quoted: m }
            );
        } finally {
            if (fs.existsSync(tempApk)) fs.unlinkSync(tempApk);
        }
    }
};
