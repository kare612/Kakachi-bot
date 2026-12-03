const gplay = require('google-play-scraper');

module.exports = {
    name: 'apk',
    aliases: ['تطبيق', 'app', 'تحميل_تطبيق'],
    async execute(sock, m, args, remoteJid) {
        const query = args.join(' ').trim();
        if (!query) {
            return await sock.sendMessage(
                remoteJid,
                { text: '⚠️ *اكتب اسم التطبيق بعد الأمر.*\nمثال: `.apk WhatsApp`' },
                { quoted: m }
            );
        }

        await sock.sendMessage(
            remoteJid,
            { text: '⏳ *جاري جلب وإرسال التطبيق...*' },
            { quoted: m }
        );

        try {
            // البحث في جوجل بلاي للحصول على معرف الحزمة الدقيق (مثل com.whatsapp)
            const results = await gplay.search({
                term: query,
                num: 1
            });

            if (!results || results.length === 0) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *لم يتم العثور على هذا التطبيق، تأكد من اسمه.*' },
                    { quoted: m }
                );
            }

            const app = results[0];
            const appId = app.appId;
            const appTitle = app.title;

            // رابط التحميل المباشر من خادم APKPure بدون حماية Cloudflare
            const directApkUrl = 'https://apkpure.net' + appId + '?version=latest';

            // إرسال ملف التطبيق مباشرة في واتساب
            await sock.sendMessage(
                remoteJid,
                {
                    document: { url: directApkUrl },
                    mimetype: 'application/vnd.android.package-archive',
                    fileName: appTitle + '.apk'
                },
                { quoted: m }
            );

        } catch (error) {
            console.error('خطأ إرسال APK:', error.message);
            await sock.sendMessage(
                remoteJid,
                { text: '❌ *تعذر إرسال التطبيق (قد يكون بصيغة XAPK أو حجمه أكبر من الحد المسموح في واتساب).* ' },
                { quoted: m }
            );
        }
    }
};
