"""The stat list, the families, the spellings and the split. Run before anything is measured:
writes stats.csv, families.csv (the split) and prints counts. Reads the logged lists only to mark
which cells are never logged (no football data).

A line below: name | family | positions | numerator | denominator | floor | count | event | per |
source | choices | sign | names to find it by in our lists (regexes, ';' separated)
"""
from __future__ import annotations

import csv
import random
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHAINS = HERE.parent
PROJECTS = CHAINS.parents[1]
SEED = 2026
QUESTIONS = ("within", "next", "moved", "inherit", "forecast")
ERAS = (("2006-2015", 2006, 2015), ("2016-2024", 2016, 2024))
FIRST = {"pbp": 2006, "ffo": 2006, "snaps": 2013, "part": 2016, "ngs": 2016, "pfr": 2018, "ftn": 2022}
PARTS = {"train": 0.6, "tune": 0.2, "final": 0.2}
ALIAS = {"R": ["WR", "TE", "RB"], "Q": ["QB"], "D": ["DL", "LB", "DB"], "T": ["TEAM_O"],
         "X": ["TEAM_D"], "TX": ["TEAM_O", "TEAM_D"], "W": ["WR", "TE"], "O": ["OL"]}

SPEC = """
# ---- targets (who is thrown to)
target share|targets|R|tgt|tm_tgt|100|share|target|team_total|pbp|2|good|target share
targets per game|targets|R|tgt|g|6|events|target|game|pbp|2|good|targets (a|per) game
air-yards share|targets|R|rec_air|tm_air|700|share|target|team_total|pbp|2|good|air[- ]yards share;share of (the )?air yards
targets per route|targets|R|tgt_rt|routes|100|rate|target|route|part|2|good|targets (a|per) route;TPRR
targets per snap|targets|R|tgt|off_snap|150|rate|target|snap|snaps|2|good|targets (a|per) snap
red-zone target share|targets|R|tgt_rz|tm_tgt_rz|15|share|target|team_total|pbp|2|good|red[- ]zone target share;red[- ]zone targets
end-zone targets per target|targets|R|tgt_ez|tgt|30|rate|target|target|pbp|2|neutral|end[- ]zone target
third-down target share|targets|R|tgt_3d|tm_tgt_3d|20|share|target|team_total|pbp|2|good|third[- ]down target
middle-of-field target rate|targets|R|tgt_mid|tgt|30|rate|target|target|pbp|2|neutral|middle[- ]of[- ](the[- ])?field;middle target
expected receptions per target|targets|R|x_rec|tgt|30|expected|target|target|ffo|2|good|expected receptions;expected catch
# ---- depth of target
depth of target|depth|R|rec_air|tgt|30|depth|target|target|pbp|2|neutral|depth of target;aDOT;target depth
deep-target rate|depth|R|tgt_deep|tgt|30|rate|target|target|pbp|2|neutral|deep[- ]target;deep target rate
behind-the-line target rate|depth|R|tgt_short|tgt|30|rate|target|target|pbp|2|neutral|behind the line;behind the LOS
QB depth of throw|depth|Q|pa_air|att|100|depth|pass|attempt|pbp|1|neutral|depth of (throw|target);QB aDOT;air yards (a|per) attempt
QB deep-throw rate|depth|Q|att_deep|att|100|rate|pass|attempt|pbp|1|neutral|deep[- ](ball|throw|pass) rate
QB short-throw rate|depth|Q|att_short|att|100|rate|pass|attempt|pbp|1|neutral|short[- ](throw|pass) rate;behind[- ]the[- ]line throws
QB past-the-sticks rate|depth|Q|att_sticks|att|100|rate|pass|attempt|pbp|1|neutral|past the sticks;beyond the sticks;to the sticks
QB middle-throw rate|depth|Q|att_mid|att|100|rate|pass|attempt|pbp|1|neutral|throws over the middle;middle[- ]of[- ](the[- ])?field
QB NGS air yards to the sticks|depth|Q|ngs_ays|att_ngs|100|depth|pass|attempt|ngs|1|neutral|air yards to (the )?sticks
QB NGS aggressiveness|depth|Q|ngs_aggr|att_ngs|100|rate|pass|attempt|ngs|1|neutral|aggressiveness
# ---- catching
catch rate|catching|R|rec|tgt|30|rate|catch|target|pbp|2|good|catch rate;catch%
drop rate (FTN)|catching|R|ftn_drop|ftn_tgt|25|rate|catch|target|ftn|1|bad|drop rate;drops
contested-target rate|catching|R|ftn_contest|ftn_tgt|25|rate|catch|target|ftn|2|neutral|contested
catchable-target rate|catching|R|ftn_catchable|ftn_tgt|25|rate|catch|target|ftn|2|good|catchable
drop rate (PFR)|catching|R|pfr_drop|tgt|30|rate|catch|target|pfr|1|bad|drop rate;drops
QB receivers' drop rate|catching|Q|pfr_qbdrop|att|100|rate|catch|attempt|pfr|2|bad|drop rate;drops
QB catchable-throw rate|catching|Q|ftn_catchable|ftn_att|100|rate|catch|attempt|ftn|1|good|catchable
# ---- receiving yards
yards per target|passyards|R|rec_yd|tgt|30|yards|target|target|pbp|2|good|yards (a|per) target;Y/T
yards per catch|passyards|R|rec_yd|rec|20|yards|catch|catch|pbp|2|good|yards (a|per) (catch|reception);Y/R
yards per route run|passyards|R|rec_yd_rt|routes|100|yards|target|route|part|2|good|yards (a|per) route;YPRR
receiving yards per game|passyards|R|rec_yd|g|6|yards|target|game|pbp|3|good|receiving yards (a|per) game
receiving EPA per target|passyards|R|rec_epa|tgt|30|epa|target|target|pbp|3|good|receiving EPA;EPA (a|per) target
receiving success per target|passyards|R|rec_suc|tgt|30|success|target|target|pbp|3|good|success (a|per) target;receiving success
receiving first downs per target|passyards|R|rec_fd|tgt|30|success|target|target|pbp|3|good|first downs (a|per) target
receiving yards over expected per target|passyards|R|ffo_rec_oe|tgt|30|over_expected|target|target|ffo|2|good|receiving yards over expected
20-yard catch rate|passyards|R|rec_20|tgt|30|rate|catch|target|pbp|2|good|explosive (catch|reception);20\\+[- ]yard (catch|reception)
receiving yards share|passyards|R|rec_yd|tm_rec_yd|700|share|target|team_total|pbp|2|good|receiving[- ]yards share;share of (the )?receiving yards
third-down conversion per target|downs|R|rec_3conv|tgt_3d|12|success|target|chance|pbp|2|good|third[- ]down conversion
# ---- yards after catch
yards after catch per catch|yac|R|yac|rec|20|yards|catch|catch|pbp|1|good|yards after (the )?catch;YAC
YAC over expected per catch|yac|R|yacoe|rec_x|20|over_expected|catch|catch|pbp|1|good|YAC over expected;yards after catch over expected
YAC share of receiving yards|yac|R|yac|rec_yd|200|share|catch|yard|pbp|1|neutral|YAC share;share of yards after
NGS YAC above expectation|yac|R|ngs_yacoe|rec_ngs|20|over_expected|catch|catch|ngs|1|good|YAC above expect
QB yards after catch per completion|yac|Q|pa_yac|cmp|60|yards|catch|catch|pbp|2|neutral|QB.*yards after (the )?catch;yards after catch.*QB
# ---- separation
cushion|separation|R|ngs_cush|tgt_ngs|30|depth|target|target|ngs|1|neutral|cushion
separation|separation|R|ngs_sep|tgt_ngs|30|depth|target|target|ngs|1|good|separation
# ---- snaps and use
offensive snap share|snaps|RB,WR,TE,QB,OL|off_snap|tm_off_snap|200|share|snap|team_total|snaps|1|good|snap share;offensive snaps
snaps per game|snaps|RB,WR,TE,OL,QB|off_snap|g|6|events|snap|game|snaps|1|good|snaps (a|per) game
defensive snap share|snaps|D|def_snap|tm_def_snap|200|share|snap|team_total|snaps|1|good|snap share;defensive snaps
special-teams snap share|snaps|RB,WR,TE,D|st_snap|tm_st_snap|100|share|snap|team_total|snaps|1|neutral|special[- ]teams snap
pass-play participation rate|snaps|RB,WR,TE|routes|tm_db_part|150|rate|snap|team_total|part|1|neutral|route participation;routes run
pass share of own snaps|snaps|RB,WR,TE|routes|onf_plays|200|rate|snap|snap|part|1|neutral|pass snaps;route share
# ---- carries (how often the back is used)
carry share|carries|RB,QB,WR|car|tm_car|100|share|carry|team_total|pbp|1|good|carry share;rush(ing)? share
carries per game|carries|RB,QB|car|g|6|events|carry|game|pbp|1|good|carries (a|per) game
carries per snap|carries|RB|car|off_snap|150|rate|carry|snap|snaps|1|neutral|carries (a|per) snap
goal-line carry share|carries|RB,QB|car_gl|tm_car_gl|8|share|carry|team_total|pbp|1|good|goal[- ]line carr
red-zone carry share|carries|RB,QB|car_rz|tm_car_rz|15|share|carry|team_total|pbp|1|good|red[- ]zone carr
short-yardage carry share|carries|RB,QB|car_short|tm_car_short|10|share|carry|team_total|pbp|1|good|short[- ]yardage
# ---- run direction
inside-run rate|rundir|RB|car_in|car|50|rate|carry|carry|pbp|2|neutral|inside run;run gap;up the middle
outside-run rate|rundir|RB|car_end|car|50|rate|carry|carry|pbp|2|neutral|outside run;off the edge;edge run
left-run rate|rundir|RB|car_left|car|50|rate|carry|carry|pbp|2|neutral|run(s)? left;left[- ]side run
# ---- rushing yards
yards per carry|rushyards|RB,QB,WR|ru_yd|car|30|yards|carry|carry|pbp|3|good|yards (a|per) carry;YPC
rushing EPA per carry|rushyards|RB,QB|ru_epa|car|30|epa|carry|carry|pbp|3|good|EPA (a|per) (carry|rush);rushing EPA
rushing success rate|rushyards|RB,QB|ru_suc|car|30|success|carry|carry|pbp|3|good|rush(ing)? success
rushing first downs per carry|rushyards|RB|ru_fd|car|50|success|carry|carry|pbp|3|good|first downs (a|per) carry
rushing yards per game|rushyards|RB,QB|ru_yd|g|6|yards|carry|game|pbp|3|good|rushing yards (a|per) game
rushing yards over expected per carry|rushyards|RB|ffo_ru_oe|car|50|over_expected|carry|carry|ffo|2|good|yards over expected;RYOE
NGS yards over expected per carry|rushyards|RB|ngs_ryoe|car_ngs|50|over_expected|carry|carry|ngs|2|good|yards over expected;RYOE
NGS rush efficiency|rushyards|RB|ngs_eff|car_ngs|50|rate|carry|carry|ngs|2|neutral|rush(ing)? efficiency
NGS time behind the line|rushyards|RB|ngs_tlos|car_ngs|50|time|carry|carry|ngs|1|neutral|time (to|behind) (the )?(line|los)
NGS share of carries into stacked boxes|rushyards|RB|ngs_box8|car_ngs|50|rate|carry|carry|ngs|2|neutral|stacked box;8\\+ defenders;eight in the box
# ---- explosive and stuffed runs
10-yard run rate|runburst|RB,QB|car_10|car|30|rate|carry|carry|pbp|3|good|explosive run;10\\+[- ]yard run
stuffed-run rate|runburst|RB,QB|car_stuff|car|30|rate|carry|carry|pbp|3|bad|stuff(ed)? (run|rate)
20-yard run rate|runburst|RB|car_20|car|50|rate|carry|carry|pbp|3|good|20\\+[- ]yard run;breakaway
# ---- contact
yards before contact per carry|contact|RB,QB|pfr_ybc|car_pfr|40|yards|carry|carry|pfr|3|good|yards before contact
yards after contact per carry|contact|RB,QB|pfr_yac_c|car_pfr|40|yards|carry|carry|pfr|1|good|yards after contact
broken tackles per carry|contact|RB,QB|pfr_brk|car_pfr|40|rate|carry|carry|pfr|1|good|broken tackle
# ---- touchdowns
receiving TDs per target|touchdowns|R|rec_td|tgt|30|td|target|target|pbp|3|good|touchdown rate;TD rate;receiving touchdown
rushing TDs per carry|touchdowns|RB,QB|ru_td|car|30|td|carry|carry|pbp|3|good|touchdown rate;TD rate;rushing touchdown
passing TDs per attempt|touchdowns|Q|pa_td|att|100|td|pass|attempt|pbp|3|good|passing touchdown rate;TD rate
TDs over expected per chance|touchdowns|RB,WR,TE|ffo_td_oe|chances|40|over_expected|snap|chance|ffo|3|good|touchdowns? over expected;TD luck
QB TDs over expected per attempt|touchdowns|Q|ffo_patd_oe|att|100|over_expected|pass|attempt|ffo|3|good|touchdowns? over expected;TD luck
red-zone TD rate per red-zone throw|touchdowns|Q|td_rz|att_rz|20|td|pass|chance|pbp|3|good|red[- ]zone (TD|touchdown)
TDs per game|touchdowns|RB,WR,TE|tot_td|g|6|td|snap|game|pbp|3|good|touchdowns (a|per) game
# ---- dropback volume
dropbacks per game|playcall|Q|db|g|6|events|dropback|game|pbp|2|neutral|dropbacks (a|per) game;pass attempts (a|per) game
pass yards per game|passyards|Q|pa_yd|g|6|yards|pass|game|pbp|3|good|passing yards (a|per) game
dropback share of team|playcall|Q|db|tm_db|150|share|dropback|team_total|pbp|1|good|dropback share
designed runs per game|carries|Q|car_design|g|6|events|carry|game|pbp|1|neutral|designed (QB )?run
shotgun rate (QB)|formation|Q|db_shot|db|100|rate|dropback|dropback|pbp|1|neutral|shotgun
no-huddle rate (QB)|pace|Q|db_nh|db|100|rate|dropback|dropback|pbp|1|neutral|no[- ]huddle
# ---- completion and accuracy
completion rate|catching|Q|cmp|att|100|rate|pass|attempt|pbp|2|good|completion (rate|percentage|%);comp%
completion over expected|catching|Q|cpoe_sum|cpoe_n|100|over_expected|pass|attempt|pbp|2|good|CPOE;completion.*over expected
NGS completion over expected|catching|Q|ngs_cpoe|att_ngs|100|over_expected|pass|attempt|ngs|2|good|CPOE;completion.*above expect
bad-throw rate|catching|Q|pfr_bad|att|100|rate|pass|attempt|pfr|1|bad|bad[- ]throw
throwaway rate|catching|Q|ftn_throwaway|ftn_att|100|rate|pass|attempt|ftn|1|neutral|throwaway;throw[- ]away
third-down conversion rate (QB)|downs|Q|conv_3d|att_3d|40|success|pass|chance|pbp|3|good|third[- ]down conversion
# ---- passing yards and EPA
yards per attempt|passyards|Q|pa_yd|att|100|yards|pass|attempt|pbp|3|good|yards (a|per) (pass )?attempt;Y/A;YPA
yards per completion|passyards|Q|pa_yd|cmp|60|yards|pass|catch|pbp|3|good|yards (a|per) completion
EPA per dropback|passyards|Q|db_epa|db|100|epa|dropback|dropback|pbp|3|good|EPA (a|per) (dropback|pass)
success per dropback|passyards|Q|db_suc|db|100|success|dropback|dropback|pbp|3|good|success (a|per) dropback;dropback success
first downs per attempt|passyards|Q|pa_fd|att|100|success|pass|attempt|pbp|3|good|first downs (a|per) (pass )?attempt
passing yards over expected per attempt|passyards|Q|ffo_pa_oe|att|100|over_expected|pass|attempt|ffo|3|good|passing yards over expected
20-yard completion rate|passyards|Q|cmp_20|att|100|rate|pass|attempt|pbp|3|good|explosive pass;20\\+[- ]yard (pass|completion)
# ---- sacks
sack rate (QB)|sacks|Q|sk|db|100|rate|sack|dropback|pbp|1|bad|sack rate;sacks (a|per) dropback
sack yards per sack|sacks|Q|sk_yd|sk|15|yards|sack|sack|pbp|1|bad|sack yards
sacks per game (defender)|sacks|D|sk_d|g|6|events|sack|game|pbp|2|good|sacks (a|per) game;pass[- ]rusher sacks;individual sacks
sacks per snap (defender)|sacks|D|sk_d|def_snap|200|rate|sack|snap|snaps|2|good|sacks (a|per) snap;sack rate
# ---- pressure and hits
QB hit rate|pressure|Q|qbhit|db|100|rate|pressure|dropback|pbp|2|bad|QB hit
pressure rate faced|pressure|Q|pfr_press|db|100|rate|pressure|dropback|pfr|2|bad|pressure rate;pressured
blitz rate faced|pressure|Q|pfr_blitz|db|100|rate|pressure|dropback|pfr|1|neutral|blitz(ed)? rate;blitz
hurry rate faced|pressure|Q|pfr_hurry|db|100|rate|pressure|dropback|pfr|2|bad|hurr(y|ied)
QB hits per game (defender)|pressure|D|qbhit_d|g|6|events|pressure|game|pbp|2|good|QB hits
pressures per snap (defender)|pressure|D|pfr_dpress|def_snap|200|rate|pressure|snap|pfr|2|good|pressure rate;pressures
blitzes per snap (defender)|pressure|D|pfr_dblitz|def_snap|200|rate|pressure|snap|pfr|1|neutral|blitz
# ---- interceptions and pass defence
interception rate (QB)|interceptions|Q|int|att|100|rate|interception|attempt|pbp|3|bad|interception rate;INT rate
interception-worthy throw rate|interceptions|Q|ftn_intworthy|ftn_att|100|rate|interception|attempt|ftn|1|bad|interception[- ]worthy;turnover[- ]worthy
interceptions per game (defender)|interceptions|D|int_d|g|6|events|interception|game|pbp|3|good|interceptions;takeaway
passes defended per game|passdefense|D|pd|g|6|events|passdefense|game|pbp|2|good|passes defended;pass breakup
passes defended per snap|passdefense|D|pd|def_snap|200|rate|passdefense|snap|snaps|2|good|passes defended;pass breakup
targets faced per snap|passdefense|D|pfr_dtgt|def_snap|200|rate|passdefense|snap|pfr|2|neutral|targets allowed;coverage targets
completion rate allowed|passdefense|D|pfr_dcmp|pfr_dtgt|30|rate|passdefense|target|pfr|2|bad|completion (rate|percentage) allowed
yards per target allowed|passdefense|D|pfr_dyd|pfr_dtgt|30|yards|passdefense|target|pfr|3|bad|yards (a|per) target allowed;coverage yards
depth of target faced|passdefense|D|pfr_dadot|pfr_dtgt|30|depth|passdefense|target|pfr|2|neutral|target depth allowed;depth of target faced
# ---- tackles
tackles per game|tackles|D|tkl|g|6|events|tackle|game|pbp|2|neutral|tackles (a|per) game;tackle numbers
tackles per snap|tackles|D|tkl|def_snap|200|rate|tackle|snap|snaps|2|neutral|tackles (a|per) snap;tackle rate
solo share of tackles|tackles|D|solo|tkl|30|share|tackle|tackle|pbp|1|neutral|solo tackle
tackle depth|tackles|D|tkl_depth|tkl|30|depth|tackle|tackle|pbp|2|bad|tackle depth;depth of tackle
missed-tackle rate|tackles|D|pfr_mtkl|pfr_tkl_att|30|rate|tackle|chance|pfr|1|bad|missed[- ]tackle
tackles on special teams per game|tackles|D|st_tkl|g|6|events|tackle|game|pbp|2|neutral|special[- ]teams tackle
# ---- stops and tackles for loss
tackles for loss per game|stops|D|tfl|g|6|events|stop|game|pbp|2|good|tackles for loss;TFL
tackles for loss per snap|stops|D|tfl|def_snap|200|rate|stop|snap|snaps|2|good|tackles for loss;TFL
stop share of tackles|stops|D|stop|tkl|30|share|stop|tackle|pbp|2|good|stop rate;run stop
forced fumbles per game|stops|D|ff|g|6|events|stop|game|pbp|2|good|forced fumble
# ---- fumbles
fumbles per touch|fumbles|RB,WR,TE|fum|touches|40|rate|fumble|chance|pbp|2|bad|fumble rate;fumbles
QB fumbles per dropback|fumbles|Q|qb_fum|db|100|rate|fumble|dropback|pbp|2|bad|fumble rate;fumbles
# ---- penalties
penalties per game|penalties|O,D|pen|g|6|events|penalty|game|pbp|1|bad|penalt(y|ies) rate;penalties (a|per) game
penalties per snap|penalties|O,D|pen|any_snap|200|rate|penalty|snap|snaps|1|bad|penalties (a|per) snap
penalty yards per penalty|penalties|O,D|pen_yd|pen|5|yards|penalty|penalty|pbp|1|bad|penalty yards
# ---- scrambles
scramble rate|scrambles|Q|scr|db|100|rate|scramble|dropback|pbp|0|neutral|scramble rate;scrambles
yards per scramble|scrambles|Q|scr_yd|scr|15|yards|scramble|scramble|pbp|1|good|yards (a|per) scramble;scramble yards
# ---- time to throw
NGS time to throw|timethrow|Q|ngs_ttt|att_ngs|100|time|pass|attempt|ngs|0|neutral|time to throw
NGS intended air distance|timethrow|Q|ngs_airdist|att_ngs|100|depth|pass|attempt|ngs|1|neutral|air distance
out-of-pocket rate|timethrow|Q|ftn_oop|ftn_db|100|rate|dropback|dropback|ftn|0|neutral|out of (the )?pocket
# ---- play design (QB)
play-action rate (QB)|playdesign|Q|ftn_pa|ftn_db|100|rate|dropback|dropback|ftn|1|neutral|play[- ]action
screen rate (QB)|playdesign|Q|ftn_screen|ftn_att|100|rate|pass|attempt|ftn|1|neutral|screen rate;screens
screen-target rate|playdesign|R|ftn_screen|ftn_tgt|25|rate|target|target|ftn|2|neutral|screen rate;screen target
# ---- fantasy expectation
expected fantasy points per game|expected|QB,RB,WR,TE|x_fp|g|6|expected|snap|game|ffo|2|good|expected fantasy points;xFP
fantasy points over expected per chance|expected|RB,WR,TE|fp_oe|chances|40|over_expected|snap|chance|ffo|2|good|fantasy points over expected
fantasy points per game|expected|QB,RB,WR,TE|fp|g|6|points|snap|game|ffo|3|good|fantasy points (a|per) game
# ---- kicking
field-goal rate|fieldgoals|K|fgm|fga|15|rate|fieldgoal|attempt|pbp|0|good|field[- ]goal (rate|percentage|accuracy);FG%
long field-goal rate|fieldgoals|K|fgm_long|fga_long|8|rate|fieldgoal|attempt|pbp|0|good|long field[- ]goal;50\\+
extra-point rate|fieldgoals|K|xpm|xpa|15|rate|fieldgoal|attempt|pbp|0|good|extra[- ]point
field-goal attempts per game|fieldgoals|K|fga|g|6|events|fieldgoal|game|pbp|3|neutral|field[- ]goal attempts
field-goal attempt distance|fieldgoals|K|fg_dist|fga|15|depth|fieldgoal|attempt|pbp|2|neutral|field[- ]goal distance
# ---- kickoffs
kickoff touchback rate|kickoffs|K,P|ko_tb|ko|20|rate|kickoff|attempt|pbp|0|good|touchback
kickoff distance|kickoffs|K,P|ko_dist|ko|20|yards|kickoff|attempt|pbp|0|good|kickoff distance
# ---- punting
punt distance|punting|P|punt_yd|punts|25|yards|punt|attempt|pbp|0|good|punt distance;gross punt
net punt yards|punting|P|punt_net|punts|25|yards|punt|attempt|pbp|2|good|net punt
punts inside the 20 rate|punting|P|punt_in20|punts|25|rate|punt|attempt|pbp|1|good|inside the 20
punt fair-catch rate|punting|P|punt_fc|punts|25|rate|punt|attempt|pbp|1|good|fair[- ]catch
punts per game|punting|P|punts|g|6|events|punt|game|pbp|3|neutral|punts (a|per) game
# ---- returns
punt return yards per return|returns|RB,WR,DB|pr_yd|pr|8|yards|return|attempt|pbp|2|good|punt return
kickoff return yards per return|returns|RB,WR,DB|kr_yd|kr|8|yards|return|attempt|pbp|2|good|kick(off)? return
returns per game|returns|RB,WR,DB|rets|g|6|events|return|game|pbp|1|neutral|return role;returns (a|per) game
punt fair-catch rate (returner)|returns|RB,WR,DB|ret_fc|ret_fc_chance|8|rate|return|chance|pbp|1|neutral|fair[- ]catch
# ---- team: offence and defence (teams)
pass rate|playcall|TX|t_pass|t_plays|300|rate|playcall|play|pbp|1|neutral|pass rate
neutral pass rate|playcall|TX|t_npass|t_nplays|150|rate|playcall|play|pbp|1|neutral|neutral pass rate
pass rate over expected|playcall|TX|t_proe|t_proe_n|300|over_expected|playcall|play|pbp|1|neutral|pass rate over expected;PROE
red-zone pass rate|playcall|TX|t_rzpass|t_rzplays|60|rate|playcall|play|pbp|1|neutral|red[- ]zone pass rate
early-down pass rate|playcall|TX|t_edpass|t_edplays|200|rate|playcall|play|pbp|1|neutral|early[- ]down pass
plays per game|pace|TX|t_plays|g|10|events|play|game|pbp|2|neutral|plays (a|per) game
seconds per play|pace|TX|t_sec|t_sec_n|300|time|play|play|pbp|1|neutral|seconds (a|per) play;pace
no-huddle rate|pace|TX|t_nh|t_plays|300|rate|playcall|play|pbp|1|neutral|no[- ]huddle
drives per game|pace|TX|t_drives|g|10|events|drive|game|pbp|2|neutral|drives (a|per) game
shotgun rate|formation|TX|t_shot|t_plays|300|rate|formation|play|pbp|1|neutral|shotgun
11-personnel rate|formation|TX|t_p11|t_p_n|300|rate|formation|play|part|1|neutral|11 personnel;personnel
heavy-personnel rate|formation|TX|t_heavy|t_p_n|300|rate|formation|play|part|1|neutral|12 personnel;heavy personnel
empty-backfield rate|formation|TX|t_empty|t_form_n|300|rate|formation|play|part|1|neutral|empty
defenders in the box|boxcount|TX|t_box|t_box_n|300|events|formation|play|part|1|neutral|box count;defenders in the box;light box
stacked-box rate|boxcount|TX|t_box8|t_box_n|300|rate|formation|play|part|1|neutral|stacked box;8 in the box
pass rushers per dropback|pressure|TX|t_rushers|t_rushers_n|200|events|pressure|dropback|part|1|neutral|pass rushers;rushers
blitz rate (team)|pressure|TX|t_blitz|t_rushers_n|200|rate|pressure|dropback|part|1|neutral|blitz rate;blitz
man-coverage rate|coverage|TX|t_man|t_cov_n|200|rate|formation|dropback|part|1|neutral|man coverage;man rate
single-high rate|coverage|TX|t_cov1or3|t_cov_n|200|rate|formation|dropback|part|1|neutral|single[- ]high;two[- ]high
play-action rate|playdesign|TX|t_ftn_pa|t_ftn_db|200|rate|playcall|dropback|ftn|1|neutral|play[- ]action
motion rate|playdesign|TX|t_ftn_motion|t_ftn_n|300|rate|playcall|play|ftn|1|neutral|motion
screen rate|playdesign|TX|t_ftn_screen|t_ftn_db|200|rate|playcall|dropback|ftn|1|neutral|screen rate;screens
RPO rate|playdesign|TX|t_ftn_rpo|t_ftn_n|300|rate|playcall|play|ftn|1|neutral|RPO
yards per play|teamyards|TX|t_yd|t_plays|300|yards|play|play|pbp|3|good|yards (a|per) play
EPA per play|teamyards|TX|t_epa|t_plays|300|epa|play|play|pbp|3|good|EPA (a|per) play
success rate|teamyards|TX|t_suc|t_plays|300|success|play|play|pbp|3|good|success rate
yards per game|teamyards|TX|t_yd|g|10|yards|play|game|pbp|3|good|yards (a|per) game;total yards
first downs per play|teamyards|TX|t_fd|t_plays|300|success|play|play|pbp|3|good|first downs
explosive-play rate|teamyards|TX|t_expl|t_plays|300|rate|play|play|pbp|3|good|explosive
dropback EPA|passyards|TX|t_db_epa|t_db|200|epa|dropback|dropback|pbp|3|good|pass EPA;dropback EPA
team yards per attempt|passyards|TX|t_pa_yd|t_att|200|yards|pass|attempt|pbp|3|good|yards (a|per) (pass )?attempt
team completion rate|catching|TX|t_cmp|t_att|200|rate|pass|attempt|pbp|3|good|completion (rate|percentage)
team depth of throw|depth|TX|t_air|t_att|200|depth|pass|attempt|pbp|2|neutral|depth of target;aDOT;air yards
team sack rate|sacks|TX|t_sk|t_db|200|rate|sack|dropback|pbp|2|bad|sack rate
team QB-hit rate|pressure|TX|t_qbhit|t_db|200|rate|pressure|dropback|pbp|2|bad|QB hit
team pressure rate|pressure|TX|t_press|t_press_n|200|rate|pressure|dropback|part|2|bad|pressure rate
team rush EPA|rushyards|TX|t_ru_epa|t_car|150|epa|carry|carry|pbp|3|good|rush(ing)? EPA
team yards per carry|rushyards|TX|t_ru_yd|t_car|150|yards|carry|carry|pbp|3|good|yards (a|per) carry;YPC
team rush success rate|rushyards|TX|t_ru_suc|t_car|150|success|carry|carry|pbp|3|good|rush success
team stuffed-run rate|runburst|TX|t_stuff|t_car|150|rate|carry|carry|pbp|3|bad|stuff
third-down conversion rate|downs|TX|t_3conv|t_3att|100|success|play|chance|pbp|3|good|third[- ]down
early-down success|teamyards|TX|t_edsuc|t_edplays|200|success|play|play|pbp|3|good|early[- ]down success
fourth-down go rate|fourth|TX|t_4go|t_4chance|40|rate|playcall|chance|pbp|0|neutral|fourth[- ]down;go rate
two-point try rate|fourth|T|t_2pt|t_td|20|rate|playcall|chance|pbp|0|neutral|two[- ]point
red-zone touchdown rate|touchdowns|TX|t_rz_td|t_rz_drives|30|td|drive|chance|pbp|3|good|red[- ]zone (TD|touchdown)
red-zone trips per game|drives|TX|t_rz_drives|g|10|events|drive|game|pbp|3|good|red[- ]zone trips
touchdowns per drive|drives|TX|t_drive_td|t_drives|100|td|drive|drive|pbp|3|good|touchdowns per drive;points per drive
points per drive|drives|TX|t_drive_pts|t_drives|100|points|drive|drive|pbp|3|good|points (a|per) drive
three-and-out rate|drives|TX|t_3out|t_drives|100|rate|drive|drive|pbp|3|bad|three[- ]and[- ]out
average starting field position|drives|TX|t_start|t_drives|100|yards|drive|drive|pbp|3|neutral|field position
team interception rate|interceptions|TX|t_int|t_att|200|rate|interception|attempt|pbp|3|bad|interception rate
fumbles lost per play|fumbles|TX|t_fl|t_plays|300|rate|fumble|play|pbp|3|bad|fumble recover;fumbles lost;fumble luck
turnovers per drive|drives|TX|t_to|t_drives|100|rate|drive|drive|pbp|3|bad|turnover
team penalties per game|penalties|TX|t_pen|g|10|events|penalty|game|pbp|2|bad|penalt
team penalty yards per game|penalties|TX|t_pen_yd|g|10|yards|penalty|game|pbp|2|bad|penalty yards
field-goal attempts per drive|fieldgoals|TX|t_fga|t_drives|100|rate|fieldgoal|drive|pbp|2|neutral|field[- ]goal attempts
punts per drive|punting|TX|t_punt|t_drives|100|rate|punt|drive|pbp|3|neutral|punts
scramble rate (team)|scrambles|TX|t_scr|t_db|200|rate|scramble|dropback|pbp|1|neutral|scramble
"""

