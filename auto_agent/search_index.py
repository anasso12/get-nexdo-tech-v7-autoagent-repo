"""Localized whole-site search: public pages, categories, apps and metadata keywords."""
import json,re
from pathlib import Path
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'site'
CATALOGS=(('apps','published.json','pc'),('mobile/apps','mobile-published.json','mobile'),('games/apps','games-published.json','games'),('wordpress-plugins/apps','wordpress-plugins-published.json','wordpress'),('ai-tools/apps','ai-tools-published.json','ai'),('mcp/apps','mcp-published.json','mcp'),('browser-extensions/apps','browser-extensions-published.json','extension'),('tv-apps/apps','tv-apps-published.json','tv'))
CATEGORIES={
'security-tools.html':('Security & Privacy','Sécurité et confidentialité','الأمان والخصوصية','security privacy antivirus vpn encryption password'),
'productivity-apps.html':('Productivity Apps','Applications de productivité','تطبيقات الإنتاجية','productivity notes calendar office tasks'),
'creative-software.html':('Creative Software','Logiciels créatifs','برامج التصميم والإبداع','creative design image video audio editor'),
'system-utilities.html':('System Utilities','Utilitaires système','أدوات النظام','utilities system backup files'),
'developer-tools.html':('Developer Tools','Outils développeurs','أدوات المطورين','developer coding programming terminal'),
'mobile/index.html':('Mobile Apps','Applications mobiles','تطبيقات الهاتف','mobile android ios iphone ipad apps'),
'games/index.html':('Games','Jeux','الألعاب','mobile pc tv games gaming android ios windows linux'),
'wordpress-plugins/index.html':('WordPress Plugins','Extensions WordPress','إضافات ووردبريس','wordpress plugin website cms seo'),
'ai-tools/index.html':('AI Tools','Outils IA','أدوات الذكاء الاصطناعي','ai artificial intelligence chatbot image video generator'),
'mcp/index.html':('MCP Tools','Outils MCP','أدوات MCP','mcp model context protocol agents tools'),
'browser-extensions/index.html':('Browser Extensions','Extensions de navigateur','إضافات المتصفح','chrome firefox edge safari browser addons extensions'),
'tv-apps/index.html':('TV Apps','Applications TV','تطبيقات التلفاز','tv android tv apple tv smart tv streaming'),
'latest/index.html':('Latest PC Software','Derniers logiciels PC','أحدث برامج الكمبيوتر','latest pc desktop software windows macos linux')}
PAGES={'index.html':('Home','Accueil','الرئيسية','home nexdo directory apps software'),
'blog/index.html':('Blog','Blog','المدونة','blog articles news guides tutorials')}
def clean(value,limit=700):
    if not isinstance(value,str):return ''
    return re.sub(r'\s+',' ',value).strip()[:limit]
def build(mapping,final=True):
    source_paths={target:source for source,target in mapping.items()}
    app_records={}
    for folder,state_file,kind in CATALOGS:
        path=ROOT/'auto_agent/state'/state_file
        for item in (json.loads(path.read_text(encoding='utf-8')) if path.exists() else []):
            if item.get('slug'):app_records['/'+folder+'/'+item['slug']+'/']=(item,kind)
    for pos,(locale,prefix) in enumerate((('en',''),('fr','/fr'),('ar','/ar'))):
        entries=[];seen=set()
        for page in sorted((SITE/prefix.strip('/')).rglob('*.html')):
            relative=page.relative_to(SITE/prefix.strip('/'))
            if relative.parts[0] in ('assets','fr','ar') or page.name in ('locker.html','404.html'):continue
            soup=BeautifulSoup(page.read_text(encoding='utf-8'),'html.parser')
            if not soup.head or not soup.find('main'):continue
            robots=' '.join(str(t.get('content','')) for t in soup.head.find_all('meta') if str(t.get('name','')).lower() in ('robots','googlebot'))
            if re.search(r'\bnoindex\b',robots,re.I) or soup.head.find('meta',attrs={'http-equiv':re.compile('^refresh$',re.I)}):continue
            rel=relative.as_posix()
            route=('/' if rel=='index.html' else '/'+rel.removesuffix('index.html')) if page.name=='index.html' else '/'+(rel.removesuffix('.html') if final else rel)
            href=prefix+route
            if href in seen:continue
            seen.add(href)
            original=source_paths.get(href,href).removeprefix(prefix)
            app=app_records.get(original)
            heading=soup.select_one('main h1')
            title=clean(heading.get_text(' ',strip=True) if heading else soup.title.get_text(' ',strip=True) if soup.title else '',160)
            meta=[]
            for m in soup.head.find_all('meta'):
                if str(m.get('name','')).lower() in ('description','keywords'):
                    meta.append(clean(m.get('content',''),350))
            keywords=[];extra=[]
            if app:
                record,kind=app
                name=clean(record.get('name') or title,160)
                copy=(record.get('copy') or {}).get(locale,{})
                if not isinstance(copy,dict):copy={}
                keywords=[clean(record.get(k),400) for k in ('description','category','platform','publisher','source')]
                keywords += [clean(copy.get(k),350) for k in ('summary','benefits','why','features')]
                keywords += [clean(k,80) for k in (record.get('topics') or []) if isinstance(k,str)]
                extra=[kind,original.replace('/',' ').replace('-',' ')]
            elif rel in CATEGORIES or rel in PAGES:
                info=CATEGORIES.get(rel) or PAGES[rel]
                name=info[pos];kind='category' if rel in CATEGORIES else 'page'
                extra=list(info[:3]);keywords=[info[3],title]
            else:
                name=title;kind='app' if '/apps/' in href else 'page'
            if not name:continue
            keyword=clean(' '.join(x for x in keywords+meta if x),950)
            aliases=clean(' '.join(x for x in extra if x),260)
            entries.append([name,href,kind,keyword,aliases])
        counts={}
        for row in entries:counts[row[2]]=counts.get(row[2],0)+1
        assert counts.get('category',0)>=10 and counts.get('page',0)>=2 and len(entries)>100,(locale,counts)
        target=SITE/'assets'/f'catalog-search-{locale}.json'
        target.write_text(json.dumps(entries,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
        print('SITE SEARCH',locale,len(entries),counts,flush=True)
if __name__=='__main__':build({},final=False)
