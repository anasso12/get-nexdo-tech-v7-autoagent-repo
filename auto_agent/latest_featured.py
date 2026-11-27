"""Select up to 16 recent published entries in each of the three catalog verticals."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def insert(soup,locale):
    for old in soup.select('#nexdo-latest-data'):old.decompose()
    cards={c.get('id'):c for c in soup.select('.flip-card[data-card]')}
    picked=[]
    prefix='/'+locale if locale else ''
    for kind,folder,filename in [('pc','apps','published.json'),('mobile','mobile/apps','mobile-published.json'),('games','games/apps','games-published.json'),('wordpress-plugins','wordpress-plugins/apps','wordpress-plugins-published.json'),('ai-tools','ai-tools/apps','ai-tools-published.json'),('mcp','mcp/apps','mcp-published.json'),('browser-extensions','browser-extensions/apps','browser-extensions-published.json'),('tv-apps','tv-apps/apps','tv-apps-published.json')]:
        rows=[]
        state=ROOT/'auto_agent/state'/filename
        data=json.loads(state.read_text(encoding='utf-8')) if state.exists() else []
        for i,r in enumerate(data):
            slug=r.get('slug','')
            if not slug or not (ROOT/'site'/folder/slug/'index.html').is_file():continue
            path=prefix+'/'+folder+'/'+slug+'/'
            if not (ROOT/'site'/path.strip('/')/'index.html').is_file():continue
            card=cards.get(slug)
            img=card.select_one('.front-preview img') if card else None
            image=r.get('logo_url') or r.get('image') or (img.get('src','') if img else '')
            if not image:continue
            rows.append((r.get('selected_date') or r.get('discovered_at') or '',i,{'category':kind,'name':r.get('name',slug),'href':path,'image':image}))
        rows.sort(key=lambda x:(x[0],x[1]),reverse=True)
        seen=set()
        for _,_,r in rows:
            if r['href'] in seen:continue
            seen.add(r['href']);picked.append(r)
            if len(seen)==16:break
        if kind in ('pc','mobile','games') and len(seen)<8:raise RuntimeError('Expected at least eight published apps for '+kind)
    script=soup.new_tag('script',attrs={'type':'application/json','id':'nexdo-latest-data'})
    script.string=json.dumps(picked,ensure_ascii=False).replace('</','<\\/')
    soup.body.append(script)
