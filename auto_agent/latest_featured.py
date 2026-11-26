"""Select newest published directory entries, not pending queues."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def insert(soup,locale):
    for old in soup.select('#nexdo-latest-data'):old.decompose()
    cards={c.get('id'):c for c in soup.select('.flip-card[data-card]')}
    rows=[]
    lang=locale or 'en'
    for folder,filename in [('apps','published.json'),('mobile/apps','mobile-published.json'),('games/apps','games-published.json')]:
        data=json.loads((ROOT/'auto_agent/state'/filename).read_text())
        for i,r in enumerate(data):
            slug=r.get('slug','')
            if not slug or not (ROOT/'site'/folder/slug/'index.html').is_file():continue
            prefix='/'+locale if locale else ''
            path=prefix+'/'+folder+'/'+slug+'/'
            if not (ROOT/'site'/path.strip('/')/'index.html').is_file():continue
            card=cards.get(slug)
            img=card.select_one('.front-preview img') if card else None
            image=r.get('logo_url') or r.get('image') or (img.get('src','') if img else '')
            if not image:continue
            rows.append((r.get('selected_date') or r.get('discovered_at') or '',i,{'name':r.get('name',slug),'href':path,'image':image}))
    rows.sort(key=lambda x:(x[0],x[1]),reverse=True)
    picked=[];seen=set()
    for _,_,r in rows:
        if r['href'] in seen:continue
        seen.add(r['href']);picked.append(r)
        if len(picked)==9:break
    if len(picked)!=9:raise RuntimeError('Expected nine published apps')
    script=soup.new_tag('script',attrs={'type':'application/json','id':'nexdo-latest-data'})
    script.string=json.dumps(picked,ensure_ascii=False).replace('</','<\\/')
    soup.body.append(script)
