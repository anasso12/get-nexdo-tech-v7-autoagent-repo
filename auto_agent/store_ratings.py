"""Collect public user ratings from exact publisher/store identities.
No invented ratings; no AppBrain paid requests; preserve last verified data on transient errors."""
import json,re,math
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone,timedelta
from urllib.parse import urlencode,urlparse,parse_qs
from urllib.request import Request,urlopen
from bs4 import BeautifulSoup

def get(url,as_json=True):
    req=Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; NEXDO public catalog ratings/1.0)','Accept':'application/json' if as_json else 'text/html,application/xhtml+xml'})
    with urlopen(req,timeout=15) as response:
        return json.load(response) if as_json else response.read().decode('utf-8',errors='replace')

def identity(row):
    aid=str(row.get('id',''));src=urlparse(row.get('source_url') or row.get('url') or '')
    if aid.startswith('amo-') and aid[4:].isdigit() and src.hostname=='addons.mozilla.org':
        return ('mozilla',aid[4:])
    if aid.startswith('wp-') and re.fullmatch('[a-z0-9-]+',aid[3:]) and src.hostname=='wordpress.org':
        return ('wordpress',aid[3:])
    if aid.startswith('play-') and re.fullmatch(r'[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+',aid[5:]) and src.hostname=='play.google.com' and parse_qs(src.query).get('id')==[aid[5:]]:
        return ('google_play',aid[5:])
    return None

def number(value):
    if isinstance(value,bool):return None
    try:
        n=float(str(value).replace(',',''))
        return n if math.isfinite(n) else None
    except (ValueError,TypeError):return None

def result(score,count,kind,now,count_kind='ratings'):
    score=number(score);count=number(count)
    if score is None or count is None or not 0<score<=5 or count<=0 or count!=int(count):return None
    return {'score':round(score,2),'count':int(count),'source':kind,'checked_at':now.isoformat(),'count_kind':count_kind}

def fetch_rating(identity,now):
    kind,ident=identity
    if kind=='mozilla':
        d=get('https://addons.mozilla.org/api/v5/addons/addon/'+ident+'/')
        if str(d.get('id'))!=ident:return None
        ratings=d.get('ratings') or {}
        return result(ratings.get('average'),ratings.get('count'),kind,now)
    if kind=='wordpress':
        d=get('https://api.wordpress.org/plugins/info/1.2/?'+urlencode({'action':'plugin_information','request[slug]':ident,'request[fields][ratings]':'true'}))
        if d.get('slug')!=ident:return None
        score=number(d.get('rating'))
        return result(score/20 if score is not None else None,d.get('num_ratings'),kind,now)
    url='https://play.google.com/store/apps/details?'+urlencode({'id':ident,'hl':'en-US','gl':'US'})
    soup=BeautifulSoup(get(url,False),'html.parser')
    canonical=soup.select_one('link[rel="canonical"]')
    if canonical and parse_qs(urlparse(canonical.get('href','')).query).get('id')!=[ident]:return None
    def walk(obj):
        if isinstance(obj,list):
            for item in obj:yield from walk(item)
        elif isinstance(obj,dict):
            if obj.get('@type') in ('SoftwareApplication','MobileApplication','VideoGame'):yield obj
            if '@graph' in obj:yield from walk(obj['@graph'])
    for tag in soup.select('script[type="application/ld+json"]'):
        try:data=json.loads(tag.string or tag.get_text())
        except (ValueError,TypeError):continue
        for item in walk(data):
            rating=item.get('aggregateRating') or {}
            if not isinstance(rating,dict):continue
            score=rating.get('ratingValue')
            count=rating.get('ratingCount')
            count_kind='ratings'
            if count is None:count=rating.get('reviewCount');count_kind='reviews'
            found=result(score,count,kind,now,count_kind)
            if found:return found
    return None

def refresh_extra(rows,items,now):
    identities={key:identity(row) for key,row in rows.items()}
    identities={key:v for key,v in identities.items() if v}
    slots={kind+':'+ident:(kind,ident) for kind,ident in identities.values()}
    def fresh(slot):
        try:return now-datetime.fromisoformat(items[slot]['checked_at'])<timedelta(days=2)
        except (KeyError,TypeError,ValueError):return False
    def fetch(slot):
        try:return slot,fetch_rating(slots[slot],now)
        except Exception as exc:
            print('WARN rating source',slot,type(exc).__name__,flush=True)
            return slot,None
    pending=[slot for slot in slots if not fresh(slot)][:60]
    with ThreadPoolExecutor(max_workers=8) as pool:
        for slot,rating in pool.map(fetch,pending):
            if rating:items[slot]=rating
    ratings={key:items[kind+':'+ident] for key,(kind,ident) in identities.items() if kind+':'+ident in items}
    for kind in ('mozilla','wordpress','google_play'):
        total=sum(k==kind for k,i in identities.values())
        done=sum(v.get('source')==kind for v in ratings.values())
        print('STORE RATINGS',kind,done,'/',total,flush=True)
    return ratings
