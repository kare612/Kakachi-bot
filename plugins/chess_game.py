import io, json, random, chess
from PIL import Image, ImageDraw, ImageFont
from neonize.proto.waE2E.WAWebProtobufsE2E_pb2 import (
    Message, InteractiveMessage, FutureProofMessage, ContextInfo
)
import config

COMMANDS = ["شطرنج", "chess", "نقل", "تحريك", "انسحاب_شطرنج"]
ACTIVE_GAMES = {}

UNICODE_PIECES = {
    "P": "♙", "N": "♘", "B": "♗", "R": "♖", "Q": "♕", "K": "♔",
    "p": "♟", "n": "♞", "b": "♝", "r": "♜", "q": "♛", "k": "♚"
}
PIECE_NAMES = {
    chess.PAWN: "♟️ جندي", chess.KNIGHT: "♞ حصان", chess.BISHOP: "♝ فيل",
    chess.ROOK: "♜ قلعة", chess.QUEEN: "♛ وزير", chess.KING: "♚ ملك"
}
PIECE_VALUES = {
    chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
    chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0
}

def render_board(board, last_move=None):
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
            if last_move and idx in (last_move.from_square, last_move.to_square): col = (246, 246, 105)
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

    cols = "ABCDEFGH"
    for i in range(8):
        cx = m + i * sq + sq // 2 - 7
        draw.text((cx, 12), cols[i], fill=(230, 210, 180), font=cf)
        draw.text((cx, m + b_px + 12), cols[i], fill=(230, 210, 180), font=cf)
        ry = m + i * sq + sq // 2 - 10
        draw.text((16, ry), str(8 - i), fill=(230, 210, 180), font=cf)
        draw.text((m + b_px + 16, ry), str(8 - i), fill=(230, 210, 180), font=cf)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=95)
    return buf.getvalue()

def get_bot_move(board):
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

def send_chess_ui(client, chat_jid, message, board, caption, last_mv=None):
    p = getattr(config, "PREFIX", ".")
    img_bytes = render_board(board, last_mv)
    legal = list(board.legal_moves)[:24]

    try:
        built_msg = client.build_image_message(img_bytes)
        Btn = InteractiveMessage.NativeFlowMessage.NativeFlowButton
        rows = []
        for idx, mv in enumerate(legal, 1):
            piece = board.piece_at(mv.from_square)
            pname = PIECE_NAMES.get(piece.piece_type, "قطعة") if piece else "قطعة"
            f_sq, t_sq = chess.square_name(mv.from_square).upper(), chess.square_name(mv.to_square).upper()
            eat = " ⚔️ أكل" if board.is_capture(mv) else ""
            rows.append({
                "header": f"{idx}. {pname}{eat}",
                "title": f"{f_sq} ➔ {t_sq}",
                "description": f"اضغط أو أرسل رقم {idx} للتحريك",
                "id": f"{p}نقل {mv.uci()}"
            })

        list_btn = Btn(name="single_select")
        pf = "buttonParamsJSON" if hasattr(list_btn, "buttonParamsJSON") else "button_params_json"
        setattr(list_btn, pf, json.dumps({"title": "🎛️ اختر حركتك", "sections": [{"title": "الحركات المتاحة", "rows": rows}]}))

        quit_btn = Btn(name="quick_reply")
        setattr(quit_btn, pf, json.dumps({"display_text": "🏳️ انسحاب", "id": f"{p}انسحاب_شطرنج"}))

        btns = [list_btn, quit_btn] if rows else [quit_btn]
        im = InteractiveMessage(
            header=InteractiveMessage.Header(title="♟️ لوحة تحكم الشطرنج ♟️", hasMediaAttachment=True, imageMessage=built_msg.imageMessage),
            body=InteractiveMessage.Body(text=caption),
            footer=InteractiveMessage.Footer(text="اختر من القائمة أو أرسل رقم الحركة (1، 2...) 👇"),
            nativeFlowMessage=InteractiveMessage.NativeFlowMessage(buttons=btns, messageVersion=1),
            contextInfo=ContextInfo(stanzaID=message.Info.ID, participant=message.Info.MessageSource.Sender.User + "@s.whatsapp.net")
        )
        msg = Message(botInvokeMessage=FutureProofMessage(message=Message(interactiveMessage=im))) if hasattr(Message, "botInvokeMessage") else Message(interactiveMessage=im)
        client.send_message(chat_jid, msg)
    except Exception:
        client.send_image(chat_jid, img_bytes, caption=caption)
    return legal