QUESTION_TEXT = {
    "within": "does it repeat within a season",
    "next": "next season on the same team",
    "moved": "next season on a new team",
    "inherit": "does the new man in the seat inherit it",
    "forecast": "does it forecast the next game",
}


def stats() -> list[dict]:
    out = []
    for line in SPEC.strip().splitlines():
        if line.startswith("#"):
            continue
        f = line.split("|")
        head, names = f[:12], f[12:]
        name, family, pos, num, den, floor, count, event, per, source, choices, sign = head
        positions = []
        for p in pos.split(","):
            positions += ALIAS.get(p, [p])
        aliases = "|".join(names).split(";") if names else []
        out.append(dict(stat=name, family=family, positions=" ".join(dict.fromkeys(positions)),
                        num=num, den=den, floor=float(floor), count=count, event=event, per=per,
                        source=source, choices=int(choices), sign=sign, aliases=";".join(aliases)))
    assert len({s["stat"] for s in out}) == len(out)
    return out


def planned_cells(ss: list[dict]):
    """(stat, position, era, question) for every cell the sources can reach."""
    for s in ss:
        for p in s["positions"].split():
            for era, _, last in ERAS:
                if FIRST[s["source"]] > last:
                    continue
                for q in QUESTIONS:
                    if q == "moved" and p.startswith("TEAM"):
                        continue
                    yield s, p, era, q


