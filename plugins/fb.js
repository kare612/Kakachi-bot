const { exec } = require('child_process');
const fs = require('fs');
const path = require('path');

module.exports = {
    name: 'fb',
    aliases: ['فيسبوك', 'facebook', 'فيس'],
    async execute(sock, m, args, remoteJid) {
        const url = args[0];
        if (!url || !url.startsWith('http')) {
            return await sock.sendMessage(
                remoteJid,
                { text: '⚠️ *يرجى وضع رابط فيديو فيسبوك بعد الأمر.*\nمثال: `.fb https://facebook.com...`' },
                { quoted: m }
            );
        }

        await sock.sendMessage(
            remoteJid,
            { text: '🦇 *جاري تحميل الفيديو من فيسبوك...*' },
            { quoted: m }
        );

        const tempFile = path.join(__dirname, 'fb_' + Date.now() + '.mp4');
        // تحميل الفيديو بصيغة MP4 متوافقة مع واتساب عبر yt-dlp
        const command = 'yt-dlp -f "best[ext=mp4]/best" --no-warnings -o "' + tempFile + '" "' + url + '"';

        exec(command, async (error) => {
            if (error || !fs.existsSync(tempFile)) {
                console.error('خطأ Facebook:', error);
                if (fs.existsSync(tempFile)) fs.unlinkSync(tempFile);
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *تعذر تحميل الفيديو (تأكد أن الفيديو عام وليس في مجموعة خاصة).* ' },
                    { quoted: m }
                );
            }

            try {
                await sock.sendMessage(
                    remoteJid,
                    {
                        video: { url: tempFile },
                        caption: '✅ *تم التحميل من فيسبوك بنجاح!*'
                    },
                    { quoted: m }
                );
            } catch (sendErr) {
                console.error('خطأ إرسال الفيديو:', sendErr);
                await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *حجم الفيديو كبير جداً للإرسال عبر واتساب.*' },
                    { quoted: m }
                );
            } finally {
                // حذف الملف المؤقت فوراً بعد الإرسال للحفاظ على مساحة الهاتف
                if (fs.existsSync(tempFile)) fs.unlinkSync(tempFile);
            }
        });
    }
};
