# Chains: can what we know predict what we haven't tested?

2026-12-24. The CEO: "What would happen if we string together findings and tested ideas into a causal or associated chain and then predict what would come next? Could we build a model or expert that is trained on some findings and tested ideas to then predict the appropriate further down findings?"

**Replaced the same day.** The CEO meant the order of our discoveries, not football cause and effect: see [`chains/PLAN.md`](chains/PLAN.md). What could come next: [`chains/NEXT.md`](chains/NEXT.md). Version 1 below isn't planned; 2 and 3 wait for its result. This was the brain's next step: from pages that store what we know to links that make a forecast that can be wrong.

## What we already tried
- **A model on our logs** (I144): learned from 165 bets, scored on the next 138. It lost to Claude's own odds (error 0.250 against 0.233). It saw only simple tags, not the football.
- **Correcting our odds by our record** (I190): lost too.
- **Composing jobs into team offense** (I99, I500): beat nothing alone.
- **Readers with our findings** (the run exam): a little better than readers with none, not clearly.

## Three versions
| | What it does | Good | Bad |
|---|---|---|---|
| **1. The chain test** (first) | Multiply measured links to forecast an end we never measured: rusher out → fewer pressures → fewer sacks → points | Gives a size. A miss points at the broken or missing link | Only "changed" links can be multiplied, and errors pile up with each one |
| **2. The missing-link finder** | We know A moves B and B moves C, but never tested A to C. List those gaps, most useful first | Turns the lists into the next questions | Many gaps are dull |
| **3. A model trained on findings** | Reads the closest past results and forecasts a new one's verdict and size | Uses all of them, failures too | About 1,500 rows, written in our own words; two simple versions already lost |

**Tempting but bad:** letting forecasts join the chain as if they were findings. One wrong guess would feed the next. **A forecast never becomes a link until it's tested.**

## The chain test's rules
- 20 ends nobody here has measured. Links and sizes come only from findings already logged.
- The chain's size and range are written before any end is measured.
- It faces three rivals: no effect, a fresh reader with the findings but no chain, and the same chain with its links shuffled.
- It wins if its sizes are closer than all three, with an interval over the 20.
- **Correlations don't multiply.** A link counts only as "a change of this much moves that by this much".

**Claude's odds:** the chain test beats all three rivals, 30%; it gets the direction right on at least 14 of 20, 50%; a trained model beats Claude's odds on the next 40 results, 25%.
