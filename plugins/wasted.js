const { downloadContentFromMessage } = require('@whiskeysockets/baileys');
const { exec } = require('child_process');
const axios = require('axios');
const fs = require('fs');
const path = require('path');

module.exports = {
    name: 'wasted',
    aliases: ['موت', 'قضي_عليه', 'gta'],
    async execute(sock, m, args, remoteJid) {
        const timestamp = Date.now();
        const inputImg = path.join(__dirname, 'in_wasted_' + timestamp + '.jpg');
        const outputImg = path.join(__dirname, 'out_wasted_' + timestamp + '.jpg');

        try {
            const quoted = m.message?.extendedTextMessage?.contextInfo?.quotedMessage;
            const imageMsg = m.message?.imageMessage || quoted?.imageMessage;
            const contextInfo = m.message?.extendedTextMessage?.contextInfo;
            const mentionedJid = contextInfo?.mentionedJid && contextInfo.mentionedJid[0];

            let buffer = null;

            // الحالة 1: الرد على صورة أو إرسال صورة مع الأمر
            if (imageMsg) {
                const stream = await downloadContentFromMessage(imageMsg, 'image');
                buffer = Buffer.from([]);
                for await (const chunk of stream) {
                    buffer = Buffer.concat([buffer, chunk]);
                }
            } 
            // الحالة 2: عمل منشن لشخص أو الرد على رسالته النصية لجلب صورة بروفايله
            else if (mentionedJid || contextInfo?.participant) {
                const targetJid = mentionedJid || contextInfo.participant;
                try {
                    const ppUrl = await sock.profilePictureUrl(targetJid, 'image');
                    const res = await axios.get(ppUrl, { responseType: 'arraybuffer' });
                    buffer = Buffer.from(res.data, 'binary');
                } catch {
                    return await sock.sendMessage(
                        remoteJid,
                        { text: '❌ *صورة بروفايل هذا الشخص مخفية، يرجى الرد على صورة مباشرة.*' },
                        { quoted: m }
                    );
                }
            } else {
                return await sock.sendMessage(
                    remoteJid,
                    { text: '⚠️ *يرجى الرد (Reply) على صورة أو عمل منشن لشخص.*\nمثال: `.wasted` أو `.wasted @الشخص`' },
                    { quoted: m }
                );
            }

            fs.writeFileSync(inputImg, buffer);

            // تطبيق تأثير GTA Wasted محلياً عبر ImageMagick
            const cmd = 'magick "' + inputImg + '" -resize 600x600^ -gravity center -extent 600x600 -colorspace Gray -fill "rgba(0,0,0,0.65)" -draw "rectangle 0,240 600,360" -gravity center -pointsize 85 -fill "#d92626" -stroke black -strokewidth 2 -annotate +0+0 "WASTED" "' + outputImg + '"';

            exec(cmd, async (error) => {
                if (error || !fs.existsSync(outputImg)) {
                    console.error('خطأ ImageMagick:', error);
                    if (fs.existsSync(inputImg)) fs.unlinkSync(inputImg);
                    if (fs.existsSync(outputImg)) fs.unlinkSync(outputImg);
                    return await sock.sendMessage(
                        remoteJid,
                        { text: '❌ *تعذر تصميم الصورة، تأكد من تثبيت imagemagick في Termux.*' },
                        { quoted: m }
                    );
                }

                try {
                    await sock.sendMessage(
                        remoteJid,
                        {
                            image: fs.readFileSync(outputImg),
                            caption: '☠️ *W A S T E D* ☠️'
                        },
                        { quoted: m }
                    );
                } finally {
                    if (fs.existsSync(inputImg)) fs.unlinkSync(inputImg);
                    if (fs.existsSync(outputImg)) fs.unlinkSync(outputImg);
                }
            });

        } catch (err) {
            console.error('خطأ wasted:', err.message);
            if (fs.existsSync(inputImg)) fs.unlinkSync(inputImg);
            if (fs.existsSync(outputImg)) fs.unlinkSync(outputImg);
            await sock.sendMessage(
                remoteJid,
                { text: '❌ *حدث خطأ أثناء معالجة الصورة.*' },
                { quoted: m }
            );
        }
    }
};
        
