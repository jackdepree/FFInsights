# core/

Shared machinery every layer uses. Nothing football-specific lives here.

- `log.py`: `get_logger(__name__)`. Masks key values in every message. Use it instead of `print`.
- `tracking.py`: the only way to use MLflow. `attempt` and `rung` for training runs, `log_model`, `log_checks` and `register` (checked runs only), `log_metrics`, `log_text`, `version_run`, `sync_champions` (the champion comes from `registry.yaml`, decision 0009), `load_model`. Importing it loads MLflow (about 5 seconds), so only modelling code imports it.
- `registry.py`: reads `projects/registry.yaml`.
- `brain.py`: the logs a row at a time (`pcf brain`, decision 0168): look up, search, add, close, check and merge hunches, ideas and findings. Use it instead of `grep` or a one-off script.
- `contract.py`: the `Expert` interface every model implements (with `benchmark`, `variant` and `first_train` where needed), `check_expert` (against the registry), the standard output schema and `check_output`, and `find(id, variant)` / `find_all(id)`.
- `vault.py`: which weeks are open (decision 0158). `window(today)` answers it from the schedule's game types and dates, and fails shut.
- `seal.py`: the sealed-week guard (decisions 0079, 0158). `seal()` at the top of every batch or exploration script makes any direct read that returns a sealed row raise `SealedSeason`; package reads aren't checked (they stop at their own `LAST`).
- `ledger.py`: the prediction ledger's files (decision 0017). `open_run`, then `Run.write` per model and `Run.close`; write once, no rows after kickoff, nothing from the future. `read` gives the counted rows (each model's first finished forecast). `ensure_clone` and `push` keep the sparse `pcf-data` clone. The live run itself is `pcf.validation.live`.
- `jobs.py`: run independent jobs as child processes, each with a time limit; `keep_awake`.
- `heartbeat.py`: a start and an end line per ledger run, pushed to `pcf-data` (decision 0084).

Paths and settings come from `pcf.config` (rule f), never from here.
