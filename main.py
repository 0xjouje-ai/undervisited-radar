"""Forecast thirty-day reach from robust momentum and engagement."""
import json
import math
import statistics
import sys
from pathlib import Path


def platform_drift(games):
    ratios = [
        math.log((sum(g['daily_visits'][-7:]) + 1) /
                 (sum(g['daily_visits'][:7]) + 1)) / 7
        for g in games
        if g['visits'] >= 25000 and len(g['daily_visits']) == 14
        and g['days_since_release'] >= 14
    ]
    return statistics.median(ratios) if ratios else 0.0


def forecast(game, drift):
    age = game['days_since_release']
    daily = game['daily_visits'][-min(age, 14):]
    logs = [math.log(x + 1) for x in daily]
    n = len(logs)
    favorites = game['favorites'] / max(1, game['visits'])
    quality = (min(1, max(0, (favorites - .025) / .065)) +
               min(1, max(0, (game['avg_session_min'] - 5) / 20))) / 2
    # A sudden jump followed by decay is different from sustained growth.
    jumps = [logs[i] - logs[i - 1] for i in range(1, n)]
    if n >= 5 and max(jumps, default=0) > 1.25:
        return 0.0
    slopes = [(logs[j] - logs[i]) / (j - i)
              for i in range(n) for j in range(i + 2, n)]
    trend = statistics.median(slopes) if slopes else 0.0
    if n < 5:
        # Very short histories need shrinkage toward a launch prior.
        trend = .035 + max(0, drift) + quality * .035
    trend = min(.25, max(-.12, trend))
    rate = trend * (.45 + .55 * quality)
    recent = sum(daily[-3:]) / min(3, n)
    future = recent * sum(math.exp(rate * min(t, 24)) for t in range(1, 31))
    return (game['visits'] + future) / 100000


def rank(snapshot):
    games = snapshot['games']
    drift = platform_drift(games)
    if drift < -.017:
        return []
    candidates = [(forecast(g, drift), g['id']) for g in games if g['visits'] < 25000]
    candidates.sort(key=lambda item: (-item[0], item[1]))
    # Quiet weeks reward a short list; viral weeks can support ten picks.
    limit = 2 if drift < -.002 else 8 if drift < .015 else 10
    return [game_id for score, game_id in candidates[:limit] if score >= .85]


def main():
    if len(sys.argv) > 1:
        source = Path(sys.argv[1])
    else:
        inputs = sorted(Path('/input').glob('*.in'))
        if len(inputs) != 1:
            raise ValueError('Expected exactly one .in file in /input')
        source = inputs[0]
    target = Path(sys.argv[2]) if len(sys.argv) > 2 else Path('/output') / (source.stem + '.out')
    answer = {'ranked': rank(json.loads(source.read_text(encoding='utf-8')))}
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(answer, separators=(',', ':')) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
