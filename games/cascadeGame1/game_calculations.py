"""Scatter pays game calculations"""

from src.executables.executables import Executables
from src.events.events import reveal_event


class GameCalculations(Executables):
    """Game specific calculations for Scatter sample game."""

    def _draw_cascade_board(self):
        """Draw full 8-reel board then trim to initial 5 active reels, saving the rest for expansion."""
        super().draw_board(emit_event=False)
        n = self.current_reel_count  # 5 on spin start

        # Save inactive reels for staged expansion
        self._pending_reels = list(self.board[n:])
        self._pending_reel_positions = list(self.reel_positions[n:])
        self._pending_anticipation = list(self.anticipation[n:])
        if self.config.include_padding:
            self._pending_top_symbols = list(self.top_symbols[n:])
            self._pending_bottom_symbols = list(self.bottom_symbols[n:])
        if hasattr(self, "padding_position"):
            self._pending_padding_positions = list(self.padding_position[n:])

        # Trim board to active reels only
        self.board = self.board[:n]
        self.reel_positions = self.reel_positions[:n]
        self.anticipation = self.anticipation[:n]
        if self.config.include_padding:
            self.top_symbols = self.top_symbols[:n]
            self.bottom_symbols = self.bottom_symbols[:n]
        if hasattr(self, "padding_position"):
            self.padding_position = self.padding_position[:n]

        self.get_special_symbols_on_board()
        reveal_event(self)
        if getattr(self, "_debug_active", False):
            self._print_spin_state("cascade 0 — initial board")

    def _expand_board_reels(self, new_reel_count):
        """Activate pre-drawn reels from _pending_reels up to new_reel_count."""
        count = new_reel_count - self.current_reel_count
        self.board.extend(self._pending_reels[:count])
        self.reel_positions.extend(self._pending_reel_positions[:count])
        self.anticipation.extend(self._pending_anticipation[:count])
        if self.config.include_padding:
            self.top_symbols.extend(self._pending_top_symbols[:count])
            self.bottom_symbols.extend(self._pending_bottom_symbols[:count])
        if hasattr(self, "_pending_padding_positions"):
            self.padding_position.extend(self._pending_padding_positions[:count])
            self._pending_padding_positions = self._pending_padding_positions[count:]
        self._pending_reels = self._pending_reels[count:]
        self._pending_reel_positions = self._pending_reel_positions[count:]
        self._pending_anticipation = self._pending_anticipation[count:]
        if self.config.include_padding:
            self._pending_top_symbols = self._pending_top_symbols[count:]
            self._pending_bottom_symbols = self._pending_bottom_symbols[count:]
        self.current_reel_count = new_reel_count
        self.get_special_symbols_on_board()

    def run_cascade_loop(self):
        """Execute cascades 1–N with progressive multipliers and reel expansion (max 30 cascades)."""
        _max_exp_key = max(self.config.reel_expansion_map.keys())
        _max_mult_key = max(self.config.cascade_multiplier_map.keys())

        while (
            self.win_data.get("totalWin", 0) > 0
            and not self.wincap_triggered
            and self.cascade_count < self.config.max_cascades
        ):
            self.cascade_count += 1

            # Resolve multiplier (capped at max key = 4 → x5)
            mult_key = min(self.cascade_count, _max_mult_key)
            self.current_multiplier = self.config.cascade_multiplier_map[mult_key]
            self.global_multiplier = self.current_multiplier

            # Determine reel expansion for this cascade stage
            exp_key = min(self.cascade_count, _max_exp_key)
            target_reel_count = self.config.reel_expansion_map[exp_key]
            will_expand = target_reel_count > self.current_reel_count

            # Remove winning symbols, apply gravity, fill new symbols from reel strip
            self.tumble_game_board()

            # Activate additional reel(s) if this cascade stage expands the grid
            if will_expand:
                self._expand_board_reels(target_reel_count)

            # Reveal board after tumble and any expansion
            reveal_event(self)

            # Evaluate wins on updated board with cascade multiplier applied
            self.get_scatterpays_update_wins()
            self.emit_tumble_win_events()

            if getattr(self, "_debug_active", False):
                expand_note = f"  [grid expanded to {target_reel_count} reels]" if will_expand else ""
                self._print_spin_state(f"cascade {self.cascade_count}{expand_note}")

            if self.win_data["totalWin"] > 0:
                self.total_win_this_spin = self.win_manager.spin_win
                self.emit_cascade_multiplier_event()
                self.emit_remove_symbols_event()
                self.emit_setwin_cascade_event()
                if will_expand:
                    self.emit_reel_expand_event(target_reel_count)

    def get_board_multipliers(self, multiplier_key: str = "multiplier") -> list:
        """Find multiplier from board using winning positions."""
        board_mult = 0
        mult_info = []
        for reel, _ in enumerate(self.board):
            for row, _ in enumerate(self.board[reel]):
                if self.board[reel][row].check_attribute(multiplier_key):
                    board_mult += self.board[reel][row].get_attribute(multiplier_key)
                    mult_info.append(
                        {"reel": reel, "row": row, "value": self.board[reel][row].get_attribute(multiplier_key)}
                    )

        return max(1, board_mult), mult_info
