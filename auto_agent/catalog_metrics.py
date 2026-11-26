"""Count actual catalog entries, excluding translated copies and unpublished queues."""
from pathlib import Path
from datetime import datetime,timezone,timedelta,date
import json
ROOT=Path(__file__).resolve().parents[1]
def stats():
    today=datetime.now(timezone.utc).date()
    since=today-timedelta(days=6)
    total=recent=0
    for folder,filename in [('apps','published.json'),('mobile/apps','mobile-published.json'),('games/apps','games-published.json')]:
        slugs={p.parent.name for p in (ROOT/'site'/folder).glob('*/index.html')}
        total+=len(slugs)
        records=json.loads((ROOT/'auto_agent/state'/filename).read_text(encoding='utf-8'))
        added=set()
        for row in records:
            if row.get('slug') not in slugs:continue
            raw=row.get('selected_date') or row.get('discovered_at') or ''
            try:day=date.fromisoformat(raw[:10])
            except ValueError:continue
            if since<=day<=today:added.add(row['slug'])
        recent+=len(added)
    return total,recent
def insert(soup,locale):
    box=soup.select_one('main .metrics')
    if not box:return
    total,recent=stats()
    labels={'':('Apps & games','New in last 7 days','Verified downloads','Not available'),'fr':('Applications et jeux','Ajouts des 7 derniers jours','Téléchargements vérifiés','Non disponible'),'ar':('التطبيقات والألعاب','إضافات آخر 7 أيام','التنزيلات الموثقة','غير متاح')}[locale]
    box.clear()
    for value,label in zip((str(total),str(recent),None),labels[:3]):
        item=soup.new_tag('span',attrs={'class':'metric'})
        if value is not None:item.string=value+' '+label
        else:
            item['data-download-unavailable']='1'
            mark=soup.new_tag('span',attrs={'class':'nexdo-download-metric-icon','aria-hidden':'true'})
            mark.string='↓'
            title=soup.new_tag('strong');title.string='—';title['aria-label']=labels[3]
            caption=soup.new_tag('span',attrs={'class':'metric-label'});caption.string=label
            item.append(mark);item.append(title);item.append(caption)
        box.append(item)
