"""Game-specific platform provenance. No fabricated store IDs or TV compatibility."""
import json,re,html
from pathlib import Path
from urllib.parse import urlparse,urlencode
from urllib.request import Request,urlopen
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]
STATE=ROOT/'auto_agent/state/games-published.json'
SITE=ROOT/'site'
# Exact identities, not title similarity; publisher/store URLs are explicitly recorded.
KNOWN={
 '431946152':{'android':'https://play.google.com/store/apps/details?id=com.roblox.client','website':'https://www.roblox.com/'},
 '1501940638':{'android':'https://play.google.com/store/apps/details?id=com.innersloth.spacemafia','website':'https://www.innersloth.com/games/among-us/'},
 '1330123889':{'android':'https://play.google.com/store/apps/details?id=com.supercell.brawlstars','website':'https://supercell.com/en/games/brawlstars/'},
 '529479190':{'android':'https://play.google.com/store/apps/details?id=com.king.candycrushsaga','website':'https://www.king.com/game/candycrush'},
}
def load_games():
    return {a['slug']:a for a in json.loads(STATE.read_text())} if STATE.exists() else {}
def groups(a):
    p=a.get('platform','').lower();links=a.get('platform_links') or {}
    g=[]
    if 'ios' in p or 'android' in p or 'ios' in links or 'android' in links:g.append('mobile')
    if 'windows' in p or 'macos' in p or 'linux' in p or 'browser' in p or 'steam' in p or 'windows' in links:g.append('pc')
    if a.get('tv_verified') is True:g.append('tv')
    return g
def tabs(lang):
    labels={'en':['All Games','Mobile','PC','TV'],'fr':['Tous les jeux','Mobile','PC','TV'],'ar':['كل الألعاب','الهاتف','الحاسوب','التلفاز']}[lang]
    return '<nav aria-label="'+labels[0]+'" class="v-game-tabs" style="display:flex;gap:8px;flex-wrap:wrap;margin:12px 0">'+''.join('<button type="button" class="v-btn" data-game-group="'+g+'" aria-pressed="'+str(i==0).lower()+'">'+label+'</button>' for i,(g,label) in enumerate(zip(('all','mobile','pc','tv'),labels)))+'</nav>'
def game_options(a,sites,packages):
    out=[];url=a.get('url','');source=a.get('source_url','')
    aid=re.search(r'/id(\d+)',url)
    if aid:
        id=aid.group(1);out.append(('ios',url))
        for k,u in KNOWN.get(id,{}).items():out.append((k,u))
        if id in packages and not any(k=='android' for k,u in out):out.append(('android','https://play.google.com/store/apps/details?id='+packages[id]))
        if sites.get(id) and not any(k=='website' for k,u in out):out.append(('website',sites[id]))
    elif a.get('source_type') in ('steam_store','gog_store','xbox_store'):
        out.append(('publisher',url))
    elif a.get('source_type')=='google_play':
        out.append(('android',url))
    elif a.get('platform')=='Web browser':
        out.append(('browser',url))
        if urlparse(source).hostname=='github.com':out.append(('github',source))
    for k,u in (a.get('platform_links') or {}).items():
        if isinstance(u,str) and u.startswith('https://') and not any(p==k or x==u for p,x in out):out.append((k,u))
    return out
def get(url):
    with urlopen(Request(url,headers={'User-Agent':'NEXDO-Catalog/1.0'}),timeout=12) as r:return json.load(r)
