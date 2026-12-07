import io
import chess
from PIL import Image, ImageDraw, ImageFont
import config

COMMANDS = ["شطرنج", "chess", "نقل", "تحريك", "انسحاب_شطرنج"]

# تخزين المباريات النشطة لكل محادثة
ACTIVE_GAMES = {}

UNICODE_PIECES = {
    "P": "♙", "N": "♘", "B": "♗", "R": "♖", "Q": "♕", "K": "♔",
    "p": "♟", "n": "♞", "b": "♝", "r": "♜", "q": "♛", "k": "♚"
}

def render_board_image(board, last_move=None):
    sq_size = 75
    margin = 45
    board_px = sq_size * 8
    total_px = board_px + margin * 2

    img = Image.new("RGB", (total_px, total_px), (34, 24, 18))
    draw = ImageDraw.Draw(img)

    # إطار ذهبي داخلي حول الرقعة
    draw.rectangle(
        [margin - 4, margin - 4, margin + board_px + 4, margin + board_px + 4],
        outline=(212, 175, 55),
        width=4
    )

    try:
        piece_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 54)
        coord_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
    except Exception:
        piece_font = ImageFont.load_default()
        coord_font = ImageFont.load_default()

    light_sq = (240, 217, 181)
    dark_sq = (181, 136, 99)
    highlight_sq = (246, 246, 105)
    check_sq = (235, 64, 52)

    king_sq = board.king(board.turn) if board.is_check() else None

    for row in range(8):
        for col in range(8):
            sq_idx = chess.square(col, 7 - row)
            x1 = margin + col * sq_size
            y1 = margin + row * sq_size
            x2 = x1 + sq_size
            y2 = y1 + sq_size

            color = light_sq if (row + col) % 2 == 0 else dark_sq
            if last_move and (sq_idx == last_move.from_square or sq_idx == last_move.to_square):
                color = highlight_sq
            if king_sq is not None and sq_idx == king_sq:
                color = check_sq

            draw.rectangle([x1, y1, x2, y2], fill=color)

            piece = board.piece_at(sq_idx)
            if piece:
                symbol = UNICODE_PIECES[piece.symbol()]
                # ظل خفيف للقطعة لإبرازها بشكل مجسم
                draw.text((x1 + 13, y1 + 9), symbol, fill=(60, 60, 60), font=piece_font)
                p_color = (255, 255, 255) if piece.color == chess.WHITE else (20, 20, 20)
                if piece.color == chess.WHITE:
                    # حدود سوداء للقطع البيضاء لكي تظهر بوضوح تام
                    for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                        draw.text((x1 + 11 + dx, y1 + 7 + dy), symbol, fill=(20, 20, 20), font=piece_font)
                draw.text((x1 + 11, y1 + 7), symbol, fill=p_color, font=piece_font)

    # رسم الحروف A-H والأرقام 1-8 على الحواف
    cols = "ABCDEFGH"
    for i in range(8):
        cx = margin + i * sq_size + sq_size // 2 - 7
        draw.text((cx, 12), cols[i], fill=(230, 210, 180), font=coord_font)
        draw.text((cx, margin + board_px + 12), cols[i], fill=(230, 210, 180), font=coord_font)

        ry = margin + i * sq_size + sq_size // 2 - 10
        num = str(8 - i)
        draw.text((16, ry), num, fill=(230, 210, 180), font=coord_font)
        draw.text((margin + board_px + 16, ry), num, fill=(230, 210, 180), font=coord_font)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=95)
    return buf.getvalue()

def parse_move(board, text):
    clean = text.strip().replace(" ", "").lower()
    if len(clean) in:
        try:
            move = chess.Move.from_uci(clean)
            if move in board.legal_moves:
                return move
            # ترقية تلقائية للوزير عند وصول الجندي للنهاية
            promo_move = chess.Move.from_uci(clean + "q")
            if promo_move in board.legal_moves:
                return promo_move
        except Exception:
            pass
    try:
        return board.parse_san(text.strip())
    except Exception:
        return None

def execute(client, message, args):
    chat_jid = message.Info.MessageSource.Chat
    chat_id = str(chat_jid.User)
    sender_id = message.Info.MessageSource.Sender.User

    msg_obj = message.Message
    if msg_obj.HasField("deviceSentMessage"):
        msg_obj = msg_obj.deviceSentMessage.message

    raw_text = msg_obj.conversation or (msg_obj.extendedTextMessage.text if msg_obj.HasField("extendedTextMessage") else "")
    cmd = raw_text.strip()[len(config.PREFIX):].split()[0].lower()

    if cmd == "انسحاب_شطرنج":
        if chat_id in ACTIVE_GAMES:
            del ACTIVE_GAMES[chat_id]
            client.send_message(chat_jid, "*🏳️ تم إنهاء مباراة الشطرنج الحالية.*")
        else:
            client.send_message(chat_jid, "*⚠️ لا توجد مباراة شطرنج نشطة حالياً.*")
        return

    if cmd in ["شطرنج", "chess"] and not args:
        board = chess.Board()
        ACTIVE_GAMES[chat_id] = {"board": board, "last_move": None}
        img_bytes = render_board_image(board)
        caption = (
            "*♟️ بـدأت مـبـاراة شـطـرنـج واقـعـيـة!*\n\n"
            "*• للتحريك اكتب الإحداثيات مباشرة في الشات:*\n"
            "مثال: `e2 e4` أو `g1 f3`\n"
            "*• للانسحاب:* `.انسحاب_شطرنج`\n\n"
            "*⚪ الدور الآن للأبيض*"
        )
        client.send_image(chat_jid, img_bytes, caption=caption)
        return

    # في حال كتب اللاعب .نقل e2 e4
    if args:
        process_chess_turn(client, chat_jid, chat_id, " ".join(args))

def process_chess_turn(client, chat_jid, chat_id, move_text):
    game = ACTIVE_GAMES.get(chat_id)
    if not game:
        return False

    board = game["board"]
    move = parse_move(board, move_text)
    if not move:
        return False

    board.push(move)
    game["last_move"] = move

    turn_text = "⚪ الأبيض" if board.turn == chess.WHITE else "⚫ الأسود"
    status_line = f"*• الدور الآن:* {turn_text}"

    if board.is_checkmate():
        winner = "⚫ الأسود" if board.turn == chess.WHITE else "⚪ الأبيض"
        status_line = f"*🏆 كـش مـلـك! الفائز هو {winner}!*"
        del ACTIVE_GAMES[chat_id]
    elif board.is_stalemate() or board.is_insufficient_material():
        status_line = "*🤝 انتهت المباراة بالتعادل!*"
        del ACTIVE_GAMES[chat_id]
    elif board.is_check():
        status_line += "\n*⚠️ كـش مـلـك (Check)!*"

    img_bytes = render_board_image(board, move)
    caption = f"*♟️ حـركـة:* `{move.uci().upper()}`\n{status_line}"
    client.send_image(chat_jid, img_bytes, caption=caption)
    return True

def check_answer(client, message, msg_text):
    chat_jid = message.Info.MessageSource.Chat
    chat_id = str(chat_jid.User)
    if chat_id in ACTIVE_GAMES:
        return process_chess_turn(client, chat_jid, chat_id, msg_text)
    return False
