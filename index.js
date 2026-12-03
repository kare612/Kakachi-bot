const { default: makeWASocket, useMultiFileAuthState, DisconnectReason, delay, fetchLatestBaileysVersion, makeCacheableSignalKeyStore, Browsers } = require('@whiskeysockets/baileys')
const pino = require('pino')
const fs = require('fs')
const path = require('path')

const phoneNumber = "212784776925"
const OWNER_IDS = ['212715469251', '68531186057376']

const commands = new Map()
const spamTracker = new Map()

global.antiLinkGroups = global.antiLinkGroups || {}
global.antiContactGroups = global.antiContactGroups || {}
global.antiSpamGroups = global.antiSpamGroups || {}
global.welcomeDisabled = global.welcomeDisabled || {}
global.goodbyeDisabled = global.goodbyeDisabled || {}
global.bannedUsers = global.bannedUsers || new Set()
global.botMode = global.botMode || 'public'
global.botPrefix = global.botPrefix || '.'

let pairingCodeRequested = false

function loadCommands() {
    commands.clear()
    const pluginsDir = path.join(__dirname, 'plugins')
    if (!fs.existsSync(pluginsDir)) fs.mkdirSync(pluginsDir)

    const files = fs.readdirSync(pluginsDir).filter(file => file.endsWith('.js'))
    for (const file of files) {
        try {
            delete require.cache[require.resolve(path.join(pluginsDir, file))]
            const command = require(path.join(pluginsDir, file))
            if (command.name && command.execute) {
                commands.set(command.name, command)
                if (command.aliases && Array.isArray(command.aliases)) {
                    command.aliases.forEach(alias => commands.set(alias, command))
                }
            }
        } catch (error) {
            console.error(`❌ خطأ في تحميل ملف الأمر ${file}:`, error)
        }
    }
    console.log(`📊 تم تحميل ${files.length} أمر من مجلد الإضافات بنجاح.`)
}

async function startKakashiBot() {
    const { state, saveCreds } = await useMultiFileAuthState('session')
    const { version } = await fetchLatestBaileysVersion()

    loadCommands()

    const sock = makeWASocket({
        version,
        logger: pino({ level: 'silent' }),
        printQRInTerminal: false,
        browser: Browsers.ubuntu('Chrome'),
        auth: {
            creds: state.creds,
            keys: makeCacheableSignalKeyStore(state.keys, pino({ level: 'silent' }))
        },
        syncFullHistory: false,
        markOnlineOnConnect: false,
        generateHighQualityLinkPreview: false,
        connectTimeoutMs: 60000,
        defaultQueryTimeoutMs: 0,
        keepAliveIntervalMs: 15000
    })

    sock.ev.on('creds.update', saveCreds)

    if (!sock.authState.creds.registered && !pairingCodeRequested) {
        pairingCodeRequested = true
        setTimeout(async () => {
            try {
                const cleanNumber = phoneNumber.replace(/[^0-9]/g, '')
                let code = await sock.requestPairingCode(cleanNumber)
                code = code?.match(/.{1,4}/g)?.join('-') || code

                console.log('\n======================================')
                console.log(`🔥 كود ربط بوت كاكاشي الخاص بك هو: [ ${code} ]`)
                console.log('======================================\n')
            } catch (error) {
                pairingCodeRequested = false
                console.error('\n❌ تعذر طلب الكود حالياً:', error.message)
            }
        }, 5000)
    }

    sock.ev.on('connection.update', async (update) => {
        const { connection, lastDisconnect } = update

        if (connection === 'close') {
            const statusCode = lastDisconnect?.error?.output?.statusCode
            const reason = lastDisconnect?.error?.message || 'غير معروف'
            const shouldReconnect = statusCode !== DisconnectReason.loggedOut

            console.log(`⚠️ سبب الانقطاع [${statusCode}]: ${reason}`)

            if (shouldReconnect) {
                console.log('🔄 جاري إعادة المحاولة بعد 8 ثوانٍ...')
                await delay(8000)
                startKakashiBot()
            } else {
                pairingCodeRequested = false
                console.log('⚠️ تم تسجيل الخروج! احذف مجلد session وأعد التشغيل.')
            }
        } else if (connection === 'open') {
            pairingCodeRequested = false
            console.log('✅ بنجاح! بوت كاكاشي متصل برقمك وشغال الآن.')
        }
    })

    // معالجة الرسائل والأوامر
    sock.ev.on('messages.upsert', async ({ messages, type }) => {
        if (type !== 'notify') return
        const m = messages[0]
        if (!m.message || m.key.fromMe) return

        const remoteJid = m.key.remoteJid
        const sender = m.key.participant || remoteJid
        const senderNumber = sender.split('@')[0]

        if (global.bannedUsers.has(senderNumber)) return

        const body = m.message.conversation ||
                     m.message.extendedTextMessage?.text ||
                     m.message.imageMessage?.caption ||
                     m.message.videoMessage?.caption || ''

        if (!body.startsWith(global.botPrefix)) return

        const isOwner = OWNER_IDS.includes(senderNumber)
        if (global.botMode === 'private' && !isOwner) return

        const args = body.slice(global.botPrefix.length).trim().split(/ +/)
        const commandName = args.shift().toLowerCase()

        const command = commands.get(commandName)
        if (command) {
            try {
                await command.execute(sock, m, args, remoteJid)
            } catch (err) {
                console.error(`❌ خطأ أثناء تنفيذ الأمر ${commandName}:`, err)
            }
        }
    })
}

// منع توقف البوت في الاستضافة بسبب الأخطاء غير المتوقعة
process.on('uncaughtException', (err) => console.error('خطأ غير متوقع:', err))
process.on('unhandledRejection', (err) => console.error('رفض غير معالج:', err))

startKakashiBot()
                                                    