def split(ss: list[dict]) -> dict[str, str]:
    """Families to train/tune/final at random (seed 2026): 20,000 random assignments with the
    family counts fixed at 60/20/20, keeping the one whose planned cells are closest to 60/20/20
    within every position and overall. Only planned counts are used, never a value."""
    fams = sorted({s["family"] for s in ss})
    n = {f: Counter() for f in fams}
    for s, p, _, _ in planned_cells(ss):
        n[s["family"]][p] += 1
    total = Counter()
    for f in fams:
        total.update(n[f])
    k_tune = k_final = round(0.2 * len(fams))
    labels = ["train"] * (len(fams) - k_tune - k_final) + ["tune"] * k_tune + ["final"] * k_final
    rng = random.Random(SEED)
    best, best_loss = None, 1e18
    for _ in range(20000):
        rng.shuffle(labels)
        got = {k: Counter() for k in PARTS}
        for f, lab in zip(fams, labels):
            got[lab].update(n[f])
        loss = 0.0
        for k, share in PARTS.items():
            loss += sum((got[k][p] / total[p] - share) ** 2 for p in total)
            loss += len(total) * (sum(got[k].values()) / sum(total.values()) - share) ** 2
        if loss < best_loss:
            best, best_loss = dict(zip(fams, labels)), loss
    return best


