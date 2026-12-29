# Causal methods worth trying (2026-12-29)

The CEO, 2026-12-29: "Trying to be creative, because even if it fails, that just means that we have a new finding that says that this doesn't work. ... feel free to be very creative with more nuanced techniques, especially ones that other researchers have used for similar tabular data."

They already know double machine learning, difference in differences, propensity scores and average treatment effects. These go past that. **Sources are from memory:** the session that uses one checks it first.

| Method, in plain words | Where researchers used it | Our use |
|---|---|---|
| **Luck comparison.** Same play, a random bounce decides the result, so compare what happens next | Shots that hit the post and go in or out, in soccer (Gauriot and Page, "Fooled by Performance Randomness") | Interceptable throws caught or dropped; fumbles kept or lost |
| **Local randomization.** Right at a sharp line, which side you land on is close to chance. Test that, don't assume it | Close elections (Cattaneo and others) | The 1 against the 2-yard line; short of the sticks or just past |
| **Shuffle test.** Deal the "treatment" out again many times by the rule chance would follow; the real answer must beat the fakes | Fisher; small experiments | Every luck comparison |
| **Predicted-dose instrument.** Use only the part of a change that an old habit predicts, never the part chosen today | Shift-share designs in trade and migration (Bartik) | A rusher's usual rest pattern |
| **Leniency design.** People assigned by rotation differ in habit, which moves the outcome by chance | Judges and bail, patent examiners | Position coaches' rotation habits; officiating crews and flags |
| **Movers with three owners.** People who change partners show whose the result is; a correction stops small samples from inflating the spread | Workers and firms (Abowd, Kramarz and Margolis; Kline, Saggio and Sølvsten) | Quarterback, line and play caller on a sack |
| **Chains (mediation).** Split an effect into the steps it runs through, when the steps affect each other | Epidemiology (interventional effects: VanderWeele, Vansteelandt) | Rush, then decision, throw or depth |
| **Two stand-ins for what we can't see (proximal inference).** One stand-in tied to the cause and one tied to the result cancel a hidden factor | Health records (Miao, Geng and Tchetgen Tchetgen) | The sideline information a coach has and we don't |
| **Same answer everywhere.** A true cause keeps its strength across eras, coaches and stadiums; a stand-in doesn't | Genetics (invariant causal prediction: Peters, Bühlmann and Meinshausen) | Which driver of a sack holds in every team and season |
| **Honest bounds.** When a piece is missing, give the range it could be, not one number | Job training (Manski; Lee) | Charters may mark a throw interceptable because it was caught |
| **How strong would a hidden cause have to be?** Say how much we'd have to be missing to erase the result | Oster; the E-value (VanderWeele and Ding) | Beside any result that clears zero |

**Rules that stay.** A creative method faces the same checks: the size it could find is planted first, and under 60% found the answer stays closed. Something that must not move is checked. A method that can't see the planted effect is a finding too: a closed path.
