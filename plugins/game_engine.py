import io, random, chess
from PIL import Image, ImageDraw, ImageFont
import config

COMMANDS = ["العاب", "شطرنج", "اكس_او", "تخمين", "ايقاف_اللعبة", "انسحاب"]

# قاموس مركزي يدير جميع الألعاب النشطة في كل محادثة
ACTIVE_SESSIONS = {}

UNICODE_PIECES = {
    "P": "♙", "N": "♘", "B": "♗", "R": "♖", "Q": "♕", "K": "♔",
    "p": "♟", "n": "♞", "b": "♝", "r": "♜", "q": "♛", "k": "♚"
}
PIECE_VALUES = {
    chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
    chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0
}

def render_chess(board, last_mv=None):
    sq, m = 75, 45
    b_px = sq * 8
    tot = b_px + m * 2
    img = Image.new("RGB", (tot, tot), (34, 24, 18))
    draw = ImageDraw.Draw(img)
    draw.rectangle([m - 4, m - 4, m + b_px + 4, m + b_px + 4], outline=(212, 175, 55), width=4)
    try:
        pf = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 54)
        cf = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
    except Exception:
        pf = cf = ImageFont.load_default()

    king_sq = board.king(board.turn) if board.is_check() else None
    for r in range(8):
        for c in range(8):
            idx = chess.square(c, 7 - r)
            x1, y1 = m + c * sq, m + r * sq
            col = (240, 217, 181) if (r + c) % 2 == 0 else (181, 136, 99)
            if last_mv and idx in (last_mv.from_square, last_mv.to_square): col = (246, 246, 105)
            if king_sq is not None and idx == king_sq: col = (235, 64, 52)
            draw.rectangle([x1, y1, x1 + sq, y1 + sq], fill=col)
            p = board.piece_at(idx)
            if p:
                sym = UNICODE_PIECES[p.symbol()]
                draw.text((x1 + 13, y1 + 9), sym, fill=(60, 60, 60), font=pf)
                pcol = (255, 255, 255) if p.color == chess.WHITE else (20, 20, 20)
                if p.color == chess.WHITE:
                    for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                        draw.text((x1 + 11 + dx, y1 + 7 + dy), sym, fill=(20, 20, 20), font=pf)
                draw.text((x1 + 11, y1 + 7), sym, fill=pcol, font=pf)

    for i, ch in enumerate("ABCDEFGH"):
        cx = m + i * sq + sq // 2 - 7
        draw.text((cx, 12), ch, fill=(230, 210, 180), font=cf)
        draw.text((cx, m + b_px + 12), ch, fill=(230, 210, 180), font=cf)
        ry = m + i * sq + sq // 2 - 10
        draw.text((16, ry), str(8 - i), fill=(230, 210, 180), font=cf)
        draw.text((m + b_px + 16, ry), str(8 - i), fill=(230, 210, 180), font=cf)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=95)
    return buf.getvalue()

def get_bot_chess_move(board):
    best_s, best_m = -999, []
    for mv in list(board.legal_moves):
        s = 0
        if board.is_capture(mv):
            cap = board.piece_at(mv.to_square)
            s += PIECE_VALUES.get(cap.piece_type, 1) * 10 if cap else 10
        board.push(mv)
        if board.is_checkmate(): s += 1000
        elif board.is_check(): s += 5
        board.pop()
        if s > best_s: best_s, best_m = s, [mv]
        elif s == best_s: best_m.append(mv)
    return random.choice(best_m)

def format_xo_board(b):
    nums = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣"]
    cells = [b[i] if b[i] else nums[i] for i in range(9)]
    return f"{cells[0]} │ {cells[1]} │ {cells[2]}\n──┼───┼──\n{cells[3]} │ {cells[4]} │ {cells[5]}\n──┼───┼──\n{cells[6]} │ {cells[7]} │ {cells[8]}"

