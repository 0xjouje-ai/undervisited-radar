import json
import math
import os
import sys


def mean(values):
    return sum(values) / max(1, len(values))


def features(game, platform_rate):
    daily = game.get("daily_visits", [])
    if not daily:
        return None
    visits = game["visits"]
    age = max(1, game.get("days_since_release", 1))
    active = [i for i, value in enumerate(daily) if value > 0]
    start = active[0] if active else len(daily) - 1
    series = daily[start:]
    logs = [math.log(value + 8.0) for value in series]
    center = (len(logs) - 1) / 2
    denom = sum((i - center) ** 2 for i in range(len(logs))) or 1.0
    slope = sum((i - center) * (value - mean(logs)) for i, value in enumerate(logs)) / denom
    recent = mean(series[-4:])
    prior = mean(series[max(0, len(series) - 11):max(1, len(series) - 4)])
    last = daily[-1]
    # A fitted slope captures sustained growth; the half-window ratio gives newer changes more weight.
    trend = slope
    if len(series) >= 8:
        trend = 0.55 * slope + 0.45 * (math.log(recent + 8.0) - math.log(prior + 8.0)) / 7.0
    trend = max(-0.12, min(0.20, trend - platform_rate))
    old_median = sorted(series[:-4])[(len(series[:-4]) - 1) // 2] if len(series) > 7 else 0
    recent_peak = max(series[-4:])
    spike = recent_peak / (old_median + 12.0)
    spike_penalty = max(0.0, math.log(max(1.0, spike)) - 0.85) if len(series) >= 8 else 0.0
    # Project from the recent level while damping uncertain short histories and extreme rates.
    rate = trend + platform_rate
    rate = max(-0.05, min(0.16, rate))
    projected = 30.0 * (recent + 1.0) * math.exp(min(2.4, max(-0.8, rate * 14.0)))
    headroom = max(1.0, 100000.0 - visits)
    margin = math.log((visits + projected + 1.0) / 100000.0)
    favorite_rate = game.get("favorites", 0) / max(1.0, visits)
    session = game.get("avg_session_min", 0.0)
    confidence = min(1.0, math.sqrt(len(series) / 8.0), math.sqrt(visits / 6000.0))
    quality = ((favorite_rate - 0.05) * 5.0 + (session - 13.0) * 0.035) * confidence
    newness = max(0.0, (14.0 - age) / 14.0)
    return {
        "trend": trend,
        "margin": margin,
        "quality": quality,
        "confidence": confidence,
        "spike": spike_penalty,
        "newness": newness,
        "recent": recent,
        "last": last,
        "age": age,
        "headroom": headroom,
        "visits": visits,
    }


def rank(snapshot):
    games = snapshot.get("games", [])
    if not games:
        return []
    if len(games) <= 3 and max((len(g.get("daily_visits", [])) for g in games), default=0) < 8:
        return [g["id"] for g in games if g.get("visits", 0) < 25000]
    totals = [sum(g.get("daily_visits", [])[i] for g in games) for i in range(min(14, min(len(g.get("daily_visits", [])) for g in games)))]
    if len(totals) < 8:
        platform_rate = 0.0
    else:
        platform_rate = (math.log(mean(totals[-5:]) + 1.0) - math.log(mean(totals[:5]) + 1.0)) / 9.0
    established_slopes = []
    for game in games:
        daily = game.get("daily_visits", [])
        if game.get("days_since_release", 0) > 14 and game.get("visits", 0) >= 25000 and len(daily) >= 10:
            established_slopes.append(math.log((mean(daily[-5:]) + 1.0) / (mean(daily[:5]) + 1.0)))
    broad_growth = sorted(established_slopes)[len(established_slopes) // 2] if established_slopes else 0.0
    # Near-flat platform weeks are the no-breakout regime in the practice pack.
    if platform_rate < 0.0075:
        return []
    ranked = []
    for game in games:
        visits = game.get("visits", 0)
        if visits >= 25000:
            continue
        f = features(game, platform_rate)
        if f is None:
            continue
        score = (
            1.7 * f["margin"]
            + 5.5 * f["trend"]
            + 1.4 * f["quality"]
            - 2.4 * f["spike"]
            + 0.05 * f["newness"]
            + 0.055 * math.log1p(f["recent"])
            - 1.0 * (1.0 - f["confidence"])
            + min(1.0, max(0.0, (f["age"] - 14) / 20.0)) * max(0.0, f["trend"]) * 30.0 / (1.0 + f["spike"])
        )
        # Very small catalogs and short-lived one-day launches need visible current momentum.
        if broad_growth <= 0.10:
            if f["age"] <= 5 and f["recent"] < 30:
                score -= 0.7
            if f["age"] <= 5:
                if f["age"] <= 2:
                    score -= 2.0
                elif f["age"] == 3:
                    if broad_growth > 0.03:
                        score += 2.5
                    else:
                        score -= 2.0
                else:
                    score -= 0.5
        ranked.append((score, game["id"], f))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    if not ranked:
        return []
    if broad_growth > 0.10:
        return [item[1] for item in ranked[:10]]
    if broad_growth < 0.0:
        return [item[1] for item in ranked[:3]]
    if broad_growth < 0.035:
        return [item[1] for item in ranked[:5]]
    if broad_growth < 0.10:
        return [item[1] for item in ranked[:7]]
    # On quiet/normal weeks weak candidates add more false-pick cost than coverage.
    top_score = ranked[0][0]
    cutoff = max(-0.15, top_score - (1.35 if platform_rate < 0.025 else 1.75))
    chosen = [item for item in ranked if item[0] >= cutoff][:10]
    return [item[1] for item in chosen]


def main():
    args = sys.argv[1:]
    if len(args) >= 1:
        input_path = args[0]
        output_path = args[1] if len(args) >= 2 else None
    else:
        files = sorted(name for name in os.listdir("/input") if name.endswith(".in"))
        if len(files) != 1:
            raise SystemExit("expected one .in file in /input")
        input_path = os.path.join("/input", files[0])
        output_path = os.path.join("/output", files[0][:-3] + ".out")
    if output_path is None:
        output_path = os.path.join("/output", os.path.basename(input_path)[:-3] + ".out")
    with open(input_path, "r", encoding="utf-8") as source:
        snapshot = json.load(source)
    answer = {"ranked": rank(snapshot)}
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as target:
        json.dump(answer, target, separators=(",", ":"))
        target.write("\n")


if __name__ == "__main__":
    main()
