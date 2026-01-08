import pygame
import sys
import math
import copy
import random

# --- Constants ---
WIDTH, HEIGHT = 600, 600
BG_COLOR = (245, 245, 245)
LINE_COLOR = (50, 50, 50)
HIGHLIGHT_COLOR = (200, 200, 0)      # Yellow for Active Board
SELECT_COLOR = (0, 200, 200)         # Cyan for "Please Select a Board"
X_COLOR = (200, 50, 50)
O_COLOR = (50, 50, 200)

# Game Constants
HUMAN = -1
AI = 1
EMPTY = 0
DRAW = 2

class WinnerChoosesTicTacToe:
    def __init__(self):
        self.board = [[EMPTY for _ in range(9)] for _ in range(9)]
        self.small_board_status = [0] * 9
        self.game_over_status = None
        
        # State control
        self.active_board_index = -1   # -1 means "Waiting for board selection"
        self.selecting_board = True    # Start in selection mode
        self.chooser = HUMAN           # Human picks the first board

    def check_small_board_win(self, board_idx, player):
        b = self.board[board_idx]
        wins = [(0,1,2), (3,4,5), (6,7,8), (0,3,6), (1,4,7), (2,5,8), (0,4,8), (2,4,6)]
        for w in wins:
            if b[w[0]] == b[w[1]] == b[w[2]] == player:
                return True
        return False

    def is_small_board_full(self, board_idx):
        return all(x != EMPTY for x in self.board[board_idx])

    def select_board(self, board_idx):
        # Used when a player clicks a board to start playing in it
        if self.small_board_status[board_idx] == 0:
            self.active_board_index = board_idx
            self.selecting_board = False
            return True
        return False

    def update_state(self, cell_idx, player):
        # We only play in the active board
        board_idx = self.active_board_index
        self.board[board_idx][cell_idx] = player
        
        # Check if this move finished the small board
        round_finished = False
        if self.small_board_status[board_idx] == 0:
            if self.check_small_board_win(board_idx, player):
                self.small_board_status[board_idx] = player
                round_finished = True
                self.chooser = player # The winner gets to choose next
            elif self.is_small_board_full(board_idx):
                self.small_board_status[board_idx] = DRAW
                round_finished = True
                self.chooser = player # The player who filled it chooses (simple rule)

        self.game_over_status = self.check_game_over()
        
        if self.game_over_status is None and round_finished:
            self.selecting_board = True
            self.active_board_index = -1 # Reset active board
            
    def get_valid_moves(self):
        # Return empty list if we are in selection mode
        if self.selecting_board:
            return []
            
        moves = []
        b_idx = self.active_board_index
        for c_idx in range(9):
            if self.board[b_idx][c_idx] == EMPTY:
                moves.append((b_idx, c_idx))
        return moves

    def check_game_over(self):
        s = self.small_board_status
        wins = [(0,1,2), (3,4,5), (6,7,8), (0,3,6), (1,4,7), (2,5,8), (0,4,8), (2,4,6)]
        for w in wins:
            if s[w[0]] == s[w[1]] == s[w[2]] and s[w[0]] in [AI, HUMAN]:
                return s[w[0]]
        if all(x != 0 for x in s):
            return DRAW
        return None

    # --- AI Logic ---
    
    def evaluate(self):
        score = 0
        for val in self.small_board_status:
            if val == AI: score += 100
            elif val == HUMAN: score -= 100
        return score

    def minimax(self, depth, alpha, beta, is_maximizing):
        # Simplified Minimax for single board play
        winner = self.check_game_over() 
        # Note: In this variant, check_game_over checks the WHOLE game,
        # but inside minimax we are just simulating the active board finishing.
        # So we need a local check for the active board.
        
        b_idx = self.active_board_index
        if self.check_small_board_win(b_idx, AI): return 100
        if self.check_small_board_win(b_idx, HUMAN): return -100
        if self.is_small_board_full(b_idx): return 0
        
        if depth == 0: return 0

        moves = self.get_valid_moves()
        
        if is_maximizing:
            max_eval = -math.inf
            for move in moves:
                # Simulation: We only modify the board array directly for speed here
                self.board[move[0]][move[1]] = AI
                eval = self.minimax(depth - 1, alpha, beta, False)
                self.board[move[0]][move[1]] = EMPTY # Undo
                max_eval = max(max_eval, eval)
                alpha = max(alpha, eval)
                if beta <= alpha: break
            return max_eval
        else:
            min_eval = math.inf
            for move in moves:
                self.board[move[0]][move[1]] = HUMAN
                eval = self.minimax(depth - 1, alpha, beta, True)
                self.board[move[0]][move[1]] = EMPTY # Undo
                min_eval = min(min_eval, eval)
                beta = min(beta, eval)
                if beta <= alpha: break
            return min_eval

    def get_best_move(self):
        best_val = -math.inf
        best_move = None
        moves = self.get_valid_moves()
        
        # High depth because the search space is small (9 cells)
        for move in moves:
            self.board[move[0]][move[1]] = AI
            val = self.minimax(9, -math.inf, math.inf, False)
            self.board[move[0]][move[1]] = EMPTY # Undo
            if val > best_val:
                best_val = val
                best_move = move
        return best_move

    def get_ai_board_choice(self):
        # AI Logic to choose the next board
        # Priority 1: Choose center if available
        if self.small_board_status[4] == 0: return 4
        # Priority 2: Choose corners
        corners = [0, 2, 6, 8]
        for c in corners:
            if self.small_board_status[c] == 0: return c
        # Priority 3: First available
        for i in range(9):
            if self.small_board_status[i] == 0: return i
        return -1