def pc_candidates(existing):
    import verticals as v
    out=[]
    try:
        data=get('https://store.steampowered.com/api/featuredcategories?cc=us&l=english')
        ids=list(dict.fromkeys(x['id'] for key in ('top_sellers','new_releases','specials') for x in data.get(key,{}).get('items',[]) if x.get('id')))
        # Search free-to-play store listings as a separate Steam discovery route.
        try:
            search=BeautifulSoup(__import__('independent_sources').fetch('https://store.steampowered.com/search/?maxprice=free&category1=998&supportedlang=english&ndl=1'),'html.parser')
            ids=list(dict.fromkeys(ids+[int(m.group(1)) for a in search.select('a[href*="/app/"]') if (m:=re.search(r'/app/(\d+)',a.get('href','')))]))
            for page in (2,3,4,5):
                try:
                    more=BeautifulSoup(__import__('independent_sources').fetch('https://store.steampowered.com/search/?maxprice=free&category1=998&supportedlang=english&ndl=1&page='+str(page)),'html.parser')
                    ids=list(dict.fromkeys(ids+[int(m.group(1)) for a in more.select('a[href*="/app/"]') if (m:=re.search(r'/app/(\d+)',a.get('href','')))]))
                except Exception as exc:print('WARN Steam pagination',page,type(exc).__name__,flush=True)
        except Exception as ex:print('WARN Steam free search',str(ex)[:120])
        for id in ids[:160]:
            if 'steam-'+str(id) in existing:continue
            try:
                d=get('https://store.steampowered.com/api/appdetails?'+urlencode({'appids':id,'cc':'us','l':'english'})).get(str(id),{}).get('data',{})
                if d.get('type')!='game' or not d.get('is_free') or d.get('required_age',0) not in (0,'0'):continue
                desc=BeautifulSoup(d.get('short_description',''),'html.parser').get_text(' ',strip=True);name=d.get('name','')
                if len(desc)<35 or v.BLOCK.search(name+' '+desc):continue
                platforms=[p for p,key in [('Windows','windows'),('macOS','mac'),('Linux','linux')] if d.get('platforms',{}).get(key)]
                if not platforms:continue
                url='https://store.steampowered.com/app/'+str(id)+'/'
                links={}
                if str(d.get('website') or '').startswith('https://'):links['website']=d['website']
                out.append(dict(id='steam-'+str(id),slug=v.slug(name)+'-steam-'+str(id),name=name,publisher=', '.join(d.get('publishers',[])),description=desc,image=d.get('header_image',''),url=url,source_url=url,source='Steam',source_type='steam_store',platform=' / '.join(platforms),platform_links=links,category='PC game',kind='games',discovered_at=v.DATE,chart_rank=None,score=100))
                if len(out)>=30:break
            except Exception as e:print('WARN Steam game',id,str(e)[:80])
    except Exception as e:print('WARN Steam discovery',str(e)[:100])
    return out
def refresh():
    games=load_games()
    # Apple device metadata is explicit; TV is never inferred from an iPhone listing.
    ids={re.search(r'/id(\d+)',a['url']).group(1):a for a in games.values() if re.search(r'/id(\d+)',a.get('url',''))}
    for batch in [list(ids)[i:i+35] for i in range(0,len(ids),35)]:
        try:
            for row in get('https://itunes.apple.com/lookup?'+urlencode({'id':','.join(batch),'country':'us','entity':'software'})).get('results',[]):
                a=ids.get(str(row.get('trackId')))
                if a and any('appletv' in str(x).lower().replace(' ','') for x in row.get('supportedDevices',[])):a['tv_verified']=True
        except Exception as e:print('WARN game device lookup',str(e)[:100])
    if games:STATE.write_text(json.dumps(list(games.values()),ensure_ascii=False,indent=2))
    for loc in ('en','fr','ar'):
        p=SITE/('' if loc=='en' else loc)/'games/index.html'
        if not p.exists():continue
        soup=BeautifulSoup(p.read_text(),'html.parser')
        directory=soup.select_one('.v-directory')
        for old in soup.select('.v-game-tabs'):old.decompose()
        for c in soup.select('.v-card'):
            a=c.select_one('.v-image[href],h2 a[href]')
            slug=urlparse(a['href']).path.rstrip('/').split('/')[-1] if a else ''
            if slug in games:c['data-game-platforms']=' '.join(groups(games[slug]))
        p.write_text(str(soup),encoding='utf-8')
    print('GAME PLATFORM GROUPS:',{g:sum(g in groups(a) for a in games.values()) for g in ('mobile','pc','tv')})

def daily_group(a):
    if a.get('daily_group') in ('mobile','pc','tv'):return a['daily_group']
    g=groups(a)
    return 'mobile' if 'mobile' in g else 'pc' if 'pc' in g else 'tv' if 'tv' in g else ''

def tv_candidates(existing):
    import verticals as v
    out=[];seen=set(existing)
    # Apple-supported devices explicitly include Apple TV; never infer compatibility from a title.
    terms=('apple tv games','tvos games','arcade games','racing games','puzzle games','family games','platform games','sports games')
    for country,term in [(c,t) for c in ('us','gb','ca','au','fr','de','jp') for t in terms]:
        try:
            rows=get('https://itunes.apple.com/search?'+urlencode({'term':term,'country':country,'entity':'software','limit':100})).get('results',[])
            for row in rows:
                if not any('appletv' in str(x).lower().replace(' ','') for x in row.get('supportedDevices',[])):continue
                a=v.normalized_apple(row,'games')
                if not a or a['id'] in seen:continue
                seen.add(a['id']);a['tv_verified']=True;a['daily_group']='tv';out.append(a)
                if len(out)>=30:return out
        except Exception as e:print('WARN TV game discovery',term,str(e)[:100])
    return out
