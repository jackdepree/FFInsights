"""The pieces of the stack, as column lists, and helpers to score drop-one tables."""
import sys
sys.path.insert(0, 'deep')
import lib, polars as pl

PIECES = {
    'pie': ['b__t_pie', 'b__c_pie'],
    't_pie': ['b__t_pie'],
    'c_pie': ['b__c_pie'],
    't_act': ['v3__t_act'],
    'c_act': ['b__c_act'],
    't_pos': ['b__t_pos'],
    'c_gl': ['b__c_gl'],
    't_sharp': ['b__t_sharp'],
    'per_snap': ['b__t_ps', 'b__c_ps'],
    't_rank': ['b__t_rank'],
    'pd': ['x__t_pd_snap', 'x__c_pd_snap'],
    'ship': ['p__t_ship', 'p__c_ship'],
    'kernel': ['k__t_chg_room_kernel', 'k__c_chg_room_kernel'],
    'mix': ['m__t_shr_mix'],
}


def frame(stage):
    parts = {
        'b': lib.walk('winners_base.py', stage),
        'x': lib.walk('deep/x1_variants.py', stage),
        'p': lib.walk('deep/x6_plain.py', stage),
        'k': lib.walk('round2/r2-3_chg_room_kernel.py', stage),
        'm': lib.walk('round2/r2-4_posmix_shrunk.py', stage),
        'v3': lib.walk('deep/v3_t_act.py', stage),
    }
    return lib.merged(stage, parts)


def cols(names):
    return [x for n in names for x in PIECES[n]]


def increment(stage, fr, keep, piece, label):
    """The piece's gain beside the other kept pieces (same fits as the stack with it)."""
    rest = [n for n in keep if n != piece]
    return lib.evaluate(stage, fr, cols(rest), PIECES[piece], label)
