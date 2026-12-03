const axios = require('axios');

module.exports = {
    name: 'apk',
    aliases: ['تطبيق', 'app', 'تحميل_تطبيق'],
    async execute(sock, m, args, remoteJid) {
        const query = args.join(' ').trim();
        if (!query) {
            return await sock.sendMessage(
                remoteJid,
                { text: '⚠️ *يرجى كتابة اسم التطبيق بعد الأمر.*\nمثال: `.apk WhatsApp` أو `.تطبيق CapCut`' },
                { quoted: m }
            );
        }

        await sock.sendMessage(
            remoteJid,
            { text: '🔍 *جاري البحث عن التطبيق وتجهيزه للتحميل...*' },
            { quoted: m }
        );

        try {
            // البحث في قاعدة بيانات Aptoide الرسمية
            const res = await axios.get('https://aptoide.com', {
                params: {
                    query: query,
                    limit: 1
                }
            });

            const apps = res.data?.datalist?.list;
            if (!apps || apps.length === 0) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *لم يتم العثور على هذا التطبيق، تأكد من كتابة اسمه بالإنجليزية بشكل صحيح.*' },
                    { quoted: m }
                );
            }

            const app = apps[0];
            const appName = app.name;
            const packageName = app.package;
            const version = app.file?.vername || 'غير معروف';
            const sizeBytes = app.file?.filesize || 0;
            const sizeMB = (sizeBytes / (1024 * 1024)).toFixed(2);
            const downloadUrl = app.file?.path;
            const iconUrl = app.icon;

            if (!downloadUrl) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *رابط تحميل هذا التطبيق غير متوفر حالياً.*' },
                    { quoted: m }
                );
            }

            // التحقق من الحجم لتجنب تعليق Termux أو رفض واتساب (الحد الأقصى 100 ميغا)
            if (sizeBytes > 100 * 1024 * 1024) {
                return await sock.sendMessage(
                    remoteJid,
                    {
                        image: { url: iconUrl },
                        caption: `📦 *اسم التطبيق:* ${appName}\n📌 *الإصدار:* ${version}\n⚖️ *الحجم:* ${sizeMB} MB\n\n⚠️ *حجم التطبيق كبير جداً للإرسال المباشر عبر واتساب، يمكنك تحميله من الرابط:*\n${downloadUrl}`
                    },
                    { quoted: m }
                );
            }

            // إرسال معلومات التطبيق وأيقونته أولاً
            await sock.sendMessage(
                remoteJid,
                {
                    image: { url: iconUrl },
                    caption: `📦 *اسم التطبيق:* ${appName}\n🆔 *الحزمة:* ${packageName}\n📌 *الإصدار:* ${version}\n⚖️ *الحجم:* ${sizeMB} MB\n\n⏳ *جاري إرسال ملف APK، انتظر قليلاً...*`
                },
                { quoted: m }
            );

            // إرسال ملف التطبيق بصيغة APK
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
                { text: '❌ *حدث خطأ أثناء جلب التطبيق، حاول مرة أخرى بعد قليل.*' },
                { quoted: m }
            );
        }
    }
};
