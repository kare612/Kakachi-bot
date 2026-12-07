import io, json, random, chess
from PIL import Image, ImageDraw, ImageFont
from neonize.proto.waE2E.WAWebProtobufsE2E_pb2 import (
    Message, InteractiveMessage, FutureProofMessage, ContextInfo
)
import config

COMMANDS = ["شطرنج", "chess", "نقل", "تحريك", "انسحاب_شطرنج", "حركة_البوت"]
ACTIVE_GAMES = {}

UNICODE_PIECES = {
    "P": "♙", "N": "♘", "B": "♗", "R": "♖", "Q": "♕", "K": "♔",
    "p": "♟", "n": "♞", "b": "♝", "r": "♜", "q": "♛", "k": "♚"
}

PIECE_NAMES_AR = {
    chess.PAWN: "♟️ جندي", chess.KNIGHT: "♞ حصان", chess.BISHOP: "♝ فيل",
    chess.ROOK: "♜ قلعة", chess.QUEEN: "♛ وزير", chess.KING: "♚ ملك"
}

PIECE_VALUES = {
    chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
    chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0
}

def render_board_image(board, last_move=None):
    sq_size, margin = 75, 45
    board_px = sq_size * 8
    total_px = board_px + margin * 2
    img = Image.new("RGB", (total_px, total_px), (34, 24, 18))
    draw = ImageDraw.Draw(img)
    draw.rectangle([margin - 4, margin - 4, margin + board_px + 4, margin + board_px + 4], outline=(212, 175, 55), width=4)

    try:
        p_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 54)
        c_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
    except Exception:
        p_font = c_font = ImageFont.load_default()

    light_sq, dark_sq = (240, 217, 181), (181, 136, 99)
    hi_sq, chk_sq = (246, 246, 105), (235, 64, 52)
    king_sq = board.king(board.turn) if board.is_check() else None

    for row in range(8):
        for col in range(8):
            sq_idx = chess.square(col, 7 - row)
            x1, y1 = margin + col * sq_size, margin + row * sq_size
            x2, y2 = x1 + sq_size, y1 + sq_size
            color = light_sq if (row + col) % 2 == 0 else dark_sq
            if last_move and (sq_idx == last_move.from_square or sq_idx == last_move.to_square):
                color = hi_sq
            if king_sq is not None and sq_idx == king_sq:
                color = chk_sq
            draw.rectangle([x1, y1, x2, y2], fill=color)
            piece = board.piece_at(sq_idx)
            if piece:
                sym = UNICODE_PIECES[piece.symbol()]
                draw.text((x1 + 13, y1 + 9), sym, fill=(60, 60, 60), font=p_font)
                p_col = (255, 255, 255) if piece.color == chess.WHITE else (20, 20, 20)
                if piece.color == chess.WHITE:
                    for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                        draw.text((x1 + 11 + dx, y1 + 7 + dy), sym, fill=(20, 20, 20), font=p_font)
                draw.text((x1 + 11, y1 + 7), sym, fill=p_col, font=p_font)

    cols = "ABCDEFGH"
    for i in range(8):
        cx = margin + i * sq_size + sq_size // 2 - 7
        draw.text((cx, 12), cols[i], fill=(230, 210, 180), font=c_font)
        draw.text((cx, margin + board_px + 12), cols[i], fill=(230, 210, 180), font=c_font)
        ry = margin + i * sq_size + sq_size // 2 - 10
        draw.text((16, ry), str(8 - i), fill=(230, 210, 180), font=c_font)
        draw.text((margin + board_px + 16, ry), str(8 - i), fill=(230, 210, 180), font=c_font)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=95)
    return buf.getvalue()

def get_best_bot_move(board):
    best_score, best_moves = -999, []
    for move in list(board.legal_moves):
        score = 0
        if board.is_capture(move):
            cap = board.piece_at(move.to_square)
            score += PIECE_VALUES.get(cap.piece_type, 1) * 10 if cap else 10
        board.push(move)
        if board.is_checkmate():
            score += 1000
        elif board.is_check():
            score += 5
        board.pop()
        if score > best_score:
            best_score, best_moves = score, [move]
        elif score == best_score:
            best_moves.append(move)
    return random.choice(best_moves)

