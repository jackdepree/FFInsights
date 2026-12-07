"""Live adapters (decision 0085): a pipeline expert's own code, run at the live run's moment, for
the games due. An adapter changes no model. Each module has

    forecast(gateway, now, run_id, needs) -> list[live.Output]
    replay(gateway, weeks, started, run_id, needs) -> list[live.Output]

`needs` holds the outputs of the jobs it waits for (`live.NEEDS`). Replay rows are cut at each
game's own moment, like a live run's.
"""
