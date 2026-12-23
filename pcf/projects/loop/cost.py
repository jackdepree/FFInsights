"""Tokens and API-price equivalent of each lap, request by request, from Claude Code's local transcripts.

laps.json: for each lap, the worktree-name fragments of its sessions, and the UTC window in which the strategy chat
worked on it (its whole cost in that window counts, so it is an upper bound). Writes COSTS.md. Totals only are committed.
Prices: official list prices per million tokens, read 2026-12-22 (input, 5-min write, 1-hour write, cache read, output)."""
import datetime as dt
import glob
import json
import os
import pathlib

HERE = pathlib.Path(__file__).parent
ROOT = os.path.expanduser("~/.claude/projects/")
CHAT = "464bd7da-2267-4d8f-a340-4eb8f6477482"
PRICE = {"opus": (4, 5, 8, .2, 20), "sonnet": (2, 2.5, 4, .1, 10), "haiku": (.1, .125, .2, .01, .5),
         "haiku_long": (.5, .625, 1, .05, 2.5)}


def requests(path):
    seen = {}
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            if '"usage"' not in line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            m = row.get("message") or {}
            if isinstance(m, dict) and m.get("usage") and "claude" in str(m.get("model")):
                seen[m["id"]] = (m["model"], m["usage"], row.get("timestamp", ""))
    return seen


def price(model, u):
    kind = next((k for k in ("opus", "sonnet", "haiku") if k in model), None)
    if kind is None:
        raise ValueError(f"no price for {model}")
    hour = (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0
    v = (u.get("input_tokens") or 0, (u.get("cache_creation_input_tokens") or 0) - hour, hour,
         u.get("cache_read_input_tokens") or 0, u.get("output_tokens") or 0)
    key = "haiku_long" if kind == "haiku" and sum(v[:4]) > 1e5 else kind
    return kind, sum(v), sum(a * b for a, b in zip(v, PRICE[key])) / 1e6


def main():
    laps = json.loads((HERE / "laps.json").read_text())
    files = [f.replace("\\", "/") for f in glob.glob(ROOT + "*FFInsights*/**/*.jsonl", recursive=True)]
    out = {}
    for lap, spec in laps.items():
        seen = {}
        for f in files:
            folder = f.split("/projects/")[1].split("/")[0]
            chat = CHAT in f
            name = "strategy chat" if chat else next((s for s in spec["sessions"] if s in folder), None)
            if name is None:
                continue
            for i, (model, u, ts) in requests(f).items():
                if chat and (ts < spec["chat_from"] or (spec["chat_to"] and ts >= spec["chat_to"])):
                    continue
                seen[i] = ("strategy chat" if chat else folder.split("worktrees-")[-1], model, u)
        for who, model, u in seen.values():
            kind, tok, usd = price(model, u)
            a = out.setdefault((lap, who, kind), [0, 0, 0.0])
            a[0] += 1; a[1] += tok; a[2] += usd
    text = ["# What each lap costs", "", f"Made by `cost.py`, {dt.date.today()}. API list prices, not what the CEO's plan charges. "
            "The strategy chat's row is everything it did in the lap's window, so it's an upper bound.", "",
            "**Before the loop** (the funnel pilot, 2026-12-22): funnel 49.8M tokens, $9.38; single session 7.2M, $1.99.", "",
            "| Lap | Who | Model | Requests | Tokens | API price |", "|---|---|---|---|---|---|"]
    for lap in laps:
        rows = {k: v for k, v in out.items() if k[0] == lap}
        for (_, who, kind), (n, tok, usd) in sorted(rows.items()):
            text.append(f"| {lap} | {who} | {kind} | {n} | {tok / 1e6:.2f}M | ${usd:.2f} |")
        text.append(f"| **{lap}** | **all** | | {sum(v[0] for v in rows.values())} | {sum(v[1] for v in rows.values()) / 1e6:.2f}M | **${sum(v[2] for v in rows.values()):.2f}** |")
    (HERE / "COSTS.md").write_text("\n".join(text) + "\n", encoding="utf-8")
    print("\n".join(text))


if __name__ == "__main__":
    main()
