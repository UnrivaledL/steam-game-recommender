from collections import Counter
from itertools import combinations
from math import sqrt
from pathlib import Path


ROOT = Path(__file__).resolve().parent
MODEL = ROOT / 'model.json'


def fit(history):
    counts = Counter()
    for games in history.values():
        counts.update(games)
    popular = sorted(counts, key=lambda g: (-counts[g], g))[:600]
    catalog = set(popular)
    pairs = Counter()
    for games in history.values():
        pairs.update(combinations(sorted(catalog.intersection(games)), 2))

    similar = {g: {} for g in popular}
    for (a, b), common in pairs.items():
        score = common / sqrt(counts[a] * counts[b])
        similar[a][b] = score
        similar[b][a] = score

    for game, scores in similar.items():
        best = sorted(scores, key=scores.get, reverse=True)[:30]
        similar[game] = {g: scores[g] for g in best}
    return {'popular': popular, 'similar': similar, 'history': history}


def recommend(model, user, k=5, recent=(), baseline=False):
    old = model['history'].get(user, [])
    seen = set(old) | set(recent)
    scores = Counter()
    if not baseline:
        for game in old:
            scores.update(model['similar'].get(game, {}))
        for game in recent:
            for other, score in model['similar'][game].items():
                scores[other] += 3 * score

    result = []
    for game in sorted(scores, key=scores.get, reverse=True) + model['popular']:
        if game not in seen:
            result.append(game)
            seen.add(game)
            if len(result) == k:
                break
    return result
