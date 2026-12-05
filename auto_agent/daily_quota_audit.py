#!/usr/bin/env python3
"""Account for actual canonical listings, all quotas and recorded blockers."""
from collections import Counter
from datetime import datetime, timedelta, timezone
import json,os,sys
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
ROOT=Path(__file__).resolve().parents[1];STATE=ROOT/'auto_agent/state'
try:
    _TZ=ZoneInfo('Africa/Casablanca')
except ZoneInfoNotFoundError:
    _TZ=timezone(timedelta(hours=1))
DAY=os.getenv('REPORT_DAY') or datetime.now(_TZ).date().isoformat()
CATS=('Security','Productivity','Creative','Utilities','Developer')
def load(name,default):
    p=STATE/name
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else default
def group(a):
    return a.get('daily_group') or ('tv' if a.get('tv_verified') else 'mobile' if a.get('source_type')=='apple_store' or 'ios' in a.get('platform','').lower() else 'pc')
def build():
    rows=[]
    def add(name,q,items,ids,target=10):
        found={str(x.get('slug') if name in {'PC '+c for c in CATS} else x.get('id')) for x in items}
        done=len(found & set(ids));reasons=Counter(str(v) for k,v in q.get('failures',{}).items() if k in found and k not in ids)
        if done<target:
            if not q:reasons['Daily queue missing: discovery did not complete or run']+=1
            elif q.get('discovery_error'):reasons[q['discovery_error']]+=1
            if len(found)<target:reasons['Insufficient verified candidates in queue']+=1
            if not reasons:reasons['No recorded candidate error; inspect workflow jobs for pending, cancellation, timeout or deployment failure']+=1
        rows.append({'category':name,'published':done,'target':target,'candidates':len(found),'reasons':dict(reasons)})
    pc=load(DAY+'.json',{})
    for cat in CATS:add('PC '+cat,pc,[x for x in pc.get('queue',[]) if x.get('category')==cat],pc.get('published',[]))
    from tv_quota import counts,app_limit
    tv_games,tv_apps=counts(STATE,DAY)
    tv_game_target=min(10,tv_games)
    tv_app_target=app_limit(tv_games)
    for k in ('mobile','games','wordpress-plugins','ai-tools','mcp','browser-extensions','tv-apps'):
        q=load(k+'-'+DAY+'.json',{})
        if k=='games':
            for g in ('mobile','pc','tv'):add(g.upper()+' Games',q,[x for x in q.get('queue',[]) if group(x)==g],q.get('published',[]),target=tv_game_target if g=='tv' else 10)
        else:add(k,q,q.get('queue',[]),q.get('published',[]),target=tv_app_target if k=='tv-apps' else 10)
    blog=[x for x in load('blog-published.json',[]) if x.get('date')==DAY]
    rows.append({'category':'Blog articles','published':len(blog),'target':5,'candidates':None,'reasons':{} if len(blog)>=5 else {'See editorial workflow for Gemini, evidence or validation errors':1}})
    return rows
def main():
    rows=build();out=['# NEXDO publishing report — '+DAY,'','Counts are recorded publications in repository state, not proof of live deployment. Localized copies count once.','','| Category | Published | Target | Missing | Candidates |','|---|---:|---:|---:|---:|']
    for r in rows:out.append(f"| {r['category']} | {r['published']} | {r['target']} | {max(0,r['target']-r['published'])} | {r['candidates'] if r['candidates'] is not None else '—'} |")
    tvg=next(r for r in rows if r['category']=='TV Games')
    tva=next(r for r in rows if r['category']=='tv-apps')
    out+=['',f"TV combined: {tvg['published']} games + {tva['published']} apps / 20. Missing TV games are reassigned to TV apps (up to 20)."]
    done=sum(r['published'] for r in rows);target=sum(r['target'] for r in rows)
    out+=['',f'**Total: {done}/{target}**','','## Recorded blockers']
    for r in rows:
        if r['published']<r['target']:
            out.append('- '+r['category']+': '+'; '.join(f'{k} ({v})' for k,v in r['reasons'].items()))
    text='\n'.join(out);print(text)
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as f:f.write(text+'\n')
    if os.getenv('REPORT_JSON'):Path(os.environ['REPORT_JSON']).write_text(json.dumps({'date':DAY,'rows':rows,'published':done,'target':target},ensure_ascii=False,indent=2))
    if any(r['published']<r['target'] for r in rows):sys.exit(1)
if __name__=='__main__':main()