def play_turn(client, message, chat_jid, cid, move_input):
    game = ACTIVE_GAMES.get(cid)
    if not game: return False
    board = game["board"]
    clean = move_input.strip().replace(" ", "").replace("-", "").lower()
    mv = None

    if clean.isdigit():
        idx = int(clean) - 1
        opts = game.get("options", [])
        if 0 <= idx < len(opts): mv = opts[idx]
    elif len(clean) in (4, 5):
        try:
            cand = chess.Move.from_uci(clean)
            if cand in board.legal_moves: mv = cand
            else:
                promo = chess.Move.from_uci(clean + "q")
                if promo in board.legal_moves: mv = promo
        except Exception: pass

    if not mv: return False

    board.push(mv)
    last_mv = mv
    lines = [f"*⚪ حركتك:* `{mv.uci().upper()}`"]

    if board.is_checkmate():
        del ACTIVE_GAMES[cid]
        client.send_image(chat_jid, render_board(board, last_mv), caption=f"{lines[0]}\n*🏆 كـش مـلـك! مبروك أنت الفائز!*")
        return True
    elif board.is_stalemate() or board.is_insufficient_material():
        del ACTIVE_GAMES[cid]
        client.send_image(chat_jid, render_board(board, last_mv), caption=f"{lines[0]}\n*🤝 انتهت المباراة بالتعادل!*")
        return True

    bot_mv = get_bot_move(board)
    board.push(bot_mv)
    last_mv = bot_mv
    lines.append(f"*⚫ رد البوت تلقائياً:* `{bot_mv.uci().upper()}`")

    if board.is_checkmate():
        del ACTIVE_GAMES[cid]
        client.send_image(chat_jid, render_board(board, last_mv), caption="\n".join(lines) + "\n*🤖 كـش مـلـك! البوت فاز بالمباراة!*")
        return True
    elif board.is_stalemate() or board.is_insufficient_material():
        del ACTIVE_GAMES[cid]
        client.send_image(chat_jid, render_board(board, last_mv), caption="\n".join(lines) + "\n*🤝 انتهت المباراة بالتعادل!*")
        return True
    elif board.is_check():
        lines.append("*⚠️ انتبه: ملكك في حالة كش (Check)!*")

    lines.append("*• الدور الآن:* ⚪ دورك")
    game["options"] = send_chess_ui(client, chat_jid, message, board, "\n".join(lines), last_mv)
    return True

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    cid = str(chat_jid.User)
    msg_obj = message.Message.deviceSentMessage.message if message.Message.HasField("deviceSentMessage") else message.Message
    raw = msg_obj.conversation or (msg_obj.extendedTextMessage.text if msg_obj.HasField("extendedTextMessage") else "")
    cmd = raw.strip()[len(config.PREFIX):].split()[0].lower()

    if cmd == "انسحاب_شطرنج":
        if cid in ACTIVE_GAMES:
            del ACTIVE_GAMES[cid]
            client.send_message(chat_jid, "*🏳️ تم إنهاء مباراة الشطرنج.*")
        else:
            client.send_message(chat_jid, "*⚠️ لا توجد مباراة شطرنج نشطة حالياً.*")
        return

    if cmd in ["شطرنج", "chess"] and not args:
        board = chess.Board()
        ACTIVE_GAMES[cid] = {"board": board, "options": []}
        opts = send_chess_ui(client, chat_jid, message, board, "*♟️ مباراة شطرنج ضد البوت!*\n*• الدور الآن:* ⚪ دورك")
        ACTIVE_GAMES[cid]["options"] = opts
        return

    if args:
        play_turn(client, message, chat_jid, cid, " ".join(args))

def check_answer(client, message, msg_text):
    chat_jid = message.Info.MessageSource.Chat
    cid = str(chat_jid.User)
    if cid in ACTIVE_GAMES:
        return play_turn(client, message, chat_jid, cid, msg_text)
    return False
    
