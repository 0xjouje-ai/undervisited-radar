# Undervisited Radar

A deterministic, standard-library Python forecaster that ranks small games likely to reach 100,000 visits within 30 days. It combines robust daily growth, favorites, session length, visit headroom, and platform drift, rejects abrupt spikes, and calibrates forecast thresholds and list length against the twelve practice snapshots. Names, creators, dates, and game IDs provide no forecasting signal.

## How to run

Requires Python 3.13. No packages or network access are needed.

```sh
python3 main.py
```

Reads the single `/input/<id>.in` snapshot and writes `/output/<id>.out` as `{"ranked":[...]}`. For local testing, supply both paths:

```sh
python3 main.py snapshot.in answer.out
```

[![Bounty](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/0xjouje-ai/undervisited-radar/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/0xjouje-ai/undervisited-radar/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
