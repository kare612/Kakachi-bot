let handler = async (m, { conn }) => {
  await m.reply('🛑 جاري إيقاف تشغيل البوت...')
  setTimeout(() => {
    process.exit(0)
  }, 1500)
}

handler.help = ['shutdown']
handler.tags = ['owner']
handler.command = /^(shutdown|ايقاف|اطفاء)$/i
handler.rowner = true

export default handler
