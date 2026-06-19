from game_executables import *
from src.events.events import update_freespin_event, update_global_mult_event
from src.calculations.statistics import get_random_outcome


class GameStateOverride(GameExecutables):
    """
    This class is is used to override or extend universal state.py functions.
    e.g: A specific game may have custom book properties to reset
    """

    def reset_book(self):
        self.config.num_rows = [4] * self.config.num_reels  # Reset to min rows before board init
        super().reset_book()
        self.tumble_win = 0

    def reset_fs_spin(self):
        self.config.num_rows = [4] * self.config.num_reels
        super().reset_fs_spin()
        self.global_multiplier = 1

    def update_freespin(self) -> None:
        """Reset rows to base before each individual freespin draw."""
        self.config.num_rows = [4] * self.config.num_reels
        super().update_freespin()

    def assign_special_sym_function(self):
        self.special_symbol_functions = {"M": [self.assign_mult_property]}

    def assign_mult_property(self, symbol):
        """Use betmode conditions to assign multiplier attribute to multiplier symbol."""
        multiplier_value = get_random_outcome(
            self.get_current_distribution_conditions()["mult_values"][self.gametype]
        )
        symbol.assign_attribute({"multiplier": multiplier_value})

    def check_game_repeat(self):
        """Verify final win matches required betmode conditions."""
        if self.repeat == False:
            win_criteria = self.get_current_betmode_distributions().get_win_criteria()
            if win_criteria is not None and self.final_win != win_criteria:
                self.repeat = True

    def get_cascade_multiplier(self, cascade_index: int) -> int:
        """Return win multiplier for a given cascade stage. Capped at 5 for base game."""
        return min(cascade_index + 1, 5)

    def get_cascade_row_count(self, cascade_index: int) -> int:
        """Return target row count for a given cascade stage. Expands 4→8, capped at max_cascade_rows."""
        return min(cascade_index + 4, self.config.max_cascade_rows)

    def expand_board_rows(self, target_row_count: int) -> None:
        """Reveal symbols above the current board top to expand each reel to target_row_count rows."""
        for reel in range(self.config.num_reels):
            rows_to_add = target_row_count - len(self.board[reel])
            for _ in range(rows_to_add):
                if self.config.include_padding:
                    # Reveal the current top-padding symbol as the new top board row
                    new_sym = self.top_symbols[reel]
                    self.reel_positions[reel] = (self.reel_positions[reel] - 1) % len(self.reelstrip[reel])
                    # Advance the padding pointer one step further up the strip
                    padding_pos = (self.reel_positions[reel] - 1) % len(self.reelstrip[reel])
                    self.top_symbols[reel] = self.create_symbol(self.reelstrip[reel][padding_pos])
                else:
                    self.reel_positions[reel] = (self.reel_positions[reel] - 1) % len(self.reelstrip[reel])
                    new_sym = self.create_symbol(self.reelstrip[reel][self.reel_positions[reel]])
                self.board[reel].insert(0, new_sym)
        self.config.num_rows = [target_row_count] * self.config.num_reels
        self.get_special_symbols_on_board()