# --- Pygame Graphics ---

def draw_board(win, game):
    win.fill(BG_COLOR)
    margin = 20
    board_size = WIDTH - 2 * margin
    cell_size = board_size // 9
    
    # Visual Feedback for Selection Mode
    if game.game_over_status is None:
        if game.selecting_board:
            # Highlight all available boards in Cyan
            for i in range(9):
                if game.small_board_status[i] == 0:
                    bx = (i % 3) * (cell_size * 3) + margin
                    by = (i // 3) * (cell_size * 3) + margin
                    pygame.draw.rect(win, SELECT_COLOR, (bx, by, cell_size*3, cell_size*3))
        elif game.active_board_index != -1:
            # Highlight only the active board in Yellow
            b_idx = game.active_board_index
            bx = (b_idx % 3) * (cell_size * 3) + margin
            by = (b_idx // 3) * (cell_size * 3) + margin
            pygame.draw.rect(win, HIGHLIGHT_COLOR, (bx, by, cell_size * 3, cell_size * 3))

    # Draw Grid Lines
    for i in range(10):
        thickness = 4 if i % 3 == 0 else 1
        pos = margin + i * cell_size
        pygame.draw.line(win, LINE_COLOR, (pos, margin), (pos, HEIGHT - margin), thickness)
        pygame.draw.line(win, LINE_COLOR, (margin, pos), (WIDTH - margin, pos), thickness)

    # Draw Moves and Big Symbols
    font = pygame.font.SysFont('Arial', 40, bold=True)
    big_font = pygame.font.SysFont('Arial', 100, bold=True)

    for b_idx in range(9):
        # Draw Big X/O if board is done
        if game.small_board_status[b_idx] != 0:
            bx = (b_idx % 3) * (cell_size * 3) + margin
            by = (b_idx // 3) * (cell_size * 3) + margin
            center = (bx + (cell_size*3)//2, by + (cell_size*3)//2)
            status = game.small_board_status[b_idx]
            txt = "X" if status == AI else "O" if status == HUMAN else "-"
            col = X_COLOR if status == AI else O_COLOR
            surf = big_font.render(txt, True, col)
            rect = surf.get_rect(center=center)
            win.blit(surf, rect)
            continue 

        # Draw Cells
        for c_idx in range(9):
            val = game.board[b_idx][c_idx]
            if val == EMPTY: continue
            g_col = (b_idx % 3) * 3 + (c_idx % 3)
            g_row = (b_idx // 3) * 3 + (c_idx // 3)
            x = margin + g_col * cell_size + cell_size // 2
            y = margin + g_row * cell_size + cell_size // 2
            txt = "X" if val == AI else "O"
            col = X_COLOR if val == AI else O_COLOR
            surf = font.render(txt, True, col)
            rect = surf.get_rect(center=(x, y))
            win.blit(surf, rect)
    pygame.display.update()

def get_clicked_info(pos):
    margin = 20
    board_size = WIDTH - 2 * margin
    cell_size = board_size // 9
    x, y = pos
    if x < margin or x > WIDTH - margin or y < margin or y > HEIGHT - margin: return None
    col = (x - margin) // cell_size
    row = (y - margin) // cell_size
    b_idx = (row // 3) * 3 + (col // 3)
    c_idx = (row % 3) * 3 + (col % 3)
    return b_idx, c_idx

def main():
    pygame.init()
    win = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Ultimate Tic-Tac-Toe: Winner Chooses!")
    
    game = WinnerChoosesTicTacToe()
    run = True
    ai_turn = False
    
    while run:
        draw_board(win, game)
        
        # Check Game Over
        if game.game_over_status is not None:
            print(f"Game Over! Result: {game.game_over_status}")
            pygame.time.delay(3000)
            run = False
            continue

        # --- SELECTION PHASE ---
        if game.selecting_board:
            if game.chooser == AI:
                # AI Picks a board
                pygame.display.set_caption("AI is choosing a board...")
                pygame.event.pump()
                pygame.time.delay(500) # Small pause for effect
                choice = game.get_ai_board_choice()
                game.select_board(choice)
                ai_turn = True # AI plays first in the new board? Usually turns alternate. 
                # Actually, standard logic is turns alternate regardless of who picked.
                # Let's keep turn flow: If AI selected, AI is X, so it's X's turn?
                # Simpler: The turn flow (X or O) is separate from who chooses.
                # Since AI is always player 1 (X) and plays after Human, let's keep strict turns.
                # If Human just moved and won, it's AI turn.
                # So if chooser is AI, it means AI just won/moved? No.
                
                # Correction: Chooser logic vs Turn logic. 
                # If Human finishes a board, it is now AI's turn to MOVE.
                # But Human gets to CHOOSE the board.
                # So: Human chooses board -> AI moves first in that board.
                pass
            else:
                pygame.display.set_caption("Click a BLUE board to select it!")
        
        # --- PLAYING PHASE ---
        else:
            if ai_turn:
                pygame.display.set_caption("AI is thinking...")
                pygame.event.pump()
                move = game.get_best_move()
                if move:
                    game.update_state(move[1], AI)
                    ai_turn = False
                    pygame.display.set_caption("Your Turn (O)")
                continue

        # Event Handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT: run = False
            
            if event.type == pygame.MOUSEBUTTONDOWN:
                pos = pygame.mouse.get_pos()
                indices = get_clicked_info(pos)
                
                if indices:
                    b_idx, c_idx = indices
                    
                    # Logic 1: Selecting a Board
                    if game.selecting_board and game.chooser == HUMAN:
                        if game.select_board(b_idx):
                            # Once board is selected, whose turn is it?
                            # If Human selected, it means Human just finished previous board?
                            # Let's say turns always alternate.
                            # If game starts, Human chooses. Then Human moves?
                            # Let's say whoever chooses also plays first in that board.
                            ai_turn = False 
                    
                    # Logic 2: Playing a Move
                    elif not game.selecting_board and not ai_turn:
                        # Ensure click is in the ACTIVE board
                        if b_idx == game.active_board_index:
                            valid_moves = game.get_valid_moves()
                            if (b_idx, c_idx) in valid_moves:
                                game.update_state(c_idx, HUMAN)
                                
                                # If the move didn't finish the board, swap turns
                                if not game.selecting_board:
                                    ai_turn = True
                                else:
                                    # Board finished!
                                    # If Human won, Human chooses next.
                                    # If Human just won, AI should wait for choice.
                                    pass

        # AI Selection Handling (Inside Loop)
        if game.selecting_board and game.chooser == AI:
            choice = game.get_ai_board_choice()
            game.select_board(choice)
            ai_turn = True # AI chose, so AI plays first in it

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()