"""Conservative cross-store identity matching; persist verified package evidence.
Search results are candidates, not download links until the exact listing agrees
on title AND developer. No generated package IDs or search-as-download links.
"""
import json,re,unicodedata,time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode,urlparse,parse_qs
from urllib.request import Request,urlopen
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]/'auto_agent/state'
CACHE=ROOT/'mobile-store-matches.json'
def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',s or '').casefold() if c.isalnum())
def brand(s):
    s=re.sub(r'\b(?:incorporated|inc|llc|ltd|limited|corporation|corp|company|co|pte|gmbh|llp|sarl|ag)\b',' ',s or '',flags=re.I)
    return norm(s)
def get(url):
    with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0','Accept-Language':'en-US,en;q=0.9'}),timeout=12) as r:
        if urlparse(r.geturl()).hostname!='play.google.com':raise ValueError('unexpected host')
        return BeautifulSoup(r.read(),'html.parser')
def check(pkg,a):
    if not re.fullmatch(r'[A-Za-z][\w]*(?:\.[\w]+)+',pkg):return False
    p=get('https://play.google.com/store/apps/details?'+urlencode({'id':pkg,'hl':'en','gl':'US'}))
    title=p.select_one('h1')
    dev=p.select_one('a[href*="/store/apps/dev"],a[href*="/store/apps/developer"]')
    if not title or not dev:return False
    return norm(title.get_text(' ',strip=True))==norm(a['name']) and brand(dev.get_text(' ',strip=True))==brand(a['publisher']) and len(brand(a['publisher']))>=3
def match(a):
    try:
        p=get('https://play.google.com/store/search?'+urlencode({'q':a['name']+' '+a['publisher'],'c':'apps','hl':'en','gl':'US'}))
        ids=list(dict.fromkeys(parse_qs(urlparse(x['href']).query).get('id',[''])[0] for x in p.select('a[href*="/store/apps/details?id="]')))
        for pkg in ids[:5]:
            if check(pkg,a):return (a['id'][6:],pkg)
    except HTTPError as e:
        if e.code==429:raise
        print('WARN Play match',a['id'],str(e)[:100])
    except Exception as e:print('WARN Play match',a['id'],str(e)[:100])
    return (a['id'][6:],None)
def resolve():
    from platform_downloads import ANDROID_BY_APPLE_ID
    from game_platforms import KNOWN
    rows={}
    for kind in ('mobile','games'):
        p=ROOT/(kind+'-published.json')
        if p.exists():
            for a in json.loads(p.read_text()):
                if a['id'].startswith('apple-'):rows[a['id'][6:]]=a
    cache=json.loads(CACHE.read_text()) if CACHE.exists() else {}
    known=dict(ANDROID_BY_APPLE_ID)
    # Explicit known mappings from existing catalog source.
    for id,links in KNOWN.items():
        u=links.get('android','')
        if urlparse(u).hostname=='play.google.com':known[id]=parse_qs(urlparse(u).query).get('id',[''])[0]
    todo=[a for id,a in rows.items() if id not in known and not cache.get(id,{}).get('package') and time.time()-cache.get(id,{}).get('checked',0)>86400]
    # Bound each run; retry unresolved entries on subsequent publishing cycles.
    todo.sort(key=lambda a:cache.get(a['id'][6:],{}).get('checked',0))
    for a in todo[:40]:
        try:id,pkg=match(a)
        except HTTPError as e:
            if e.code==429:
                print('::warning::Google Play rate limit; stop requests, preserve matches and retry on a later scheduled run')
                break
            raise
        cache[id]={'package':pkg,'checked':int(time.time()),'evidence':'exact Play title and developer' if pkg else 'unresolved'}
        time.sleep(1.5)
    CACHE.write_text(json.dumps(cache,indent=2),encoding='utf-8')
    result={id:r['package'] for id,r in cache.items() if r.get('package')}
    result.update({id:pkg for id,pkg in known.items() if pkg})
    count=sum(id in result for id in rows)
    print('MOBILE CROSS STORE:',count,'/',len(rows),'unique iOS listings matched to Google Play')
    if count<len(rows):print(f'::warning::DUAL STORE COVERAGE INCOMPLETE: {len(rows)-count} apps still lack a verified Play listing; deployment success is not coverage success')
    return result
