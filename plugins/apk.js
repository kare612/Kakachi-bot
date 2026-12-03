const axios = require('axios');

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
            let apkUrl = null;
            let apkName = query;

            // المصدر الأول: API سريع ومفتوح للتطبيقات
            try {
                const res1 = await axios.get('https://davidcyriltech.my.id', {
                    params: { text: query },
                    timeout: 15000
                });
                if (res1.data && res1.data.status && res1.data.result && res1.data.result.dl_link) {
                    apkUrl = res1.data.result.dl_link;
                    apkName = res1.data.result.name || query;
                }
            } catch (e) {
                console.log('تجاوز المصدر الأول...');
            }

            // المصدر الثاني (البديل): API احتياطي في حال انشغال الأول
            if (!apkUrl) {
                const res2 = await axios.get('https://ryzendesu.vip', {
                    params: { query: query },
                    timeout: 15000
                });
                if (res2.data && res2.data.file && res2.data.file.path) {
                    apkUrl = res2.data.file.path;
                    apkName = res2.data.name || query;
                }
            }

            if (!apkUrl) {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *لم يتم العثور على التطبيق، جرب كتابة اسمه بالإنجليزية بدقة.*' },
                    { quoted: m }
                );
            }

            // إرسال ملف التطبيق مباشرة بدون صور أو روابط إضافية
            await sock.sendMessage(
                remoteJid,
                {
                    document: { url: apkUrl },
                    mimetype: 'application/vnd.android.package-archive',
                    fileName: apkName + '.apk'
                },
                { quoted: m }
            );

        } catch (error) {
            console.error('خطأ إرسال APK:', error.message);
            await sock.sendMessage(
                remoteJid,
                { text: '❌ *تعذر إرسال ملف التطبيق (قد يكون حجمه كبيراً جداً على واتساب).* ' },
                { quoted: m }
            );
        }
    }
};
