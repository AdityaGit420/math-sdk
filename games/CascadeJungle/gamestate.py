from game_override import GameStateOverride
from src.calculations.scatter import Scatter


class GameState(GameStateOverride):
    """Gamestate for a single spin"""

    def run_spin(self, sim: int, simulation_seed=None):
        self.reset_seed(sim)
        self.repeat = True
        while self.repeat:
            self.reset_book()
            self.draw_board()

            if sim < 3:
                print(f"\n--- Spin {sim + 1} | initial board ({len(self.board[0])} rows) ---")
                self.print_board(self.board)

            cascade_index = 0
            self.global_multiplier = self.get_cascade_multiplier(cascade_index)
            self.get_scatterpays_update_wins()
            self.emit_tumble_win_events()

            while (
                self.win_data["totalWin"] > 0
                and not self.wincap_triggered
                and cascade_index < self.config.max_cascades
            ):
                self.tumble_game_board()
                cascade_index += 1
                new_row_count = self.get_cascade_row_count(cascade_index)
                if new_row_count > len(self.board[0]):
                    self.expand_board_rows(new_row_count)
                self.global_multiplier = self.get_cascade_multiplier(cascade_index)
                self.get_scatterpays_update_wins()
                self.emit_tumble_win_events()

            self.set_end_tumble_event()
            self.win_manager.update_gametype_wins(self.gametype)

            if self.check_fs_condition() and self.check_freespin_entry():
                self.run_freespin_from_base()

            self.evaluate_finalwin()
            self.check_repeat()

        self.imprint_wins()

    def run_freespin(self):
        self.reset_fs_spin()
        while self.fs < self.tot_fs:
            # Resets global multiplier and num_rows at each individual freespin
            self.update_freespin()
            self.draw_board()

            self.get_scatterpays_update_wins()
            self.emit_tumble_win_events()

            cascade_index = 0
            while (
                self.win_data["totalWin"] > 0
                and not self.wincap_triggered
                and cascade_index < self.config.max_cascades
            ):
                self.tumble_game_board()
                cascade_index += 1
                self.update_global_mult()  # Special mechanic — increase multiplier with every tumble
                new_row_count = self.get_cascade_row_count(cascade_index)
                if new_row_count > len(self.board[0]):
                    self.expand_board_rows(new_row_count)
                self.get_scatterpays_update_wins()
                self.emit_tumble_win_events()

            self.set_end_tumble_event()
            self.win_manager.update_gametype_wins(self.gametype)

            if self.check_fs_condition():
                self.update_fs_retrigger_amt()

        self.end_freespin()
