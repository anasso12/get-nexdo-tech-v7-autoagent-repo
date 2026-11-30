"""Shared daily TV quota: 20 unique listings, prefer up to 10 verified games."""
import json
from pathlib import Path
BASE=10
TOTAL=20

def game_limit(apps_published):
    return max(0,min(BASE,TOTAL-apps_published))

def app_limit(games_published):
    return max(BASE,TOTAL-min(BASE,games_published))

def counts(state,day):
    state=Path(state)
    def load(name,default):
        p=state/name
        return json.loads(p.read_text(encoding='utf-8')) if p.exists() else default
    games=load('games-'+day+'.json',{})
    apps=load('tv-apps-'+day+'.json',{})
    game_ids=set(games.get('published',[]))
    app_ids=set(apps.get('published',[]))
    g={x['id'] for x in load('games-published.json',[]) if x.get('id') in game_ids and (x.get('daily_group')=='tv' or (not x.get('daily_group') and x.get('tv_verified') is True))}
    a={x['id'] for x in load('tv-apps-published.json',[]) if x.get('id') in app_ids}
    return len(g),len(a)