# ---------------------------------------------------------------- never-logged cells, by name
POS_WORDS = {"QB": r"\bQBs?\b|quarterback", "RB": r"\bRBs?\b|running back|\bbacks?\b",
             "WR": r"\bWRs?\b|receiver", "TE": r"\bTEs?\b|tight end", "OL": r"\bOL\b|lineman|linemen",
             "DL": r"\bDL\b|pass[- ]rusher|defensive (end|tackle|line)", "LB": r"\bLBs?\b|linebacker",
             "DB": r"\bDBs?\b|corner|safet|defensive back", "K": r"\bK\b|kicker", "P": r"\bpunter",
             "TEAM_O": r"\bteam|offen[cs]e|coach|play[- ]?caller", "TEAM_D": r"\bteam|defen[cs]e|coach"}
ANY_POS = "|".join(POS_WORDS.values())
GRID_COLS = {"within": ("repeat_within", "repeat_unlabelled"), "next": ("repeat_next",
             "repeat_unlabelled"), "moved": ("follows_mover",), "inherit": ("belongs_to",),
             "forecast": ("forecasts",)}


def logged_sources():
    grid = list(csv.DictReader(open(CHAINS / "grid.csv", encoding="utf-8")))
    grid = [r for r in grid if r["value"] or r["text"].strip() not in ("", "-", "—")]
    lines = []
    for name in ("CONSISTENCY.md", "FINDINGS.md"):
        lines += (PROJECTS / name).read_text(encoding="utf-8").splitlines()
    return grid, [ln for ln in lines if re.search(r"\d", ln)]


