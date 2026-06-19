from game_override import GameStateOverride
from src.calculations.scatter import Scatter
from src.events.events import set_win_event

DEBUG_PRINT_SPINS = 3  # print console output for the first N spins only (0 = off)


class GameState(GameStateOverride):
    """Gamestate for a single spin"""

    # --- Console debug printer ---

    def _print_spin_state(self, label: str = ""):
        """Print current board, reel positions, and win info to console."""
        cols = self.current_reel_count
        rows = self.config.num_rows[0]
        print(f"\n{'-' * (cols * 5 + 2)}")
        if label:
            print(f"  {label}")
        print(f"  Grid: {cols} reels x {rows} rows   |   Multiplier: x{self.current_multiplier}")
        print(f"  Reel stop positions: {self.reel_positions}")
        self.print_board(self.board)
        if self.win_data.get("totalWin", 0) > 0:
            print(f"  * WIN this cascade: {self.win_data['totalWin']:.2f}  (running total: {self.win_manager.spin_win:.2f})")
            for w in self.win_data["wins"]:
                positions_str = ", ".join(f"r{p['reel']}c{p['row']}" for p in w["positions"])
                print(f"    {w['symbol']:4s}  count={len(w['positions'])}  pay={w['win']:.2f}  [{positions_str}]")
        else:
            print("  (no win this cascade)")

    # --- Cascade event emitters ---

    def emit_cascade_multiplier_event(self):
        """Emit current cascade multiplier value."""
        self.book.add_event({
            "index": len(self.book.events),
            "type": "cascadeMultiplier",
            "multiplier": int(self.current_multiplier),
        })

    def emit_remove_symbols_event(self):
        """Emit positions of all winning symbols about to be removed."""
        positions = []
        for win in self.win_data.get("wins", []):
            for pos in win["positions"]:
                row_offset = 1 if self.config.include_padding else 0
                positions.append({"reel": pos["reel"], "row": pos["row"] + row_offset})
        self.book.add_event({
            "index": len(self.book.events),
            "type": "removeSymbols",
            "positions": sorted(positions, key=lambda p: (p["reel"], p["row"])),
        })

    def emit_reel_expand_event(self, new_reel_count):
        """Emit grid expansion notification (only when grid grows)."""
        self.book.add_event({
            "index": len(self.book.events),
            "type": "reelExpand",
            "activeReels": int(new_reel_count),
        })

    def emit_setwin_cascade_event(self):
        """Emit running total win accumulated so far this spin."""
        set_win_event(self)

    # --- Spin logic ---

    def run_spin(self, sim: int, simulation_seed=None):
        self.reset_seed(sim)
        self._debug_active = DEBUG_PRINT_SPINS > 0 and sim < DEBUG_PRINT_SPINS
        self.repeat = True
        while self.repeat:
            self.reset_book()

            # Reset cascade state variables for every new spin
            self.cascade_count = 0
            self.current_multiplier = 1
            self.current_reel_count = 5
            self.total_win_this_spin = 0
            self.global_multiplier = 1

            # Draw initial 5-reel board (saves reels 6-8 for staged expansion)
            self._draw_cascade_board()

            if self._debug_active:
                print(f"\n{'=' * 50}")
                print(f"  SPIN {sim}  -  cascade 0  (initial draw)")
                print(f"{'=' * 50}")

            # Evaluate cascade-0 wins then run full cascade loop
            self.execute_base_cascade_wins()

            if self._debug_active:
                print(f"\n  -- SPIN {sim} COMPLETE  |  total win: {self.win_manager.spin_win:.2f}  |  cascades: {self.cascade_count}  |  final reels: {self.current_reel_count}")

            # End-of-spin: emit setTotalWin (and setWin if any win exists)
            self.set_end_tumble_event()
            self.win_manager.update_gametype_wins(self.gametype)

            if self.check_fs_condition() and self.check_freespin_entry():
                self.run_freespin_from_base()

            # Emit finalWin (capped at max_win_multiplier)
            self.evaluate_finalwin()
            self.check_repeat()

        self.imprint_wins()

    def run_freespin(self):
        self.reset_fs_spin()
        while self.fs < self.tot_fs:
            self.update_freespin()
            self.draw_board()

            self.get_scatterpays_update_wins()
            self.emit_tumble_win_events()

            while self.win_data["totalWin"] > 0 and not (self.wincap_triggered):
                self.tumble_game_board()
                self.update_global_mult()

                self.get_scatterpays_update_wins()
                self.emit_tumble_win_events()

            self.set_end_tumble_event()
            self.win_manager.update_gametype_wins(self.gametype)

            if self.check_fs_condition():
                self.update_fs_retrigger_amt()

        self.end_freespin()