def send_chess_controller(client, chat_jid, message, board, caption):
    p = getattr(config, "PREFIX", ".")
    img_bytes = render_board_image(board, board.peek() if board.move_stack else None)
    try:
        built_msg = client.build_image_message(img_bytes)
        Btn = InteractiveMessage.NativeFlowMessage.NativeFlowButton
        rows = []
        for move in list(board.legal_moves)[:24]:
            piece = board.piece_at(move.from_square)
            p_name = PIECE_NAMES_AR.get(piece.piece_type, "قطعة") if piece else "قطعة"
            f_sq, t_sq = chess.square_name(move.from_square).upper(), chess.square_name(move.to_square).upper()
            cap = " ⚔️ أكل" if board.is_capture(move) else ""
            rows.append({
                "header": f"{p_name}{cap}",
                "title": f"تحريك: {f_sq} ➔ {t_sq}",
                "description": f"اضغط لنقل القطعة من {f_sq} إلى {t_sq}",
                "id": f"{p}نقل {move.uci()}"
            })

        list_btn = Btn(name="single_select")
        pf = "buttonParamsJSON" if hasattr(list_btn, "buttonParamsJSON") else "button_params_json"
        setattr(list_btn, pf, json.dumps({"title": "🎛️ اختر حركتك", "sections": [{"title": "الحركات المتاحة", "rows": rows}]}))

        bot_btn = Btn(name="quick_reply")
        setattr(bot_btn, pf, json.dumps({"display_text": "🤖 حركة البوت", "id": f"{p}حركة_البوت"}))

        quit_btn = Btn(name="quick_reply")
        setattr(quit_btn, pf, json.dumps({"display_text": "🏳️ انسحاب", "id": f"{p}انسحاب_شطرنج"}))

        btns = [list_btn, bot_btn, quit_btn] if rows else [quit_btn]
        im = InteractiveMessage(
            header=InteractiveMessage.Header(title="♟️ لوحة تحكم الشطرنج ♟️", hasMediaAttachment=True, imageMessage=built_msg.imageMessage),
            body=InteractiveMessage.Body(text=caption),
            footer=InteractiveMessage.Footer(text="اختر حركتك من القائمة أو العب ضد البوت 👇"),
            nativeFlowMessage=InteractiveMessage.NativeFlowMessage(buttons=btns, messageVersion=1),
            contextInfo=ContextInfo(stanzaID=message.Info.ID, participant=message.Info.MessageSource.Sender.User + "@s.whatsapp.net")
        )
        msg = Message(botInvokeMessage=FutureProofMessage(message=Message(interactiveMessage=im))) if hasattr(Message, "botInvokeMessage") else Message(interactiveMessage=im)
        client.send_message(chat_jid, msg)
    except Exception:
        client.send_image(chat_jid, img_bytes, caption=caption)

def parse_move(board, text):
    clean = text.strip().replace(" ", "").lower()
    if len(clean) in (4, 5):
        try:
            m = chess.Move.from_uci(clean)
            if m in board.legal_moves:
                return m
            pm = chess.Move.from_uci(clean + "q")
            if pm in board.legal_moves:
                return pm
        except Exception:
            pass
    try:
        return board.parse_san(text.strip())
    except Exception:
        return None

def process_chess_turn(client, message, chat_jid, chat_id, move_text):
    game = ACTIVE_GAMES.get(chat_id)
    if not game:
        return False
    board = game["board"]
    move = parse_move(board, move_text)
    if not move:
        return False

    board.push(move)
    turn_text = "⚪ الأبيض" if board.turn == chess.WHITE else "⚫ الأسود"
    status = f"*• الدور الآن:* {turn_text}"

    if board.is_checkmate():
        winner = "⚫ الأسود" if board.turn == chess.WHITE else "⚪ الأبيض"
        del ACTIVE_GAMES[chat_id]
        client.send_image(chat_jid, render_board_image(board, move), caption=f"*♟️ حـركـة:* `{move.uci().upper()}`\n*🏆 كـش مـلـك! الفائز هو {winner}!*")
        return True
    elif board.is_stalemate() or board.is_insufficient_material():
        del ACTIVE_GAMES[chat_id]
        client.send_image(chat_jid, render_board_image(board, move), caption=f"*♟️ حـركـة:* `{move.uci().upper()}`\n*🤝 انتهت المباراة بالتعادل!*")
        return True
    elif board.is_check():
        status += "\n*⚠️ كـش مـلـك (Check)!*"

    send_chess_controller(client, chat_jid, message, board, f"*♟️ حـركـة:* `{move.uci().upper()}`\n{status}")
    return True

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    chat_id = str(chat_jid.User)
    msg_obj = message.Message.deviceSentMessage.message if message.Message.HasField("deviceSentMessage") else message.Message
    raw = msg_obj.conversation or (msg_obj.extendedTextMessage.text if msg_obj.HasField("extendedTextMessage") else "")
    cmd = raw.strip()[len(config.PREFIX):].split()[0].lower()

    if cmd == "انسحاب_شطرنج":
        if chat_id in ACTIVE_GAMES:
            del ACTIVE_GAMES[chat_id]
            client.send_message(chat_jid, "*🏳️ تم إنهاء مباراة الشطرنج الحالية.*")
        else:
            client.send_message(chat_jid, "*⚠️ لا توجد مباراة شطرنج نشطة حالياً.*")
        return

    if cmd == "حركة_البوت":
        game = ACTIVE_GAMES.get(chat_id)
        if not game:
            client.send_message(chat_jid, "*⚠️ ابدأ مباراة أولاً عبر `.شطرنج`*")
            return
        bot_move = get_best_bot_move(game["board"])
        process_chess_turn(client, message, chat_jid, chat_id, bot_move.uci())
        return

    if cmd in ["شطرنج", "chess"] and not args:
        board = chess.Board()
        ACTIVE_GAMES[chat_id] = {"board": board}
        send_chess_controller(client, chat_jid, message, board, "*♟️ مـبـاراة شـطـرنـج تـفـاعـلـيـة!*\n*• الدور الآن:* ⚪ الأبيض")
        return

    if args:
        process_chess_turn(client, message, chat_jid, chat_id, " ".join(args))

def check_answer(client, message, msg_text):
    chat_jid = message.Info.MessageSource.Chat
    chat_id = str(chat_jid.User)
    if chat_id in ACTIVE_GAMES:
        return process_chess_turn(client, message, chat_jid, chat_id, msg_text)
    return False
    