def check_xo_winner(b):
    wins = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
    for x, y, z in wins:
        if b[x] and b[x] == b[y] == b[z]: return b[x]
    return "DRAW" if all(b) else None

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    cid = str(chat_jid.User)
    p = getattr(config, "PREFIX", ".")
    msg_obj = message.Message.deviceSentMessage.message if message.Message.HasField("deviceSentMessage") else message.Message
    raw = msg_obj.conversation or (msg_obj.extendedTextMessage.text if msg_obj.HasField("extendedTextMessage") else "")
    cmd = raw.strip()[len(p):].split()[0].lower()

    if cmd == "العاب":
        menu = (
            f"*🎮 مـحـرك ألـعـاب 𝐃𝐎𝐔𝐇𝐀 𝐁𝐎𝐓:*\n\n"
            f"• `{p}شطرنج` — مباراة شطرنج بالصور ضد البوت\n"
            f"• `{p}اكس_او` — لعبة X O تفاعلية ضد البوت\n"
            f"• `{p}تخمين` — تحدي تخمين الرقم السري (1 - 50)\n"
            f"• `{p}ايقاف_اللعبة` — إنهاء اللعبة الحالية"
        )
        client.send_message(chat_jid, menu)

    elif cmd in ["ايقاف_اللعبة", "انسحاب"]:
        if cid in ACTIVE_SESSIONS:
            del ACTIVE_SESSIONS[cid]
            client.send_message(chat_jid, "*🛑 تم إيقاف اللعبة الحالية بنجاح.*")
        else:
            client.send_message(chat_jid, "*⚠️ لا توجد أي لعبة نشطة في هذه المحادثة.*")

    elif cmd == "شطرنج":
        board = chess.Board()
        ACTIVE_SESSIONS[cid] = {"type": "chess", "board": board}
        cap = "*♟️ بـدأت مـبـاراة الـشـطـرنـج ضـد الـبـوت!*\n*• أرسل حركتك مباشرة:* `e2 e4` أو `g1 f3`\n*• للإنهاء:* `.ايقاف_اللعبة`"
        client.send_image(chat_jid, render_chess(board), caption=cap)

    elif cmd == "اكس_او":
        board = [""] * 9
        ACTIVE_SESSIONS[cid] = {"type": "xo", "board": board}
        cap = f"*❌ ⭕ لـعـبـة إكـس أو ضـد الـبـوت!*\n\n{format_xo_board(board)}\n\n*• أرسل رقم الخانة من 1 إلى 9 للعب:*"
        client.send_message(chat_jid, cap)

    elif cmd == "تخمين":
        secret = random.randint(1, 50)
        ACTIVE_SESSIONS[cid] = {"type": "guess", "secret": secret, "tries": 0}
        client.send_message(chat_jid, "*🔢 اخترت رقماً سرياً بين 1 و 50!*\n*• أرسل تخمينك مباشرة في الشات:*")

def check_answer(client, message, msg_text):
    chat_jid = message.Info.MessageSource.Chat
    cid = str(chat_jid.User)
    session = ACTIVE_SESSIONS.get(cid)
    if not session: return False

    g_type = session["type"]
    clean = msg_text.strip()

    # 1. محرك الشطرنج
    if g_type == "chess":
        board = session["board"]
        uci = clean.replace(" ", "").replace("-", "").lower()
        mv = None
        if len(uci) in (4, 5):
            try:
                c = chess.Move.from_uci(uci)
                mv = c if c in board.legal_moves else (chess.Move.from_uci(uci + "q") if chess.Move.from_uci(uci + "q") in board.legal_moves else None)
            except Exception: pass
        if not mv: return False

        board.push(mv)
        last = mv
        lines = [f"*⚪ حركتك:* `{mv.uci().upper()}`"]
        if board.is_checkmate():
            del ACTIVE_SESSIONS[cid]
            client.send_image(chat_jid, render_chess(board, last), caption=f"{lines[0]}\n*🏆 كـش مـلـك! أنت الفائز!*")
            return True
        if board.is_stalemate():
            del ACTIVE_SESSIONS[cid]
            client.send_image(chat_jid, render_chess(board, last), caption=f"{lines[0]}\n*🤝 تعادل!*")
            return True

        bmv = get_bot_chess_move(board)
        board.push(bmv)
        last = bmv
        lines.append(f"*⚫ رد البوت:* `{bmv.uci().upper()}`")
        if board.is_checkmate():
            del ACTIVE_SESSIONS[cid]
            client.send_image(chat_jid, render_chess(board, last), caption="\n".join(lines) + "\n*🤖 كـش مـلـك! البوت فاز!*")
            return True
        client.send_image(chat_jid, render_chess(board, last), caption="\n".join(lines))
        return True

    # 2. محرك إكس أو (XO)
    elif g_type == "xo":
        if not clean.isdigit() or not (1 <= int(clean) <= 9): return False
        idx = int(clean) - 1
        b = session["board"]
        if b[idx]:
            client.send_message(chat_jid, "*⚠️ هذه الخانة محجوزة، اختر رقماً آخر!*")
            return True
        b[idx] = "❌"
        res = check_xo_winner(b)
        if res:
            del ACTIVE_SESSIONS[cid]
            end_msg = "*🎉 مبروك! فزت على البوت!*" if res == "❌" else "*🤝 تعادل!*"
            client.send_message(chat_jid, f"{format_xo_board(b)}\n\n{end_msg}")
            return True

        empty = [i for i, v in enumerate(b) if not v]
        b[random.choice(empty)] = "⭕"
        res = check_xo_winner(b)
        if res:
            del ACTIVE_SESSIONS[cid]
            end_msg = "*🤖 البوت فاز هذه المرة!*" if res == "⭕" else "*🤝 تعادل!*"
            client.send_message(chat_jid, f"{format_xo_board(b)}\n\n{end_msg}")
            return True

        client.send_message(chat_jid, f"{format_xo_board(b)}\n\n*• دورك (اختر رقماً):*")
        return True

    # 3. محرك تخمين الرقم
    elif g_type == "guess":
        if not clean.isdigit(): return False
        num = int(clean)
        session["tries"] += 1
        sec = session["secret"]
        if num == sec:
            tries = session["tries"]
            del ACTIVE_SESSIONS[cid]
            client.send_message(chat_jid, f"*🎉 أحسنت! الرقم الصحيح هو `{sec}` (خمنته في {tries} محاولات)!*")
        elif num < sec:
            client.send_message(chat_jid, "*📈 الرقم السري أكبر من ذلك! حاول مجدداً:*")
        else:
            client.send_message(chat_jid, "*📉 الرقم السري أصغر من ذلك! حاول مجدداً:*")
        return True

    return False
          
