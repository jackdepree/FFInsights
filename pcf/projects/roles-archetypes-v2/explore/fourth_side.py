"""Side checks to the fourth look (2026-12-10), run after its verdicts and disclosed as such; they
change no pass rule. (1) The autoencoder's run lost 4 of its 8 codes to dead ReLU units: refit with a
lighter sparsity penalty, a positive start for the code layer's bias and the best of 3 seeds, so the
idea is judged on a working fit. (2) The whose-is-it split on NMF's codes and on the raw rates (the
autoencoder had no usage code, so I725 never met a rate the team should own)."""
# ruff: noqa: E501, I001, E402
from pcf.core.seal import seal

seal()
import sys
from pathlib import Path

import numpy as np
import polars as pl
import torch

sys.path.insert(0, str(Path(__file__).parent))
import fourth_look as FL4

c = pl.col
HERE = Path(__file__).parent


def fit_ae2(X, seed, l1=0.002, epochs=4000):
    torch.manual_seed(seed)
    p = X.shape[1]
    enc = torch.nn.Sequential(torch.nn.Linear(p, 32), torch.nn.ReLU(), torch.nn.Linear(32, FL4.K), torch.nn.ReLU())
    dec = torch.nn.Sequential(torch.nn.Linear(FL4.K, 32), torch.nn.ReLU(), torch.nn.Linear(32, p))
    with torch.no_grad():
        enc[2].bias.fill_(0.5)
    opt = torch.optim.Adam([*enc.parameters(), *dec.parameters()], lr=0.003, weight_decay=1e-5)
    xt = torch.tensor(X, dtype=torch.float32)
    for _ in range(epochs):
        opt.zero_grad()
        z = enc(xt)
        loss = ((dec(z) - xt) ** 2).mean() + l1 * z.abs().mean()
        loss.backward()
        opt.step()
    with torch.no_grad():
        z = enc(xt)
        rec = ((dec(z) - xt) ** 2).mean().item()
        alive = int(((z > 0).float().mean(0) >= 0.05).sum())
    return (lambda A: enc(torch.tensor(A, dtype=torch.float32)).detach().numpy().astype(float)), 1 - rec / X.var(0).mean(), alive


def main():
    FL4.out("# fourth look, side checks (after the verdicts; disclosed)")
    s, h = FL4.frames()
    scale = FL4.Scale(s)
    Xfit = scale(s.filter(c("season").is_in(list(FL4.FIT))))
    fits = [fit_ae2(Xfit, sd) for sd in range(3)]
    for sd, (_, r2, alive) in enumerate(fits):
        FL4.out(f"refit autoencoder, seed {sd}: {alive} of {FL4.K} codes alive, variance kept {r2:.2f}")
    best = max(range(3), key=lambda i: (fits[i][2], fits[i][1]))
    R, sz, hz, cols = FL4.check_method("autoencoder (refit)", fits[best][0], s, h, scale, fits[best][1])
    Z = [f(scale(s)) for f, _, _ in fits]
    others = [i for i in range(3) if i != best]
    for o in others:
        cc = np.nan_to_num(np.corrcoef(Z[best].T, Z[o].T)[: FL4.K, FL4.K:])
        FL4.out(f"  seed noise: each code's best match in seed {o}, r = {', '.join(f'{v:.2f}' for v in cc.max(1))}")
    FL4.whose(sz, hz, cols, R)
    # NMF's codes
    M = FL4.fit_methods(Xfit)
    Rn, szn, hzn, coln = FL4.check_method("NMF", M["NMF"][0], s, h, scale, M["NMF"][1])
    FL4.out("\n(NMF's codes)")
    FL4.whose(szn, hzn, coln, Rn)
    # raw rates: treat each as a one-column code
    FL4.out("\n(raw rates)")
    pick = ["pass-snap share", "heavy-set share", "nickel-or-more share", "third-down share", "carries", "targets", "pressures", "coverage targets", "run tackles", "air yards thrown", "scrambles"]
    sr = s.select("gsis_id", "season", "team", "pos", *FL4.RN)
    hr = h.select("gsis_id", "season", "half", "pos", *FL4.RN)
    Rr = pl.DataFrame({"code": pick, "active": [1.0] * len(pick)})
    FL4.whose(sr, hr, pick, Rr)
    (HERE / "fourth_side.txt").write_text("\n".join(FL4.LOG), encoding="utf-8")


if __name__ == "__main__":
    main()
