import csv
import json
import random
from math import log2
from recommender import ROOT, MODEL, fit, recommend


def load_data():
    path = ROOT / 'data' / 'steam-200k.csv'
    if not path.exists():
        raise SystemExit(f'Положите распакованный CSV сюда: {path}')
    history = {}
    with path.open(encoding='utf-8-sig', newline='') as file:
        for row in csv.reader(file):
            if len(row) < 4 or row[2] != 'play':
                continue
            user, game = row[0].strip(), row[1].strip()
            if user.isdigit() and game and float(row[3]) > 0:
                history.setdefault(user, set()).add(game)
    if not history:
        raise SystemExit('Нет событий play.')
    return {user: sorted(games) for user, games in history.items()}


def split(history):
    rng = random.Random(42)
    train, test = {}, {}
    for user, games in history.items():
        if len(games) >= 5:
            test[user] = set(rng.sample(games, len(games) // 5))
        train[user] = [g for g in games if g not in test.get(user, ())]
    return train, test


def evaluate(model, test, baseline, k=5):
    precision = recall = ndcg = 0
    shown = set()
    for user, target in test.items():
        result = recommend(model, user, k, baseline=baseline)
        shown.update(result)
        hits = len(target.intersection(result))
        precision += hits / k
        recall += hits / len(target)
        dcg = sum(1 / log2(i + 2) for i, g in enumerate(result) if g in target)
        ideal = sum(1 / log2(i + 2) for i in range(min(k, len(target))))
        ndcg += dcg / ideal
    n = len(test)
    return precision / n, recall / n, ndcg / n, len(shown) / len(model['popular'])


def main():
    history = load_data()
    train, test = split(history)
    if not test:
        raise SystemExit('Нет пользователей с пятью играми для проверки.')
    print('Игроков:', len(history), 'Уникальных игр:', len(set().union(*history.values())))
    print('Пар игрок-игра в train:', sum(map(len, train.values())))
    print('Скрытых пар:', sum(map(len, test.values())), 'Игроков в тесте:', len(test))
    model = fit(train)
    print('Топ-5 в train:', model['popular'][:5])
    print('Модель       Precision@5  Recall@5  NDCG@5  Coverage@5')
    for name, baseline in [('Popular', True), ('Item-to-Item', False)]:
        p, r, n, c = evaluate(model, test, baseline)
        print(f'{name:12} {p:11.4f} {r:9.4f} {n:7.4f} {c:11.4f}')
    print('Пересчёт модели для API на всех данных...')
    model = fit(history)
    MODEL.write_text(json.dumps(model, ensure_ascii=False), encoding='utf-8')
    print('Сохранено:', MODEL)


if __name__ == '__main__':
    main()