def never_logged(ss: list[dict]) -> dict[tuple, bool]:
    """A cell is never logged when (a) grid.csv has no filled cell for that question whose stat
    or description matches one of the stat's names, for this position or none named, and (b) no
    line of CONSISTENCY.md or FINDINGS.md with a digit matches a name together with this position
    (or with no position at all)."""
    grid, lines = logged_sources()
    out = {}
    for s in ss:
        rx = re.compile("|".join(a for a in s["aliases"].split(";") if a), re.I)
        g = [r for r in grid if rx.search(f"{r['stat']} {r['made_of']} {r['header']}")]
        ln = [x for x in lines if rx.search(x)]
        for p in s["positions"].split():
            mine, anyp = re.compile(POS_WORDS[p], re.I), re.compile(ANY_POS, re.I)
            fits = lambda text: bool(mine.search(text)) or not anyp.search(text)
            in_lines = any(fits(x) for x in ln)
            cols = {r["column"] for r in g if fits(f"{r['whose']} {r['stat']} {r['made_of']}")}
            for q in QUESTIONS:
                out[(s["stat"], p, q)] = not in_lines and not cols.intersection(GRID_COLS[q])
    return out


def main() -> None:
    ss = stats()
    parts = split(ss)
    never = never_logged(ss)
    with open(HERE / "stats.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=[*ss[0], "part", "never_logged_positions"])
        w.writeheader()
        for s in ss:
            nl = [p for p in s["positions"].split() if never[(s["stat"], p, "within")]
                  and never[(s["stat"], p, "forecast")]]
            w.writerow({**s, "part": parts[s["family"]], "never_logged_positions": " ".join(nl)})
    cells = list(planned_cells(ss))
    with open(HERE / "families.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["family", "part", "stats", "planned_cells"])
        for fam in sorted(parts, key=lambda x: (parts[x], x)):
            w.writerow([fam, parts[fam], sum(s["family"] == fam for s in ss),
                        sum(c[0]["family"] == fam for c in cells)])
    print("stats", len(ss), "stat-positions", sum(len(s["positions"].split()) for s in ss),
          "planned cells", len(cells), "families", len(parts), Counter(parts.values()))
    by = Counter((parts[c[0]["family"]], c[1]) for c in cells)
    for p in sorted({c[1] for c in cells}):
        print(f"{p:7s}", {k: by[(k, p)] for k in PARTS})
    print("by part", Counter(parts[c[0]["family"]] for c in cells))
    print("never-logged planned cells by part",
          Counter(parts[s["family"]] for s, p, _, q in cells if never[(s["stat"], p, q)]))


if __name__ == "__main__":
    main()
