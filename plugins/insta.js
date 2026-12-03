const { exec } = require('child_process');
const fs = require('fs');
const path = require('path');

module.exports = {
    name: 'insta',
    aliases: ['ig', 'tiktok', 'tt', 'fb', 'video', 'ytmp4', 'تحميل'],
    async execute(sock, m, args, remoteJid) {
        const url = args[0];
        if (!url || !url.startsWith('http')) {
            return await sock.sendMessage(
                remoteJid,
                { text: '⚠️ *يرجى وضع رابط الفيديو بعد الأمر.*\nمثال: `.insta https://instagram.com...`' },
                { quoted: m }
            );
        }

        await sock.sendMessage(
            remoteJid,
            { text: '🦇 *جاري سحب الفيديو عبر النظام المحلي...*' },
            { quoted: m }
        );

        const tempFile = path.join(__dirname, `temp_${Date.now()}.mp4`);
        // أمر yt-dlp لتحميل الفيديو بأفضل صيغة MP4 متوافقة مع واتساب
        const command = `yt-dlp -f "best[ext=mp4]/best" --no-warnings -o "${tempFile}" "${url}"`;

        exec(command, async (error) => {
            if (error || !fs.existsSync(tempFile)) {
                console.error('خطأ yt-dlp:', error);
                if (fs.existsSync(tempFile)) fs.unlinkSync(tempFile);
                return await sock.sendMessage(
                    remoteJid,
                    { text: '❌ *تعذر تحميل الفيديو (تأكد أن الحساب عام والرابط صحيح).* ' },
                    { quoted: m }
                );
            }

            try {
                await sock.sendMessage(
                    remoteJid,
                    {
                        video: fs.readFileSync(tempFile),
                        caption: '✅ *تم التحميل بنجاح!*'
                    },
                    { quoted: m }
                );
            } catch (sendErr) {
                console.error('خطأ الإرسال:', sendErr);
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
