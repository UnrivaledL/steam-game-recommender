import json
import uvicorn
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from recommender import MODEL, recommend


if not MODEL.exists():
    raise SystemExit('Сначала запустите train.py')

model = json.loads(MODEL.read_text(encoding='utf-8'))
recent = {}
app = FastAPI(title='Steam Games')


class Event(BaseModel):
    user_id: int = Field(gt=0)
    game: str = Field(min_length=1, max_length=300)


@app.get('/recommend')
async def get_games(user_id: int = Query(gt=0), k: int = Query(5, ge=1, le=20)):
    user = str(user_id)
    new = recent.get(user, [])
    games = recommend(model, user, k, new)
    return {'user_id': user_id, 'history_size': len(model['history'].get(user, [])),
            'recent': new, 'games': games}


@app.post('/event')
async def add_event(event: Event):
    game = event.game.strip()
    if game not in model['similar']:
        raise HTTPException(404, 'Игры нет в каталоге рекомендаций')
    user = str(event.user_id)
    games = recent.setdefault(user, [])
    if game in games:
        games.remove(game)
    games.append(game)
    recent[user] = games[-5:]
    return {'saved': game}


if __name__ == '__main__':
    uvicorn.run(app, host='127.0.0.1', port=8000)
