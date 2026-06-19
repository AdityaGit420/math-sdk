from game_calculations import GameCalculations
from src.events.events import win_info_event


class GameExecutables(GameCalculations):

    def evaluate_payline_win(self):
        """Check the middle row of all 3 reels for a full H1 match."""
        payline_row = 1
        win_sym = "H1"
        win_mult = self.get_current_distribution_conditions().get("win_multiplier", 0)

        all_match = all(
            self.board[reel][payline_row].name == win_sym
            for reel in range(self.config.num_reels)
        )

        total_win = float(win_mult) if all_match else 0.0
        self.win_data = {"totalWin": total_win, "wins": []}

        if all_match:
            self.win_data["wins"].append(
                {
                    "symbol": win_sym,
                    "kind": self.config.num_reels,
                    "win": total_win,
                    "positions": [
                        {"reel": r, "row": payline_row}
                        for r in range(self.config.num_reels)
                    ],
                }
            )
            win_info_event(self, include_padding_index=False)

        self.win_manager.update_spinwin(total_win)
