#!/usr/bin/env python3
"""Daily publication targets and screenshot-provenance audit for GET.NEXDO.

One canonical listing is counted once regardless of its EN/FR/AR mirrors.
Targets are best-effort: report real verified results, never synthetic entries.
"""
from collections import Counter
from datetime import datetime
import json
import os
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[1]
STATE=ROOT/'auto_agent'/'state'
DAY=os.getenv('REPORT_DAY') or datetime.now(ZoneInfo('Africa/Casablanca')).date().isoformat()
CATEGORIES=('Security','Productivity','Creative','Utilities','Developer')
TARGET=10

def load(path,default):
    file=STATE/path
    if not file.exists():return default
    return json.loads(file.read_text(encoding='utf-8'))

pc=load(DAY+'.json',{})
queue={c.get('slug'):c for c in pc.get('queue',[])}
published=set(pc.get('published',[]))
numbers=Counter(queue[s].get('category','Other') for s in published if s in queue)
mobile=load('mobile-'+DAY+'.json',{})
games=load('games-'+DAY+'.json',{})
rows=[(cat,numbers[cat],TARGET,len([x for x in queue.values() if x.get('category')==cat])) for cat in CATEGORIES]
rows += [('Mobile AI & Chat',len(mobile.get('published',[])),TARGET,len(mobile.get('queue',[]))),
         ('Games',len(games.get('published',[])),TARGET,len(games.get('queue',[])))]
report=['# GET.NEXDO daily verified publishing audit — '+DAY,'',
        'One app = one canonical listing; translated pages are not extra apps.',
        '',
        '| Category | Verified new listings | Target | Candidate queue | Status |',
        '|---|---:|---:|---:|---|']
for cat,count,target,candidates in rows:
    report.append(f'| {cat} | {count} | {target} | {candidates} | '+('Met' if count>=target else 'Below target')+' |')
report += ['',f'**Total**: {sum(row[1] for row in rows)} verified new listings out of {sum(row[2] for row in rows)} desired.',
           '', 'Shortfalls must be investigated, but never filled using fake, repeated, irrelevant, or non-screen software images.']
text='\n'.join(report)
print(text)
if os.getenv('GITHUB_STEP_SUMMARY'):
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as f:f.write(text+'\n')
if any(c<t for _,c,t,_ in rows):
    print('::warning::One or more daily targets are below quota; review discovery, screenshot evidence and API limits.',file=sys.stderr)
    sys.exit(1)
