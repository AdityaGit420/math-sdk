from optimization_program.optimization_config import (
    ConstructScaling,
    ConstructParameters,
    ConstructConditions,
    ConstructFenceBias,
    verify_optimization_input,
)


class OptimizationSetup:
    def __init__(self, game_config):
        self.game_config = game_config
        wincaps = {bm.get_name(): bm.get_wincap() for bm in game_config.bet_modes}

        self.game_config.opt_params = {
            "100x": {
                "conditions": {
                    # search_conditions value is in bet units — Rust divides payoutMultiplier by 100
                    # before comparing. win_type=true (exact match) requires start==end.
                    "basegame": ConstructConditions(
                        rtp=0.96, av_win=wincaps["100x"], search_conditions=wincaps["100x"]
                    ).return_dict(),
                    "0": ConstructConditions(rtp=0, av_win=0, search_conditions=0).return_dict(),
                },
                "scaling": ConstructScaling(
                    [{"criteria": "basegame", "scale_factor": 1.0, "win_range": (1, wincaps["100x"]), "probability": 1.0}]
                ).return_dict(),
                "parameters": ConstructParameters(
                    num_show=1000,
                    num_per_fence=5000,
                    min_m2m=1.0,
                    max_m2m=5.0,
                    pmb_rtp=1.0,
                    sim_trials=1000,
                    test_spins=[100, 200, 500],
                    test_weights=[0.3, 0.4, 0.3],
                    score_type="rtp",
                ).return_dict(),
                "distribution_bias": ConstructFenceBias(
                    applied_criteria=["basegame"],
                    bias_ranges=[(1.0, 2.0)],
                    bias_weights=[0.5],
                ).return_dict(),
            },
            "1000x": {
                "conditions": {
                    "basegame": ConstructConditions(
                        rtp=0.96, av_win=wincaps["1000x"], search_conditions=wincaps["1000x"]
                    ).return_dict(),
                    "0": ConstructConditions(rtp=0, av_win=0, search_conditions=0).return_dict(),
                },
                "scaling": ConstructScaling(
                    [{"criteria": "basegame", "scale_factor": 1.0, "win_range": (1, wincaps["1000x"]), "probability": 1.0}]
                ).return_dict(),
                "parameters": ConstructParameters(
                    num_show=1000,
                    num_per_fence=5000,
                    min_m2m=1.0,
                    max_m2m=5.0,
                    pmb_rtp=1.0,
                    sim_trials=1000,
                    test_spins=[100, 200, 500],
                    test_weights=[0.3, 0.4, 0.3],
                    score_type="rtp",
                ).return_dict(),
                "distribution_bias": ConstructFenceBias(
                    applied_criteria=["basegame"],
                    bias_ranges=[(1.0, 2.0)],
                    bias_weights=[0.5],
                ).return_dict(),
            },
        }

        verify_optimization_input(self.game_config, self.game_config.opt_params)
