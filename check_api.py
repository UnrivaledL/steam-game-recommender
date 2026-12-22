import json
from time import time_ns
import requests
from recommender import MODEL, recommend


url = 'http://127.0.0.1:8000'
model = json.loads(MODEL.read_text(encoding='utf-8'))


def get(user, k=5):
    return requests.get(url + '/recommend', params={'user_id': user, 'k': k}, timeout=5)


def play(user, game):
    return requests.post(url + '/event', json={'user_id': int(user), 'game': game}, timeout=5)


print('1. Игрок с историей')
for user, history in model['history'].items():
    if 20 <= len(history) <= 60:
        data = get(user).json()
        if not data['recent'] and data['games'] != recommend(model, user, baseline=True):
            break
else:
    raise SystemExit('Нет подходящего игрока. Перезапустите api.py и проверьте данные.')

before = data['games']
print('ID:', user, 'Игр в истории:', len(history))
print('Примеры из истории:', history[:3])
print('Рекомендации:', before)
assert data['history_size'] == len(history)
assert len(set(before)) == 5 and not set(before).intersection(history)
assert before == recommend(model, user)
print('OK')

print('\n2. Холодный старт')
new_user = time_ns()
cold = get(new_user).json()
print('ID:', new_user, 'Игр в истории:', cold['history_size'])
print('Рекомендации:', cold['games'])
assert cold['history_size'] == 0 and not cold['recent']
assert cold['games'] == model['popular'][:5]
print('OK')

print('\n3. Новое событие для первого игрока')
game = before[0]
for candidate in before:
    expected = recommend(model, user, recent=[candidate])
    simple = [g for g in recommend(model, user, 6) if g != candidate][:5]
    if expected != simple:
        game = candidate
        break
print('До:', before)
print('Игрок запустил:', game)
response = play(user, game)
response.raise_for_status()
after = get(user).json()
print('После:', after['games'])
assert after['recent'] == [game]
assert game not in after['games'] and before != after['games']
assert after['games'] == recommend(model, user, recent=[game])
print('OK')

print('\n4. Некорректные запросы')
error1 = get(new_user, 0).status_code
error2 = play(new_user, 'UNKNOWN_GAME_987654321').status_code
print('k=0:', error1, 'Неизвестная игра:', error2)
assert error1 == 422 and error2 == 404
print('OK')
