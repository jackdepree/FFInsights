"""Writes round 2's files from round 1's yards chain: only who is charged for each throw changes."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
base = (HERE / "r1e_yards.py").read_text(encoding="utf-8")


def swap(src, old, new):
    assert src.count(old) == 1, old
    return src.replace(old, new)


# the receiver's side of the catch stage (`rc`) is now its own column; the passer keeps `catch`
base = swap(base, '''def credit(data):
    t = plays(data)''', '''def centred(t):
    """The rule moves charge between players, not the season's level: its mean shift is taken back."""
    return t.with_columns(rc=c("rc") - (c("rc") - c("catch_raw")).mean().over("season"))


def rule(t):
    """Who is charged: `rc` is the receiver's part of the catch stage, `catch` the passer's."""
@@RULE@@


def credit(data):
    t = centred(rule(plays(data)))''')
base = swap(base, 'base = t.group_by("receiver_id", "season").agg(catch=c("catch").sum(),', 'base = t.group_by("receiver_id", "season").agg(catch=c("rc").sum(),')

RULES = {
    "r2a_h309_thin": ("H309 in the chain: an uncatchable throw costs the receiver nothing and the passer all of it",
        '''    miss = (c("complete") == 0) & (c("catchable") == 0).fill_null(False)
    return t.with_columns(rc=pl.when(miss).then(0.0).otherwise(c("catch")))''', True),
    "r2b_h308_thin": ("H308 in the chain: an open throw is the receiver's in full, any other half; the passer keeps a quarter of open ones",
        '''    open_ = ((c("catchable") == 1) & (c("contested") == 0)).fill_null(False)
    return t.with_columns(rc=c("catch") * pl.when(open_).then(1.0).otherwise(0.5),
                          catch=c("catch") * pl.when(open_).then(0.25).otherwise(1.0))''', True),
    "r2c_lowcp_miss": ("H309 by stand-in: a miss on a throw under a 40% completion chance costs the receiver nothing",
        '''    miss = (c("complete") == 0) & (c("pcf_cp") < 0.4).fill_null(False)
    return t.with_columns(rc=pl.when(miss).then(0.0).otherwise(c("catch")))''', False),
    "r2d_lowcp_both": ("Throws under a 40% completion chance are the passer's, caught or not",
        '''    low = (c("pcf_cp") < 0.4).fill_null(False)
    return t.with_columns(rc=pl.when(low).then(0.0).otherwise(c("catch")))''', False),
    "r2e_highcp_full": ("H308 by stand-in: throws over a 70% completion chance are the receiver's in full, the rest half",
        '''    high = (c("pcf_cp") > 0.7).fill_null(False)
    return t.with_columns(rc=c("catch") * pl.when(high).then(1.0).otherwise(0.5))''', False),
}

# the receiver's share on each kind of play, from each rule's own weights on those plays
SPLIT = '''def split(data):
    """The receiver's share by the rule's own weights (mean over that kind's charted plays) and pulls."""
    t = rule(plays(data)).filter(c("catchable").is_not_null() & c("contested").is_not_null())
    kinds = {
        "contested": (c("complete") == 1) & (c("contested") == 1),
        "clean": (c("complete") == 1) & (c("contested") == 0) & (c("catchable") == 1),
        "uncatchable": (c("complete") == 0) & (c("catchable") == 0),
    }
    out = {}
    for k, mask in kinds.items():
        m = t.filter(mask).select(r=(c("rc").abs().sum()), q=(c("catch").abs().sum()), all=c("catch_raw").abs().sum())
        r, q = m["r"][0] / m["all"][0] / K_CATCH, m["q"][0] / m["all"][0] / K_QB
        out[k] = r / (r + q)
    return out
'''
base = base[: base.index("def split(data):")] + SPLIT
base = swap(base, 'def rule(t):', 'def rule(t):\n    t = t.with_columns(catch_raw=c("catch"))')
base = swap(base, 'def rule(t):\n    t = t.with_columns(catch_raw=c("catch"))\n    """Who is charged: `rc` is the receiver\'s part of the catch stage, `catch` the passer\'s."""',
            'def rule(t):\n    """Who is charged: `rc` is the receiver\'s part of the catch stage, `catch` the passer\'s."""\n    t = t.with_columns(catch_raw=c("catch"))')

for name, (idea, rule, thin) in RULES.items():
    src = swap(base, base.splitlines()[0], f'"""{idea}"""')
    src = src.replace("@@RULE@@", rule)
    if thin:  # charting starts in 2022: nothing is pooled from before it and nothing is credited before it
        src = swap(src, "    t = centred(rule(plays(data)))\n    s_max", "    t = centred(rule(plays(data)))\n    s_max")
        src = swap(src, '    base = base.join(pos, on=["receiver_id", "season"])\n', '    base = base.join(pos, on=["receiver_id", "season"]).filter(c("season") >= 2022)\n')
        src = swap(src, 'return pl.concat([rec.select(cols), q.select(cols)], how="vertical_relaxed").sort("gsis_id", "season")',
                   'return pl.concat([rec.select(cols), q.select(cols)], how="vertical_relaxed").filter(c("season") >= 2022).sort("gsis_id", "season")')
    (HERE / f"{name}.py").write_text(src, encoding="utf-8", newline="\n")
