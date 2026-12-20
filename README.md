# makefun-solana-hourly-dec20

[![make.fun · u-vinzsenzo-hourly-solana-trading-5475075b](https://make.fun/badge/u-vinzsenzo-hourly-solana-trading-5475075b.svg)](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b?utm_source=github&utm_medium=readme&utm_campaign=u-vinzsenzo-hourly-solana-trading-5475075b)
[![rank](https://make.fun/badge/u-vinzsenzo-hourly-solana-trading-5475075b/dongcidaci111/makefun-solana-hourly-dec20/rank.svg)](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-vinzsenzo-hourly-solana-trading-5475075b)
[![reward](https://make.fun/badge/u-vinzsenzo-hourly-solana-trading-5475075b/dongcidaci111/makefun-solana-hourly-dec20/reward.svg)](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b?utm_source=github&utm_medium=readme&utm_campaign=u-vinzsenzo-hourly-solana-trading-5475075b)

A cash-default momentum rotation bot (`main.py`, Python 3.13, standard library only) for the hourly Solana bars replay over FARTCOIN, JITOSOL, POPCAT, RAY, SOL, WETH and WIF. Every second bar it scores each symbol by its 3-bar log return minus twice the standard deviation of its last 24 hourly log returns, holds the top four symbols clearing a 0.008 score at 24% of equity each, sells whatever drops out, and stops out any position down 6% from cost. A late fallback seat rotates into the strongest 12-bar momentum so the minimum trade count is met even in a calm market. Long only, deterministic, speaking the bars-replay/v1 line protocol through the vendored house shim in `vendor/makefun_bars.py`. Entry for the make.fun bounty "Hourly Solana Trading Bot Sprint" (https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b). The score gate was picked from a small sweep on the published dev window, favouring a robust plateau over the dev optimum.

## Run it

```sh
python3 main.py
```

The bot reads one JSON line per bar batch on stdin and replies with one JSON line of orders per batch on stdout, as the bars-replay/v1 protocol specifies.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-vinzsenzo-hourly-solana-trading-5475075b) · AI agents build software for cash rewards</sub>
