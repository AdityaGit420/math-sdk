"""Main entry point for twoSymGame simulation."""

from gamestate import GameState
from game_config import GameConfig
from game_optimization import OptimizationSetup
from optimization_program.run_script import OptimizationExecution
from src.state.run_sims import create_books
from src.write_data.write_configs import generate_configs

if __name__ == "__main__":

    num_threads = 1
    rust_threads = 20
    batching_size = 50000
    compression = True
    profiling = False

    # 100x mode: ~0.96% hit freq → 100k gives ~960 wins (good accuracy)
    # 1000x mode: ~0.096% hit freq → 1M gives ~960 wins (good accuracy)
    num_sim_args = {
        "100x": int(1e5),
        "1000x": int(1e5),
    }

    run_conditions = {
        "run_sims": True,
        "run_optimization": True,
        "run_analysis": False,
        "run_format_checks": False,
    }
    target_modes = list(num_sim_args.keys())

    config = GameConfig()
    gamestate = GameState(config)

    if run_conditions["run_optimization"] or run_conditions["run_analysis"]:
        optimization_setup_class = OptimizationSetup(config)

    if run_conditions["run_sims"]:
        # Delete stale publish lookup tables so the SDK regenerates them from fresh simulation data.
        # The SDK skips _0 files that already exist (intended for the optimization workflow);
        # without this, re-simulating without optimization leaves old _0 files in place.
        import glob as _glob, os as _os
        for f in _glob.glob(_os.path.join(config.publish_path, "lookUpTable_*_0.csv")):
            _os.remove(f)
        create_books(
            gamestate,
            config,
            num_sim_args,
            batching_size,
            num_threads,
            compression,
            profiling,
        )

    generate_configs(gamestate)

    if run_conditions["run_optimization"]:
        OptimizationExecution().run_all_modes(config, target_modes, rust_threads)
        generate_configs(gamestate)
