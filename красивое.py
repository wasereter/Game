import tkinter as tk
from tkinter import messagebox

CELL_SIZE = 60
BOARD_SIZE = 8
LIGHT_COLOR = "#F0D9B5"
DARK_COLOR = "#B58863"
DEFAULT_TIME = 300  # 5 минут

START_BOARD = [
    ["bR","bN","bB","bQ","bK","bB","bN","bR"],
    ["bp"]*8,
    [""]*8,
    [""]*8,
    [""]*8,
    [""]*8,
    ["wp"]*8,
    ["wR","wN","wB","wQ","wK","wB","wN","wR"]
]

PIECE_SYMBOLS = {
    "wK":"♔", "wQ":"♕", "wR":"♖", "wB":"♗", "wN":"♘", "wp":"♙",
    "bK":"♚", "bQ":"♛", "bR":"♜", "bB":"♝", "bN":"♞", "bp":"♟"
}

class ChessGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Шахматы на Tkinter")
        self.board_frame = tk.Frame(self.root)
        self.board_frame.pack()

        self.canvas = tk.Canvas(self.board_frame, width=CELL_SIZE*BOARD_SIZE, height=CELL_SIZE*BOARD_SIZE)
        self.canvas.pack()

        self.info_frame = tk.Frame(self.root)
        self.info_frame.pack(pady=5)

        self.turn_label = tk.Label(self.info_frame, text="Ходят белые", font=("Arial", 16))
        self.turn_label.grid(row=0, column=0, columnspan=2)

        self.time_label = tk.Label(self.info_frame, text="", font=("Arial", 14))
        self.time_label.grid(row=1, column=0, columnspan=2, pady=5)

        tk.Label(self.info_frame, text="Время на игру (сек):").grid(row=2, column=0)
        self.time_entry = tk.Entry(self.info_frame, width=5)
        self.time_entry.grid(row=2, column=1)
        self.time_entry.insert(0, str(DEFAULT_TIME))

        self.start_button = tk.Button(self.info_frame, text="Начать заново", command=self.restart_game)
        self.start_button.grid(row=3, column=0, columnspan=2, pady=5)

        self.reset_variables()
        self.draw_board()
        self.canvas.bind("<Button-1>", self.click)

        self.update_timer()

    def reset_variables(self):
        self.board = [row[:] for row in START_BOARD]
        self.turn = "w"
        self.selected = None
        self.valid_moves = []
        self.white_time = DEFAULT_TIME
        self.black_time = DEFAULT_TIME
        try:
            t = int(self.time_entry.get())
            if t > 0:
                self.white_time = t
                self.black_time = t
        except:
            pass
        self.running = True
        self.update_labels()

    def restart_game(self):
        if messagebox.askyesno("Перезапустить игру", "Вы уверены, что хотите начать заново?"):
            self.reset_variables()
            self.draw_board()

    def update_labels(self):
        self.turn_label.config(text=f"Ходят {'белые' if self.turn == 'w' else 'черные'}")
        self.time_label.config(text=f"Время - Белые: {self.format_time(self.white_time)} | Черные: {self.format_time(self.black_time)}")

    def format_time(self, seconds):
        m = seconds // 60
        s = seconds % 60
        return f"{m:02d}:{s:02d}"

    def draw_board(self):
        self.canvas.delete("all")
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                color = LIGHT_COLOR if (r + c) % 2 == 0 else DARK_COLOR
                self.canvas.create_rectangle(c*CELL_SIZE, r*CELL_SIZE,
                                             (c+1)*CELL_SIZE, (r+1)*CELL_SIZE,
                                             fill=color)
                piece = self.board[r][c]
                if piece:
                    self.canvas.create_text(c*CELL_SIZE+CELL_SIZE//2,
                                            r*CELL_SIZE+CELL_SIZE//2,
                                            text=PIECE_SYMBOLS[piece],
                                            font=("Arial", 36))
        if self.selected:
            sr, sc = self.selected
            self.canvas.create_rectangle(sc*CELL_SIZE, sr*CELL_SIZE,
                                         (sc+1)*CELL_SIZE, (sr+1)*CELL_SIZE,
                                         outline="blue", width=3)
            for (mr, mc) in self.valid_moves:
                self.canvas.create_oval(mc*CELL_SIZE+CELL_SIZE//3,
                                        mr*CELL_SIZE+CELL_SIZE//3,
                                        mc*CELL_SIZE+2*CELL_SIZE//3,
                                        mr*CELL_SIZE+2*CELL_SIZE//3,
                                        fill="blue")

    def click(self, event):
        if not self.running:
            return
        c, r = event.x // CELL_SIZE, event.y // CELL_SIZE
        if self.selected:
            if (r, c) in self.valid_moves:
                self.move_piece(self.selected, (r, c))
                if self.is_king_captured():
                    self.end_game()
                    return
                # После хода проверяем шах
                if self.is_in_check(self.turn):
                    messagebox.showinfo("Шах", f"Шах {('белому' if self.turn == 'w' else 'черному')} королю!")
                self.turn = 'b' if self.turn == 'w' else 'w'
                self.selected = None
                self.valid_moves = []
                self.update_labels()
                self.draw_board()
            else:
                piece = self.board[r][c]
                if piece and piece[0] == self.turn:
                    self.selected = (r, c)
                    self.valid_moves = self.get_valid_moves(r, c)
                    self.draw_board()
                else:
                    self.selected = None
                    self.valid_moves = []
                    self.draw_board()
        else:
            piece = self.board[r][c]
            if piece and piece[0] == self.turn:
                self.selected = (r, c)
                self.valid_moves = self.get_valid_moves(r, c)
                self.draw_board()

    def move_piece(self, start, end):
        sr, sc = start
        er, ec = end
        piece = self.board[sr][sc]
        self.board[sr][sc] = ""
        # Превращение пешки в ферзя
        if piece[1] == 'p' and (er == 0 or er == 7):
            piece = piece[0] + 'Q'
        self.board[er][ec] = piece

    def get_valid_moves(self, r, c, ignore_check=False):
        piece = self.board[r][c]
        if not piece:
            return []
        color, ptype = piece[0], piece[1]
        moves = []
        opponent = 'b' if color == 'w' else 'w'

        def add_move(nr, nc):
            if 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE:
                target = self.board[nr][nc]
                if target == "":
                    moves.append((nr, nc))
                    return True
                elif target[0] == opponent:
                    moves.append((nr, nc))
                return False
            return False

        def valid_moves_with_check_filtered(sr, sc, moves_list):
            if ignore_check:
                return moves_list
            filtered = []
            for (nr, nc) in moves_list:
                # Сделать ход виртуально
                saved_piece = self.board[nr][nc]
                self.board[nr][nc] = self.board[sr][sc]
                self.board[sr][sc] = ""
                # Проверка шаха
                in_check = self.is_in_check(color)
                # Вернуть позицию как было
                self.board[sr][sc] = self.board[nr][nc]
                self.board[nr][nc] = saved_piece
                if not in_check:
                    filtered.append((nr, nc))
            return filtered

        if ptype == 'p':
            dir = -1 if color == 'w' else 1
            nr = r + dir
            if 0 <= nr < BOARD_SIZE and self.board[nr][c] == "":
                moves.append((nr, c))
                if (color == 'w' and r == 6) or (color == 'b' and r == 1):
                    nr2 = r + 2*dir
                    if self.board[nr2][c] == "":
                        moves.append((nr2, c))
            for dc in [-1, 1]:
                nc = c + dc
                if 0 <= nc < BOARD_SIZE and 0 <= nr < BOARD_SIZE:
                    target = self.board[nr][nc]
                    if target != "" and target[0] == opponent:
                        moves.append((nr, nc))
        elif ptype == 'N':
            knight_moves = [(2,1),(2,-1),(-2,1),(-2,-1),(1,2),(1,-2),(-1,2),(-1,-2)]
            for dr, dc in knight_moves:
                nr, nc = r+dr, c+dc
                if 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE:
                    target = self.board[nr][nc]
                    if target == "" or target[0] == opponent:
                        moves.append((nr, nc))
        elif ptype == 'R':
            for dr, dc in [(1,0),(-1,0),(0,1),(0,-1)]:
                nr, nc = r+dr, c+dc
                while 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE:
                    if self.board[nr][nc] == "":
                        moves.append((nr, nc))
                    else:
                        if self.board[nr][nc][0] == opponent:
                            moves.append((nr, nc))
                        break
                    nr += dr
                    nc += dc
        elif ptype == 'B':
            for dr, dc in [(1,1),(1,-1),(-1,1),(-1,-1)]:
                nr, nc = r+dr, c+dc
                while 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE:
                    if self.board[nr][nc] == "":
                        moves.append((nr, nc))
                    else:
                        if self.board[nr][nc][0] == opponent:
                            moves.append((nr, nc))
                        break
                    nr += dr
                    nc += dc
        elif ptype == 'Q':
            for dr, dc in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]:
                nr, nc = r+dr, c+dc
                while 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE:
                    if self.board[nr][nc] == "":
                        moves.append((nr, nc))
                    else:
                        if self.board[nr][nc][0] == opponent:
                            moves.append((nr, nc))
                        break
                    nr += dr
                    nc += dc
        elif ptype == 'K':
            for dr in [-1,0,1]:
                for dc in [-1,0,1]:
                    if dr == 0 and dc == 0:
                        continue
                    nr, nc = r+dr, c+dc
                    if 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE:
                        target = self.board[nr][nc]
                        if target == "" or target[0] == opponent:
                            moves.append((nr, nc))

        # Убираем ходы, которые приводят к шаху своему королю, если ignore_check==False
        return valid_moves_with_check_filtered(r, c, moves)

    def is_in_check(self, color):
        king = color + 'K'
        kr = kc = -1
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                if self.board[r][c] == king:
                    kr, kc = r, c
                    break
            if kr != -1:
                break
        if kr == -1:  # Король не найден
            return False
        opponent = 'b' if color == 'w' else 'w'
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                piece = self.board[r][c]
                if piece and piece[0] == opponent:
                    moves = self.get_valid_moves(r, c, ignore_check=True)
                    if (kr, kc) in moves:
                        return True
        return False

    def is_king_captured(self):
        flat = sum(self.board, [])
        return 'wK' not in flat or 'bK' not in flat

    def end_game(self):
        winner = "Белые" if 'bK' not in sum(self.board, []) else "Черные"
        messagebox.showinfo("Игра окончена", f"Победили {winner}!")
        self.running = False

    def update_timer(self):
        if not self.running:
            return
        if self.turn == 'w':
            self.white_time -= 1
        else:
            self.black_time -= 1
        if self.white_time <= 0:
            messagebox.showinfo("Время вышло", "Время белых истекло. Победа черных!")
            self.running = False
            return
        if self.black_time <= 0:
            messagebox.showinfo("Время вышло", "Время черных истекло. Победа белых!")
            self.running = False
            return
        self.update_labels()
        self.root.after(1000, self.update_timer)

if __name__ == "__main__":
    root = tk.Tk()
    game = ChessGame(root)
    root.mainloop()
