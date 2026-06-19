"""Game-specific configuration for twoSymGame — 3-reel, 3-row, single payline (middle row).
Two bet modes, each with a different reel set and win multiplier; no freespins.
"""

import os
from src.config.config import Config
from src.config.distributions import Distribution
from src.config.betmode import BetMode


class GameConfig(Config):

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        super().__init__()
        self.game_id = "twoSymGame"
        self.provider_number = 0
        self.working_name = "Two Symbol Game"
        self.wincap = 1000.0
        self.win_type = "lines"
        self.rtp = 0.96
        self.construct_paths()

        self.num_reels = 3
        self.num_rows = [3] * self.num_reels

        # Both H1 (win symbol) and BLANK (filler) must be registered in the
        # symbol map.  Actual win amounts are controlled by each mode's
        # win_multiplier condition, not the paytable value here.
        self.paytable = {
            (3, "H1"): 1,
            (3, "BLANK"): 0,
        }

        # Single middle-row payline (row index 1 in 0-indexed 3-row display)
        self.paylines = {1: [1, 1, 1]}

        self.include_padding = False
        self.special_symbols = {"wild": [], "scatter": []}

        # No freespins — use an unreachably high scatter count as a dummy to
        # prevent draw_board() from raising ValueError on min({}.keys()).
        self.freespin_triggers = {self.basegame_type: {999: 1}, self.freegame_type: {999: 1}}
        self.anticipation_triggers = {self.basegame_type: 0, self.freegame_type: 0}

        self.reels = {
            "100x": self.read_reels_csv_ragged(os.path.join(self.reels_path, "reels_100x.csv")),
            "1000x": self.read_reels_csv_ragged(os.path.join(self.reels_path, "reels_1000x.csv")),
        }

        conditions_100x = {
            "reel_weights": {self.basegame_type: {"100x": 1}},
            "win_multiplier": 100,
            "force_wincap": False,
            "force_freegame": False,
        }

        conditions_1000x = {
            "reel_weights": {self.basegame_type: {"1000x": 1}},
            "win_multiplier": 1000,
            "force_wincap": False,
            "force_freegame": False,
        }

        self.bet_modes = [
            BetMode(
                name="100x",
                cost=1.0,
                rtp=self.rtp,
                max_win=100.0,
                auto_close_disabled=False,
                is_feature=True,
                is_buybonus=False,
                distributions=[
                    Distribution(
                        criteria="basegame",
                        quota=1.0,
                        conditions=conditions_100x,
                    ),
                ],
            ),
            BetMode(
                name="1000x",
                cost=1.0,
                rtp=self.rtp,
                max_win=1000.0,
                auto_close_disabled=False,
                is_feature=False,
                is_buybonus=False,
                distributions=[
                    Distribution(
                        criteria="basegame",
                        quota=1.0,
                        conditions=conditions_1000x,
                    ),
                ],
            ),
        ]

    def read_reels_csv_ragged(self, file_path):
        """Read a CSV where each column is one reel strip, tolerating ragged rows.

        Unlike the SDK's read_reels_csv, empty cells are silently skipped so
        reels with different strip lengths can coexist in the same file.
        Returns list-of-lists: result[reel_index][position_index] -> symbol str.
        """
        reelstrips = None
        with open(os.path.abspath(file_path), "r", encoding="UTF-8") as f:
            for line in f:
                cells = line.strip().split(",")
                if reelstrips is None:
                    reelstrips = [[] for _ in range(len(cells))]
                for reel_idx, cell in enumerate(cells):
                    sym = "".join(ch for ch in cell if ch.strip().isalnum())
                    if sym:
                        reelstrips[reel_idx].append(sym)
        return reelstrips
